"""
Smart Chunker for SRB content.

Intelligently chunks parsed content into embeddable units:
- Tables: Keep entire table as single chunk (no fragmentation)
- Text: Use RecursiveCharacterTextSplitter with overlap
- Metadata: Extract and enrich for filtering

Strategy:
- Table chunks: 1 table = 1 chunk (preserve structure)
- Text chunks: 800 tokens with 150 token overlap
- Classification: policy, guideline, procedure, general
"""

import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field
from loguru import logger
from chonkie import SemanticChunker

from ingestion.llamaindex_parser import PageContent, TableBlock, TextBlock


@dataclass
class TableChunk:
    """Chunk representing a course table or structured data"""
    chunk_id: str
    content: str                        # Markdown representation
    page_number: int
    type: str = "course_table"

    # Metadata extracted from table
    program: Optional[str] = None       # "B Tech Information Technology"
    program_type: Optional[str] = None  # "B Tech"
    batch: Optional[str] = None         # "2024-28"
    year: Optional[str] = None          # "First Year"
    academic_year: Optional[str] = None # "2024-25"
    semester: Optional[str] = None      # "Semester I"
    total_credits: Optional[int] = None
    course_count: Optional[int] = None
    has_electives: bool = False
    courses: List[Dict] = field(default_factory=list)  # Structured course data


@dataclass
class TextChunk:
    """Chunk representing text content"""
    chunk_id: str
    content: str
    page_number: int
    type: str = "text"

    # Classification
    chunk_type: str = "general"         # "policy" | "guideline" | "procedure" | "general"
    section: Optional[str] = None       # "Attendance Rules"

    # Source info
    parent_id: Optional[str] = None
    has_table_reference: bool = False


