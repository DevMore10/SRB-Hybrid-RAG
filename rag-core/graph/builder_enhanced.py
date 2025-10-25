"""
Enhanced Graph Builder - Captures ALL semesters across multiple pages.

Key improvements:
1. Context tracking - remembers current program being parsed
2. Continuation table detection - recognizes semester tables without full headers
3. Semester mapping - extracts semester from various formats
"""

import re
import json
from typing import List, Dict, Any, Set, Tuple, Optional
from pathlib import Path
from loguru import logger

from graph.schema import (
    CourseNode,
    ProgramNode,
    SemesterNode,
    DepartmentNode,
    NodeLabel,
    RelationType,
    generate_course_id,
    generate_program_id,
    generate_semester_id,
    generate_department_id,
)
from storage.neo4j_client import Neo4jManager


class EnhancedGraphBuilder:
    """
    Enhanced builder that captures courses from continuation tables.

    Maintains context of the current program being parsed and applies it to
    subsequent tables that don't have full "Course Structure for..." headers.
    """

    def __init__(self, neo4j_manager: Neo4jManager):
        """Initialize the enhanced graph builder."""
        self.neo4j = neo4j_manager
        self.courses: List[CourseNode] = []
        self.programs: List[ProgramNode] = []
        self.semesters: List[SemesterNode] = []
        self.departments: List[DepartmentNode] = []

        # Track created entities
        self._course_ids: Set[str] = set()
        self._program_ids: Set[str] = set()
        self._semester_ids: Set[str] = set()
        self._department_ids: Set[str] = set()

        # Context tracking for continuation tables
        self._current_program_context: Optional[Dict[str, str]] = None

    def load_and_parse_json(self, json_path: Path) -> Dict[str, Any]:
        """Load SRB JSON file."""
        logger.info(f"Loading SRB JSON from {json_path}")

        if not json_path.exists():
            raise FileNotFoundError(f"SRB JSON not found: {json_path}")

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        logger.info(f"✓ Loaded {len(data.get('pages', []))} pages")
        return data

    def extract_program_info(self, table_text: str) -> Optional[Tuple[str, str, str, str]]:
        """Extract program info from table header."""
        patterns = [
            r"Course Structure for\s+(B\s*Tech|M\s*Tech|MBA\s*Tech|Diploma)\s+([A-Za-z\s&]+)\s*\(Batch\s+(\d{4}-\d{2,4})\)",
            r"(B\s*Tech|M\s*Tech|MBA\s*Tech|Diploma)\s+([A-Za-z\s&]+)\s*\(Batch\s+(\d{4}-\d{2,4})\)",
        ]

        for pattern in patterns:
            match = re.search(pattern, table_text, re.IGNORECASE)
            if match:
                program_type = match.group(1).strip()
                program_name = match.group(2).strip()
                batch = match.group(3).strip()
                department = self._infer_department(program_name)
                return program_type, program_name, batch, department

        return None

    def extract_semester_info(self, text: str) -> Optional[Tuple[str, int, Optional[str]]]:
        """Extract semester information with enhanced detection."""
        # Try standard "Semester I" format
        semester_match = re.search(r"Semester\s+(I{1,3}|IV|V{1,3}|VI{1,3}|IX|X{1,2})", text, re.IGNORECASE)
        if semester_match:
            semester_name = f"Semester {semester_match.group(1).upper()}"
            year_of_program = self._semester_to_year(semester_match.group(1).upper())

            # Extract academic year if present
            academic_year = None
            year_match = re.search(r"Academic Year\s+(\d{4}-\d{2})", text)
            if year_match:
                academic_year = year_match.group(1)

            return semester_name, year_of_program, academic_year

        # Try "First Year", "Second Year" format and infer semester
        year_match = re.search(r"(First|Second|Third|Fourth|Fifth)\s+Year", text, re.IGNORECASE)
        if year_match:
            year_word = year_match.group(1).lower()
            year_num = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}[year_word]

            # Check if it's Semester I or II of that year
            if "Semester - I" in text or "Semester I" in text:
                semester_num = (year_num - 1) * 2 + 1
            elif "Semester - II" in text or "Semester II" in text:
                semester_num = (year_num - 1) * 2 + 2
            else:
                # Default to first semester of that year
                semester_num = (year_num - 1) * 2 + 1

            semester_name = self._number_to_roman_semester(semester_num)
            return semester_name, year_num, None

        return None

    def _semester_to_year(self, roman: str) -> int:
        """Convert Roman numeral semester to year of program."""
        mapping = {
            "I": 1, "II": 1, "III": 2, "IV": 2,
            "V": 3, "VI": 3, "VII": 4, "VIII": 4,
            "IX": 5, "X": 5
        }
        return mapping.get(roman, 1)

    def _number_to_roman_semester(self, num: int) -> str:
        """Convert semester number to Roman numeral format."""
        mapping = {
            1: "Semester I", 2: "Semester II", 3: "Semester III", 4: "Semester IV",
            5: "Semester V", 6: "Semester VI", 7: "Semester VII", 8: "Semester VIII",
            9: "Semester IX", 10: "Semester X"
        }
        return mapping.get(num, f"Semester {num}")

    def _infer_department(self, program_name: str) -> str:
        """Infer department from program name."""
        name_lower = program_name.lower()

        if "computer" in name_lower or "information technology" in name_lower:
            return "Computer Engineering"
        elif "electronics" in name_lower or "communication" in name_lower:
            return "Electronics & Telecommunication Engineering"
        elif "mechanical" in name_lower or "mechatronics" in name_lower:
            return "Mechanical Engineering"
        elif "civil" in name_lower:
            return "Civil Engineering"
        elif "artificial intelligence" in name_lower or "data science" in name_lower:
            return "Computer Engineering"  # AI/DS often under CS department
        elif "mba" in name_lower or "business" in name_lower or "management" in name_lower:
            return "Management"
        else:
            return "General"

    def is_continuation_table(self, table_text: str) -> bool:
        """
        Check if this is a continuation table (semester table without full header).

        Returns True if the table contains semester info but no "Course Structure for" header.
        """
        has_semester = bool(re.search(r"Semester\s+(I{1,3}|IV|V{1,3}|VI{1,3}|IX|X{1,2})", table_text, re.IGNORECASE))
        has_year = bool(re.search(r"(First|Second|Third|Fourth|Fifth)\s+Year", table_text, re.IGNORECASE))
        has_program_header = "Course Structure for" in table_text

        return (has_semester or has_year) and not has_program_header

    def parse_course_table(
        self,
        table: Dict[str, Any],
        page_number: int,
        is_continuation: bool = False
    ) -> List[CourseNode]:
        """
        Parse a course table (either full header or continuation).

        Args:
            table: Table dictionary
            page_number: Page number
            is_continuation: Whether this is a continuation table

        Returns:
            List of extracted courses
        """
        courses = []
        rows = table.get("rows", [])

        if len(rows) < 2:
            return courses

        header_text = " ".join(str(cell) for cell in rows[0])

        # Try to extract program info
        program_info = self.extract_program_info(header_text)

        if program_info:
            # This is a new program - set context
            program_type, program_name, batch, department = program_info
            program_id = generate_program_id(program_type, program_name, batch)

            self._current_program_context = {
                "program_type": program_type,
                "program_name": program_name,
                "batch": batch,
                "department": department,
                "program_id": program_id
            }

            logger.debug(f"Page {page_number}: New program context set - {program_name}")

            # Add program and department
            self._add_program(program_id, program_name, program_type, batch, department)
            dept_id = generate_department_id(department)
            self._add_department(dept_id, department)

        elif is_continuation and self._current_program_context:
            # This is a continuation - use stored context
            program_id = self._current_program_context["program_id"]
            logger.debug(f"Page {page_number}: Using continuation context - {self._current_program_context['program_name']}")

        else:
            # No context available - skip this table
            logger.warning(f"Page {page_number}: No program context available")
            return courses

        # Parse semester columns
        semester_info = {}
        for col_idx, header_cell in enumerate(rows[0]):
            semester_data = self.extract_semester_info(str(header_cell))
            if semester_data:
                semester_name, year_of_program, academic_year = semester_data
                semester_id = generate_semester_id(semester_name)
                semester_info[col_idx] = (semester_id, semester_name, year_of_program, academic_year)

                self._add_semester(semester_id, semester_name, year_of_program, academic_year)

        # Parse course rows
        for row in rows[1:]:
            if not row or len(row) < 2:
                continue

            col_idx = 0
            while col_idx + 2 < len(row):
                sr_no = str(row[col_idx]).strip()
                course_name = str(row[col_idx + 1]).strip()
                credits_str = str(row[col_idx + 2]).strip()

                # Skip invalid rows
                if not sr_no.isdigit() or not course_name or course_name.lower() in ["total", "", "credits"]:
                    col_idx += 3
                    continue

                # Extract credits
                try:
                    credits = int(credits_str)
                except ValueError:
                    credits = 0

                # Determine semester
                semester_id, semester_name = "semester_i", "Semester I"
                if col_idx in semester_info:
                    semester_id = semester_info[col_idx][0]
                    semester_name = semester_info[col_idx][1]

                # Check if elective
                is_elective = self._is_elective(course_name)

                # Generate course ID
                course_id = generate_course_id(program_id, course_name, semester_name)

                # Avoid duplicates
                if course_id not in self._course_ids:
                    course = CourseNode(
                        id=course_id,
                        name=course_name,
                        credits=credits,
                        semester=semester_name,
                        is_elective=is_elective,
                        program_id=program_id,
                        page_number=page_number,
                    )
                    courses.append(course)
                    self.courses.append(course)
                    self._course_ids.add(course_id)

                col_idx += 3

        return courses

    def _is_elective(self, course_name: str) -> bool:
        """Check if course is an elective."""
        elective_keywords = [
            "elective", "choose any", "optional", "department elective",
            "open elective", "specialization"
        ]
        name_lower = course_name.lower()
        return any(keyword in name_lower for keyword in elective_keywords)

    def _add_program(self, program_id: str, name: str, program_type: str, batch: str, department: str):
        """Add program if not exists."""
        if program_id not in self._program_ids:
            program = ProgramNode(
                id=program_id,
                name=name,
                type=program_type,
                batch=batch,
                department=department
            )
            self.programs.append(program)
            self._program_ids.add(program_id)

    def _add_semester(self, semester_id: str, name: str, year_of_program: int, academic_year: Optional[str]):
        """Add semester if not exists."""
        if semester_id not in self._semester_ids:
            semester = SemesterNode(
                id=semester_id,
                name=name,
                year_of_program=year_of_program,
                academic_year=academic_year
            )
            self.semesters.append(semester)
            self._semester_ids.add(semester_id)

    def _add_department(self, dept_id: str, name: str):
        """Add department if not exists."""
        if dept_id not in self._department_ids:
            dept = DepartmentNode(id=dept_id, name=name)
            self.departments.append(dept)
            self._department_ids.add(dept_id)

    def build_graph(self, json_path: Path) -> Dict[str, int]:
        """
        Build the complete knowledge graph with enhanced parsing.
        """
        logger.info("🔨 Building Knowledge Graph (Enhanced Mode)...")

        data = self.load_and_parse_json(json_path)
        pages = data.get("pages", [])

        tables_parsed = 0
        continuation_tables_parsed = 0

        for page in pages:
            page_num = page.get("page", 0)
            items = page.get("items", [])
            tables = [item for item in items if item.get("type") == "table"]

            for table in tables:
                rows = table.get("rows", [])
                if not rows:
                    continue

                header_text = " ".join(str(cell) for cell in rows[0])

                # Check if this is a continuation table
                if self.is_continuation_table(header_text):
                    courses = self.parse_course_table(table, page_num, is_continuation=True)
                    if courses:
                        continuation_tables_parsed += 1
                        tables_parsed += 1
                else:
                    courses = self.parse_course_table(table, page_num, is_continuation=False)
                    if courses:
                        tables_parsed += 1

        logger.info(f"✓ Parsed {tables_parsed} tables ({continuation_tables_parsed} continuation tables)")
        logger.info(f"✓ Extracted {len(self.courses)} courses")
        logger.info(f"✓ Extracted {len(self.programs)} programs")
        logger.info(f"✓ Extracted {len(self.semesters)} semesters")
        logger.info(f"✓ Extracted {len(self.departments)} departments")

        # Create nodes and relationships
        self._create_nodes()
        self._create_relationships()

        return {
            "courses": len(self.courses),
            "programs": len(self.programs),
            "semesters": len(self.semesters),
            "departments": len(self.departments),
            "tables_processed": tables_parsed,
            "continuation_tables": continuation_tables_parsed,
        }

    def _create_nodes(self):
        """Create all nodes in Neo4j."""
        logger.info("Creating nodes...")

        for dept in self.departments:
            self.neo4j.merge_node(NodeLabel.DEPARTMENT, dept.to_dict(), ["id"])

        for program in self.programs:
            self.neo4j.merge_node(NodeLabel.PROGRAM, program.to_dict(), ["id"])

        for semester in self.semesters:
            self.neo4j.merge_node(NodeLabel.SEMESTER, semester.to_dict(), ["id"])

        for course in self.courses:
            self.neo4j.merge_node(NodeLabel.COURSE, course.to_dict(), ["id"])

        logger.info("✓ All nodes created")

    def _create_relationships(self):
        """Create all relationships in Neo4j."""
        logger.info("Creating relationships...")

        rel_count = {
            "PART_OF": 0,
            "IN_SEMESTER": 0,
            "IS_ELECTIVE_FOR": 0,
            "OFFERED_BY": 0,
        }

        for course in self.courses:
            if course.program_id:
                self.neo4j.create_relationship(
                    NodeLabel.COURSE, course.id, RelationType.PART_OF,
                    NodeLabel.PROGRAM, course.program_id
                )
                rel_count["PART_OF"] += 1

            semester_id = generate_semester_id(course.semester)
            self.neo4j.create_relationship(
                NodeLabel.COURSE, course.id, RelationType.IN_SEMESTER,
                NodeLabel.SEMESTER, semester_id
            )
            rel_count["IN_SEMESTER"] += 1

            if course.is_elective and course.program_id:
                self.neo4j.create_relationship(
                    NodeLabel.COURSE, course.id, RelationType.IS_ELECTIVE_FOR,
                    NodeLabel.PROGRAM, course.program_id
                )
                rel_count["IS_ELECTIVE_FOR"] += 1

        for program in self.programs:
            dept_id = generate_department_id(program.department)
            self.neo4j.create_relationship(
                NodeLabel.PROGRAM, program.id, RelationType.OFFERED_BY,
                NodeLabel.DEPARTMENT, dept_id
            )
            rel_count["OFFERED_BY"] += 1

        logger.info(f"✓ Created {sum(rel_count.values())} relationships")
        for rel_type, count in rel_count.items():
            logger.info(f"  - {rel_type}: {count}")
