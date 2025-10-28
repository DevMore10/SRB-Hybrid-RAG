"""
LlamaIndex JSON Parser for SRB document.

Parses the LlamaIndex Cloud-generated JSON output to extract:
- Pages with structured content
- Table blocks (markdown + rows)
- Text blocks (headings, paragraphs, lists)

This parser processes the 4MB SRB.json file and outputs structured
PageContent objects ready for chunking and embedding.
"""

import json
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from loguru import logger


@dataclass
class TableBlock:
    """Represents a table extracted from PDF"""
    page_number: int
    markdown: str                       # Table in markdown format
    rows: List[List[str]]              # 2D array of cell values
    headers: List[str]                 # Column headers (first row)
    bbox: Optional[Dict[str, float]]   # Bounding box {x0, y0, x1, y1}
    raw_text: str = ""                 # Original text representation


@dataclass
class TextBlock:
    """Represents a text block from PDF"""
    page_number: int
    content: str
    block_type: str = "text"           # "text" | "heading" | "list"
    font_size: Optional[float] = None


@dataclass
class PageContent:
    """Complete page content with tables and text"""
    page_number: int
    tables: List[TableBlock] = field(default_factory=list)
    text_blocks: List[TextBlock] = field(default_factory=list)
    raw_markdown: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class LlamaIndexParser:
    """
    Parse LlamaIndex JSON output from SRB document.

    The JSON structure from LlamaIndex Cloud:
    {
      "pages": [
        {
          "page": 1,
          "text": "...",
          "markdown": "...",
          "items": [
            {"type": "text", "text": "..."},
            {"type": "heading", "text": "..."},
            {"type": "table", "markdown": "...", "rows": [[...]], "bbox": {...}}
          ]
        }
      ]
    }
    """

    def __init__(self, json_path: str):
        """
        Initialize parser with path to SRB.json file.

        Args:
            json_path: Path to LlamaIndex JSON output file
        """
        self.json_path = Path(json_path)
        self.data: Dict = {}
        self.pages: List[PageContent] = []

        logger.info(f"Initializing LlamaIndexParser with: {self.json_path}")

    def load(self) -> None:
        """Load JSON file into memory"""
        if not self.json_path.exists():
            raise FileNotFoundError(f"JSON file not found: {self.json_path}")

        logger.info(f"Loading JSON from {self.json_path}...")
        with open(self.json_path, 'r', encoding='utf-8') as f:
            self.data = json.load(f)

        num_pages = len(self.data.get('pages', []))
        logger.info(f"Loaded {num_pages} pages from JSON")

    def parse(self) -> List[PageContent]:
        """
        Parse all pages from JSON.

        Returns:
            List of PageContent objects, one per page
        """
        if not self.data:
            self.load()

        logger.info("Parsing page content...")
        self.pages = []

        for page_data in self.data.get('pages', []):
            page_number = page_data.get('page', 0)

            # Extract tables
            tables = self.extract_tables(page_data)

            # Extract text blocks
            text_blocks = self.extract_text(page_data)

            # Get raw markdown
            raw_markdown = page_data.get('md', page_data.get('markdown', ''))

            # Create PageContent
            page_content = PageContent(
                page_number=page_number,
                tables=tables,
                text_blocks=text_blocks,
                raw_markdown=raw_markdown,
                metadata={
                    'has_tables': len(tables) > 0,
                    'table_count': len(tables),
                    'text_block_count': len(text_blocks)
                }
            )

            self.pages.append(page_content)

        logger.info(f"Parsed {len(self.pages)} pages")
        logger.info(f"Pages with tables: {sum(1 for p in self.pages if p.tables)}")
        logger.info(f"Total tables: {sum(len(p.tables) for p in self.pages)}")
        logger.info(f"Total text blocks: {sum(len(p.text_blocks) for p in self.pages)}")

        return self.pages

    def extract_tables(self, page_data: Dict) -> List[TableBlock]:
        """
        Extract table blocks from page data.

        Args:
            page_data: Page dictionary from JSON

        Returns:
            List of TableBlock objects
        """
        tables = []
        page_number = page_data.get('page', 0)

        for item in page_data.get('items', []):
            if item.get('type') == 'table' or 'rows' in item:
                # Extract table data
                markdown = item.get('md', item.get('markdown', ''))

                # Clean markdown: remove <br/> tags and HTML artifacts
                if markdown:
                    markdown = markdown.replace('<br/>', ' ')
                    markdown = markdown.replace('<br>', ' ')
                    markdown = markdown.replace('</br>', ' ')

                rows = item.get('rows', [])
                bbox = item.get('bBox', item.get('bbox'))

                # Extract headers (assume first row)
                headers = rows[0] if rows else []

                # Create TableBlock
                table = TableBlock(
                    page_number=page_number,
                    markdown=markdown,
                    rows=rows,
                    headers=headers,
                    bbox=bbox,
                    raw_text=item.get('value', item.get('text', ''))
                )

                tables.append(table)

        return tables

    def extract_text(self, page_data: Dict) -> List[TextBlock]:
        """
        Extract text blocks from page data.

        Args:
            page_data: Page dictionary from JSON

        Returns:
            List of TextBlock objects
        """
        text_blocks = []
        page_number = page_data.get('page', 0)

        for item in page_data.get('items', []):
            item_type = item.get('type', '')

            # Skip tables (handled separately)
            if item_type == 'table':
                continue

            # Extract text content (use 'value' key from LlamaIndex JSON)
            content = item.get('value', item.get('text', '')).strip()

            # Skip empty content
            if not content:
                continue

            # Determine block type
            block_type = "text"
            if item_type == 'heading':
                block_type = "heading"
            elif item_type in ['list', 'list_item']:
                block_type = "list"

            # Create TextBlock
            text_block = TextBlock(
                page_number=page_number,
                content=content,
                block_type=block_type,
                font_size=item.get('fontSize', item.get('font_size'))
            )

            text_blocks.append(text_block)

        return text_blocks

    def get_stats(self) -> Dict[str, Any]:
        """
        Get parsing statistics.

        Returns:
            Dictionary with statistics
        """
        if not self.pages:
            return {}

        total_tables = sum(len(p.tables) for p in self.pages)
        total_text_blocks = sum(len(p.text_blocks) for p in self.pages)
        pages_with_tables = sum(1 for p in self.pages if p.tables)

        # Analyze table distribution
        table_pages = [p.page_number for p in self.pages if p.tables]

        # Analyze text block types
        text_types = {}
        for page in self.pages:
            for block in page.text_blocks:
                text_types[block.block_type] = text_types.get(block.block_type, 0) + 1

        return {
            'total_pages': len(self.pages),
            'pages_with_tables': pages_with_tables,
            'total_tables': total_tables,
            'total_text_blocks': total_text_blocks,
            'table_pages': table_pages,
            'text_block_types': text_types,
            'avg_tables_per_page': total_tables / len(self.pages) if self.pages else 0,
            'avg_text_blocks_per_page': total_text_blocks / len(self.pages) if self.pages else 0,
        }

    def get_page(self, page_number: int) -> Optional[PageContent]:
        """
        Get specific page by number.

        Args:
            page_number: Page number to retrieve

        Returns:
            PageContent if found, None otherwise
        """
        for page in self.pages:
            if page.page_number == page_number:
                return page
        return None

    def get_pages_with_tables(self) -> List[PageContent]:
        """
        Get all pages that contain tables.

        Returns:
            List of PageContent objects with tables
        """
        return [p for p in self.pages if p.tables]

    def get_pages_with_text(self) -> List[PageContent]:
        """
        Get all pages that contain text blocks.

        Returns:
            List of PageContent objects with text
        """
        return [p for p in self.pages if p.text_blocks]
