"""
Custom Table Parser for SRB Course Structure Tables.
Extracts course information from unstructured text using regex patterns.

CRITICAL: The PDF tables have NO markup - they're just text with spacing.
This parser uses regex patterns to detect and extract structured data.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
from loguru import logger


@dataclass
class Course:
    """
    Represents a single course in a semester.

    Attributes:
        sr_no: Serial number in the table
        name: Course name
        credits: Credit hours
        is_elective: Whether this is an elective course
    """
    sr_no: int
    name: str
    credits: int
    is_elective: bool = False

    def __str__(self):
        elective_mark = " (Elective)" if self.is_elective else ""
        return f"{self.sr_no}. {self.name}{elective_mark} - {self.credits} credits"


@dataclass
class CourseTableChunk:
    """
    Represents a parsed course table for a specific semester.

    Attributes:
        chunk_type: Always "course_table"
        program: Full program name (e.g., "MBA Tech Information Technology")
        program_type: Type of program (e.g., "B Tech", "MBA Tech", "M Tech")
        program_name: Specific program (e.g., "Information Technology")
        batch: Batch year range (e.g., "2024-29")
        year: Year of program (e.g., "First Year")
        academic_year: Academic year (e.g., "2024-25")
        semester: Semester name (e.g., "Semester I")
        courses: List of courses in this semester
        total_credits: Total credits for the semester
        page_number: PDF page number
        markdown: Markdown representation for embedding
        department: Department name (extracted if available)
    """
    chunk_type: str = "course_table"
    program: str = ""
    program_type: str = ""
    program_name: str = ""
    batch: str = ""
    year: str = ""
    academic_year: str = ""
    semester: str = ""
    courses: List[Course] = field(default_factory=list)
    total_credits: int = 0
    page_number: int = 0
    markdown: str = ""
    department: str = "MPSTME"

    def __post_init__(self):
        """Generate markdown representation after initialization."""
        if not self.markdown:
            self.markdown = self._generate_markdown()

    def _generate_markdown(self) -> str:
        """Generate markdown representation of the table."""
        lines = [
            f"# {self.program} (Batch {self.batch})",
            f"**{self.year} - Academic Year {self.academic_year}**",
            f"## {self.semester}",
            "",
            "| Sr. No | Course Name | Credits |",
            "|--------|-------------|---------|",
        ]

        for course in self.courses:
            elective = " (Elective)" if course.is_elective else ""
            lines.append(
                f"| {course.sr_no} | {course.name}{elective} | {course.credits} |"
            )

        lines.extend([
            "",
            f"**Total Credits: {self.total_credits}**",
            "",
            f"*Source: Page {self.page_number}*",
        ])

        return "\n".join(lines)


class SRBTableParser:
    """
    Parser for extracting course tables from SRB PDF text.
    Uses regex patterns to identify and parse unstructured tables.
    """

    # Regex patterns as class attributes
    PROGRAM_PATTERN = re.compile(
        r"Course Structure for (.+?)\s*\(Batch\s+(\d{4}-\d{2,4})\)",
        re.IGNORECASE
    )

    YEAR_PATTERN = re.compile(
        r"Year of the Programme\s*[:：]\s*(.+?)\s*\(Academic Year\s+(\d{4}-\d{2})\)",
        re.IGNORECASE
    )

    SEMESTER_HEADER_PATTERN = re.compile(
        r"(Semester\s+[IVX]+)",
        re.IGNORECASE
    )

    COLUMN_HEADER_PATTERN = re.compile(
        r"Sr\.\s*No|Course\s*Name|Credit[s]?\s*/?\s*s?",
        re.IGNORECASE
    )

    TOTAL_PATTERN = re.compile(
        r"Total\s+(\d+)",
        re.IGNORECASE
    )

    # Program type extraction
    PROGRAM_TYPE_PATTERN = re.compile(
        r"(B\.?\s*Tech|MBA\s*Tech|M\.?\s*Tech|Diploma|BBA|MBA)",
        re.IGNORECASE
    )

    def __init__(self):
        """Initialize the table parser."""
        self.debug_mode = False

    def detect_table(self, text: str) -> Tuple[bool, float]:
        """
        Detect if text contains a course table.

        Args:
            text: Page text to analyze

        Returns:
            Tuple of (has_table: bool, confidence: float)
        """
        indicators = {
            "program_header": bool(self.PROGRAM_PATTERN.search(text)),
            "year_header": bool(self.YEAR_PATTERN.search(text)),
            "semester_header": bool(self.SEMESTER_HEADER_PATTERN.search(text)),
            "column_headers": bool(self.COLUMN_HEADER_PATTERN.search(text)),
            "total": bool(self.TOTAL_PATTERN.search(text)),
        }

        found_count = sum(indicators.values())
        confidence = found_count / len(indicators)

        has_table = found_count >= 3  # Need at least 3 indicators

        if self.debug_mode:
            logger.debug(f"Table detection: {indicators}, confidence={confidence:.2f}")

        return has_table, confidence

    def extract_metadata(self, text: str) -> Dict[str, str]:
        """
        Extract table metadata (program, batch, year, etc.).

        Args:
            text: Page text

        Returns:
            Dictionary of metadata fields
        """
        metadata = {
            "program": "",
            "program_type": "",
            "program_name": "",
            "batch": "",
            "year": "",
            "academic_year": "",
        }

        # Extract program and batch
        program_match = self.PROGRAM_PATTERN.search(text)
        if program_match:
            full_program = program_match.group(1).strip()
            metadata["program"] = full_program
            metadata["batch"] = program_match.group(2).strip()

            # Extract program type
            type_match = self.PROGRAM_TYPE_PATTERN.search(full_program)
            if type_match:
                metadata["program_type"] = type_match.group(1).strip()
                # Extract program name (what comes after the type)
                metadata["program_name"] = full_program.replace(
                    metadata["program_type"], ""
                ).strip()
            else:
                metadata["program_name"] = full_program

        # Extract year and academic year
        year_match = self.YEAR_PATTERN.search(text)
        if year_match:
            metadata["year"] = year_match.group(1).strip()
            metadata["academic_year"] = year_match.group(2).strip()

        return metadata

    def split_by_semesters(self, text: str) -> List[Dict[str, str]]:
        """
        Split text into semester sections.
        Handles side-by-side semester layouts.

        Args:
            text: Page text

        Returns:
            List of dictionaries with semester data
        """
        lines = text.split('\n')

        # Find lines with semester headers
        semester_header_lines = []
        for line_idx, line in enumerate(lines):
            # Check if line contains semester headers
            matches = self.SEMESTER_HEADER_PATTERN.findall(line)
            if matches:
                semester_header_lines.append((line_idx, matches))

        if not semester_header_lines:
            return []

        sections = []

        # Process each semester header line
        for i, (header_line_idx, semesters) in enumerate(semester_header_lines):
            # Determine the end of this table section
            # (next semester header line or end of text)
            if i + 1 < len(semester_header_lines):
                section_end = semester_header_lines[i + 1][0]
            else:
                section_end = len(lines)

            # Extract lines for this section
            section_lines = lines[header_line_idx:section_end]

            # Check if we have side-by-side semesters (2 on same line)
            if len(semesters) >= 2:
                # Split into columns
                left_col, right_col = self._split_side_by_side(section_lines)

                sections.append({
                    "semester": semesters[0],
                    "text": "\n".join(left_col)
                })
                sections.append({
                    "semester": semesters[1],
                    "text": "\n".join(right_col)
                })
            else:
                # Single semester
                sections.append({
                    "semester": semesters[0],
                    "text": "\n".join(section_lines)
                })

        return sections

    def _split_side_by_side(self, lines: List[str]) -> Tuple[List[str], List[str]]:
        """
        Split side-by-side columns into left and right.
        Uses a smarter approach based on whitespace analysis.

        Args:
            lines: Lines of text with two columns

        Returns:
            Tuple of (left_column_lines, right_column_lines)
        """
        # Analyze first few lines to find split point
        # Look for consistent large whitespace gap
        split_pos = 40  # Default fallback

        # Sample lines to find split point
        sample_lines = [l for l in lines[:10] if len(l) > 60]
        if sample_lines:
            # Find common gap position
            gaps = []
            for line in sample_lines:
                # Find sequences of 5+ spaces
                gap_matches = re.finditer(r'\s{5,}', line)
                for match in gap_matches:
                    gaps.append(match.start())

            if gaps:
                # Use median gap position
                gaps.sort()
                split_pos = gaps[len(gaps) // 2]

        left_col = []
        right_col = []

        for line in lines:
            if len(line) > split_pos:
                left_col.append(line[:split_pos].strip())
                right_col.append(line[split_pos:].strip())
            else:
                # Short line - might be part of left column
                left_col.append(line.strip())
                right_col.append("")

        return left_col, right_col

    def parse_courses(self, text: str) -> Tuple[List[Course], int]:
        """
        Parse courses from semester text.
        This version rebuilds the text into a cleaner format first.

        Args:
            text: Semester section text

        Returns:
            Tuple of (courses list, total credits)
        """
        courses = []
        total_credits = 0

        # Clean and filter lines
        lines = [l.strip() for l in text.split('\n') if l.strip()]

        # Skip semester headers and column headers
        start_idx = 0
        for idx, line in enumerate(lines):
            if re.match(r'^\d+\s+', line):  # First line starting with a number
                start_idx = idx
                break

        # Build course entries by pattern matching
        i = start_idx
        current_course = None

        while i < len(lines):
            line = lines[i]

            # Check for total line
            if re.search(r'total', line, re.IGNORECASE):
                total_match = self.TOTAL_PATTERN.search(line)
                if total_match:
                    total_credits = int(total_match.group(1))
                break

            # Check if line starts with a number (new course)
            number_match = re.match(r'^(\d+)\s+(.*)$', line)
            if number_match:
                # Save previous course if exists
                if current_course:
                    courses.append(current_course)

                sr_no = int(number_match.group(1))
                rest = number_match.group(2).strip()

                # Check if credits are on same line
                credit_match = re.search(r'\s+(\d+)\s*$', rest)
                if credit_match:
                    credits = int(credit_match.group(1))
                    course_name = rest[:credit_match.start()].strip()

                    current_course = Course(
                        sr_no=sr_no,
                        name=course_name,
                        credits=credits,
                        is_elective="elective" in course_name.lower()
                    )
                else:
                    # Course name continues, credits come later
                    current_course = {
                        'sr_no': sr_no,
                        'name_parts': [rest],
                        'credits': None
                    }
            elif current_course and isinstance(current_course, dict):
                # Continuing a multi-line course
                # Check if this line is credits
                if re.match(r'^\d+\s*$', line):
                    credits = int(line.strip())
                    course_name = " ".join(current_course['name_parts'])

                    current_course = Course(
                        sr_no=current_course['sr_no'],
                        name=course_name,
                        credits=credits,
                        is_elective="elective" in course_name.lower()
                    )
                else:
                    # More course name
                    # Check if line ends with credits
                    credit_match = re.search(r'\s+(\d+)\s*$', line)
                    if credit_match:
                        credits = int(credit_match.group(1))
                        current_course['name_parts'].append(line[:credit_match.start()].strip())
                        course_name = " ".join(current_course['name_parts'])

                        current_course = Course(
                            sr_no=current_course['sr_no'],
                            name=course_name,
                            credits=credits,
                            is_elective="elective" in course_name.lower()
                        )
                    else:
                        current_course['name_parts'].append(line)

            i += 1

        # Add last course
        if current_course and isinstance(current_course, Course):
            courses.append(current_course)

        # Calculate total if not found
        if total_credits == 0 and courses:
            total_credits = sum(c.credits for c in courses)

        return courses, total_credits

    def _parse_course_row(self, lines: List[str], start_idx: int) -> Optional[Course]:
        """
        Parse a single course row (may span multiple lines).

        Args:
            lines: All lines
            start_idx: Starting index

        Returns:
            Course object or None
        """
        if start_idx >= len(lines):
            return None

        line = lines[start_idx]

        # Try to match: number at start
        sr_no_match = re.match(r'^(\d+)\s*(.*)$', line)
        if not sr_no_match:
            return None

        sr_no = int(sr_no_match.group(1))
        rest = sr_no_match.group(2).strip()

        # Extract credits (usually at end)
        # Credits can be 0-9 usually
        credit_match = re.search(r'(\d+)\s*$', rest)

        if credit_match:
            credits = int(credit_match.group(1))
            course_name = rest[:credit_match.start()].strip()
        else:
            # Credits might be on next line
            if start_idx + 1 < len(lines):
                next_line = lines[start_idx + 1]
                credit_match = re.match(r'^(\d+)\s*$', next_line)
                if credit_match:
                    credits = int(credit_match.group(1))
                    course_name = rest
                else:
                    # Try to get course name from rest and next line
                    course_name = rest
                    # Look for credits in next line
                    credits_found = re.search(r'(\d+)', next_line)
                    credits = int(credits_found.group(1)) if credits_found else 0
            else:
                return None

        # Clean up course name
        course_name = re.sub(r'\s+', ' ', course_name).strip()

        # Check if elective
        is_elective = bool(re.search(r'elective', course_name, re.IGNORECASE))

        # Skip if course name is empty or just "Credit"
        if not course_name or course_name.lower() in ['credit', 'credits', 'credit/s']:
            return None

        return Course(
            sr_no=sr_no,
            name=course_name,
            credits=credits,
            is_elective=is_elective
        )

    def parse_course_table(
        self, text: str, page_number: int
    ) -> List[CourseTableChunk]:
        """
        Parse course table from page text.

        Args:
            text: Full page text
            page_number: Page number in PDF

        Returns:
            List of CourseTableChunk objects (one per semester)
        """
        # Check if this is a table page
        has_table, confidence = self.detect_table(text)

        if not has_table:
            logger.debug(f"Page {page_number}: No table detected (confidence={confidence:.2f})")
            return []

        logger.debug(f"Page {page_number}: Table detected (confidence={confidence:.2f})")

        # Extract metadata
        metadata = self.extract_metadata(text)

        if not metadata["program"]:
            logger.warning(f"Page {page_number}: Could not extract program metadata")
            return []

        # Split by semesters
        semester_sections = self.split_by_semesters(text)

        if not semester_sections:
            logger.warning(f"Page {page_number}: No semester sections found")
            return []

        # Parse each semester
        chunks = []
        for section in semester_sections:
            courses, total_credits = self.parse_courses(section["text"])

            if not courses:
                logger.debug(f"Page {page_number}, {section['semester']}: No courses found")
                continue

            chunk = CourseTableChunk(
                program=metadata["program"],
                program_type=metadata["program_type"],
                program_name=metadata["program_name"],
                batch=metadata["batch"],
                year=metadata["year"],
                academic_year=metadata["academic_year"],
                semester=section["semester"],
                courses=courses,
                total_credits=total_credits,
                page_number=page_number,
            )

            chunks.append(chunk)
            logger.info(
                f"Parsed {section['semester']}: {len(courses)} courses, "
                f"{total_credits} credits"
            )

        return chunks

    def to_markdown(self, chunk: CourseTableChunk) -> str:
        """
        Convert CourseTableChunk to markdown.

        Args:
            chunk: The course table chunk

        Returns:
            Markdown formatted string
        """
        return chunk.markdown


if __name__ == "__main__":
    """Test the table parser."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent.parent))

    from config import get_settings
    from ingestion.pdf_parser import PDFParser

    # Setup logging
    import os
    os.makedirs("logs", exist_ok=True)
    logger.add(
        "logs/table_parser.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
    )

    settings = get_settings()

    print("=" * 80)
    print("Table Parser Test")
    print("=" * 80)

    parser = SRBTableParser()
    parser.debug_mode = True

    with PDFParser() as pdf_parser:
        # Test on known table pages (75-77)
        print("\nTesting on pages 75-77 (known table pages)...\n")
        pages = pdf_parser.extract_pages(settings.pdf_path, start_page=75, end_page=77)

        for page in pages:
            print(f"\n{'='*80}")
            print(f"PAGE {page.page_number}")
            print('='*80)

            chunks = parser.parse_course_table(page.text, page.page_number)

            if chunks:
                print(f"\nFound {len(chunks)} semester(s):\n")
                for chunk in chunks:
                    print(f"Program: {chunk.program}")
                    print(f"Batch: {chunk.batch}")
                    print(f"Year: {chunk.year} ({chunk.academic_year})")
                    print(f"Semester: {chunk.semester}")
                    print(f"Courses: {len(chunk.courses)}")
                    print(f"Total Credits: {chunk.total_credits}")
                    print("\nCourses:")
                    for course in chunk.courses:
                        print(f"  {course}")
                    print("\n" + "-" * 80)
                    print("Markdown Preview:")
                    print("-" * 80)
                    print(chunk.markdown)
                    print("-" * 80)
            else:
                print("No tables found on this page")

    print("\n" + "=" * 80)
    print("Test complete!")
    print("=" * 80)
