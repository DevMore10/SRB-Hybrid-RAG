"""
LLM-Enhanced Knowledge Graph Builder using Gemini 2.5 Pro.

This builder uses a Large Language Model to intelligently extract entities
and relationships from PDF content, creating a rich knowledge graph.

Advantages over rule-based extraction:
- Understands context and implicit relationships
- Handles format variations
- Extracts richer metadata
- Can infer missing information
- More accurate entity recognition
"""

import json
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from loguru import logger
import google.generativeai as genai
from neo4j import GraphDatabase


@dataclass
class ExtractedCourse:
    """Course entity extracted by LLM"""
    name: str
    code: Optional[str] = None
    credits: Optional[int] = None
    semester: Optional[str] = None
    program: Optional[str] = None
    description: Optional[str] = None
    prerequisites: List[str] = None
    page_number: Optional[int] = None
    is_elective: bool = False


@dataclass
class ExtractedProgram:
    """Program entity extracted by LLM"""
    name: str
    degree_type: Optional[str] = None
    duration: Optional[str] = None
    total_credits: Optional[int] = None
    courses: List[str] = None
    page_number: Optional[int] = None


@dataclass
class ExtractedPolicy:
    """Policy entity extracted by LLM"""
    title: str
    category: str  # attendance, grading, examination, etc.
    description: str
    page_number: Optional[int] = None


