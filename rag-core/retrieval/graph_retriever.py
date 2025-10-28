"""
Graph Retriever using Neo4j for structured entity search.

Queries the knowledge graph for related entities and their relationships.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from loguru import logger

from neo4j import GraphDatabase
from retrieval.vector_retriever import RetrievalResult


class GraphRetriever:
    """
    Retrieves related entities from Neo4j knowledge graph.

    Features:
    - Entity-based search (courses, programs, departments, etc.)
    - Relationship traversal (prerequisites, offerings, etc.)
    - Context-aware results (program/semester filtering)
    - Multi-hop queries for complex relationships
    """

    def __init__(
        self,
        neo4j_uri: str,
        neo4j_username: str,
        neo4j_password: str,
        neo4j_database: str = "neo4j"
    ):
        """
        Initialize graph retriever.

        Args:
            neo4j_uri: Neo4j connection URI
            neo4j_username: Neo4j username
            neo4j_password: Neo4j password
            neo4j_database: Neo4j database name
        """
        self.driver = GraphDatabase.driver(
            neo4j_uri,
            auth=(neo4j_username, neo4j_password)
        )
        self.database = neo4j_database

        logger.info(f"GraphRetriever initialized with Neo4j at {neo4j_uri}")

    def close(self):
        """Close Neo4j driver connection"""
        self.driver.close()

    def search_course(
        self,
        course_code: str,
        include_prerequisites: bool = True,
        include_offerings: bool = True
    ) -> List[RetrievalResult]:
        """
        Search for a specific course and its related entities.
        Aggregates all programs offering each unique course.

        Args:
            course_code: Course code (e.g., "COMP 6721") or course name (e.g., "Calculus")
            include_prerequisites: Include prerequisite courses
            include_offerings: Include course offerings

        Returns:
            List of graph retrieval results (one per unique course name with all programs)
        """
        with self.driver.session(database=self.database) as session:
            # Updated for Hybrid builder schema - get ALL matching courses with their programs
            # Note: Courses use PART_OF relationship to Programs, not BELONGS_TO
            query = """
            MATCH (c:Course)
            WHERE c.code = $course_code OR toLower(c.name) CONTAINS toLower($course_code)
            OPTIONAL MATCH (c)-[:PREREQUISITE]->(prereq:Course)
            OPTIONAL MATCH (c)-[:PART_OF]->(program:Program)
            OPTIONAL MATCH (program)-[:PART_OF]->(dept:Department)
            OPTIONAL MATCH (c)-[:COVERS_TOPIC]->(topic:Topic)
            OPTIONAL MATCH (c)-[:RELATED_TO]->(related:Course)
            OPTIONAL MATCH (c)-[:IN_SEMESTER]->(semester:Semester)

            RETURN c,
                   collect(DISTINCT prereq) as prerequisites,
                   collect(DISTINCT program) as programs,
                   collect(DISTINCT dept) as departments,
                   collect(DISTINCT topic) as topics,
                   collect(DISTINCT related) as related_courses,
                   collect(DISTINCT semester) as semesters
            """

            result = session.run(query, course_code=course_code)
            records = list(result)

            if not records:
                return []

            # Group courses by name to aggregate all programs
            course_map = {}  # {course_name: {course_data, all_programs, all_depts, etc}}
            
            for record in records:
                course = record["c"]
                course_name = course.get("name", "")
                
                if not course_name:
                    continue
                
                # Initialize or update course entry
                if course_name not in course_map:
                    course_map[course_name] = {
                        "course": course,
                        "programs": set(),
                        "departments": set(),
                        "topics": set(),
                        "prerequisites": set(),
                        "related_courses": set()
                    }
                
                # Aggregate all programs, depts, topics across all instances of this course
                entry = course_map[course_name]
                
                for prog in record.get("programs", []):
                    if prog:
                        entry["programs"].add(prog.get("name", ""))
                
                for dept in record.get("departments", []):
                    if dept:
                        entry["departments"].add(dept.get("name", ""))
                
                for topic in record.get("topics", []):
                    if topic:
                        entry["topics"].add(topic.get("name", ""))
                
                for prereq in record.get("prerequisites", []):
                    if prereq:
                        entry["prerequisites"].add(prereq.get("name", ""))
                
                for related in record.get("related_courses", []):
                    if related:
                        entry["related_courses"].add(related.get("name", ""))
            
            # Now create results from aggregated data
            results = []
            
            for course_name, entry in course_map.items():
                course = entry["course"]
                content = self._format_course(course)
                course_id = course.get('code') or course.get('id') or course.get('name')

                course = entry["course"]
                content = self._format_course(course)
                course_id = course.get('code') or course.get('id') or course.get('name')

                # Add aggregated program and department context
                context_parts = []
                if entry["programs"]:
                    # Remove empty strings and sort
                    prog_names = sorted([p for p in entry["programs"] if p])
                    if prog_names:
                        context_parts.append(f"Programs: {', '.join(prog_names)}")
                
                if entry["departments"]:
                    dept_names = sorted([d for d in entry["departments"] if d])
                    if dept_names:
                        context_parts.append(f"Departments: {', '.join(dept_names)}")
                
                if entry["topics"]:
                    topic_names = sorted([t for t in entry["topics"] if t])[:5]  # Limit to 5
                    if topic_names:
                        context_parts.append(f"Topics: {', '.join(topic_names)}")
                
                if context_parts:
                    content += "\n" + " | ".join(context_parts)

                results.append(RetrievalResult(
                    chunk_id=f"graph_course_{hash(course_id)}",
                    content=content,
                    score=1.0,  # Graph results have high confidence
                    metadata={
                        "entity_type": "Course",
                        "course_code": course.get("code", ""),
                        "course_name": course.get("name", ""),
                        "page_number": course.get("page_number"),
                        "programs": list(entry["programs"]),
                        "departments": list(entry["departments"])
                    },
                    source="graph"
                ))

                # Prerequisites
                if include_prerequisites and entry["prerequisites"]:
                    for prereq_name in sorted(entry["prerequisites"]):
                        if prereq_name:
                            results.append(RetrievalResult(
                                chunk_id=f"graph_prereq_{hash(prereq_name)}",
                                content=f"Prerequisite for {course_name}: {prereq_name}",
                                score=0.9,
                                metadata={
                                    "entity_type": "Prerequisite",
                                    "prerequisite_name": prereq_name,
                                    "for_course": course_name
                                },
                                source="graph"
                            ))

                # Related courses
                if entry["related_courses"]:
                    for related_name in sorted(entry["related_courses"]):
                        if related_name:
                            results.append(RetrievalResult(
                                chunk_id=f"graph_related_{hash(related_name)}",
                                content=f"Related to {course_name}: {related_name}",
                                score=0.85,
                                metadata={
                                    "entity_type": "RelatedCourse",
                                    "related_name": related_name,
                                    "related_to": course_name
                                },
                                source="graph"
                            ))

            return results

    def search_program(
        self,
        program_name: str,
        include_courses: bool = True
    ) -> List[RetrievalResult]:
        """
        Search for a specific program and its courses.

        Args:
            program_name: Program name (e.g., "Computer Science")
            include_courses: Include program courses

        Returns:
            List of graph retrieval results
        """
        with self.driver.session(database=self.database) as session:
            query = """
            MATCH (p:Program)
            WHERE p.name CONTAINS $program_name OR p.code CONTAINS $program_name
            OPTIONAL MATCH (c:Course)-[:PART_OF]->(p)

            RETURN p, collect(DISTINCT c) as courses
            LIMIT 5
            """

            results_list = []
            records = session.run(query, program_name=program_name)

            for record in records:
                program = record["p"]

                # Program info
                content = self._format_program(program)
                results_list.append(RetrievalResult(
                    chunk_id=f"graph_program_{program.get('code', program.element_id)}",
                    content=content,
                    score=1.0,
                    metadata={
                        "entity_type": "Program",
                        "program_name": program.get("name", ""),
                        "program_code": program.get("code", "")
                    },
                    source="graph"
                ))

                # Program courses
                if include_courses and record["courses"]:
                    for course in record["courses"]:
                        if course:
                            content = f"Course in {program.get('name', '')}: {self._format_course(course)}"
                            results_list.append(RetrievalResult(
                                chunk_id=f"graph_course_{course['code']}",
                                content=content,
                                score=0.85,
                                metadata={
                                    "entity_type": "Course",
                                    "course_code": course["code"],
                                    "program": program.get("name", "")
                                },
                                source="graph"
                            ))

            return results_list

    def search_prerequisite_chain(
        self,
        course_code: str,
        max_depth: int = 3
    ) -> List[RetrievalResult]:
        """
        Find the full prerequisite chain for a course (multi-hop query).

        Args:
            course_code: Starting course code
            max_depth: Maximum depth of prerequisite traversal

        Returns:
            List of prerequisites at various depths
        """
        with self.driver.session(database=self.database) as session:
            # Updated for Hybrid builder schema (PREREQUISITE instead of HAS_PREREQUISITE)
            query = """
            MATCH path = (c:Course)-[:PREREQUISITE*1..3]->(prereq:Course)
            WHERE c.code = $course_code OR toLower(c.name) CONTAINS toLower($course_code)
            RETURN c, prereq, length(path) as depth
            ORDER BY depth
            """

            results_list = []
            records = session.run(query, course_code=course_code)

            for record in records:
                prereq = record["prereq"]
                depth = record["depth"]

                content = f"Level {depth} Prerequisite: {self._format_course(prereq)}"
                results_list.append(RetrievalResult(
                    chunk_id=f"graph_prereq_chain_{prereq['code']}_depth{depth}",
                    content=content,
                    score=1.0 - (depth * 0.1),  # Decay score with depth
                    metadata={
                        "entity_type": "PrerequisiteChain",
                        "course_code": prereq["code"],
                        "for_course": course_code,
                        "depth": depth
                    },
                    source="graph"
                ))

            return results_list

    def search_by_entity_name(
        self,
        entity_name: str,
        entity_types: Optional[List[str]] = None
    ) -> List[RetrievalResult]:
        """
        Search for entities by name across multiple types.

        Args:
            entity_name: Name to search for
            entity_types: List of entity types to search (Course, Program, Department, etc.)
                         If None, searches all types

        Returns:
            List of matching entities (deduplicated by name for Courses)
        """
        if entity_types is None:
            # Updated for Hybrid builder schema (Topic instead of CourseOffering)
            entity_types = ["Course", "Program", "Department", "Topic", "Policy", "Location", "Committee", "Scholarship"]

        results_list = []
        seen_course_names = set()  # Track seen course names to avoid duplicates

        with self.driver.session(database=self.database) as session:
            for entity_type in entity_types:
                # Different properties for different entity types
                if entity_type in ["Course", "Program"]:
                    query = f"""
                    MATCH (e:{entity_type})
                    WHERE toLower(e.name) CONTAINS toLower($entity_name)
                       OR toLower(e.code) CONTAINS toLower($entity_name)
                       OR toLower(e.id) CONTAINS toLower($entity_name)
                    RETURN e
                    LIMIT 10
                    """
                else:
                    # Other entities typically just have 'name' property
                    query = f"""
                    MATCH (e:{entity_type})
                    WHERE toLower(e.name) CONTAINS toLower($entity_name)
                       OR toLower(e.id) CONTAINS toLower($entity_name)
                    RETURN e
                    LIMIT 5
                    """

                records = session.run(query, entity_name=entity_name)

                for record in records:
                    entity = record["e"]
                    
                    # For Courses, deduplicate by name (skip if we've seen this course name)
                    if entity_type == "Course":
                        course_name = entity.get("name", "").lower()
                        if course_name in seen_course_names:
                            continue  # Skip duplicate course
                        seen_course_names.add(course_name)

                    # Format based on entity type
                    if entity_type == "Course":
                        content = self._format_course(entity)
                    elif entity_type == "Program":
                        content = self._format_program(entity)
                    elif entity_type == "Department":
                        content = self._format_department(entity)
                    elif entity_type == "Topic":
                        content = self._format_topic(entity)
                    elif entity_type in ["Policy", "Location", "Committee", "Scholarship"]:
                        content = self._format_generic_entity(entity, entity_type)
                    else:
                        content = str(dict(entity))

                    results_list.append(RetrievalResult(
                        chunk_id=f"graph_{entity_type.lower()}_{entity.get('code', entity.get('id', entity.element_id))}",
                        content=content,
                        score=0.9,
                        metadata={
                            "entity_type": entity_type,
                            **dict(entity)
                        },
                        source="graph"
                    ))

        return results_list

    def search_courses_by_semester(
        self,
        semester_name: str,
        limit: int = 20
    ) -> List[RetrievalResult]:
        """
        Search for courses offered in a specific semester.

        Args:
            semester_name: Semester name (e.g., "Semester I", "First Year Semester I")
            limit: Maximum number of courses to return

        Returns:
            List of courses in that semester
        """
        with self.driver.session(database=self.database) as session:
            query = """
            MATCH (c:Course)-[:IN_SEMESTER]->(s:Semester)
            WHERE toLower(s.name) CONTAINS toLower($semester_name)
               OR toLower(s.id) CONTAINS toLower($semester_name)
            RETURN c, s.name as semester_name
            LIMIT $limit
            """

            results_list = []
            records = session.run(query, semester_name=semester_name, limit=limit)

            for record in records:
                course = record["c"]
                semester = record["semester_name"]

                content = f"{self._format_course(course)} [In {semester}]"
                results_list.append(RetrievalResult(
                    chunk_id=f"graph_semester_course_{hash(course.get('name', course.element_id))}",
                    content=content,
                    score=1.0,
                    metadata={
                        "entity_type": "Course",
                        "course_name": course.get("name", ""),
                        "semester": semester,
                        "credits": course.get("credits")
                    },
                    source="graph"
                ))

            return results_list

    def _format_course(self, course) -> str:
        """Format course node as readable text"""
        code = course.get("code", "")
        name = course.get("name", "")
        credits = course.get("credits", "")
        description = course.get("description", "")
        semester = course.get("semester", "")
        page_number = course.get("page_number", "")

        # For NMIMS data where code is empty, just use name
        if code and code.strip():
            parts = [f"{code}: {name}"]
        else:
            parts = [name]

        if credits:
            parts.append(f"({credits} credits)")
        if semester:
            parts.append(f"[{semester}]")
        if page_number:
            parts.append(f"[Page {page_number}]")
        if description:
            parts.append(f"\n{description}")

        return " ".join(parts)

    def _format_program(self, program) -> str:
        """Format program node as readable text"""
        code = program.get("code", "")
        name = program.get("name", "")
        degree = program.get("degree", "")

        parts = []
        if code:
            parts.append(f"Program: {code}")
        if name:
            parts.append(f"- {name}")
        if degree:
            parts.append(f"({degree})")

        return " ".join(parts)

    def _format_department(self, dept) -> str:
        """Format department node as readable text"""
        code = dept.get("code", "")
        name = dept.get("name", "")

        return f"Department: {code} - {name}"

    def _format_topic(self, topic) -> str:
        """Format topic node as readable text"""
        name = topic.get("name", "")
        description = topic.get("description", "")
        
        parts = [f"Topic: {name}"]
        if description:
            parts.append(f"- {description}")
        
        return " ".join(parts)
    
    def _format_generic_entity(self, entity, entity_type: str) -> str:
        """Format generic entity (Policy, Location, Committee, Scholarship) as readable text"""
        name = entity.get("name", "")
        description = entity.get("description", "")
        
        parts = [f"{entity_type}: {name}"]
        if description:
            parts.append(f"- {description}")
        
        return " ".join(parts)
