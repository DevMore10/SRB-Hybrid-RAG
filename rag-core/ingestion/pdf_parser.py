"""
PDF Parser for extracting text from SRB PDF.
Uses PyMuPDF (fitz) to extract text while preserving layout and spacing.
"""

import fitz  # PyMuPDF
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
from loguru import logger


@dataclass
class PageContent:
    """
    Represents the content of a single PDF page.

    Attributes:
        page_number: 1-indexed page number
        text: Extracted text with layout preserved
        raw_text: Raw text without processing
        char_count: Number of characters in the page
        has_tables: Whether the page likely contains tables (heuristic)
    """
    page_number: int
    text: str
    raw_text: str
    char_count: int
    has_tables: bool = False


class PDFParser:
    """
    Parser for extracting text from PDF files using PyMuPDF.
    Preserves layout and spacing which is critical for table parsing.
    """

    def __init__(self):
        """Initialize the PDF parser."""
        self.document: Optional[fitz.Document] = None
        self.total_pages: int = 0

    def load_pdf(self, pdf_path: Path) -> bool:
        """
        Load a PDF file.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            True if loaded successfully, False otherwise

        Raises:
            FileNotFoundError: If PDF file doesn't exist
            Exception: If PDF cannot be opened
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        try:
            self.document = fitz.open(str(pdf_path))
            self.total_pages = len(self.document)
            logger.info(f"Loaded PDF: {pdf_path.name} ({self.total_pages} pages)")
            return True

        except Exception as e:
            logger.error(f"Failed to open PDF: {str(e)}")
            raise Exception(f"Cannot open PDF file: {str(e)}")

    def extract_page(self, page_number: int) -> PageContent:
        """
        Extract text from a single page.

        Args:
            page_number: 0-indexed page number

        Returns:
            PageContent object with extracted text

        Raises:
            ValueError: If page number is invalid
        """
        if not self.document:
            raise ValueError("No PDF loaded. Call load_pdf() first.")

        if page_number < 0 or page_number >= self.total_pages:
            raise ValueError(
                f"Invalid page number: {page_number}. "
                f"Document has {self.total_pages} pages (0-indexed)."
            )

        try:
            page = self.document[page_number]

            # Extract text with layout preservation
            # "text" mode preserves layout and spacing
            text = page.get_text("text")

            # Also get raw text for comparison
            raw_text = page.get_text()

            # Check if page likely contains tables
            # Heuristic: look for common table indicators
            has_tables = self._detect_table_indicators(text)

            page_content = PageContent(
                page_number=page_number + 1,  # Convert to 1-indexed
                text=text,
                raw_text=raw_text,
                char_count=len(text),
                has_tables=has_tables,
            )

            logger.debug(
                f"Extracted page {page_number + 1}: "
                f"{len(text)} chars, tables={has_tables}"
            )

            return page_content

        except Exception as e:
            logger.error(f"Error extracting page {page_number}: {str(e)}")
            raise

    def _detect_table_indicators(self, text: str) -> bool:
        """
        Detect if text likely contains course tables.

        Args:
            text: Page text

        Returns:
            True if table indicators found
        """
        table_indicators = [
            "Sr. No",
            "Course Name",
            "Credit",
            "Semester I",
            "Semester II",
            "Course Structure",
            "Total Credits",
        ]

        # Check if at least 2 indicators are present
        found_count = sum(1 for indicator in table_indicators if indicator in text)
        return found_count >= 2

    def extract_pages(
        self, pdf_path: Path, start_page: Optional[int] = None, end_page: Optional[int] = None
    ) -> List[PageContent]:
        """
        Extract text from all pages or a page range.

        Args:
            pdf_path: Path to the PDF file
            start_page: Starting page number (1-indexed), None for first page
            end_page: Ending page number (1-indexed, inclusive), None for last page

        Returns:
            List of PageContent objects

        Example:
            # Extract all pages
            pages = parser.extract_pages(pdf_path)

            # Extract pages 10-20
            pages = parser.extract_pages(pdf_path, start_page=10, end_page=20)
        """
        # Load the PDF
        self.load_pdf(pdf_path)

        # Determine page range
        start_idx = (start_page - 1) if start_page else 0
        end_idx = end_page if end_page else self.total_pages

        # Validate range
        if start_idx < 0:
            start_idx = 0
        if end_idx > self.total_pages:
            end_idx = self.total_pages

        logger.info(
            f"Extracting pages {start_idx + 1} to {end_idx} "
            f"({end_idx - start_idx} pages)"
        )

        # Extract pages
        pages = []
        for page_num in range(start_idx, end_idx):
            try:
                page_content = self.extract_page(page_num)
                pages.append(page_content)
            except Exception as e:
                logger.warning(
                    f"Skipping page {page_num + 1} due to error: {str(e)}"
                )
                continue

        logger.info(f"Successfully extracted {len(pages)} pages")

        return pages

    def get_page_count(self) -> int:
        """
        Get the total number of pages in the loaded PDF.

        Returns:
            Number of pages

        Raises:
            ValueError: If no PDF is loaded
        """
        if not self.document:
            raise ValueError("No PDF loaded. Call load_pdf() first.")
        return self.total_pages

    def close(self):
        """Close the PDF document and free resources."""
        if self.document:
            self.document.close()
            self.document = None
            logger.debug("PDF document closed")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - ensures PDF is closed."""
        self.close()

    def extract_sample_pages(
        self, pdf_path: Path, num_pages: int = 5
    ) -> List[PageContent]:
        """
        Extract a sample of pages from the PDF for testing.
        Useful for development and debugging.

        Args:
            pdf_path: Path to the PDF file
            num_pages: Number of pages to extract from the start

        Returns:
            List of PageContent objects
        """
        return self.extract_pages(pdf_path, start_page=1, end_page=num_pages)


def extract_pdf_text(pdf_path: Path) -> List[PageContent]:
    """
    Convenience function to extract all text from a PDF.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        List of PageContent objects

    Example:
        from pathlib import Path
        from ingestion.pdf_parser import extract_pdf_text

        pages = extract_pdf_text(Path("data/raw/SRB.pdf"))
        for page in pages:
            print(f"Page {page.page_number}: {page.char_count} chars")
    """
    with PDFParser() as parser:
        return parser.extract_pages(pdf_path)


if __name__ == "__main__":
    """Test the PDF parser."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config import get_settings

    # Configure logger
    import os
    os.makedirs("logs", exist_ok=True)
    logger.add(
        "logs/pdf_parser.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
    )

    # Get settings
    settings = get_settings()

    print("=" * 60)
    print("PDF Parser Test")
    print("=" * 60)

    # Test extraction
    with PDFParser() as parser:
        # Extract first 5 pages as a test
        print(f"\nExtracting first 5 pages from {settings.pdf_path.name}...")
        pages = parser.extract_sample_pages(settings.pdf_path, num_pages=5)

        print(f"\nExtracted {len(pages)} pages:\n")

        for page in pages:
            print(f"Page {page.page_number}:")
            print(f"  Characters: {page.char_count}")
            print(f"  Has tables: {page.has_tables}")
            print(f"  Preview (first 200 chars):")
            print(f"  {page.text[:200].strip()}...")
            print()

    print("=" * 60)
    print("Test complete!")
    print("=" * 60)