class LLMGraphBuilder:
    """
    Build knowledge graph using LLM-powered extraction.
    """

    def __init__(
        self,
        neo4j_uri: str,
        neo4j_username: str,
        neo4j_password: str,
        gemini_api_key: str,
        model_name: str = "gemini-2.5-pro"
    ):
        """
        Initialize LLM graph builder.

        Args:
            neo4j_uri: Neo4j connection URI
            neo4j_username: Neo4j username
            neo4j_password: Neo4j password
            gemini_api_key: Google Gemini API key
            model_name: Gemini model to use
        """
        # Neo4j connection
        self.driver = GraphDatabase.driver(
            neo4j_uri,
            auth=(neo4j_username, neo4j_password)
        )

        # Gemini configuration
        genai.configure(api_key=gemini_api_key)
        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config={
                "temperature": 0.1,  # Low temperature for factual extraction
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 8192,
            }
        )

        logger.info(f"LLMGraphBuilder initialized with {model_name}")

    def close(self):
        """Close Neo4j connection"""
        self.driver.close()

    def extract_courses_from_chunk(
        self,
        text: str,
        page_number: Optional[int] = None
    ) -> List[ExtractedCourse]:
        """
        Use LLM to extract course information from a text chunk.

        Args:
            text: Text chunk to analyze
            page_number: Page number of the chunk

        Returns:
            List of extracted courses
        """
        prompt = f"""
You are an expert at extracting structured course information from academic documents.

Analyze the following text and extract ALL courses mentioned. For each course, identify:
- Course name (required)
- Course code (if mentioned, e.g., "COMP 6721")
- Credits (number)
- Semester (e.g., "Semester I", "Fall 2024")
- Program (e.g., "B.Tech Computer Science")
- Prerequisites (list of course names/codes)
- Is it an elective? (true/false)

TEXT:
{text[:4000]}

Return ONLY valid JSON array, no markdown formatting:
[
  {{
    "name": "Course Name",
    "code": "COURSE 123" or null,
    "credits": 4 or null,
    "semester": "Semester I" or null,
    "program": "Program Name" or null,
    "description": "Brief description" or null,
    "prerequisites": ["Course1", "Course2"] or [],
    "is_elective": false
  }}
]

If no courses found, return: []
"""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()

            # Remove markdown code blocks if present
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()

            courses_data = json.loads(response_text)

            courses = []
            for course_dict in courses_data:
                course = ExtractedCourse(
                    name=course_dict.get("name"),
                    code=course_dict.get("code"),
                    credits=course_dict.get("credits"),
                    semester=course_dict.get("semester"),
                    program=course_dict.get("program"),
                    description=course_dict.get("description"),
                    prerequisites=course_dict.get("prerequisites", []),
                    is_elective=course_dict.get("is_elective", False),
                    page_number=page_number
                )
                courses.append(course)

            logger.info(f"Extracted {len(courses)} courses from page {page_number}")
            return courses

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response as JSON: {e}")
            logger.debug(f"Response text: {response_text[:200]}...")
            return []
        except Exception as e:
            logger.error(f"Error extracting courses: {e}")
            return []

    def extract_programs_from_chunk(
        self,
        text: str,
        page_number: Optional[int] = None
    ) -> List[ExtractedProgram]:
        """
        Use LLM to extract program information from a text chunk.

        Args:
            text: Text chunk to analyze
            page_number: Page number of the chunk

        Returns:
            List of extracted programs
        """
        prompt = f"""
You are an expert at extracting academic program information.

Analyze this text and extract ALL academic programs mentioned:
- Program name (e.g., "B.Tech Computer Science")
- Degree type (e.g., "Bachelor", "Master", "Diploma")
- Duration (e.g., "4 years", "2 semesters")
- Total credits
- List of courses in the program (just names)

TEXT:
{text[:4000]}

Return ONLY valid JSON array:
[
  {{
    "name": "Program Name",
    "degree_type": "Bachelor" or null,
    "duration": "4 years" or null,
    "total_credits": 160 or null,
    "courses": ["Course1", "Course2"] or []
  }}
]

If no programs found, return: []
"""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()

            # Clean markdown
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()

            programs_data = json.loads(response_text)

            programs = []
            for prog_dict in programs_data:
                program = ExtractedProgram(
                    name=prog_dict.get("name"),
                    degree_type=prog_dict.get("degree_type"),
                    duration=prog_dict.get("duration"),
                    total_credits=prog_dict.get("total_credits"),
                    courses=prog_dict.get("courses", []),
                    page_number=page_number
                )
                programs.append(program)

            logger.info(f"Extracted {len(programs)} programs from page {page_number}")
            return programs

        except Exception as e:
            logger.error(f"Error extracting programs: {e}")
            return []

    def extract_policies_from_chunk(
        self,
        text: str,
        page_number: Optional[int] = None
    ) -> List[ExtractedPolicy]:
        """
        Use LLM to extract policy information from a text chunk.

        Args:
            text: Text chunk to analyze
            page_number: Page number of the chunk

        Returns:
            List of extracted policies
        """
        prompt = f"""
You are an expert at extracting policy information from academic documents.

Analyze this text and extract ALL policies mentioned:
- Policy title
- Category (attendance, grading, examination, scholarship, admission, etc.)
- Description

TEXT:
{text[:4000]}

Return ONLY valid JSON array:
[
  {{
    "title": "Attendance Policy",
    "category": "attendance",
    "description": "100% attendance is expected..."
  }}
]

If no policies found, return: []
"""

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()

            # Clean markdown
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()

            policies_data = json.loads(response_text)

            policies = []
            for pol_dict in policies_data:
                policy = ExtractedPolicy(
                    title=pol_dict.get("title"),
                    category=pol_dict.get("category"),
                    description=pol_dict.get("description"),
                    page_number=page_number
                )
                policies.append(policy)

            logger.info(f"Extracted {len(policies)} policies from page {page_number}")
            return policies

        except Exception as e:
            logger.error(f"Error extracting policies: {e}")
            return []

    def create_course_node(self, course: ExtractedCourse) -> None:
        """
        Create a course node in Neo4j.

        Args:
            course: Extracted course entity
        """
        with self.driver.session() as session:
            query = """
            MERGE (c:Course {id: $id})
            SET c.name = $name,
                c.code = $code,
                c.credits = $credits,
                c.semester = $semester,
                c.program = $program,
                c.description = $description,
                c.page_number = $page_number,
                c.is_elective = $is_elective,
                c.extraction_method = 'llm'
            RETURN c
            """

            # Generate unique ID
            course_id = f"{course.program or 'general'}_{course.semester or 'unknown'}_{course.name}".lower().replace(" ", "_")

            session.run(
                query,
                id=course_id,
                name=course.name,
                code=course.code or "",
                credits=course.credits,
                semester=course.semester,
                program=course.program,
                description=course.description,
                page_number=course.page_number,
                is_elective=course.is_elective
            )

    def create_program_node(self, program: ExtractedProgram) -> None:
        """
        Create a program node in Neo4j.

        Args:
            program: Extracted program entity
        """
        # Skip if program has no name
        if not program.name:
            logger.warning("Skipping program with no name")
            return

        with self.driver.session() as session:
            query = """
            MERGE (p:Program {id: $id})
            SET p.name = $name,
                p.degree_type = $degree_type,
                p.duration = $duration,
                p.total_credits = $total_credits,
                p.page_number = $page_number,
                p.extraction_method = 'llm'
            RETURN p
            """

            program_id = program.name.lower().replace(" ", "_")

            session.run(
                query,
                id=program_id,
                name=program.name,
                degree_type=program.degree_type,
                duration=program.duration,
                total_credits=program.total_credits,
                page_number=program.page_number
            )

    def create_policy_node(self, policy: ExtractedPolicy) -> None:
        """
        Create a policy node in Neo4j.

        Args:
            policy: Extracted policy entity
        """
        # Skip if policy has no title or category
        if not policy.title or not policy.category:
            logger.warning("Skipping policy with missing title or category")
            return

        with self.driver.session() as session:
            query = """
            MERGE (p:Policy {id: $id})
            SET p.title = $title,
                p.category = $category,
                p.description = $description,
                p.page_number = $page_number,
                p.extraction_method = 'llm'
            RETURN p
            """

            policy_id = f"{policy.category}_{policy.title}".lower().replace(" ", "_")

            session.run(
                query,
                id=policy_id,
                title=policy.title,
                category=policy.category,
                description=policy.description,
                page_number=policy.page_number
            )

    def create_prerequisite_relationships(self, course: ExtractedCourse) -> None:
        """
        Create prerequisite relationships for a course.

        Args:
            course: Course with prerequisites
        """
        if not course.prerequisites:
            return

        with self.driver.session() as session:
            course_id = f"{course.program or 'general'}_{course.semester or 'unknown'}_{course.name}".lower().replace(" ", "_")

            for prereq_name in course.prerequisites:
                # Try to find prerequisite course by name
                query = """
                MATCH (c:Course {id: $course_id})
                MATCH (prereq:Course)
                WHERE toLower(prereq.name) CONTAINS toLower($prereq_name)
                MERGE (c)-[:HAS_PREREQUISITE]->(prereq)
                """

                session.run(
                    query,
                    course_id=course_id,
                    prereq_name=prereq_name
                )

    def build_graph_from_chunks(
        self,
        chunks: List[Dict[str, Any]],
        extract_courses: bool = True,
        extract_programs: bool = True,
        extract_policies: bool = True
    ) -> Dict[str, int]:
        """
        Build knowledge graph from text chunks using LLM extraction.

        Args:
            chunks: List of text chunks with metadata
            extract_courses: Whether to extract courses
            extract_programs: Whether to extract programs
            extract_policies: Whether to extract policies

        Returns:
            Statistics dict
        """
        stats = {
            "courses": 0,
            "programs": 0,
            "policies": 0,
            "chunks_processed": 0
        }

        for i, chunk in enumerate(chunks, 1):
            text = chunk.get("content", "")
            page_number = chunk.get("page_number")

            logger.info(f"Processing chunk {i}/{len(chunks)} (page {page_number})")

            # Extract courses
            if extract_courses:
                courses = self.extract_courses_from_chunk(text, page_number)
                for course in courses:
                    self.create_course_node(course)
                    self.create_prerequisite_relationships(course)
                stats["courses"] += len(courses)

            # Extract programs
            if extract_programs:
                programs = self.extract_programs_from_chunk(text, page_number)
                for program in programs:
                    self.create_program_node(program)
                stats["programs"] += len(programs)

            # Extract policies
            if extract_policies:
                policies = self.extract_policies_from_chunk(text, page_number)
                for policy in policies:
                    self.create_policy_node(policy)
                stats["policies"] += len(policies)

            stats["chunks_processed"] += 1

        logger.info(f"Graph building complete: {stats}")
        return stats
