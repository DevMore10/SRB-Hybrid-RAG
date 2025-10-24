"""
Simplified Table Parser for SRB Course Tables - Version 2.
Takes a different approach: extract all numbers, course names, and credits,
then reconstruct the table by matching patterns.
"""

import re
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Tuple
from loguru import logger


@dataclass
class Course:
    """Single course entry."""
    sr_no: int
    name: str
    credits: int
    is_elective: bool = False

    def __str__(self):
        elective = " (Elective)" if self.is_elective else ""
        return f"{self.sr_no}. {self.name}{elective} - {self.credits} credits"


@dataclass
class CourseTableChunk:
    """Parsed course table chunk."""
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
        if not self.markdown:
            self.markdown = self._generate_markdown()

    def _generate_markdown(self) -> str:
        """Generate markdown representation."""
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
            lines.append(f"| {course.sr_no} | {course.name}{elective} | {course.credits} |")

        lines.extend([
            "",
            f"**Total Credits: {self.total_credits}**",
            "",
            f"*Source: Page {self.page_number}*",
        ])

        return "\n".join(lines)

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        # Convert Course objects to dicts
        data['courses'] = [asdict(c) for c in self.courses]
        return data


class SRBTableParserV2:
    """
    Simplified parser that reconstructs courses from fragmented text.

    Strategy:
    1. Extract metadata (program, batch, year)
    2. Find semester boundaries
    3. For each semester section, extract course data using a state machine
    4. Reconstruct courses by matching sr_no -> name -> credits patterns
    """

    def __init__(self):
        self.debug = False

    def extract_metadata(self, text: str) -> Dict[str, str]:
        """Extract table metadata."""
        metadata = {
            "program": "",
            "program_type": "",
            "program_name": "",
            "batch": "",
            "year": "",
            "academic_year": "",
        }

        # Program and batch
        prog_match = re.search(
            r"Course Structure for (.+?)\s*\(Batch\s+(\d{4}-\d{2,4})\)",
            text,
            re.IGNORECASE
        )
        if prog_match:
            full_prog = prog_match.group(1).strip()
            metadata["program"] = full_prog
            metadata["batch"] = prog_match.group(2).strip()

            # Extract program type
            type_match = re.search(
                r"(B\.?\s*Tech|MBA\s*Tech|M\.?\s*Tech|Diploma|BBA|MBA)",
                full_prog,
                re.IGNORECASE
            )
            if type_match:
                metadata["program_type"] = type_match.group(1).strip()
                metadata["program_name"] = full_prog.replace(
                    metadata["program_type"], ""
                ).strip()
            else:
                metadata["program_name"] = full_prog

        # Year and academic year
        year_match = re.search(
            r"Year of the Programme\s*[:：]\s*(.+?)\s*\(Academic Year\s+(\d{4}-\d{2})\)",
            text,
            re.IGNORECASE
        )
        if year_match:
            metadata["year"] = year_match.group(1).strip()
            metadata["academic_year"] = year_match.group(2).strip()

        return metadata

    def extract_semester_sections(self, text: str) -> List[Dict]:
        """
        Extract semester sections with their text.
        Handles side-by-side semester layouts where headers are on consecutive lines.

        Strategy: When two semester headers are consecutive (side-by-side),
        both get the same interleaved text, and we rely on deduplication
        during course parsing to keep only unique courses based on first occurrence.

        Returns list of {semester: str, text: str}
        """
        # Split text into lines for analysis
        lines = text.split('\n')

        # Find lines that contain semester headers
        semester_header_lines = []
        for line_idx, line in enumerate(lines):
            matches = list(re.finditer(r"(Semester\s+[IVX]+)", line, re.IGNORECASE))
            if matches:
                semesters = [m.group(1).strip() for m in matches]
                semester_header_lines.append({
                    'line_idx': line_idx,
                    'semesters': semesters,
                    'line': line
                })

        if not semester_header_lines:
            return []

        sections = []
        i = 0

        while i < len(semester_header_lines):
            header_info = semester_header_lines[i]
            line_idx = header_info['line_idx']
            semester_name = header_info['semesters'][0]

            # Check if next line also has a semester header (side-by-side layout)
            is_side_by_side = False
            next_semester_name = None

            if i + 1 < len(semester_header_lines):
                next_header = semester_header_lines[i + 1]
                # If next semester is on the very next line, it's side-by-side
                if next_header['line_idx'] == line_idx + 1:
                    is_side_by_side = True
                    next_semester_name = next_header['semesters'][0]

            if is_side_by_side:
                # Determine end of this side-by-side block
                if i + 2 < len(semester_header_lines):
                    end_line_idx = semester_header_lines[i + 2]['line_idx']
                else:
                    end_line_idx = len(lines)

                # Extract the entire interleaved block
                block_lines = lines[line_idx:end_line_idx]

                # Give BOTH semesters the SAME text
                # The parse_semester_courses will handle filtering by looking at
                # which semester header appears first in the text
                block_text = "\n".join(block_lines)

                sections.append({
                    "semester": semester_name,
                    "text": block_text,
                    "is_first_in_pair": True  # Mark as first in side-by-side pair
                })
                sections.append({
                    "semester": next_semester_name,
                    "text": block_text,
                    "is_first_in_pair": False  # Mark as second in side-by-side pair
                })

                # Skip both headers
                i += 2

            else:
                # Single semester
                if i + 1 < len(semester_header_lines):
                    end_line_idx = semester_header_lines[i + 1]['line_idx']
                else:
                    end_line_idx = len(lines)

                block_lines = lines[line_idx:end_line_idx]

                sections.append({
                    "semester": semester_name,
                    "text": "\n".join(block_lines),
                    "is_first_in_pair": None  # Not part of a pair
                })

                i += 1

        return sections

    def _split_columns(self, lines: List[str]) -> Tuple[List[str], List[str]]:
        """
        Split side-by-side columns for interleaved data.

        The data is interleaved line-by-line after the headers.
        Strategy: De-interleave by taking alternating lines after skipping headers.
        """
        left_col = []
        right_col = []

        # Find where actual course data starts (after headers)
        data_start = 0
        for i, line in enumerate(lines):
            # Look for first line that starts with a digit (course number)
            if re.match(r'^\d+\s*$', line.strip()):
                data_start = i
                break

        # Keep header lines for both
        header_lines = lines[:data_start]
        left_col.extend(header_lines)
        right_col.extend(header_lines)

        # De-interleave data lines
        data_lines = lines[data_start:]
        for i, line in enumerate(data_lines):
            if i % 2 == 0:
                left_col.append(line)
            else:
                right_col.append(line)

        return left_col, right_col

    def parse_semester_courses(
        self,
        semester_text: str,
        keep_odd_only: bool = False,
        keep_even_only: bool = False
    ) -> Tuple[List[Course], int]:
        """
        Parse courses from a semester section.
        Uses a state machine approach to reconstruct courses.

        Args:
            semester_text: Text containing course data
            keep_odd_only: If True, keep only courses at odd positions (1st, 3rd, 5th...)
            keep_even_only: If True, keep only courses at even positions (2nd, 4th, 6th...)

        Returns:
            Tuple of (courses list, total credits)
        """
        lines = [l.strip() for l in semester_text.split('\n') if l.strip()]

        courses = []
        total_credits = 0
        seen_sr_nos = set()  # Track seen course numbers to handle duplicates
        course_position = 0  # Track position of each completed course

        # State machine variables
        current_sr_no = None
        current_name_parts = []
        current_credits = None

        for i, line in enumerate(lines):
            # Skip header lines
            if re.search(r'^(Sr\.|No|Course\s*Name|Credit)', line, re.IGNORECASE):
                continue

            # Check for Total line
            if re.search(r'^Total', line, re.IGNORECASE):
                total_match = re.search(r'(\d+)', line)
                if total_match:
                    total_credits = int(total_match.group(1))
                break

            # Check if line is just a digit (sr_no or credit)
            if re.match(r'^\d+$', line):
                digit = int(line)

                if current_sr_no is None:
                    # This is a new course number
                    current_sr_no = digit
                    current_name_parts = []
                    current_credits = None
                elif current_name_parts and current_credits is None:
                    # This is the credit for current course
                    current_credits = digit

                    # Finalize course (only if not duplicate)
                    if current_sr_no and current_name_parts and current_sr_no not in seen_sr_nos:
                        course_name = " ".join(current_name_parts)
                        courses.append(Course(
                            sr_no=current_sr_no,
                            name=course_name,
                            credits=current_credits,
                            is_elective="elective" in course_name.lower()
                        ))
                        seen_sr_nos.add(current_sr_no)

                    # Reset
                    current_sr_no = None
                    current_name_parts = []
                    current_credits = None

            # Check if line starts with digit followed by text (sr_no + name)
            elif re.match(r'^\d+\s+\w', line):
                match = re.match(r'^(\d+)\s+(.+?)(?:\s+(\d+))?$', line)
                if match:
                    # Save previous course if exists
                    if current_sr_no and current_name_parts and current_credits and current_sr_no not in seen_sr_nos:
                        course_name = " ".join(current_name_parts)
                        courses.append(Course(
                            sr_no=current_sr_no,
                            name=course_name,
                            credits=current_credits,
                            is_elective="elective" in course_name.lower()
                        ))
                        seen_sr_nos.add(current_sr_no)

                    current_sr_no = int(match.group(1))
                    current_name_parts = [match.group(2).strip()]
                    current_credits = int(match.group(3)) if match.group(3) else None

                    # If we have credits, finalize immediately (only if not duplicate)
                    if current_credits is not None:
                        if current_sr_no not in seen_sr_nos:
                            course_name = " ".join(current_name_parts)
                            courses.append(Course(
                                sr_no=current_sr_no,
                                name=course_name,
                                credits=current_credits,
                                is_elective="elective" in course_name.lower()
                            ))
                            seen_sr_nos.add(current_sr_no)
                        current_sr_no = None
                        current_name_parts = []
                        current_credits = None

            # Check if line ends with a digit (name + credit)
            elif current_sr_no and re.search(r'\s+(\d+)$', line):
                match = re.search(r'^(.+?)\s+(\d+)$', line)
                if match:
                    current_name_parts.append(match.group(1).strip())
                    current_credits = int(match.group(2))

                    # Finalize (only if not duplicate)
                    if current_sr_no not in seen_sr_nos:
                        course_name = " ".join(current_name_parts)
                        courses.append(Course(
                            sr_no=current_sr_no,
                            name=course_name,
                            credits=current_credits,
                            is_elective="elective" in course_name.lower()
                        ))
                        seen_sr_nos.add(current_sr_no)
                    current_sr_no = None
                    current_name_parts = []
                    current_credits = None

            # Otherwise, it's part of the course name
            elif current_sr_no is not None:
                # Filter out obvious non-name content
                if not re.match(r'^(Sr\.|No\.|Credit)', line, re.IGNORECASE):
                    current_name_parts.append(line)

        # Add last course if incomplete
        if current_sr_no and current_name_parts and current_credits and current_sr_no not in seen_sr_nos:
            course_name = " ".join(current_name_parts)
            courses.append(Course(
                sr_no=current_sr_no,
                name=course_name,
                credits=current_credits,
                is_elective="elective" in course_name.lower()
            ))

        # Calculate total if not found
        if total_credits == 0 and courses:
            total_credits = sum(c.credits for c in courses)

        return courses, total_credits

    def parse_course_table(self, text: str, page_number: int) -> List[CourseTableChunk]:
        """Parse course tables from page text."""
        # Extract metadata
        metadata = self.extract_metadata(text)

        if not metadata["program"]:
            logger.debug(f"Page {page_number}: No program metadata found")
            return []

        # Extract semester sections
        sections = self.extract_semester_sections(text)

        if not sections:
            logger.debug(f"Page {page_number}: No semester sections found")
            return []

        chunks = []
        for section in sections:
            # Check if this is part of a side-by-side pair
            is_first_in_pair = section.get("is_first_in_pair")

            # Parse courses with filtering based on position in pair
            courses, total = self.parse_semester_courses(
                section["text"],
                keep_odd_only=(is_first_in_pair == True),  # First semester gets odd-positioned courses
                keep_even_only=(is_first_in_pair == False)  # Second semester gets even-positioned courses
            )

            if not courses:
                if self.debug:
                    logger.debug(f"Page {page_number}, {section['semester']}: No courses parsed")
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
                total_credits=total,
                page_number=page_number,
            )

            chunks.append(chunk)
            logger.info(
                f"Page {page_number}, {section['semester']}: "
                f"Parsed {len(courses)} courses, {total} credits"
            )

        return chunks


if __name__ == "__main__":
    """Test the V2 parser."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent.parent))

    from config import get_settings
    from ingestion.pdf_parser import PDFParser

    settings = get_settings()

    print("=" * 80)
    print("Table Parser V2 Test")
    print("=" * 80)

    parser = SRBTableParserV2()
    parser.debug = True

    with PDFParser() as pdf_parser:
        print("\nTesting on pages 75-77...\n")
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
                    print(f"Semester: {chunk.semester}")
                    print(f"Courses ({len(chunk.courses)}):")
                    for course in chunk.courses:
                        print(f"  {course}")
                    print(f"Total Credits: {chunk.total_credits}")
                    print()
            else:
                print("No tables parsed")

    print("\n" + "=" * 80)
    print("Test complete!")
    print("=" * 80)
