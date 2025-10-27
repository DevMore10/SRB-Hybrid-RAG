"""
Session management for conversational RAG.

Handles conversation history persistence across requests.
"""

from typing import Dict, Optional
from datetime import datetime, timedelta
from orchestration import ConversationalRAG
import uuid
from loguru import logger


class SessionManager:
    """
    Manages conversational RAG sessions.

    Features:
    - Session creation with unique IDs
    - Conversation history per session
    - Automatic cleanup of old sessions
    - Session timeout (30 minutes default)
    """

    def __init__(self, vector_retriever, graph_retriever, reranker, llm_client, timeout_minutes: int = 30):
        """
        Initialize session manager.

        Args:
            vector_retriever: Vector retriever instance
            graph_retriever: Graph retriever instance
            reranker: Reranker instance
            llm_client: LLM client instance
            timeout_minutes: Session timeout in minutes
        """
        self.sessions: Dict[str, Dict] = {}
        self.vector_retriever = vector_retriever
        self.graph_retriever = graph_retriever
        self.reranker = reranker
        self.llm_client = llm_client
        self.timeout = timedelta(minutes=timeout_minutes)

        logger.info(f"SessionManager initialized with {timeout_minutes}min timeout")

    def create_session(self, session_id: Optional[str] = None) -> str:
        """
        Create a new session.

        Args:
            session_id: Optional custom session ID, generates UUID if not provided

        Returns:
            Session ID
        """
        if session_id is None:
            session_id = str(uuid.uuid4())

        # Create new RAG instance for this session (each session gets its own history)
        from orchestration import ConversationalRAG

        session_rag = ConversationalRAG(
            vector_retriever=self.vector_retriever,
            graph_retriever=self.graph_retriever,
            reranker=self.reranker,
            llm_client=self.llm_client
        )

        self.sessions[session_id] = {
            "rag": session_rag,
            "created_at": datetime.now(),
            "last_accessed": datetime.now(),
            "query_count": 0
        }

        logger.info(f"Created session: {session_id}")
        return session_id

    def get_session(self, session_id: str) -> Optional[ConversationalRAG]:
        """
        Get RAG instance for a session.

        Args:
            session_id: Session ID

        Returns:
            ConversationalRAG instance or None if session not found/expired
        """
        if session_id not in self.sessions:
            logger.warning(f"Session not found: {session_id}")
            return None

        session = self.sessions[session_id]

        # Check if session expired
        if datetime.now() - session["last_accessed"] > self.timeout:
            logger.info(f"Session expired: {session_id}")
            self.delete_session(session_id)
            return None

        # Update last accessed time
        session["last_accessed"] = datetime.now()
        session["query_count"] += 1

        return session["rag"]

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.

        Args:
            session_id: Session ID

        Returns:
            True if deleted, False if not found
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Deleted session: {session_id}")
            return True
        return False

    def reset_session(self, session_id: str) -> bool:
        """
        Reset conversation history for a session.

        Args:
            session_id: Session ID

        Returns:
            True if reset, False if session not found
        """
        rag = self.get_session(session_id)
        if rag is None:
            return False

        rag.reset_conversation()
        logger.info(f"Reset session: {session_id}")
        return True

    def cleanup_expired_sessions(self):
        """Remove all expired sessions"""
        now = datetime.now()
        expired = [
            sid for sid, session in self.sessions.items()
            if now - session["last_accessed"] > self.timeout
        ]

        for sid in expired:
            self.delete_session(sid)

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired sessions")

    def get_session_stats(self, session_id: str) -> Optional[Dict]:
        """
        Get statistics for a session.

        Args:
            session_id: Session ID

        Returns:
            Session stats or None if not found
        """
        if session_id not in self.sessions:
            return None

        session = self.sessions[session_id]
        rag = session["rag"]

        return {
            "session_id": session_id,
            "created_at": session["created_at"].isoformat(),
            "last_accessed": session["last_accessed"].isoformat(),
            "query_count": session["query_count"],
            "conversation_length": len(rag.get_history())
        }

    def get_all_stats(self) -> Dict:
        """Get statistics for all sessions"""
        return {
            "total_sessions": len(self.sessions),
            "sessions": {
                sid: self.get_session_stats(sid)
                for sid in self.sessions.keys()
            }
        }
