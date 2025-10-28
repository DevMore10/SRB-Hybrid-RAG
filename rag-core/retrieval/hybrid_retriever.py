"""
Hybrid Retriever combining Vector Search (Qdrant) and Graph Search (Neo4j).

Fusion strategy for optimal results from both semantic similarity and structured relationships.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from loguru import logger
import re

from retrieval.vector_retriever import VectorRetriever, RetrievalResult
from retrieval.graph_retriever import GraphRetriever


@dataclass
class QueryIntent:
    """Parsed query intent for routing"""
    query_type: str  # "course", "program", "prerequisite", "general"
    entities: Dict[str, str]  # Extracted entities (course codes, program names, etc.)
    use_vector: bool = True
    use_graph: bool = True


class HybridRetriever:
    """
    Combines vector search and graph search for comprehensive retrieval.

    Strategy:
    1. Parse query to understand intent (course lookup, prerequisites, etc.)
    2. Route to appropriate retrievers (vector, graph, or both)
    3. Fuse results using score-based ranking
    4. Deduplicate and rerank
    """

    def __init__(
        self,
        vector_retriever: VectorRetriever,
        graph_retriever: GraphRetriever
    ):
        """
        Initialize hybrid retriever.

        Args:
            vector_retriever: VectorRetriever instance
            graph_retriever: GraphRetriever instance
        """
        self.vector = vector_retriever
        self.graph = graph_retriever

        # Course code pattern (e.g., COMP 6721, SOEN 6841)
        self.course_pattern = re.compile(r'\b([A-Z]{4})\s*(\d{4})\b')

        logger.info("HybridRetriever initialized")

    def retrieve(
        self,
        query: str,
        top_k: int = 10,
        vector_weight: float = 0.5,  # Balanced weight instead of 0.6
        graph_weight: float = 0.5    # Balanced weight instead of 0.4
    ) -> List[RetrievalResult]:
        """
        Hybrid retrieval combining vector and graph search.

        Args:
            query: User query
            top_k: Number of final results to return
            vector_weight: Weight for vector search scores (0-1)
            graph_weight: Weight for graph search scores (0-1)

        Returns:
            Fused and ranked retrieval results
        """
        # Parse query intent
        intent = self._parse_query(query)

        logger.info(f"Query intent: {intent.query_type}")
        logger.info(f"Entities: {intent.entities}")

        # Retrieve from vector search
        vector_results = []
        if intent.use_vector:
            vector_results = self._retrieve_vector(query, intent, top_k=15)
            logger.info(f"Vector search returned {len(vector_results)} results")

        # Retrieve from graph search
        graph_results = []
        if intent.use_graph:
            graph_results = self._retrieve_graph(query, intent, top_k=10)
            logger.info(f"Graph search returned {len(graph_results)} results")

        # Adaptive weighting: if graph found strong matches, boost graph and filter vector
        if graph_results and len(graph_results) >= 3:
            # Graph found good results - boost graph importance
            vector_weight = 0.3
            graph_weight = 0.7
            logger.info("Strong graph results detected - boosting graph weight to 0.7")
            
            # Filter vector results to only those relevant to the query
            vector_results = self._filter_vector_results(vector_results, query, graph_results)
            logger.info(f"Filtered vector results to {len(vector_results)} relevant items")
        else:
            vector_weight = 0.5
            graph_weight = 0.5

        # Fuse results
        fused_results = self._fuse_results(
            vector_results,
            graph_results,
            vector_weight,
            graph_weight
        )

        # Deduplicate
        deduplicated = self._deduplicate(fused_results)

        # Return top-k
        return deduplicated[:top_k]

    def _parse_query(self, query: str) -> QueryIntent:
        """
        Parse query to understand intent and extract entities.

        Args:
            query: User query

        Returns:
            QueryIntent with routing information
        """
        query_lower = query.lower()
        entities = {}

        # Extract course codes
        course_matches = self.course_pattern.findall(query)
        if course_matches:
            entities["courses"] = [f"{dept} {num}" for dept, num in course_matches]

        # Determine query type - simplified and less rigid
        # Course/credit/structure questions - need tables
        course_keywords = ["credit", "credits", "course", "courses", "semester", "calculus",
                          "mathematics", "physics", "chemistry", "programming", "elective"]

        # Policy/procedural questions - clearly vector-only
        policy_keywords = ["policy", "policies", "procedure", "rule", "rules", "guideline",
                          "apply", "application", "deadline", "requirement", "eligibility"]

        if "prerequisite" in query_lower or "prereq" in query_lower:
            query_type = "prerequisite"
            use_graph = True
            use_vector = True

        elif entities.get("courses"):
            # Explicit course codes detected
            query_type = "course"
            use_graph = True
            use_vector = True

        elif any(word in query_lower for word in course_keywords):
            # Course-related question - need table search
            query_type = "course"
            use_graph = True
            use_vector = True

        elif any(word in query_lower for word in policy_keywords):
            # Clear policy question - vector search is better
            query_type = "general"
            use_graph = False
            use_vector = True

        else:
            # Default: try course type (search tables + text)
            # Most queries about academic content benefit from table data
            query_type = "course"
            use_graph = True
            use_vector = True

        return QueryIntent(
            query_type=query_type,
            entities=entities,
            use_vector=use_vector,
            use_graph=use_graph
        )

    def _retrieve_vector(
        self,
        query: str,
        intent: QueryIntent,
        top_k: int = 15
    ) -> List[RetrievalResult]:
        """
        Retrieve from vector database based on intent.

        Args:
            query: User query
            intent: Parsed query intent
            top_k: Number of results

        Returns:
            Vector retrieval results
        """
        # For course/table queries, prioritize table search
        if intent.query_type in ["course", "program", "prerequisite"]:
            results = self.vector.search_hybrid(
                query,
                top_k_tables=5,  # More tables for structured info
                top_k_text=10
            )
        else:
            results = self.vector.search_hybrid(
                query,
                top_k_tables=3,
                top_k_text=12
            )

        return results[:top_k]

    def _retrieve_graph(
        self,
        query: str,
        intent: QueryIntent,
        top_k: int = 10
    ) -> List[RetrievalResult]:
        """
        Retrieve from knowledge graph based on intent.

        Args:
            query: User query
            intent: Parsed query intent
            top_k: Number of results

        Returns:
            Graph retrieval results
        """
        results = []

        # Course-specific queries
        if intent.entities.get("courses"):
            for course_code in intent.entities["courses"]:
                # Get course info
                course_results = self.graph.search_course(
                    course_code,
                    include_prerequisites=True,
                    include_offerings=True
                )
                results.extend(course_results)

                # If prerequisite query, get full chain
                if intent.query_type == "prerequisite":
                    chain_results = self.graph.search_prerequisite_chain(
                        course_code,
                        max_depth=3
                    )
                    results.extend(chain_results)

        # Check for semester-specific queries
        query_lower = query.lower()
        semester_keywords = ["semester", "sem"]
        if any(kw in query_lower for kw in semester_keywords):
            # Extract semester identifier
            import re
            # Match patterns like "semester 1", "semester I", "first semester", etc.
            # Map number to Roman numerals
            num_to_roman = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII"}
            
            sem_identifier = None
            
            # Try Roman numerals (semester i, semester ii, etc.)
            match = re.search(r'semester\s*(i+|ii+|iii+|iv+|v+|vi+|vii+|viii+)', query_lower)
            if match:
                sem_identifier = f"Semester {match.group(1).upper()}"
            
            # Try Arabic numbers (semester 1, semester 2, etc.)
            if not sem_identifier:
                match = re.search(r'semester\s*(\d+)', query_lower)
                if match:
                    num = int(match.group(1))
                    if num in num_to_roman:
                        sem_identifier = f"Semester {num_to_roman[num]}"
            
            # Try word forms (first semester, second semester, etc.)
            if not sem_identifier:
                word_to_num = {"first": 1, "second": 2, "third": 3, "fourth": 4, 
                              "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8}
                for word, num in word_to_num.items():
                    if f"{word} semester" in query_lower:
                        sem_identifier = f"Semester {num_to_roman[num]}"
                        break
            
            if sem_identifier:
                # Search for courses in this semester
                semester_results = self.graph.search_courses_by_semester(
                    sem_identifier,
                    limit=15
                )
                results.extend(semester_results)
                logger.info(f"Found {len(semester_results)} courses for semester: {sem_identifier}")

        # For all other query types: try intelligent keyword extraction
        if not results:  # Only do keyword search if we didn't find specific results above
            # Extract meaningful keywords from query
            # Refined stop words - removed generic nouns (course, program) that might be meaningful
            stop_words = {"tell", "me", "about", "what", "is", "the", "a", "an", "are",
                         "how", "does", "do", "can", "you", "explain", "describe", "show",
                         "give", "provide", "find", "get", "help", "with", "for", "in", "on",
                         "many", "much", "and", "or", "as", "there", "of", "to", "from"}

            # Split query into words and filter out stop words
            words = query.lower().split()
            # Remove stop words only, no length restriction
            keywords = [w.strip('?.,!') for w in words if w not in stop_words]

            # Try to detect multi-word entities (e.g., "MBA Tech", "Computer Science")
            # Look for common program patterns
            multi_word_entities = []
            for i in range(len(keywords) - 1):
                # Check for common program patterns: "MBA Tech", "B.Tech", "M.Tech"
                if keywords[i] in ['mba', 'mca', 'tech', 'b.tech', 'm.tech', 'computer', 'civil', 'mechanical', 'electronics']:
                    combined = f"{keywords[i]} {keywords[i+1]}"
                    multi_word_entities.append(combined)

            # Combine multi-word entities with individual keywords
            all_search_terms = multi_word_entities + keywords[:3]  # Prioritize multi-word, then individual
            
            logger.info(f"Extracted keywords for graph search: {all_search_terms[:5]}")

            # Try searching with each keyword/phrase
            for keyword in all_search_terms[:5]:  # Limit to first 5 meaningful terms
                # Try course search
                course_results = self.graph.search_course(
                    keyword,
                    include_prerequisites=False,
                    include_offerings=False
                )
                results.extend(course_results)

                # Try general entity search
                entity_results = self.graph.search_by_entity_name(
                    keyword,
                    entity_types=["Course", "Program", "Department"]
                )
                results.extend(entity_results)

        return results[:top_k]

    def _filter_vector_results(
        self,
        vector_results: List[RetrievalResult],
        query: str,
        graph_results: List[RetrievalResult]
    ) -> List[RetrievalResult]:
        """
        Filter vector results to keep only those relevant to the query.
        When graph has strong matches, remove vector results that don't mention key terms.

        Args:
            vector_results: Results from vector search
            query: Original query
            graph_results: Results from graph (to extract key entities)

        Returns:
            Filtered vector results
        """
        # Extract key terms from query and graph results
        query_lower = query.lower()
        key_terms = set()
        
        # Get terms from query (excluding stop words)
        stop_words = {"tell", "me", "about", "what", "is", "the", "a", "an", "are",
                     "how", "does", "do", "can", "you", "explain", "describe", "show",
                     "give", "provide", "find", "get", "help", "with", "for", "in", "on",
                     "many", "much", "and", "or", "as", "subject", "subjects", "course",
                     "courses", "program", "programs"}
        
        for word in query_lower.split():
            word = word.strip('?.,!')
            if word not in stop_words and len(word) > 3:
                key_terms.add(word)
        
        # Get course names from graph results (these are the entities we found)
        for result in graph_results[:5]:  # Top 5 graph results
            if result.metadata.get('entity_type') == 'Course':
                course_name = result.metadata.get('course_name', '')
                if course_name:
                    # Add each word from course name
                    for word in course_name.lower().split():
                        if len(word) > 3:
                            key_terms.add(word)
        
        logger.info(f"Key terms for filtering: {list(key_terms)[:5]}")
        
        # Filter vector results: keep only if content mentions at least one key term
        filtered = []
        for result in vector_results:
            content_lower = result.content.lower()
            
            # For table results, be more strict - they often list many courses
            # Only keep if they're focused on the key term (appears multiple times or in title)
            is_table = result.metadata.get('chunk_type') == 'table'
            
            if is_table:
                # Count how many times key terms appear
                term_count = sum(content_lower.count(term) for term in key_terms)
                
                # Only keep table if:
                # 1. Key term appears at least 3 times (focused on that topic), OR
                # 2. It's a small table (< 500 chars) mentioning the term
                if term_count >= 3 or (len(result.content) < 500 and term_count > 0):
                    filtered.append(result)
                else:
                    logger.debug(f"Filtered out table (not focused enough): {result.content[:50]}...")
            else:
                # For text results, keep if any key term appears
                if any(term in content_lower for term in key_terms):
                    filtered.append(result)
                else:
                    logger.debug(f"Filtered out vector result (no key terms): {result.content[:50]}...")
        
        return filtered

    def _fuse_results(
        self,
        vector_results: List[RetrievalResult],
        graph_results: List[RetrievalResult],
        vector_weight: float,
        graph_weight: float
    ) -> List[RetrievalResult]:
        """
        Fuse vector and graph results using weighted scores.

        Args:
            vector_results: Results from vector search
            graph_results: Results from graph search
            vector_weight: Weight for vector scores
            graph_weight: Weight for graph scores

        Returns:
            Fused results sorted by weighted score
        """
        # Apply weights to scores
        for result in vector_results:
            result.score = result.score * vector_weight

        for result in graph_results:
            result.score = result.score * graph_weight

        # Combine and sort
        all_results = vector_results + graph_results
        all_results.sort(key=lambda x: x.score, reverse=True)

        return all_results

    def _deduplicate(self, results: List[RetrievalResult]) -> List[RetrievalResult]:
        """
        Remove duplicate results (same content from different sources).

        Args:
            results: List of retrieval results

        Returns:
            Deduplicated results
        """
        seen_content = set()
        deduplicated = []

        for result in results:
            # Use first 100 chars as dedup key
            content_key = result.content[:100].strip()

            if content_key not in seen_content:
                seen_content.add(content_key)
                deduplicated.append(result)

        logger.info(f"Deduplicated: {len(results)} -> {len(deduplicated)} results")
        return deduplicated

    def retrieve_with_context(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        top_k: int = 10
    ) -> Tuple[List[RetrievalResult], QueryIntent]:
        """
        Retrieve with additional context (program, semester, etc.).

        Args:
            query: User query
            context: Additional context (e.g., {"program": "Computer Science", "semester": "Fall 2024"})
            top_k: Number of results

        Returns:
            Tuple of (results, intent)
        """
        # Parse intent
        intent = self._parse_query(query)

        # Add context to metadata filtering if provided
        filters = {}
        if context:
            if "program" in context:
                filters["program"] = context["program"]
            if "semester" in context:
                filters["semester"] = context["semester"]

        # Retrieve from vector with filters
        vector_results = []
        if intent.use_vector:
            if intent.query_type in ["course", "program", "prerequisite"]:
                vector_results = self.vector.search_hybrid(
                    query,
                    top_k_tables=5,
                    top_k_text=10
                )
            else:
                vector_results = self.vector.search_text(query, top_k=15, filters=filters)

        # Retrieve from graph
        graph_results = []
        if intent.use_graph:
            graph_results = self._retrieve_graph(query, intent, top_k=10)

        # Fuse and deduplicate
        fused = self._fuse_results(vector_results, graph_results, 0.5, 0.5)  # Balanced weights
        deduplicated = self._deduplicate(fused)

        return deduplicated[:top_k], intent
