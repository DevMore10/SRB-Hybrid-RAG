"""
Context builder for formatting retrieval results.
"""

from typing import List, Dict
from retrieval.vector_retriever import RetrievalResult


class ContextBuilder:
    """
    Builds formatted context from retrieval results for LLM.

    Features:
    - Formats vector and graph results
    - Adds citations and metadata
    - Deduplicates content
    - Limits context length
    """

    def __init__(self, max_context_tokens: int = 8000):
        """
        Initialize context builder.

        Args:
            max_context_tokens: Maximum tokens for context (leaves room for response)
        """
        self.max_context_tokens = max_context_tokens

    def build_context(
        self,
        results: List[RetrievalResult],
        include_metadata: bool = True
    ) -> str:
        """
        Build formatted context from retrieval results.

        Args:
            results: List of retrieval results (already ranked)
            include_metadata: Whether to include metadata in context

        Returns:
            Formatted context string
        """
        if not results:
            return "No relevant information found in the Student Resource Book."

        context_parts = []
        current_tokens = 0

        for i, result in enumerate(results, 1):
            # Format based on source type
            if result.source == "graph":
                formatted = self._format_graph_result(result, i)
            elif "table" in result.source:
                formatted = self._format_table_result(result, i)
            else:
                formatted = self._format_text_result(result, i, include_metadata)

            # Estimate tokens (rough: 1 token ≈ 4 chars)
            result_tokens = len(formatted) // 4

            # Check if adding this would exceed limit
            if current_tokens + result_tokens > self.max_context_tokens:
                context_parts.append(f"\n[Additional results omitted to stay within context limit]")
                break

            context_parts.append(formatted)
            current_tokens += result_tokens

        # Join all parts
        context = "\n\n".join(context_parts)

        return context

    def _format_graph_result(self, result: RetrievalResult, index: int) -> str:
        """Format graph retrieval result"""
        entity_type = result.metadata.get('entity_type', 'Entity')

        formatted = f"[{index}] [KNOWLEDGE GRAPH] | {entity_type} | Score: {result.score:.3f}\n"
        formatted += f"Source: Neo4j graph database (structured relationships)\n"
        formatted += result.content

        return formatted

    def _format_table_result(self, result: RetrievalResult, index: int, include_metadata: bool = True) -> str:
        """Format table retrieval result"""
        page = result.metadata.get('page_number', 'Unknown')

        formatted = f"[{index}] [COURSE TABLE] | Page {page} | Score: {result.score:.3f}\n"
        formatted += f"Source: Course structure table from SRB\n"

        # Add metadata context if available
        if include_metadata:
            program = result.metadata.get('program', '')
            semester = result.metadata.get('semester', '')

            if program:
                formatted += f"Program: {program}\n"
            if semester:
                formatted += f"Semester: {semester}\n"
            formatted += "\n"

        # Parse and format table content for better LLM readability
        formatted += self._simplify_table_markdown(result.content)

        return formatted

    def _simplify_table_markdown(self, markdown_table: str) -> str:
        """
        Simplify markdown table for better LLM comprehension.
        Converts complex markdown tables to structured text format.
        """
        if not markdown_table or not '|' in markdown_table:
            return markdown_table

        lines = markdown_table.strip().split('\n')
        # Filter out empty lines and separator lines (----)
        lines = [line.strip() for line in lines if line.strip() and not line.strip().replace('-', '').replace('|', '').strip() == '']

        if len(lines) < 2:
            return markdown_table

        # Extract cells from each row
        rows = []
        for line in lines:
            # Split by | and clean up cells
            cells = [cell.strip() for cell in line.split('|') if cell.strip()]
            if cells:
                rows.append(cells)

        if not rows:
            return markdown_table

        # Format as structured list
        headers = rows[0] if rows else []
        data_rows = rows[1:] if len(rows) > 1 else []

        formatted = "COURSE INFORMATION:\n\n"

        # If it looks like a course table (has columns like "Name", "Credits", "Sr No")
        # Format it more explicitly
        for i, row in enumerate(data_rows, 1):
            if len(row) >= 2:
                formatted += f"Course {i}:\n"
                for j, cell in enumerate(row):
                    if j < len(headers):
                        header = headers[j].replace('Semester I', '').replace('Semester II', '').strip()
                        if header and cell:
                            formatted += f"  {header}: {cell}\n"
                formatted += "\n"

        return formatted

    def _format_text_result(self, result: RetrievalResult, index: int, include_metadata: bool = True) -> str:
        """Format text retrieval result"""
        page = result.metadata.get('page_number', 'Unknown')

        formatted = f"[{index}] [VECTOR DATABASE - Text] | Page {page} | Score: {result.score:.3f}\n"
        formatted += f"Source: Qdrant vector search (semantic similarity on policy text)\n"

        # Add chunk type if available
        if include_metadata:
            chunk_type = result.metadata.get('chunk_type', '')
            if chunk_type and chunk_type != 'general':
                formatted += f"Type: {chunk_type.title()}\n"

        formatted += "\n"

        # Add content
        formatted += result.content

        return formatted

    def build_context_with_sources(
        self,
        results: List[RetrievalResult]
    ) -> tuple[str, List[Dict]]:
        """
        Build context and return separate source metadata.

        Args:
            results: List of retrieval results

        Returns:
            Tuple of (formatted_context, source_metadata_list)
        """
        context = self.build_context(results, include_metadata=True)

        # Extract source metadata
        sources = []
        for i, result in enumerate(results, 1):
            source_info = {
                "index": i,
                "source_type": result.source,
                "page": result.metadata.get('page_number'),
                "score": result.score,
                "entity_type": result.metadata.get('entity_type'),
                "chunk_type": result.metadata.get('chunk_type')
            }
            sources.append(source_info)

        return context, sources
