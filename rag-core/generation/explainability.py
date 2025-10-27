"""
Explainability module for RAG pipeline transparency.

Provides decision paths, confidence scores, and source attribution.
"""

from typing import List, Dict, Any
from dataclasses import dataclass, asdict
from retrieval.vector_retriever import RetrievalResult
from retrieval.hybrid_retriever import QueryIntent


@dataclass
class RetrievalExplanation:
    """Explanation of retrieval strategy and decisions"""
    query_type: str
    entities_detected: Dict[str, Any]
    retrieval_strategy: str  # "vector", "graph", "hybrid"
    why_this_strategy: str
    vector_used: bool
    graph_used: bool
    matched_keywords: List[str]


@dataclass
class ConfidenceScores:
    """Confidence scores for different pipeline stages"""
    retrieval_quality: float  # 0-1: How good are the retrieved chunks
    answer_grounding: float  # 0-1: How well answer matches context
    citation_coverage: float  # 0-1: % of answer with citations
    overall_confidence: float  # 0-1: Combined confidence


@dataclass
class SourceAttribution:
    """Detailed attribution for a single source"""
    index: int
    source_type: str  # "vector_table", "vector_text", "graph"
    database: str  # "Qdrant Vector DB" or "Neo4j Knowledge Graph"
    page_number: Any
    score: float
    entity_type: str | None
    chunk_type: str | None
    content_preview: str  # First 100 chars


@dataclass
class ExplainableRAGResult:
    """
    Complete explainable RAG result.

    Contains answer + full explanation of how it was generated.
    """
    query: str
    answer: str
    retrieval_explanation: RetrievalExplanation
    confidence_scores: ConfidenceScores
    sources: List[SourceAttribution]
    decision_path: List[str]  # Step-by-step decisions


