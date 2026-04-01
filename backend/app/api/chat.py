"""Chat API endpoints."""

import json
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database import get_db
from app.dependencies import ActiveUser
from app.models.document import Document
from app.models.message import Message
from app.models.session import Session
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    IntentInfo,
    MessageResponse,
    SessionCreate,
    SessionResponse,
)
from app.services.rag.rag_service import rag_service
from app.services.llm.zhipu import zhipu_llm_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> ChatResponse:
    """Send a chat message and get a response."""
    # Get or create session
    if request.session_id:
        result = await db.execute(
            select(Session)
            .where(Session.id == request.session_id)
            .options(selectinload(Session.messages))
        )
        session = result.scalar_one_or_none()

        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )

        if session.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this session",
            )
    else:
        # Create new session
        session = Session(
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message,
            user_id=current_user.id,
            knowledge_base_id=request.knowledge_base_id,
            model=request.model or settings.zhipu_model,
            temperature=request.temperature or 0.7,
            max_tokens=request.max_tokens,
        )
        db.add(session)
        await db.flush()

    # Save user message
    user_message = Message(
        session_id=session.id,
        role="user",
        content=request.message,
    )
    db.add(user_message)
    await db.flush()

    # Build knowledge base IDs list
    kb_ids = request.knowledge_base_ids or []
    if request.knowledge_base_id and request.knowledge_base_id not in kb_ids:
        kb_ids.append(request.knowledge_base_id)

    # RAG retrieval
    sources = []
    context = ""
    if request.use_rag and kb_ids:
        try:
            top_k = request.top_k or settings.top_k_retrieval
            score_threshold = request.score_threshold or 0.7

            retrieved = await rag_service.retrieve_and_rerank(
                db=db,
                query=request.message,
                knowledge_base_ids=kb_ids,
                top_k=top_k,
                score_threshold=score_threshold,
                rerank_top_k=settings.rerank_top_k,
                use_rewrite=request.use_rewrite,
            )

            if retrieved:
                # Fetch document names for sources
                doc_ids = [doc.get("document_id") for doc in retrieved if doc.get("document_id")]
                if doc_ids:
                    doc_result = await db.execute(
                        select(Document.id, Document.filename).where(Document.id.in_(doc_ids))
                    )
                    doc_map = {row[0]: row[1] for row in doc_result.all()}
                else:
                    doc_map = {}

                sources = [
                    {
                        "document_id": doc.get("document_id"),
                        "document_name": doc_map.get(doc.get("document_id"), "Unknown"),
                        "chunk_id": doc.get("chunk_id"),
                        "score": doc.get("score"),
                        "content": doc.get("content", "")[:200] + "...",  # Truncate for response
                    }
                    for doc in retrieved
                ]
                context = rag_service.build_context(retrieved)

        except Exception as e:
            logger.error(f"RAG retrieval error: {e}")

    # Build messages for LLM
    if context:
        llm_messages = rag_service.build_rag_prompt(
            query=request.message,
            context=context,
        )
    else:
        llm_messages = [{"role": "user", "content": request.message}]

    # Detect topic switch and handle conversation history
    intent_info = None
    should_use_history = True

    if request.session_id and session.messages and request.detect_intent:
        # Build history for intent detection
        history_for_detection = [
            {"role": msg.role, "content": msg.content}
            for msg in session.messages[-5:]  # Last 5 messages for detection
        ]

        # Detect if topic has switched
        intent_info = await rag_service.detect_topic_switch(
            query=request.message,
            conversation_history=history_for_detection,
        )

        # If topic switched with high confidence, don't use old history
        if intent_info["is_topic_switch"] and intent_info["confidence"] > 0.7:
            should_use_history = False
            logger.info(f"Topic switch detected: {intent_info['reason']}")

    # Add conversation history if continuing session and no topic switch
    if request.session_id and session.messages and should_use_history:
        history_messages = [
            {"role": msg.role, "content": msg.content}
            for msg in session.messages[-10:]  # Last 10 messages for context
        ]
        # Insert history before current message
        if context:
            # Keep system message, add history, then current prompt
            llm_messages = [llm_messages[0]] + history_messages + [llm_messages[-1]]
        else:
            llm_messages = history_messages + llm_messages

    # Call LLM
    try:
        llm_response = await zhipu_llm_service.chat(
            messages=llm_messages,
            model=request.model or session.model,
            temperature=request.temperature or session.temperature,
            max_tokens=request.max_tokens or 2048,
        )
        assistant_content = llm_response.get("content", "")
    except Exception as e:
        logger.error(f"LLM call error: {e}")
        assistant_content = "抱歉，生成回答时出现错误，请稍后重试。"

    # Save assistant message
    assistant_message = Message(
        session_id=session.id,
        role="assistant",
        content=assistant_content,
        model=session.model,
        sources=json.dumps(sources) if sources else None,
        prompt_tokens=llm_response.get("usage", {}).get("prompt_tokens", 0) if "llm_response" in dir() else 0,
        completion_tokens=llm_response.get("usage", {}).get("completion_tokens", 0) if "llm_response" in dir() else 0,
    )
    assistant_message.total_tokens = (assistant_message.prompt_tokens or 0) + (assistant_message.completion_tokens or 0)
    db.add(assistant_message)

    # Update session stats
    session.message_count += 2
    session.total_tokens += assistant_message.total_tokens
    await db.commit()
    await db.refresh(assistant_message)

    return ChatResponse(
        session_id=session.id,
        message=MessageResponse.model_validate(assistant_message),
        sources=sources,
        intent=IntentInfo(**intent_info) if intent_info else None,
        finish_reason="stop",
    )


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> StreamingResponse:
    """Stream chat response."""
    # Similar setup as chat endpoint
    if request.session_id:
        result = await db.execute(
            select(Session).where(Session.id == request.session_id)
        )
        session = result.scalar_one_or_none()

        if not session or session.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found or unauthorized",
            )
    else:
        session = Session(
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message,
            user_id=current_user.id,
            knowledge_base_id=request.knowledge_base_id,
            model=request.model or settings.zhipu_model,
        )
        db.add(session)
        await db.flush()

    # Save user message
    user_message = Message(
        session_id=session.id,
        role="user",
        content=request.message,
    )
    db.add(user_message)
    await db.commit()

    # Build knowledge base IDs list
    kb_ids = request.knowledge_base_ids or []
    if request.knowledge_base_id and request.knowledge_base_id not in kb_ids:
        kb_ids.append(request.knowledge_base_id)

    # RAG retrieval
    sources = []
    context = ""
    if request.use_rag and kb_ids:
        try:
            top_k = request.top_k or settings.top_k_retrieval
            score_threshold = request.score_threshold or 0.7

            retrieved = await rag_service.retrieve_and_rerank(
                db=db,
                query=request.message,
                knowledge_base_ids=kb_ids,
                top_k=top_k,
                score_threshold=score_threshold,
                rerank_top_k=settings.rerank_top_k,
                use_rewrite=request.use_rewrite,
            )

            if retrieved:
                # Fetch document names for sources
                doc_ids = [doc.get("document_id") for doc in retrieved if doc.get("document_id")]
                if doc_ids:
                    doc_result = await db.execute(
                        select(Document.id, Document.filename).where(Document.id.in_(doc_ids))
                    )
                    doc_map = {row[0]: row[1] for row in doc_result.all()}
                else:
                    doc_map = {}

                sources = [
                    {
                        "document_id": doc.get("document_id"),
                        "document_name": doc_map.get(doc.get("document_id"), "Unknown"),
                        "chunk_id": doc.get("chunk_id"),
                        "score": doc.get("score"),
                    }
                    for doc in retrieved
                ]
                context = rag_service.build_context(retrieved)

        except Exception as e:
            logger.error(f"RAG retrieval error: {e}")

    # Build messages for LLM
    if context:
        llm_messages = rag_service.build_rag_prompt(
            query=request.message,
            context=context,
        )
    else:
        llm_messages = [{"role": "user", "content": request.message}]

    async def generate():
        """Generate streaming response."""
        import asyncio

        full_content = ""

        try:
            async for chunk in zhipu_llm_service.chat_stream(
                messages=llm_messages,
                model=request.model or session.model,
                temperature=request.temperature or session.temperature,
                max_tokens=request.max_tokens or 2048,
            ):
                full_content += chunk
                yield f"data: {json.dumps({'content': chunk})}\n\n"

            # Save assistant message after streaming completes
            assistant_message = Message(
                session_id=session.id,
                role="assistant",
                content=full_content,
                model=session.model,
                sources=json.dumps(sources) if sources else None,
            )
            db.add(assistant_message)
            session.message_count += 2
            await db.commit()

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
    )
