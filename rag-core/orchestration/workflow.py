"""
LangGraph workflow for SRB RAG system.

Builds the state machine for conversational RAG.
"""

from typing import Dict, List
from langgraph.graph import StateGraph, END
from loguru import logger

from orchestration.state import SRBRAGState
from orchestration.nodes import RAGNodes
from retrieval import VectorRetriever, GraphRetriever, HybridRetriever, JinaReranker
from generation import ContextBuilder, GeminiClient


def should_retry(state: SRBRAGState) -> str:
    """
    Conditional edge: decide whether to retry or finish.

    Args:
        state: Current state

    Returns:
        "retry" or "finish"
    """
    confidence = state.get("confidence", {})
    overall_confidence = confidence.get("overall", 0.0)
    retry_count = state.get("retry_count", 0)

    # Retry if confidence low and haven't retried too many times
    if overall_confidence < 0.3 and retry_count < 2:
        logger.warning(f"Low confidence ({overall_confidence:.1%}), retrying (attempt {retry_count + 1})")
        return "retry"
    else:
        return "finish"


def build_rag_workflow(
    vector_retriever: VectorRetriever,
    graph_retriever: GraphRetriever,
    reranker: JinaReranker,
    llm_client: GeminiClient
) -> StateGraph:
    """
    Build the complete RAG workflow graph.

    Workflow:
    1. Parse query (with conversation context)
    2. Hybrid retrieval (vector + graph)
    3. Rerank results
    4. Build context
    5. Generate answer
    6. Evaluate quality
    7. [Conditional] Retry if low confidence OR finish
    8. Save to history

    Args:
        vector_retriever: Vector retriever instance
        graph_retriever: Graph retriever instance
        reranker: Reranker instance
        llm_client: LLM client instance

    Returns:
        Compiled StateGraph
    """
    # Initialize hybrid retriever and nodes
    hybrid_retriever = HybridRetriever(vector_retriever, graph_retriever)
    context_builder = ContextBuilder()

    nodes = RAGNodes(
        hybrid_retriever=hybrid_retriever,
        reranker=reranker,
        context_builder=context_builder,
        llm_client=llm_client
    )

    # Create graph
    workflow = StateGraph(SRBRAGState)

    # Add nodes
    workflow.add_node("parse_query", nodes.parse_query_node)
    workflow.add_node("retrieve", nodes.hybrid_retrieve_node)
    workflow.add_node("rerank", nodes.rerank_node)
    workflow.add_node("build_context", nodes.build_context_node)
    workflow.add_node("generate", nodes.generate_node)
    workflow.add_node("evaluate", nodes.evaluate_quality_node)
    workflow.add_node("save_history", nodes.save_to_history_node)

    # Set entry point
    workflow.set_entry_point("parse_query")

    # Add edges (linear flow)
    workflow.add_edge("parse_query", "retrieve")
    workflow.add_edge("retrieve", "rerank")
    workflow.add_edge("rerank", "build_context")
    workflow.add_edge("build_context", "generate")
    workflow.add_edge("generate", "evaluate")

    # Conditional edge: retry or finish
    workflow.add_conditional_edges(
        "evaluate",
        should_retry,
        {
            "retry": "retrieve",  # Loop back to retrieval
            "finish": "save_history"
        }
    )

    # Final edge
    workflow.add_edge("save_history", END)

    # Compile and return
    compiled = workflow.compile()

    logger.info("RAG workflow compiled successfully")

    return compiled


class ConversationalRAG:
    """
    Conversational RAG system with memory.

    Wraps the LangGraph workflow for easy use.
    """

    def __init__(
        self,
        vector_retriever: VectorRetriever,
        graph_retriever: GraphRetriever,
        reranker: JinaReranker,
        llm_client: GeminiClient
    ):
        """
        Initialize conversational RAG.

        Args:
            vector_retriever: Vector retriever
            graph_retriever: Graph retriever
            reranker: Reranker
            llm_client: LLM client
        """
        self.workflow = build_rag_workflow(
            vector_retriever,
            graph_retriever,
            reranker,
            llm_client
        )

        # Conversation history (persists across queries)
        self.conversation_history = []

        logger.info("ConversationalRAG initialized")

    def query(self, question: str, verbose: bool = False) -> Dict:
        """
        Ask a question (with conversation context).

        Args:
            question: User question
            verbose: Whether to print decision log

        Returns:
            Response dict with answer, confidence, sources, etc.
        """
        from orchestration.state import create_initial_state

        # Create initial state with conversation history
        initial_state = create_initial_state(question, self.conversation_history)

        # Run workflow
        logger.info(f"Processing query: {question}")
        final_state = self.workflow.invoke(initial_state)

        # Update conversation history
        self.conversation_history = final_state.get("chat_history", [])

        # Print decision log if verbose
        if verbose:
            print("\n" + "="*80)
            print("DECISION PATH")
            print("="*80)
            for i, decision in enumerate(final_state.get("decision_log", []), 1):
                print(f"{i}. {decision}")

        # Build response
        response = {
            "answer": final_state.get("answer"),
            "confidence": final_state.get("confidence"),
            "sources": final_state.get("sources"),
            "decision_log": final_state.get("decision_log"),
            "retrieval_strategy": final_state.get("retrieval_strategy"),
            "why_strategy": final_state.get("why_strategy")
        }

        return response

    def reset_conversation(self):
        """Clear conversation history"""
        self.conversation_history = []
        logger.info("Conversation history cleared")

    def get_history(self) -> List:
        """Get conversation history"""
        return self.conversation_history
