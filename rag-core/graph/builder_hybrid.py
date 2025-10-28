"""
Hybrid Graph Builder - Best of Both Worlds.

Combines:
1. Your existing Enhanced builder's proven table parsing
2. LangChain's semantic relationship extraction

Strategy:
- Use Enhanced builder to extract courses, programs, semesters (fast, accurate)
- Use LangChain to discover implicit relationships (prerequisites, topics, skills)
- Merge both into comprehensive knowledge graph
"""

import json
from pathlib import Path
from typing import Dict, Any, List
from loguru import logger

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain_core.documents import Document
from langchain_community.graphs import Neo4jGraph

from config import get_settings
from graph.builder_enhanced import EnhancedGraphBuilder
from storage.neo4j_client import Neo4jManager


class HybridGraphBuilder:
    """
    Hybrid approach: Enhanced parsing + LLM semantic extraction.
    
    Phase 1: Use EnhancedGraphBuilder to create structured nodes
    Phase 2: Use LLM to discover additional semantic relationships
    
    Best of both worlds:
    - Fast, accurate structured parsing
    - Rich semantic understanding
    - Controlled schema
    """

    def __init__(self, neo4j_manager: Neo4jManager):
        """
        Initialize hybrid graph builder.

        Args:
            neo4j_manager: Neo4j database manager
        """
        self.neo4j = neo4j_manager
        self.settings = get_settings()
        
        # Initialize enhanced builder for structured extraction
        self.enhanced_builder = EnhancedGraphBuilder(neo4j_manager)
        
        # Initialize LLM for semantic extraction
        self.llm = ChatGoogleGenerativeAI(
            model=self.settings.gemini_model,  # gemini-2.5-pro
            temperature=0,
            google_api_key=self.settings.gemini_api_key,
        )
        
        # Configure transformer for relationship discovery only
        self.transformer = LLMGraphTransformer(
            llm=self.llm,
            allowed_relationships=[
                "PREREQUISITE",
                "CO_REQUISITE",
                "COVERS_TOPIC",
                "REQUIRES_SKILL",
                "RELATED_TO",
            ],
        )
        
        self.stats = {}

    def create_semantic_documents(self, json_path: Path) -> List[Document]:
        """
        Create documents for semantic relationship extraction.
        
        Uses the courses already extracted by EnhancedBuilder to create
        rich context documents for LLM analysis.
        
        Args:
            json_path: Path to SRB.json
            
        Returns:
            List of Documents for semantic analysis
        """
        documents = []
        
        # Group courses by program for context
        courses_by_program = {}
        for course in self.enhanced_builder.courses:
            program_id = course.program_id
            if program_id not in courses_by_program:
                courses_by_program[program_id] = []
            courses_by_program[program_id].append(course)
        
        # Create rich context documents
        for program_id, courses in courses_by_program.items():
            # Find program details
            program = next(
                (p for p in self.enhanced_builder.programs if p.id == program_id),
                None
            )
            
            if not program:
                continue
            
            # Build document with course information
            content_parts = [
                f"Program: {program.type} {program.name}",
                f"Department: {program.department}",
                f"Batch: {program.batch}",
                "\nCourse List:"
            ]
            
            # Group by semester
            courses_by_sem = {}
            for course in courses:
                sem = course.semester
                if sem not in courses_by_sem:
                    courses_by_sem[sem] = []
                courses_by_sem[sem].append(course)
            
            # Add courses with context
            for semester, sem_courses in sorted(courses_by_sem.items()):
                content_parts.append(f"\n{semester}:")
                for course in sem_courses:
                    content_parts.append(
                        f"  - {course.name} ({course.credits} credits)"
                    )
            
            doc = Document(
                page_content="\n".join(content_parts),
                metadata={
                    "program": program.name,
                    "program_type": program.type,
                    "department": program.department,
                }
            )
            documents.append(doc)
        
        return documents

    def build_graph(self, json_path: Path) -> Dict[str, int]:
        """
        Build hybrid knowledge graph.
        
        Args:
            json_path: Path to SRB.json
            
        Returns:
            Stats dictionary
        """
        logger.info("🔀 Starting Hybrid Graph Building...")
        logger.info("")
        
        # PHASE 1: Structured extraction with EnhancedGraphBuilder
        logger.info("📊 Phase 1: Structured entity extraction (Enhanced Builder)")
        logger.info("   Fast, accurate parsing of courses, programs, semesters...")
        logger.info("")
        
        structured_stats = self.enhanced_builder.build_graph(json_path)
        
        logger.info("")
        logger.info(f"✓ Phase 1 Complete:")
        logger.info(f"   • Courses: {structured_stats['courses']}")
        logger.info(f"   • Programs: {structured_stats['programs']}")
        logger.info(f"   • Semesters: {structured_stats['semesters']}")
        logger.info(f"   • Departments: {structured_stats['departments']}")
        
        # PHASE 2: Semantic relationship extraction
        logger.info("")
        logger.info("🤖 Phase 2: Semantic relationship discovery (LLM)")
        logger.info(f"   Model: {self.settings.gemini_model}")
        logger.info("   Discovering implicit relationships...")
        logger.info("")
        
        # Create rich documents for semantic analysis
        logger.info("   Creating context documents...")
        semantic_docs = self.create_semantic_documents(json_path)
        logger.info(f"   ✓ Created {len(semantic_docs)} context documents")
        
        if semantic_docs:
            # Connect to Neo4j with LangChain
            graph = Neo4jGraph(
                url=self.settings.neo4j_uri,
                username=self.settings.neo4j_username,
                password=self.settings.neo4j_password,
                database=self.settings.neo4j_database,
            )
            
            # Extract semantic relationships
            logger.info("")
            logger.info("   Processing with Gemini 2.5 Pro...")
            logger.info("   (This may take a few minutes)")
            logger.info("")
            
            try:
                # Process in small batches
                batch_size = 3
                semantic_relationships = 0
                
                for i in range(0, len(semantic_docs), batch_size):
                    batch = semantic_docs[i:i+batch_size]
                    batch_num = (i // batch_size) + 1
                    total_batches = (len(semantic_docs) + batch_size - 1) // batch_size
                    
                    logger.info(f"   Batch {batch_num}/{total_batches}: Processing {len(batch)} documents...")
                    
                    try:
                        graph_docs = self.transformer.convert_to_graph_documents(batch)
                        
                        # Add to graph
                        if graph_docs:
                            graph.add_graph_documents(graph_docs)
                            
                            # Count relationships
                            for doc in graph_docs:
                                semantic_relationships += len(doc.relationships)
                            
                            logger.info(f"      ✓ Found {len(graph_docs)} graph documents")
                    except Exception as e:
                        logger.warning(f"      ⚠ Batch {batch_num} failed: {e}")
                        continue
                
                logger.info("")
                logger.info(f"✓ Phase 2 Complete:")
                logger.info(f"   • Semantic relationships discovered: {semantic_relationships}")
                
            except Exception as e:
                logger.warning(f"Semantic extraction failed: {e}")
                logger.info("Continuing with structured data only...")
        
        # Combine stats
        self.stats = {
            **structured_stats,
            "semantic_relationships": semantic_relationships if semantic_docs else 0,
        }
        
        logger.info("")
        logger.info("✅ Hybrid graph building complete!")
        logger.info("")
        logger.info("📊 Final Summary:")
        logger.info(f"   • Nodes: {structured_stats['courses'] + structured_stats['programs'] + structured_stats['semesters'] + structured_stats['departments']}")
        logger.info(f"   • Structured relationships: ~{structured_stats['courses'] * 3}")
        logger.info(f"   • Semantic relationships: {self.stats.get('semantic_relationships', 0)}")
        
        return self.stats


# Alias for compatibility
GraphBuilder = HybridGraphBuilder
