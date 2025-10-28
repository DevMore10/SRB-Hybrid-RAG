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

        Args:
            course_code: Course code (e.g., "COMP 6721") or course name (e.g., "Calculus")
            include_prerequisites: Include prerequisite courses
            include_offerings: Include course offerings

        Returns:
            List of graph retrieval results
        """
        with self.driver.session(database=self.database) as session:
            # Updated for Hybrid builder schema
            query = """
            MATCH (c:Course)
            WHERE c.code = $course_code OR toLower(c.name) CONTAINS toLower($course_code)
            OPTIONAL MATCH (c)-[:PREREQUISITE]->(prereq:Course)
            OPTIONAL MATCH (c)-[:BELONGS_TO]->(program:Program)
            OPTIONAL MATCH (program)-[:PART_OF]->(dept:Department)
            OPTIONAL MATCH (c)-[:COVERS_TOPIC]->(topic:Topic)
            OPTIONAL MATCH (c)-[:RELATED_TO]->(related:Course)

            RETURN c,
                   collect(DISTINCT prereq) as prerequisites,
                   collect(DISTINCT program) as programs,
                   collect(DISTINCT dept) as departments,
                   collect(DISTINCT topic) as topics,
                   collect(DISTINCT related) as related_courses
            LIMIT 5
            """

            result = session.run(query, course_code=course_code)
            records = list(result)

            if not records:
                return []

            results = []

            # Process all matching courses (may be multiple)
            for record in records:
                # Main course info
                course = record["c"]
                content = self._format_course(course)
                course_id = course.get('code') or course.get('id') or course.get('name')

                # Add program and department context to main course
                programs = record.get("programs", [])
                depts = record.get("departments", [])
                topics = record.get("topics", [])
                
                context_parts = []
                if programs:
                    prog_names = [p.get("name", "") for p in programs if p]
                    if prog_names:
                        context_parts.append(f"Programs: {', '.join(prog_names)}")
                if depts:
                    dept_names = [d.get("name", "") for d in depts if d]
                    if dept_names:
                        context_parts.append(f"Departments: {', '.join(dept_names)}")
                if topics:
                    topic_names = [t.get("name", "") for t in topics if t]
                    if topic_names:
                        context_parts.append(f"Topics: {', '.join(topic_names[:5])}")  # Limit to 5 topics
                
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
                        "page_number": course.get("page_number")
                    },
                    source="graph"
                ))

                # Prerequisites
                if include_prerequisites and record["prerequisites"]:
                    for prereq in record["prerequisites"]:
                        if prereq:  # Check if not None
                            content = f"Prerequisite: {self._format_course(prereq)}"
                            prereq_id = prereq.get('code') or prereq.get('id') or prereq.get('name')
                            results.append(RetrievalResult(
                                chunk_id=f"graph_prereq_{hash(prereq_id)}",
                                content=content,
                                score=0.9,
                                metadata={
                                    "entity_type": "Prerequisite",
                                    "course_code": prereq.get("code", ""),
                                    "for_course": course.get("code", ""),
                                    "page_number": prereq.get("page_number")
                                },
                                source="graph"
                            ))

                # Related courses (from RELATED_TO relationships)
                if record.get("related_courses"):
                    for related in record["related_courses"]:
                        if related:
                            content = f"Related Course: {self._format_course(related)}"
                            related_id = related.get('code') or related.get('id') or related.get('name')
                            results.append(RetrievalResult(
                                chunk_id=f"graph_related_{hash(related_id)}",
                                content=content,
                                score=0.85,
                                metadata={
                                    "entity_type": "RelatedCourse",
                                    "course_code": related.get("code", ""),
                                    "related_to": course.get("code", "")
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
            OPTIONAL MATCH (c:Course)-[:BELONGS_TO]->(p)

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
            List of matching entities
        """
        if entity_types is None:
            # Updated for Hybrid builder schema (Topic instead of CourseOffering)
            entity_types = ["Course", "Program", "Department", "Topic", "Policy", "Location", "Committee", "Scholarship"]

        results_list = []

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
                    LIMIT 5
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
