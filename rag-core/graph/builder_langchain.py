"""
LangChain-based Knowledge Graph Builder.

Uses LangChain's LLMGraphTransformer with Gemini 2.5 Pro to extract:
- Explicit entities from your structured JSON
- Implicit relationships (e.g., prerequisites, co-requisites)
- Semantic connections across semesters

Combines structured parsing with LLM intelligence.
"""

import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
from loguru import logger

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain_core.documents import Document
from langchain_community.graphs import Neo4jGraph

from config import get_settings
from graph.schema import (
    generate_course_id,
    generate_program_id,
    generate_semester_id,
    generate_department_id,
)
from storage.neo4j_client import Neo4jManager


class LangChainGraphBuilder:
    """
    Hybrid graph builder using LangChain + Gemini 2.5 Pro.
    
    Strategy:
    1. Parse JSON for structured data (courses, programs, semesters)
    2. Use LLMGraphTransformer to extract implicit relationships
    3. Normalize entity names (ML -> Machine Learning)
    4. Create comprehensive Neo4j graph
    """

    def __init__(self, neo4j_manager: Neo4jManager):
        """
        Initialize LangChain graph builder.

        Args:
            neo4j_manager: Neo4j database manager
        """
        self.neo4j = neo4j_manager
        self.settings = get_settings()
        
        # Initialize LangChain components
        self.llm = ChatGoogleGenerativeAI(
            model=self.settings.gemini_model,  # gemini-2.5-pro
            temperature=0,  # Deterministic for entity extraction
            google_api_key=self.settings.gemini_api_key,
        )
        
        # Configure graph transformer with allowed entity types
        self.transformer = LLMGraphTransformer(
            llm=self.llm,
            allowed_nodes=[
                "Course",
                "Program", 
                "Semester",
                "Department",
                "Topic",
                "Skill",
            ],
            allowed_relationships=[
                "BELONGS_TO",
                "OFFERED_IN",
                "HAS_COURSE",
                "PREREQUISITE",
                "CO_REQUISITE",
                "TEACHES",
                "REQUIRES_SKILL",
                "COVERS_TOPIC",
            ],
        )
        
        # Track entities
        self._course_ids: Set[str] = set()
        self._program_ids: Set[str] = set()
        self._semester_ids: Set[str] = set()
        self._department_ids: Set[str] = set()
        
        # Stats
        self.stats = {
            "courses": 0,
            "programs": 0,
            "semesters": 0,
            "departments": 0,
            "tables_processed": 0,
            "llm_relationships_found": 0,
        }

    def normalize_entity_names(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize common abbreviations and synonyms.
        
        Args:
            data: Raw JSON data
            
        Returns:
            Normalized JSON data
        """
        logger.info("🔄 Normalizing entity names...")
        
        replacements = {
            # Common abbreviations
            r'\bML\b': 'Machine Learning',
            r'\bAI\b': 'Artificial Intelligence',
            r'\bDL\b': 'Deep Learning',
            r'\bNLP\b': 'Natural Language Processing',
            r'\bCV\b': 'Computer Vision',
            r'\bDBMS\b': 'Database Management Systems',
            r'\bOS\b': 'Operating Systems',
            r'\bDS\b': 'Data Structures',
            r'\bOOPS\b': 'Object Oriented Programming',
            r'\bCN\b': 'Computer Networks',
        }
        
        # Convert to string, normalize, convert back
        json_str = json.dumps(data)
        
        for pattern, replacement in replacements.items():
            json_str = re.sub(pattern, replacement, json_str, flags=re.IGNORECASE)
        
        normalized_data = json.loads(json_str)
        logger.info("✓ Entity names normalized")
        
        return normalized_data

    def extract_program_info(self, table_text: str) -> Optional[Dict[str, str]]:
        """
        Extract program information from table header.
        
        Args:
            table_text: Table text (usually first row)
            
        Returns:
            Dict with program_type, program_name, batch, department or None
        """
        patterns = [
            r"Course Structure for\s+(B\s*Tech|M\s*Tech|MBA\s*Tech|Diploma)\s+([A-Za-z\s&]+)\s*\(Batch\s+(\d{4}-\d{2,4})\)",
            r"(B\s*Tech|M\s*Tech|MBA\s*Tech|Diploma)\s+([A-Za-z\s&]+)\s*(\d{4}-\d{2,4})",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, table_text, re.IGNORECASE)
            if match:
                return {
                    "program_type": match.group(1).strip(),
                    "program_name": match.group(2).strip(),
                    "batch": match.group(3).strip(),
                    "department": match.group(2).strip(),  # Use program name as department
                }
        
        return None

    def parse_table_to_documents(self, table: Dict[str, Any], page_num: int) -> List[Document]:
        """
        Convert a table into LangChain Documents for LLM processing.
        
        Args:
            table: Table data from JSON (rows structure from LlamaIndex)
            page_num: Page number for reference
            
        Returns:
            List of Document objects
        """
        documents = []
        
        rows = table.get("rows", [])
        if not rows:
            return documents
        
        # First row is usually the header
        header_text = " ".join(str(cell) for cell in rows[0])
        
        # Extract program context
        program_info = self.extract_program_info(header_text)
        
        if not program_info:
            # Skip tables without program info
            return documents
        
        # Create context document for the entire table
        context = f"""
Program: {program_info['program_type']} {program_info['program_name']}
Batch: {program_info['batch']}
Department: {program_info['department']}
Page: {page_num}

Course Structure:
"""
        
        # Parse rows as course entries (skip header row)
        for row_idx, row in enumerate(rows[1:], start=1):
            if not row or len(row) < 3:
                continue
            
            # Enhanced builders expect rows as lists of cell values
            # Typical structure: [Sr. No., Course Code, Course Name, Credits, ...]
            try:
                # Try to extract course information
                if len(row) >= 3:
                    # Skip if first cell doesn't look like a serial number
                    first_cell = str(row[0]).strip()
                    if not first_cell.isdigit():
                        continue
                    
                    course_code = str(row[1]).strip() if len(row) > 1 else ""
                    course_name = str(row[2]).strip() if len(row) > 2 else ""
                    credits = str(row[3]).strip() if len(row) > 3 else ""
                    
                    if course_code and course_name:
                        course_entry = f"""
Course Code: {course_code}
Course Name: {course_name}
Credits: {credits}
Program: {program_info['program_type']} {program_info['program_name']}
Row: {row_idx}
"""
                        context += course_entry
            except (IndexError, TypeError) as e:
                # Skip malformed rows
                continue
        
        # Only create document if we found courses
        if "Course Code:" in context:
            doc = Document(
                page_content=context,
                metadata={
                    "page": page_num,
                    "program": f"{program_info['program_type']} {program_info['program_name']}",
                    "batch": program_info['batch'],
                    "department": program_info['department'],
                }
            )
            
            documents.append(doc)
        
        return documents

    def build_graph(self, json_path: Path) -> Dict[str, int]:
        """
        Build knowledge graph from SRB JSON using LangChain.
        
        Args:
            json_path: Path to SRB.json
            
        Returns:
            Stats dictionary
        """
        logger.info("🚀 Starting LangChain-based graph building...")
        logger.info(f"   Model: {self.settings.gemini_model}")
        logger.info("")
        
        # Load and normalize JSON
        with open(json_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        data = self.normalize_entity_names(raw_data)
        pages = data.get("pages", [])
        
        logger.info(f"Loaded {len(pages)} pages from JSON")
        
        # Create LangChain Neo4j graph interface
        graph = Neo4jGraph(
            url=self.settings.neo4j_uri,
            username=self.settings.neo4j_username,
            password=self.settings.neo4j_password,
            database=self.settings.neo4j_database,
        )
        
        # Process tables in batches
        all_documents = []
        
        logger.info("📄 Converting tables to documents...")
        for page_idx, page in enumerate(pages):
            # Get tables from items array (LlamaIndex structure)
            items = page.get("items", [])
            tables = [item for item in items if item.get("type") == "table"]
            
            for table in tables:
                docs = self.parse_table_to_documents(table, page_idx + 1)
                all_documents.extend(docs)
                
                if docs:
                    self.stats["tables_processed"] += 1
        
        logger.info(f"✓ Created {len(all_documents)} documents from tables")
        
        # Process documents in batches (LLM can be slow)
        batch_size = 5
        total_batches = (len(all_documents) + batch_size - 1) // batch_size
        
        logger.info("")
        logger.info(f"🤖 Processing with Gemini 2.5 Pro ({total_batches} batches)...")
        logger.info("   (This may take a few minutes)")
        logger.info("")
        
        all_graph_docs = []
        
        for i in range(0, len(all_documents), batch_size):
            batch = all_documents[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            
            logger.info(f"   Batch {batch_num}/{total_batches}: Processing {len(batch)} documents...")
            
            try:
                # Transform documents to graph documents
                graph_docs = self.transformer.convert_to_graph_documents(batch)
                all_graph_docs.extend(graph_docs)
                
                # Extract stats
                for doc in graph_docs:
                    self.stats["llm_relationships_found"] += len(doc.relationships)
                
                logger.info(f"      ✓ Extracted {len(graph_docs)} graph documents")
                
            except Exception as e:
                logger.warning(f"      ⚠ Batch {batch_num} failed: {e}")
                continue
        
        logger.info("")
        logger.info(f"✓ Extracted {len(all_graph_docs)} graph documents")
        logger.info(f"✓ Found {self.stats['llm_relationships_found']} LLM-discovered relationships")
        logger.info("")
        
        # Add to Neo4j
        logger.info("💾 Writing to Neo4j...")
        
        if all_graph_docs:
            graph.add_graph_documents(all_graph_docs)
            logger.info("✓ Graph documents added to Neo4j")
        
        # Count entities created
        self._count_entities()
        
        logger.info("")
        logger.info("✅ LangChain graph building complete!")
        
        return self.stats

    def _count_entities(self):
        """Count entities in Neo4j to update stats."""
        try:
            with self.neo4j._driver.session(database=self.neo4j.database) as session:
                # Count courses
                result = session.run("MATCH (c:Course) RETURN count(c) as count")
                self.stats["courses"] = result.single()["count"]
                
                # Count programs
                result = session.run("MATCH (p:Program) RETURN count(p) as count")
                self.stats["programs"] = result.single()["count"]
                
                # Count semesters
                result = session.run("MATCH (s:Semester) RETURN count(s) as count")
                self.stats["semesters"] = result.single()["count"]
                
                # Count departments
                result = session.run("MATCH (d:Department) RETURN count(d) as count")
                self.stats["departments"] = result.single()["count"]
            
        except Exception as e:
            logger.warning(f"Could not count entities: {e}")


# Alias for compatibility
GraphBuilder = LangChainGraphBuilder
