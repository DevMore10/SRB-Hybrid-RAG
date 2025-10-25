"""
Graph Builder - Constructs the knowledge graph from parsed SRB data.

Extracts courses, programs, semesters, and relationships from table data.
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


class GraphBuilder:
    """
    Builds the knowledge graph from SRB JSON data.

    Extracts entities (courses, programs, semesters, departments) from
    course tables and establishes relationships between them.
    """

    def __init__(self, neo4j_manager: Neo4jManager):
        """
        Initialize the graph builder.

        Args:
            neo4j_manager: Neo4j database manager
        """
        self.neo4j = neo4j_manager
        self.courses: List[CourseNode] = []
        self.programs: List[ProgramNode] = []
        self.semesters: List[SemesterNode] = []
        self.departments: List[DepartmentNode] = []

        # Track created entities to avoid duplicates
        self._course_ids: Set[str] = set()
        self._program_ids: Set[str] = set()
        self._semester_ids: Set[str] = set()
        self._department_ids: Set[str] = set()

    def load_and_parse_json(self, json_path: Path) -> Dict[str, Any]:
        """
        Load SRB JSON file.

        Args:
            json_path: Path to SRB.json

        Returns:
            Parsed JSON data

        Raises:
            FileNotFoundError: If JSON file doesn't exist
        """
        logger.info(f"Loading SRB JSON from {json_path}")

        if not json_path.exists():
            raise FileNotFoundError(f"SRB JSON not found: {json_path}")

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        logger.info(f"✓ Loaded {len(data.get('pages', []))} pages")
        return data

    def extract_program_info(self, table_text: str) -> Optional[Tuple[str, str, str, str]]:
        """
        Extract program information from table header.

        Args:
            table_text: Table text (usually first row)

        Returns:
            Tuple of (program_type, program_name, batch, department) or None
        """
        # Pattern: "Course Structure for B Tech Information Technology (Batch 2024-28)"
        # Or: "B Tech Information Technology 2024-28"

        patterns = [
            r"Course Structure for\s+(B\s*Tech|M\s*Tech|MBA\s*Tech|Diploma)\s+([A-Za-z\s&]+)\s*\(Batch\s+(\d{4}-\d{2,4})\)",
            r"(B\s*Tech|M\s*Tech|MBA\s*Tech|Diploma)\s+([A-Za-z\s&]+)\s*(\d{4}-\d{2,4})",
        ]

        for pattern in patterns:
            match = re.search(pattern, table_text, re.IGNORECASE)
            if match:
                program_type = match.group(1).strip()
                program_name = match.group(2).strip()
                batch = match.group(3).strip()

                # Infer department from program name
                department = self._infer_department(program_name)

                return program_type, program_name, batch, department

        return None

    def extract_semester_info(self, text: str) -> Optional[Tuple[str, int, Optional[str]]]:
        """
        Extract semester information.

        Args:
            text: Text containing semester info

        Returns:
            Tuple of (semester_name, year_of_program, academic_year) or None
        """
        # Pattern: "Semester I", "Semester II", etc.
        semester_match = re.search(r"Semester\s+(I{1,3}|IV|V{1,3}|VI{1,3}|IX|X{1,2})", text, re.IGNORECASE)
        if not semester_match:
            return None

        semester_name = f"Semester {semester_match.group(1).upper()}"

        # Map Roman numerals to year
        roman_to_year = {
            "I": 1, "II": 1, "III": 2, "IV": 2,
            "V": 3, "VI": 3, "VII": 4, "VIII": 4,
            "IX": 5, "X": 5
        }
        year_of_program = roman_to_year.get(semester_match.group(1).upper(), 1)

        # Extract academic year if present
        academic_year = None
        year_match = re.search(r"Academic Year\s+(\d{4}-\d{2})", text)
        if year_match:
            academic_year = year_match.group(1)

        return semester_name, year_of_program, academic_year

    def _infer_department(self, program_name: str) -> str:
        """
        Infer department from program name.

        Args:
            program_name: Program name

        Returns:
            Department name
        """
        name_lower = program_name.lower()

        if "computer" in name_lower or "information technology" in name_lower:
            return "Computer Engineering"
        elif "electronics" in name_lower or "communication" in name_lower:
            return "Electronics & Telecommunication Engineering"
        elif "mechanical" in name_lower:
            return "Mechanical Engineering"
        elif "civil" in name_lower:
            return "Civil Engineering"
        elif "mba" in name_lower or "business" in name_lower or "management" in name_lower:
            return "Management"
        else:
            return "General"

    def parse_course_table(
        self,
        table: Dict[str, Any],
        page_number: int
    ) -> List[CourseNode]:
        """
        Parse a single course table and extract courses.

        Args:
            table: Table dictionary from JSON
            page_number: Page number

        Returns:
            List of CourseNode objects
        """
        courses = []
        rows = table.get("rows", [])

        if len(rows) < 2:
            return courses

        # Extract program and semester info from first row
        header_text = " ".join(str(cell) for cell in rows[0])

        program_info = self.extract_program_info(header_text)
        if not program_info:
            logger.warning(f"Could not extract program info from table on page {page_number}")
            return courses

        program_type, program_name, batch, department = program_info
        program_id = generate_program_id(program_type, program_name, batch)

        # Add program if not exists
        self._add_program(program_id, program_name, program_type, batch, department)

        # Add department if not exists
        dept_id = generate_department_id(department)
        self._add_department(dept_id, department)

        # Parse semester columns
        semester_info = {}
        for col_idx, header_cell in enumerate(rows[0]):
            semester_data = self.extract_semester_info(str(header_cell))
            if semester_data:
                semester_name, year_of_program, academic_year = semester_data
                semester_id = generate_semester_id(semester_name)
                semester_info[col_idx] = (semester_id, semester_name, year_of_program, academic_year)

                # Add semester if not exists
                self._add_semester(semester_id, semester_name, year_of_program, academic_year)

        # Parse course rows (skip header row)
        for row in rows[1:]:
            if not row or len(row) < 2:
                continue

            # Process each column group (Sr. No, Course Name, Credits)
            col_idx = 0
            while col_idx + 2 < len(row):
                sr_no = str(row[col_idx]).strip()
                course_name = str(row[col_idx + 1]).strip()
                credits_str = str(row[col_idx + 2]).strip()

                # Skip if not a valid course row
                if not sr_no.isdigit() or not course_name or course_name.lower() in ["total", ""]:
                    col_idx += 3
                    continue

                # Extract credits
                try:
                    credits = int(credits_str)
                except ValueError:
                    credits = 0

                # Determine semester for this column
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

    def _add_program(
        self,
        program_id: str,
        name: str,
        program_type: str,
        batch: str,
        department: str
    ):
        """Add program to list if not exists."""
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

    def _add_semester(
        self,
        semester_id: str,
        name: str,
        year_of_program: int,
        academic_year: Optional[str]
    ):
        """Add semester to list if not exists."""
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
        """Add department to list if not exists."""
        if dept_id not in self._department_ids:
            dept = DepartmentNode(id=dept_id, name=name)
            self.departments.append(dept)
            self._department_ids.add(dept_id)

    def build_graph(self, json_path: Path) -> Dict[str, int]:
        """
        Build the complete knowledge graph.

        Args:
            json_path: Path to SRB.json

        Returns:
            Dictionary with counts of entities created
        """
        logger.info("🔨 Building Knowledge Graph...")

        # Load JSON
        data = self.load_and_parse_json(json_path)

        # Extract entities from tables
        pages = data.get("pages", [])
        table_count = 0

        for page in pages:
            page_num = page.get("page", 0)
            items = page.get("items", [])
            tables = [item for item in items if item.get("type") == "table"]

            for table in tables:
                table_count += 1
                self.parse_course_table(table, page_num)

        logger.info(f"✓ Parsed {table_count} tables from {len(pages)} pages")
        logger.info(f"✓ Extracted {len(self.courses)} courses")
        logger.info(f"✓ Extracted {len(self.programs)} programs")
        logger.info(f"✓ Extracted {len(self.semesters)} semesters")
        logger.info(f"✓ Extracted {len(self.departments)} departments")

        # Create nodes in Neo4j
        self._create_nodes()

        # Create relationships
        self._create_relationships()

        return {
            "courses": len(self.courses),
            "programs": len(self.programs),
            "semesters": len(self.semesters),
            "departments": len(self.departments),
            "tables_processed": table_count,
        }

    def _create_nodes(self):
        """Create all nodes in Neo4j."""
        logger.info("Creating nodes...")

        # Create departments
        for dept in self.departments:
            self.neo4j.merge_node(NodeLabel.DEPARTMENT, dept.to_dict(), ["id"])

        # Create programs
        for program in self.programs:
            self.neo4j.merge_node(NodeLabel.PROGRAM, program.to_dict(), ["id"])

        # Create semesters
        for semester in self.semesters:
            self.neo4j.merge_node(NodeLabel.SEMESTER, semester.to_dict(), ["id"])

        # Create courses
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
            # Course -> Program (PART_OF)
            if course.program_id:
                self.neo4j.create_relationship(
                    NodeLabel.COURSE,
                    course.id,
                    RelationType.PART_OF,
                    NodeLabel.PROGRAM,
                    course.program_id
                )
                rel_count["PART_OF"] += 1

            # Course -> Semester (IN_SEMESTER)
            semester_id = generate_semester_id(course.semester)
            self.neo4j.create_relationship(
                NodeLabel.COURSE,
                course.id,
                RelationType.IN_SEMESTER,
                NodeLabel.SEMESTER,
                semester_id
            )
            rel_count["IN_SEMESTER"] += 1

            # Elective -> Program (IS_ELECTIVE_FOR)
            if course.is_elective and course.program_id:
                self.neo4j.create_relationship(
                    NodeLabel.COURSE,
                    course.id,
                    RelationType.IS_ELECTIVE_FOR,
                    NodeLabel.PROGRAM,
                    course.program_id
                )
                rel_count["IS_ELECTIVE_FOR"] += 1

        # Program -> Department (OFFERED_BY)
        for program in self.programs:
            dept_id = generate_department_id(program.department)
            self.neo4j.create_relationship(
                NodeLabel.PROGRAM,
                program.id,
                RelationType.OFFERED_BY,
                NodeLabel.DEPARTMENT,
                dept_id
            )
            rel_count["OFFERED_BY"] += 1

        logger.info(f"✓ Created {sum(rel_count.values())} relationships")
        for rel_type, count in rel_count.items():
            logger.info(f"  - {rel_type}: {count}")