class ExplainabilityTracker:
    """
    Tracks and explains RAG pipeline decisions.

    Usage:
        tracker = ExplainabilityTracker()
        tracker.track_query(query, intent)
        tracker.track_retrieval(results, reranked_results)
        explanation = tracker.generate_explanation(answer)
    """

    def __init__(self):
        self.query = None
        self.intent = None
        self.initial_results = []
        self.reranked_results = []
        self.answer = None
        self.decision_log = []

    def track_query(self, query: str, intent: QueryIntent):
        """Track query and intent parsing"""
        self.query = query
        self.intent = intent

        self.decision_log.append(f"Query received: '{query}'")
        self.decision_log.append(f"Intent detected: {intent.query_type}")
        self.decision_log.append(f"Entities: {intent.entities}")

    def track_retrieval(
        self,
        initial_results: List[RetrievalResult],
        reranked_results: List[RetrievalResult]
    ):
        """Track retrieval and reranking"""
        self.initial_results = initial_results
        self.reranked_results = reranked_results

        # Count sources
        vector_count = sum(1 for r in reranked_results if "vector" in r.source)
        graph_count = sum(1 for r in reranked_results if r.source == "graph")

        self.decision_log.append(f"Retrieved {len(initial_results)} initial results")
        self.decision_log.append(f"Reranked to top {len(reranked_results)} results")
        self.decision_log.append(f"Sources: {vector_count} from Vector DB, {graph_count} from Knowledge Graph")

    def track_generation(self, answer: str):
        """Track LLM generation"""
        self.answer = answer
        self.decision_log.append(f"Generated answer ({len(answer)} chars)")

    def calculate_confidence(self) -> ConfidenceScores:
        """Calculate confidence scores"""
        if not self.reranked_results:
            return ConfidenceScores(0.0, 0.0, 0.0, 0.0)

        # 1. Retrieval quality (based on top scores)
        top_3_scores = [r.score for r in self.reranked_results[:3]]
        avg_score = sum(top_3_scores) / len(top_3_scores) if top_3_scores else 0.0
        retrieval_quality = min(avg_score, 1.0)

        # 2. Answer grounding (check if answer seems grounded)
        # Simple heuristic: presence of citations
        citation_count = self.answer.count("[Page") if self.answer else 0
        answer_grounding = min(citation_count / 3.0, 1.0)  # Expect ~3 citations

        # 3. Citation coverage (% of sentences with citations)
        if self.answer:
            sentences = self.answer.split('. ')
            cited_sentences = sum(1 for s in sentences if '[Page' in s)
            citation_coverage = cited_sentences / len(sentences) if sentences else 0.0
        else:
            citation_coverage = 0.0

        # 4. Overall confidence (weighted average)
        overall = (
            retrieval_quality * 0.4 +
            answer_grounding * 0.3 +
            citation_coverage * 0.3
        )

        return ConfidenceScores(
            retrieval_quality=round(retrieval_quality, 3),
            answer_grounding=round(answer_grounding, 3),
            citation_coverage=round(citation_coverage, 3),
            overall_confidence=round(overall, 3)
        )

    def build_retrieval_explanation(self) -> RetrievalExplanation:
        """Build explanation of retrieval strategy"""
        if not self.intent:
            return None

        # Determine why this strategy was chosen
        reasons = []
        if self.intent.entities:
            reasons.append(f"Detected entities: {self.intent.entities}")

        if self.intent.query_type == "general":
            why = "General policy question -> Vector search for semantic similarity"
        elif self.intent.query_type == "course":
            why = "Course-specific query -> Hybrid (Vector + Graph) for complete info"
        elif self.intent.query_type == "prerequisite":
            why = "Prerequisite query -> Graph for relationships + Vector for policies"
        elif self.intent.query_type == "program":
            why = "Program query -> Hybrid for structure and descriptions"
        else:
            why = f"{self.intent.query_type} query type detected"

        # Extract keywords from query
        query_lower = self.query.lower()
        policy_keywords = ["policy", "rule", "requirement", "procedure", "guideline"]
        course_keywords = ["course", "semester", "credit", "program"]
        graph_keywords = ["prerequisite", "chair", "member", "committee"]

        matched_keywords = []
        for kw in policy_keywords + course_keywords + graph_keywords:
            if kw in query_lower:
                matched_keywords.append(kw)

        return RetrievalExplanation(
            query_type=self.intent.query_type,
            entities_detected=self.intent.entities,
            retrieval_strategy="hybrid" if (self.intent.use_vector and self.intent.use_graph) else ("vector" if self.intent.use_vector else "graph"),
            why_this_strategy=why,
            vector_used=self.intent.use_vector,
            graph_used=self.intent.use_graph,
            matched_keywords=matched_keywords
        )

    def build_source_attributions(self) -> List[SourceAttribution]:
        """Build detailed source attributions"""
        attributions = []

        for i, result in enumerate(self.reranked_results, 1):
            # Determine database
            if result.source == "graph":
                database = "Neo4j Knowledge Graph"
            else:
                database = "Qdrant Vector Database"

            attribution = SourceAttribution(
                index=i,
                source_type=result.source,
                database=database,
                page_number=result.metadata.get('page_number'),
                score=round(result.score, 3),
                entity_type=result.metadata.get('entity_type'),
                chunk_type=result.metadata.get('chunk_type'),
                content_preview=result.content[:100].replace('\n', ' ')
            )
            attributions.append(attribution)

        return attributions

    def generate_explanation(self, answer: str = None) -> ExplainableRAGResult:
        """
        Generate complete explainable result.

        Returns:
            ExplainableRAGResult with full explanation
        """
        if answer:
            self.track_generation(answer)

        retrieval_explanation = self.build_retrieval_explanation()
        confidence_scores = self.calculate_confidence()
        source_attributions = self.build_source_attributions()

        return ExplainableRAGResult(
            query=self.query,
            answer=self.answer,
            retrieval_explanation=retrieval_explanation,
            confidence_scores=confidence_scores,
            sources=source_attributions,
            decision_path=self.decision_log.copy()
        )

    def print_explanation(self, result: ExplainableRAGResult):
        """Pretty print explanation"""
        print("\n" + "="*80)
        print("EXPLAINABLE RAG RESULT")
        print("="*80)

        print(f"\nQUERY: {result.query}")

        print("\n" + "-"*80)
        print("RETRIEVAL STRATEGY")
        print("-"*80)
        exp = result.retrieval_explanation
        print(f"Query Type: {exp.query_type}")
        print(f"Strategy: {exp.retrieval_strategy.upper()}")
        print(f"Reason: {exp.why_this_strategy}")
        print(f"Vector DB Used: {'Yes' if exp.vector_used else 'No'}")
        print(f"Knowledge Graph Used: {'Yes' if exp.graph_used else 'No'}")
        if exp.matched_keywords:
            print(f"Matched Keywords: {', '.join(exp.matched_keywords)}")
        if exp.entities_detected:
            print(f"Entities Detected: {exp.entities_detected}")

        print("\n" + "-"*80)
        print("CONFIDENCE SCORES")
        print("-"*80)
        conf = result.confidence_scores
        print(f"Retrieval Quality: {conf.retrieval_quality:.1%} (how relevant are retrieved chunks)")
        print(f"Answer Grounding: {conf.answer_grounding:.1%} (how well answer uses context)")
        print(f"Citation Coverage: {conf.citation_coverage:.1%} (% of answer cited)")
        print(f"Overall Confidence: {conf.overall_confidence:.1%}")

        print("\n" + "-"*80)
        print("SOURCES USED")
        print("-"*80)
        for src in result.sources[:5]:  # Show top 5
            print(f"\n[{src.index}] {src.database}")
            print(f"    Type: {src.source_type} | Score: {src.score:.3f}")
            if src.page_number:
                print(f"    Page: {src.page_number}")
            if src.entity_type:
                print(f"    Entity: {src.entity_type}")
            print(f"    Preview: {src.content_preview}...")

        print("\n" + "-"*80)
        print("DECISION PATH")
        print("-"*80)
        for i, step in enumerate(result.decision_path, 1):
            print(f"{i}. {step}")

        print("\n" + "-"*80)
        print("ANSWER")
        print("-"*80)
        print(result.answer)

        print("\n" + "="*80)
