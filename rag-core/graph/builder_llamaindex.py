"""
LlamaIndex-based Knowledge Graph Builder.

Uses LlamaIndex's KnowledgeGraphIndex for fully automatic:
- Entity extraction from text
- Relationship detection
- Graph construction

This is the most automated approach - LlamaIndex handles everything.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Set
from loguru import logger

from llama_index.core import Document
from llama_index.core import KnowledgeGraphIndex
from llama_index.core import Settings
from llama_index.graph_stores.neo4j import Neo4jGraphStore
from llama_index.llms.gemini import Gemini

from config import get_settings
from storage.neo4j_client import Neo4jManager


class LlamaIndexGraphBuilder:
    """
    Fully automated graph builder using LlamaIndex KnowledgeGraphIndex.
    
    Strategy:
    1. Load SRB.json data
    2. Convert tables to Documents
    3. Let LlamaIndex automatically extract entities and relationships
    4. Write directly to Neo4j
    
    Pros:
    - Fully automatic entity/relationship extraction
    - Semantic understanding of content
    - Minimal manual parsing
    
    Cons:
    - Slower (more LLM calls)
    - Less control over schema
    - Higher API costs
    """

    def __init__(self, neo4j_manager: Neo4jManager):
        """
        Initialize LlamaIndex graph builder.

        Args:
            neo4j_manager: Neo4j database manager
        """
        self.neo4j = neo4j_manager
        self.settings = get_settings()
        
        # Configure LlamaIndex with Gemini 2.5 Pro
        # LlamaIndex requires model names to start with "models/"
        model_name = self.settings.gemini_model
        if not model_name.startswith("models/"):
            model_name = f"models/{model_name}"
        
        Settings.llm = Gemini(
            model_name=model_name,
            api_key=self.settings.gemini_api_key,
            temperature=0,  # Deterministic for entity extraction
        )
        
        # Note: LlamaIndex will use OpenAI embeddings by default
        # Make sure OPENAI_API_KEY environment variable is set
        
        # Track stats
        self.stats = {
            "courses": 0,
            "programs": 0,
            "semesters": 0,
            "departments": 0,
            "tables_processed": 0,
            "documents_created": 0,
        }
        
        self._processed_programs: Set[str] = set()

    def extract_program_info(self, table_text: str) -> Dict[str, str]:
        """Extract program information from table header."""
        import re
        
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
                }
        
        return None

    def table_to_documents(self, table: Dict[str, Any], page_num: int) -> List[Document]:
        """
        Convert table to LlamaIndex Documents.
        
        Args:
            table: Table from SRB.json
            page_num: Page number
            
        Returns:
            List of Document objects
        """
        documents = []
        
        rows = table.get("rows", [])
        if not rows or len(rows) < 2:
            return documents
        
        # Extract program info from first row
        header_text = " ".join(str(cell) for cell in rows[0])
        program_info = self.extract_program_info(header_text)
        
        if not program_info:
            return documents
        
        # Build structured text content
        content_parts = []
        content_parts.append(f"Program: {program_info['program_type']} {program_info['program_name']}")
        content_parts.append(f"Batch: {program_info['batch']}")
        content_parts.append(f"Page: {page_num}")
        content_parts.append("\nCourses:")
        
        # Parse course rows
        courses_found = 0
        for row_idx, row in enumerate(rows[1:], start=1):
            if not row or len(row) < 3:
                continue
            
            try:
                first_cell = str(row[0]).strip()
                if not first_cell.isdigit():
                    continue
                
                course_code = str(row[1]).strip() if len(row) > 1 else ""
                course_name = str(row[2]).strip() if len(row) > 2 else ""
                credits = str(row[3]).strip() if len(row) > 3 else "0"
                
                if course_code and course_name:
                    content_parts.append(
                        f"- {course_code}: {course_name} ({credits} credits)"
                    )
                    courses_found += 1
                    
            except (IndexError, TypeError):
                continue
        
        # Only create document if we found courses
        if courses_found > 0:
            doc = Document(
                text="\n".join(content_parts),
                metadata={
                    "page": page_num,
                    "program": f"{program_info['program_type']} {program_info['program_name']}",
                    "batch": program_info['batch'],
                    "source": "SRB",
                }
            )
            documents.append(doc)
            
            # Track unique program
            program_key = f"{program_info['program_type']}_{program_info['program_name']}"
            self._processed_programs.add(program_key)
        
        return documents

    def build_graph(self, json_path: Path) -> Dict[str, int]:
        """
        Build knowledge graph using LlamaIndex KnowledgeGraphIndex.
        
        Args:
            json_path: Path to SRB.json
            
        Returns:
            Stats dictionary
        """
        logger.info("🦙 Starting LlamaIndex-based graph building...")
        logger.info(f"   Model: {self.settings.gemini_model}")
        logger.info("")
        
        # Load JSON
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        pages = data.get("pages", [])
        logger.info(f"Loaded {len(pages)} pages from JSON")
        
        # Create Neo4j graph store
        logger.info("Connecting to Neo4j...")
        graph_store = Neo4jGraphStore(
            username=self.settings.neo4j_username,
            password=self.settings.neo4j_password,
            url=self.settings.neo4j_uri,
            database=self.settings.neo4j_database,
        )
        logger.info("✓ Connected to Neo4j")
        
        # Convert tables to documents
        logger.info("")
        logger.info("📄 Converting tables to LlamaIndex documents...")
        
        all_documents = []
        
        for page_idx, page in enumerate(pages):
            items = page.get("items", [])
            tables = [item for item in items if item.get("type") == "table"]
            
            for table in tables:
                docs = self.table_to_documents(table, page_idx + 1)
                all_documents.extend(docs)
                
                if docs:
                    self.stats["tables_processed"] += 1
        
        self.stats["documents_created"] = len(all_documents)
        logger.info(f"✓ Created {len(all_documents)} documents from {self.stats['tables_processed']} tables")
        
        if not all_documents:
            logger.warning("⚠ No documents created - check table structure")
            return self.stats
        
        # Build knowledge graph with LlamaIndex
        logger.info("")
        logger.info("🤖 Building knowledge graph with LlamaIndex...")
        logger.info(f"   Processing {len(all_documents)} documents with Gemini 2.5 Pro")
        logger.info("   (This will take several minutes - LlamaIndex extracts entities automatically)")
        logger.info("")
        
        try:
            # Create KnowledgeGraphIndex
            kg_index = KnowledgeGraphIndex.from_documents(
                all_documents,
                storage_context=None,  # Uses default in-memory
                graph_store=graph_store,
                max_triplets_per_chunk=10,  # How many relationships per document
                include_embeddings=False,  # We'll add embeddings later if needed
                show_progress=True,
            )
            
            logger.info("")
            logger.info("✓ Knowledge graph built successfully!")
            
        except Exception as e:
            logger.error(f"Failed to build knowledge graph: {e}")
            raise
        
        # Count entities created
        logger.info("")
        logger.info("📊 Counting entities in Neo4j...")
        self._count_entities()
        
        logger.info("")
        logger.info("✅ LlamaIndex graph building complete!")
        
        return self.stats

    def _count_entities(self):
        """Count entities in Neo4j to update stats."""
        try:
            with self.neo4j._driver.session(database=self.neo4j.database) as session:
                # Count all node types
                result = session.run("""
                    MATCH (n)
                    RETURN labels(n)[0] as label, count(n) as count
                """)
                
                for record in result:
                    label = record["label"]
                    count = record["count"]
                    
                    # Map to our expected stats
                    label_lower = label.lower() if label else ""
                    if "course" in label_lower:
                        self.stats["courses"] = count
                    elif "program" in label_lower:
                        self.stats["programs"] = count
                    elif "semester" in label_lower:
                        self.stats["semesters"] = count
                    elif "department" in label_lower:
                        self.stats["departments"] = count
                
                # Estimate programs if not found in graph
                if self.stats["programs"] == 0:
                    self.stats["programs"] = len(self._processed_programs)
            
        except Exception as e:
            logger.warning(f"Could not count entities: {e}")
            # Use processed counts as fallback
            self.stats["programs"] = len(self._processed_programs)


# Alias for compatibility
GraphBuilder = LlamaIndexGraphBuilder
