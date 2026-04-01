"""Main API router that includes all sub-routers."""

from fastapi import APIRouter

from app.api import auth, chat, documents, feedback, knowledge_bases, sessions, users

api_router = APIRouter()

# Include all sub-routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(knowledge_bases.router, prefix="/knowledge-bases", tags=["Knowledge Bases"])
api_router.include_router(documents.router, prefix="/documents", tags=["Documents"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["Sessions"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
api_router.include_router(feedback.router, prefix="/feedback", tags=["Feedback"])
