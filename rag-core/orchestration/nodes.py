"""
Workflow nodes for LangGraph RAG orchestration.

Each node is a function that takes state and returns updated state.
"""

from typing import Dict, Any
from loguru import logger

from orchestration.state import SRBRAGState
from retrieval import HybridRetriever, JinaReranker
from generation import ContextBuilder, GeminiClient, SYSTEM_PROMPT, format_user_prompt, ExplainabilityTracker


class RAGNodes:
    """
    Collection of workflow nodes for RAG pipeline.

    Each node is a pure function: state -> state
    """

    def __init__(
        self,
        hybrid_retriever: HybridRetriever,
        reranker: JinaReranker,
        context_builder: ContextBuilder,
        llm_client: GeminiClient
    ):
        self.hybrid_retriever = hybrid_retriever
        self.reranker = reranker
        self.context_builder = context_builder
        self.llm_client = llm_client

    def parse_query_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Parse query with conversation context.

        Determines:
        - Query intent
        - Extracted entities
        - Whether previous context is needed
        """
        logger.info(f"[Node: parse_query] Processing query: {state['query']}")

        query = state["query"]
        chat_history = state.get("chat_history", [])

        # Check if query refers to previous context
        needs_context = any(
            word in query.lower()
            for word in ["that", "this", "it", "them", "more", "what about", "how about"]
        )

        # If needs context and we have history, enrich query
        enriched_query = query
        if needs_context and chat_history:
            # Get last assistant message for context
            last_messages = [msg for msg in chat_history if msg.role == "assistant"]
            if last_messages:
                last_context = last_messages[-1].content[:200]  # First 200 chars
                enriched_query = f"Context: {last_context}\n\nQuestion: {query}"
                logger.info(f"[Node: parse_query] Enriched query with previous context")

        # Parse intent (using hybrid retriever's logic)
        results, intent = self.hybrid_retriever.retrieve_with_context(enriched_query, top_k=1)

        # Update state
        return {
            "query_intent": intent.query_type,
            "entities": intent.entities,
            "needs_context": needs_context,
            "retrieval_strategy": "hybrid" if (intent.use_vector and intent.use_graph) else ("vector" if intent.use_vector else "graph"),
            "decision_log": [
                f"Query parsed: intent={intent.query_type}",
                f"Entities detected: {intent.entities}",
                f"Needs previous context: {needs_context}"
            ]
        }

    def hybrid_retrieve_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Hybrid retrieval from vector and graph databases.
        """
        logger.info(f"[Node: hybrid_retrieve] Retrieving with strategy: {state.get('retrieval_strategy')}")

        query = state["query"]

        # Enrich with context if needed
        if state.get("needs_context") and state.get("chat_history"):
            last_messages = [msg for msg in state["chat_history"] if msg.role == "assistant"]
            if last_messages:
                context = last_messages[-1].content[:200]
                query = f"Previous context: {context}\n\nCurrent question: {query}"

        # Retrieve
        results, intent = self.hybrid_retriever.retrieve_with_context(query, top_k=15)

        logger.info(f"[Node: hybrid_retrieve] Retrieved {len(results)} chunks")

        # Determine why this strategy
        if intent.query_type == "general":
            why = "General policy question -> Vector search for semantic similarity"
        elif intent.query_type == "course":
            why = "Course query -> Hybrid (Vector + Graph) for complete info"
        elif intent.query_type == "prerequisite":
            why = "Prerequisite query -> Graph for relationships + Vector for policies"
        else:
            why = f"{intent.query_type} query type detected"

        return {
            "retrieved_chunks": results,
            "why_strategy": why,
            "decision_log": [
                f"Retrieved {len(results)} chunks",
                f"Strategy: {state.get('retrieval_strategy')}",
                f"Reason: {why}"
            ]
        }

    def rerank_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Rerank retrieved chunks using Jina.
        """
        logger.info(f"[Node: rerank] Reranking chunks")

        query = state["query"]
        results = state.get("retrieved_chunks", [])

        if not results:
            logger.warning("[Node: rerank] No chunks to rerank")
            return {"reranked_chunks": []}

        # Rerank
        reranked = self.reranker.rerank(query, results, top_k=8)

        logger.info(f"[Node: rerank] Reranked to top {len(reranked)} chunks")

        return {
            "reranked_chunks": reranked,
            "decision_log": [
                f"Reranked {len(results)} -> {len(reranked)} chunks",
                f"Top score: {reranked[0].score:.3f}" if reranked else "No results"
            ]
        }

    def build_context_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Build formatted context from reranked chunks.
        """
        logger.info(f"[Node: build_context] Building context")

        reranked = state.get("reranked_chunks", [])

        if not reranked:
            context = "No relevant information found in the Student Resource Book."
        else:
            context = self.context_builder.build_context(reranked, include_metadata=True)

        context_tokens = len(context) // 4

        logger.info(f"[Node: build_context] Context: {len(context)} chars (~{context_tokens} tokens)")

        return {
            "context": context,
            "decision_log": [
                f"Context built: {len(context)} chars",
                f"Sources: {len(reranked)} chunks"
            ]
        }

    def generate_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Generate answer using Gemini LLM.
        """
        logger.info(f"[Node: generate] Generating answer")

        query = state["query"]
        context = state.get("context", "")

        # Build prompt
        prompt = format_user_prompt(query, context)

        # Generate
        answer = self.llm_client.generate(prompt, system_instruction=SYSTEM_PROMPT)

        logger.info(f"[Node: generate] Generated answer ({len(answer)} chars)")

        return {
            "answer": answer,
            "decision_log": [
                f"Generated answer: {len(answer)} chars",
                f"Citations: {answer.count('[Page')}"
            ]
        }

    def evaluate_quality_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Evaluate answer quality and compute confidence scores.
        """
        logger.info(f"[Node: evaluate_quality] Evaluating answer quality")

        answer = state.get("answer", "")
        reranked = state.get("reranked_chunks", [])

        # Calculate confidence scores
        if not reranked:
            confidence = {"retrieval_quality": 0.0, "answer_grounding": 0.0, "citation_coverage": 0.0, "overall": 0.0}
        else:
            # Retrieval quality
            top_3_scores = [r.score for r in reranked[:3]]
            retrieval_quality = sum(top_3_scores) / len(top_3_scores) if top_3_scores else 0.0

            # Answer grounding (citation count)
            citation_count = answer.count("[Page") if answer else 0
            answer_grounding = min(citation_count / 3.0, 1.0)

            # Citation coverage
            sentences = answer.split('. ') if answer else []
            cited_sentences = sum(1 for s in sentences if '[Page' in s)
            citation_coverage = cited_sentences / len(sentences) if sentences else 0.0

            # Overall
            overall = (retrieval_quality * 0.4 + answer_grounding * 0.3 + citation_coverage * 0.3)

            confidence = {
                "retrieval_quality": round(retrieval_quality, 3),
                "answer_grounding": round(answer_grounding, 3),
                "citation_coverage": round(citation_coverage, 3),
                "overall": round(overall, 3)
            }

        # Build source attributions
        sources = []
        for i, result in enumerate(reranked[:5], 1):
            source = {
                "index": i,
                "source_type": result.source,
                "database": "Neo4j Knowledge Graph" if result.source == "graph" else "Qdrant Vector Database",
                "page": result.metadata.get('page_number'),
                "score": round(result.score, 3)
            }
            sources.append(source)

        logger.info(f"[Node: evaluate_quality] Overall confidence: {confidence['overall']:.1%}")

        # Increment retry count if we're going to retry
        current_retry_count = state.get("retry_count", 0)
        will_retry = confidence["overall"] < 0.3 and current_retry_count < 2

        return {
            "confidence": confidence,
            "sources": sources,
            "should_continue": confidence["overall"] >= 0.3,  # Continue if confidence good
            "retry_count": current_retry_count + 1 if will_retry else current_retry_count,
            "decision_log": [
                f"Confidence: {confidence['overall']:.1%}",
                f"Retrieval: {confidence['retrieval_quality']:.1%}",
                f"Grounding: {confidence['answer_grounding']:.1%}"
            ]
        }

    def save_to_history_node(self, state: SRBRAGState) -> Dict[str, Any]:
        """
        Save query and answer to conversation history.
        """
        from orchestration.state import Message

        logger.info(f"[Node: save_to_history] Saving to conversation history")

        query = state["query"]
        answer = state.get("answer", "")

        # Add both user query and assistant answer to history
        new_messages = [
            Message(role="user", content=query),
            Message(role="assistant", content=answer)
        ]

        return {
            "chat_history": new_messages,
            "decision_log": ["Saved to conversation history"]
        }