class SmartChunker:
    """
    Intelligent content chunking for SRB document.

    Rules:
    1. Tables are kept intact (no splitting)
    2. Text is chunked with overlap for context
    3. Metadata is extracted and enriched
    4. Content is classified by type
    """

    def __init__(
        self,
        text_chunk_size: int = 1200,
        text_chunk_overlap: int = 200
    ):
        """
        Initialize chunker with Chonkie for better semantic chunking.

        Args:
            text_chunk_size: Target size for text chunks (in characters)
            text_chunk_overlap: Overlap between consecutive chunks
        """
        self.text_chunk_size = text_chunk_size
        self.text_chunk_overlap = text_chunk_overlap
        self.chunk_counter = 0

        # Initialize Chonkie SemanticChunker (BEST for semantic understanding!)
        # SemanticChunker groups content by meaning, not just size
        # This creates natural chunks that preserve complete ideas/policies
        self.text_splitter = SemanticChunker(
            chunk_size=512,  # Max tokens per chunk (larger for complete policies)
            similarity_threshold=0.5  # Higher = more similar content grouped together
        )

        logger.info(f"SmartChunker initialized with Chonkie SemanticChunker: target_size=~{text_chunk_size} chars, semantic similarity threshold=0.5")

    def chunk_document(
        self,
        pages: List[PageContent]
    ) -> Tuple[List[TableChunk], List[TextChunk]]:
        """
        Chunk entire document.

        Args:
            pages: List of PageContent from parser

        Returns:
            Tuple of (table_chunks, text_chunks)
        """
        logger.info(f"Chunking document with {len(pages)} pages...")

        table_chunks = []
        text_chunks = []

        for page in pages:
            # Process tables
            for table in page.tables:
                chunk = self.chunk_table(table, page)
                if chunk:
                    table_chunks.append(chunk)

            # Process text blocks
            if page.text_blocks:
                chunks = self.chunk_text(page.text_blocks, page.page_number)
                text_chunks.extend(chunks)

        logger.info(f"Chunking complete: {len(table_chunks)} table chunks, {len(text_chunks)} text chunks")

        return table_chunks, text_chunks

    def chunk_table(
        self,
        table: TableBlock,
        page: PageContent
    ) -> Optional[TableChunk]:
        """
        Process single table into chunk.

        Args:
            table: TableBlock from parser
            page: Parent PageContent

        Returns:
            TableChunk or None if table is invalid
        """
        # Skip empty tables
        if not table.rows or len(table.rows) < 2:
            return None

        # Generate chunk ID
        chunk_id = f"table_p{table.page_number}_{self.chunk_counter}"
        self.chunk_counter += 1

        # Use markdown as content
        content = table.markdown if table.markdown else self._format_table_as_markdown(table)

        # Extract metadata from content
        metadata = self.extract_table_metadata(content, table)

        # Create chunk
        chunk = TableChunk(
            chunk_id=chunk_id,
            content=content,
            page_number=table.page_number,
            program=metadata.get('program'),
            program_type=metadata.get('program_type'),
            batch=metadata.get('batch'),
            year=metadata.get('year'),
            academic_year=metadata.get('academic_year'),
            semester=metadata.get('semester'),
            total_credits=metadata.get('total_credits'),
            course_count=metadata.get('course_count'),
            has_electives=metadata.get('has_electives', False),
            courses=metadata.get('courses', [])
        )

        return chunk

    def chunk_text(
        self,
        text_blocks: List[TextBlock],
        page_number: int
    ) -> List[TextChunk]:
        """
        Chunk text blocks with overlap using LangChain's optimized splitter.

        Args:
            text_blocks: List of TextBlock from parser
            page_number: Page number

        Returns:
            List of TextChunk objects
        """
        chunks = []

        # Combine text blocks into single text (preserve headings)
        combined_text = ""
        current_section = None

        for block in text_blocks:
            if block.block_type == "heading":
                current_section = block.content
                combined_text += f"\n\n## {block.content}\n\n"
            else:
                combined_text += block.content + "\n\n"

        # Split into chunks with overlap
        text = combined_text.strip()

        if not text:
            return chunks

        # Use Chonkie's SemanticChunker (groups by meaning!)
        # chunk() returns list of Chunk objects with .text attribute
        semantic_chunks = self.text_splitter.chunk(text)

        # Convert to TextChunk objects
        for chonkie_chunk in semantic_chunks:
            chunk_text = chonkie_chunk.text.strip()

            if chunk_text:
                # Generate chunk ID
                chunk_id = f"text_p{page_number}_{self.chunk_counter}"
                self.chunk_counter += 1

                # Classify chunk type (keep this - it's fast)
                chunk_type = self.classify_text_chunk(chunk_text)

                # Create chunk
                chunk = TextChunk(
                    chunk_id=chunk_id,
                    content=chunk_text,
                    page_number=page_number,
                    chunk_type=chunk_type,
                    section=current_section,
                    has_table_reference=self._has_table_reference(chunk_text)
                )

                chunks.append(chunk)

        return chunks

    def extract_table_metadata(self, content: str, table: TableBlock) -> Dict[str, Any]:
        """
        Extract structured metadata from table content.

        Args:
            content: Table markdown content
            table: TableBlock object

        Returns:
            Dictionary with metadata fields
        """
        metadata = {
            'program': None,
            'program_type': None,
            'batch': None,
            'year': None,
            'academic_year': None,
            'semester': None,
            'total_credits': None,
            'course_count': len(table.rows) - 1 if table.rows else 0,  # Exclude header
            'has_electives': False,
            'courses': []
        }

        # Extract program info
        program_match = re.search(r'Course Structure for (.+?)(?:\(Batch|\n|$)', content, re.IGNORECASE)
        if program_match:
            metadata['program'] = program_match.group(1).strip()

            # Extract program type
            for prog_type in ['B Tech', 'MBA Tech', 'M Tech', 'Diploma', 'MBA', 'M.Tech', 'B.Tech']:
                if prog_type.lower() in metadata['program'].lower():
                    metadata['program_type'] = prog_type
                    break

        # Extract batch
        batch_match = re.search(r'Batch[:\s]*(\d{4}[-–]\d{2,4})', content, re.IGNORECASE)
        if batch_match:
            metadata['batch'] = batch_match.group(1)

        # Extract year
        year_match = re.search(r'(First|Second|Third|Fourth|Fifth)\s+Year', content, re.IGNORECASE)
        if year_match:
            metadata['year'] = year_match.group(0)

        # Extract academic year
        ay_match = re.search(r'Academic Year[:\s]*(\d{4}[-–]\d{2,4})', content, re.IGNORECASE)
        if ay_match:
            metadata['academic_year'] = ay_match.group(1)

        # Extract semester
        semester_match = re.search(r'Semester\s+([IVX]+|\d+)', content, re.IGNORECASE)
        if semester_match:
            metadata['semester'] = f"Semester {semester_match.group(1)}"

        # Check for electives
        if 'elective' in content.lower():
            metadata['has_electives'] = True

        # Extract total credits (sum from table rows)
        credits_sum = 0
        for row in table.rows[1:]:  # Skip header
            for cell in row:
                # Look for credit values (typically 1-6)
                if cell.strip().isdigit() and 1 <= int(cell.strip()) <= 10:
                    credits_sum += int(cell.strip())

        if credits_sum > 0:
            metadata['total_credits'] = credits_sum

        # Extract course list (simplified)
        for row in table.rows[1:]:  # Skip header
            if len(row) >= 2:
                course_name = row[1] if len(row) > 1 else row[0]
                if course_name and len(course_name) > 3:
                    metadata['courses'].append({
                        'name': course_name.strip(),
                        'credits': self._extract_credits_from_row(row)
                    })

        return metadata

    def classify_text_chunk(self, content: str) -> str:
        """
        Classify text chunk type.

        Args:
            content: Chunk text content

        Returns:
            Classification: "policy" | "guideline" | "procedure" | "general"
        """
        content_lower = content.lower()

        # Define keywords for each type
        keywords = {
            'policy': ['policy', 'rule', 'must', 'shall', 'mandatory', 'required', 'prohibited', 'not allowed'],
            'guideline': ['guideline', 'should', 'recommended', 'advised', 'suggested', 'encouraged'],
            'procedure': ['procedure', 'steps', 'process', 'apply', 'submit', 'how to', 'follow', 'form'],
        }

        # Score each type
        scores = {chunk_type: 0 for chunk_type in keywords}

        for chunk_type, kw_list in keywords.items():
            for keyword in kw_list:
                if keyword in content_lower:
                    scores[chunk_type] += 1

        # Get type with highest score
        max_score = max(scores.values())
        if max_score > 0:
            return max(scores, key=scores.get)

        return "general"

    def _format_table_as_markdown(self, table: TableBlock) -> str:
        """Format table rows as markdown"""
        if not table.rows:
            return ""

        lines = []

        # Header
        if table.headers:
            lines.append("| " + " | ".join(str(h) for h in table.headers) + " |")
            lines.append("|" + "|".join(["---"] * len(table.headers)) + "|")

        # Rows
        for row in table.rows[1:]:  # Skip first row (it's the header)
            lines.append("| " + " | ".join(str(cell) for cell in row) + " |")

        return "\n".join(lines)

    def _extract_credits_from_row(self, row: List[str]) -> Optional[int]:
        """Extract credit value from table row"""
        for cell in row:
            if cell.strip().isdigit() and 1 <= int(cell.strip()) <= 10:
                return int(cell.strip())
        return None

    def _has_table_reference(self, text: str) -> bool:
        """Check if text references a table"""
        table_indicators = [
            'table', 'above', 'below', 'following', 'see table',
            'as shown', 'refer to', 'listed in'
        ]
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in table_indicators)
