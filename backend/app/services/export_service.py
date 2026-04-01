"""Export service for chat sessions."""

import json
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.session import Session
from app.schemas.export import ExportFormat


class ExportService:
    """Service for exporting chat sessions."""

    async def export_session(
        self,
        session: Session,
        format: ExportFormat = ExportFormat.MARKDOWN,
        include_metadata: bool = True,
        include_sources: bool = True,
    ) -> tuple[str, str, str]:
        """
        Export a session to the specified format.

        Args:
            session: Session model with messages loaded
            format: Export format (markdown, json, text)
            include_metadata: Whether to include session metadata
            include_sources: Whether to include RAG sources

        Returns:
            Tuple of (content, filename, content_type)
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in session.title)[:50]

        if format == ExportFormat.MARKDOWN:
            content = self._to_markdown(session, include_metadata, include_sources)
            filename = f"{safe_title}_{timestamp}.md"
            content_type = "text/markdown"
        elif format == ExportFormat.JSON:
            content = self._to_json(session, include_metadata, include_sources)
            filename = f"{safe_title}_{timestamp}.json"
            content_type = "application/json"
        else:  # TEXT
            content = self._to_text(session, include_metadata, include_sources)
            filename = f"{safe_title}_{timestamp}.txt"
            content_type = "text/plain"

        return content, filename, content_type

    def _to_markdown(
        self,
        session: Session,
        include_metadata: bool,
        include_sources: bool,
    ) -> str:
        """Convert session to Markdown format."""
        lines: list[str] = []

        # Title
        lines.append(f"# {session.title}")
        lines.append("")

        # Metadata
        if include_metadata:
            lines.append("## 会话信息")
            lines.append("")
            lines.append(f"- **创建时间**: {session.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f"- **最后更新**: {session.updated_at.strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f"- **消息数量**: {session.message_count}")
            lines.append(f"- **模型**: {session.model}")
            if session.total_tokens > 0:
                lines.append(f"- **总Token数**: {session.total_tokens}")
            lines.append("")

        # Messages
        lines.append("## 对话记录")
        lines.append("")

        for message in session.messages:
            if message.role == "user":
                lines.append("### 👤 用户")
            else:
                lines.append("### 🤖 助手")

            lines.append("")
            lines.append(message.content)
            lines.append("")

            # Sources
            if include_sources and message.sources:
                try:
                    sources = json.loads(message.sources)
                    if sources:
                        lines.append("**引用来源:**")
                        lines.append("")
                        for i, source in enumerate(sources, 1):
                            doc_id = source.get("document_id", "未知")
                            score = source.get("score", 0)
                            lines.append(f"{i}. 文档 {doc_id} (相关度: {score:.2f})")
                        lines.append("")
                except json.JSONDecodeError:
                    pass

            lines.append("---")
            lines.append("")

        return "\n".join(lines)

    def _to_json(
        self,
        session: Session,
        include_metadata: bool,
        include_sources: bool,
    ) -> str:
        """Convert session to JSON format."""
        data: dict[str, Any] = {
            "title": session.title,
            "messages": [],
        }

        if include_metadata:
            data["metadata"] = {
                "id": session.id,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "message_count": session.message_count,
                "model": session.model,
                "temperature": session.temperature,
                "total_tokens": session.total_tokens,
            }

        for message in session.messages:
            msg_data = {
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at.isoformat(),
            }

            if include_sources and message.sources:
                try:
                    msg_data["sources"] = json.loads(message.sources)
                except json.JSONDecodeError:
                    msg_data["sources"] = None

            data["messages"].append(msg_data)

        return json.dumps(data, ensure_ascii=False, indent=2)

    def _to_text(
        self,
        session: Session,
        include_metadata: bool,
        include_sources: bool,
    ) -> str:
        """Convert session to plain text format."""
        lines: list[str] = []

        # Title
        lines.append(f"{'=' * 50}")
        lines.append(f"  {session.title}")
        lines.append(f"{'=' * 50}")
        lines.append("")

        # Metadata
        if include_metadata:
            lines.append(f"创建时间: {session.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f"消息数量: {session.message_count}")
            lines.append(f"模型: {session.model}")
            lines.append("")

        # Messages
        for message in session.messages:
            if message.role == "user":
                lines.append("[用户]")
            else:
                lines.append("[助手]")

            lines.append(message.content)
            lines.append("")

            if include_sources and message.sources:
                try:
                    sources = json.loads(message.sources)
                    if sources:
                        lines.append("引用来源:")
                        for i, source in enumerate(sources, 1):
                            doc_id = source.get("document_id", "未知")
                            lines.append(f"  {i}. 文档 {doc_id}")
                        lines.append("")
                except json.JSONDecodeError:
                    pass

            lines.append("-" * 40)
            lines.append("")

        return "\n".join(lines)


# Singleton instance
export_service = ExportService()
