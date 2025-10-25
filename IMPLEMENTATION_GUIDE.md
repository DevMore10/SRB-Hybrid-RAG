# Implementation Guide - Knowledge Graph RAG System

**Project:** NMIMS SRB Knowledge Graph Enhanced RAG  
**Architecture:** Hybrid Retrieval (Vector Search + Graph Traversal)  
**Last Updated:** 2025-10-24

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Data Flow](#data-flow)
3. [Module Specifications](#module-specifications)
4. [API Specifications](#api-specifications)
5. [Database Schemas](#database-schemas)
6. [Testing Strategy](#testing-strategy)
7. [Deployment Guide](#deployment-guide)

---

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER QUERY                               │
│                   "Prerequisites for ML?"                         │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                  LANGGRAPH ORCHESTRATION                         │
│  ┌──────────┐  ┌──────────┐  ┌────────────┐  ┌──────────┐     │
│  │ Classify │→ │  Embed   │→ │   Hybrid   │→ │ Generate │     │
│  │  Query   │  │  Query   │  │  Retrieve  │  │ Response │     │
│  └──────────┘  └──────────┘  └────────────┘  └──────────┘     │
└──────────────────────────┬──────────────────────────────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
┌────────▼───────┐  ┌──────▼──────┐  ┌──────▼──────┐
│  Query Router  │  │   Voyage    │  │   Entity    │
│  (Gemini       │  │  Embedding  │  │  Extractor  │
│   Flash)       │  │             │  │  (Gemini)   │
└────────┬───────┘  └──────┬──────┘  └──────┬──────┘
         │                 │                 │
         │          ┌──────▼──────┐         │
         │          │   Qdrant    │         │
         │          │  (Vectors)  │         │
         │          └──────┬──────┘         │
         │                 │                 │
         └─────────────────┼─────────────────┘
                           │
                    ┌──────▼──────┐
                    │   Hybrid    │
                    │  Retriever  │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
       ┌──────▼──────┐  ┌─▼─────┐  ┌──▼──────┐
       │   Vector    │  │ Graph │  │ Merge & │
       │   Results   │  │Results│  │ Rerank  │
       └─────────────┘  └───────┘  └────┬────┘
                                         │
                                  ┌──────▼──────┐
                                  │   Jina      │
                                  │  Reranker   │
                                  └──────┬──────┘
                                         │
                                  ┌──────▼──────┐
                                  │  Context    │
                                  │  Builder    │
                                  └──────┬──────┘
                                         │
                                  ┌──────▼──────┐
                                  │  Gemini     │
                                  │  2.5 Pro    │
                                  └──────┬──────┘
                                         │
                                  ┌──────▼──────┐
                                  │   ANSWER    │
                                  │ with sources│
                                  └─────────────┘
```

---

## Data Flow

### 1. Ingestion Pipeline

```
SRB.pdf → LlamaIndex Cloud → SRB.json (4MB)
                                │
                    ┌───────────▼───────────┐
                    │  LlamaIndexParser     │
                    │  Extract pages,       │
                    │  tables, text         │
                    └───────────┬───────────┘
                                │
                    ┌───────────▼───────────┐
                    │   SmartChunker        │
                    │   - Tables: 180       │
                    │   - Text: 450         │
                    └───────────┬───────────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
    ┌─────────▼─────────┐  ┌────▼───────────┐  ┌▼──────────────┐
    │ Voyage Embedder   │  │  Graph Builder │  │ Metadata      │
    │ 1024-dim vectors  │  │  Extract       │  │ Enrichment    │
    └─────────┬─────────┘  │  entities &    │  └───────────────┘
              │            │  relationships │
              │            └────┬───────────┘
              │                 │
    ┌─────────▼─────────┐  ┌────▼───────────┐
    │   Qdrant Cloud    │  │   Neo4j Aura   │
    │   2 Collections   │  │   488 nodes    │
    │   630 vectors     │  │   1105 edges   │
    └───────────────────┘  └────────────────┘
```

### 2. Query Pipeline

```
User Query: "What are prerequisites for Machine Learning?"
    │
    ▼
┌─────────────────────────┐
│ 1. Query Classification │ → query_type: "PREREQUISITE"
│    (QueryRouter)        │
└───────────┬─────────────┘
            │
    ┌───────▼────────┬──────────┐
    │                │          │
    ▼                ▼          ▼
┌────────┐   ┌───────────┐  ┌────────────┐
│ 2a.    │   │ 2b. Entity│  │ 2c. Embed  │
│ Skip   │   │ Extract   │  │ Query      │
│ vector │   │ (Gemini)  │  │ (Voyage)   │
│ search │   └─────┬─────┘  └─────┬──────┘
│ (graph │         │              │
│  only) │         ▼              ▼
└────────┘   ┌──────────┐   ┌──────────┐
             │ Entities:│   │  Vector  │
             │ ["ML"]   │   │ [1024d]  │
             └────┬─────┘   └────┬─────┘
                  │              │
                  ▼              ▼
            ┌─────────────────────────┐
            │ 3. Hybrid Retrieval     │
            │    - Graph: Query Neo4j │
            │      for prerequisites  │
            │    - Vector: (skipped)  │
            └───────────┬─────────────┘
                        │
                        ▼
            ┌─────────────────────────┐
            │ 4. Merge & Rerank       │
            │    (Jina Reranker v2)   │
            └───────────┬─────────────┘
                        │
                        ▼
            ┌─────────────────────────┐
            │ 5. Build Context        │
            │    Format graph results │
            │    Add citations        │
            └───────────┬─────────────┘
                        │
                        ▼
            ┌─────────────────────────┐
            │ 6. Generate Answer      │
            │    (Gemini 2.5 Pro)     │
            └───────────┬─────────────┘
                        │
                        ▼
            "Machine Learning has the following prerequisites:
             - Linear Algebra (Semester 2, 4 credits) [Graph]
             - Probability and Statistics (Semester 3, 3 credits) [Graph]
             These courses must be completed before enrolling in Machine Learning."
```

---

## Module Specifications

### Module 1: LlamaIndex Parser

**File:** `rag-core/ingestion/llamaindex_parser.py`

**Purpose:** Parse LlamaIndex Cloud JSON output to extract tables and text

**Key Classes:**

```python
@dataclass
class TableBlock:
    """Represents a table extracted from PDF"""
    page_number: int
    markdown: str                    # Table in markdown format
    rows: List[List[str]]           # 2D array of cell values
    headers: List[str]              # Column headers
    bbox: Optional[Dict[str, float]] # Bounding box {x0, y0, x1, y1}
    raw_text: str                   # Original text

@dataclass
class TextBlock:
    """Represents a text block from PDF"""
    page_number: int
    content: str
    block_type: str                 # "text" | "heading" | "list"
    font_size: Optional[float]
    
@dataclass
class PageContent:
    """Complete page content"""
    page_number: int
    tables: List[TableBlock]
    text_blocks: List[TextBlock]
    raw_markdown: str

class LlamaIndexParser:
    """Parse LlamaIndex JSON output"""
    
    def __init__(self, json_path: str):
        """Load JSON file"""
        
    def parse(self) -> List[PageContent]:
        """
        Parse all pages from JSON
        
        Returns:
            List of PageContent objects, one per page
        """
        
    def extract_tables(self, page_data: Dict) -> List[TableBlock]:
        """Extract table blocks from page data"""
        
    def extract_text(self, page_data: Dict) -> List[TextBlock]:
        """Extract text blocks from page data"""
```

**Implementation Notes:**

```python
# LlamaIndex JSON structure:
{
  "pages": [
    {
      "page": 76,
      "text": "...",
      "markdown": "...",
      "tables": [
        {
          "markdown": "| Sr. No | Course Name | Credits |\n...",
          "rows": [["1", "Calculus", "4"], ...],
          "bbox": {"x0": 50, "y0": 100, "x1": 500, "y1": 400}
        }
      ]
    }
  ]
}

# Key extraction logic:
1. Iterate through pages
2. For each page:
   a. Extract tables if present
   b. Extract text blocks
   c. Preserve page numbers
3. Return structured PageContent objects
```

**Example Usage:**

```python
parser = LlamaIndexParser("data/processed/SRB.json")
pages = parser.parse()

print(f"Total pages: {len(pages)}")
print(f"Pages with tables: {sum(1 for p in pages if p.tables)}")
print(f"Total tables: {sum(len(p.tables) for p in pages)}")

# Output:
# Total pages: 121
# Pages with tables: 72
# Total tables: 180
```

**Unit Tests:**

```python
def test_parse_loads_all_pages():
    parser = LlamaIndexParser("test_data/sample.json")
    pages = parser.parse()
    assert len(pages) == 121
    
def test_extract_tables_preserves_structure():
    parser = LlamaIndexParser("test_data/sample.json")
    pages = parser.parse()
    page_with_table = next(p for p in pages if p.tables)
    table = page_with_table.tables[0]
    assert table.markdown is not None
    assert len(table.rows) > 0
    assert len(table.headers) > 0
```

---

### Module 2: Smart Chunker

**File:** `rag-core/ingestion/chunker.py`

**Purpose:** Intelligently chunk parsed content for embedding

**Key Classes:**

```python
@dataclass
class TableChunk:
    """Chunk representing a course table"""
    type: str = "course_table"
    content: str                    # Markdown representation
    
    # Metadata extracted from table
    program: str                    # "B Tech Information Technology"
    program_type: str               # "B Tech"
    batch: str                      # "2024-28"
    year: str                       # "First Year"
    academic_year: str              # "2024-25"
    semester: str                   # "Semester I"
    total_credits: int
    course_count: int
    has_electives: bool
    
    # Source info
    page_number: int
    courses: List[Dict]             # Structured course data
    
@dataclass
class TextChunk:
    """Chunk representing text content"""
    type: str = "text"
    content: str
    
    # Classification
    chunk_type: str                 # "policy" | "guideline" | "procedure" | "general"
    section: str                    # "Attendance Rules"
    
    # Source info
    page_number: int
    parent_id: str
    has_table_reference: bool
    
class SmartChunker:
    """Intelligent content chunking"""
    
    def __init__(
        self,
        text_chunk_size: int = 800,
        text_chunk_overlap: int = 150
    ):
        self.text_chunk_size = text_chunk_size
        self.text_chunk_overlap = text_chunk_overlap
        
    def chunk_document(
        self,
        pages: List[PageContent]
    ) -> Tuple[List[TableChunk], List[TextChunk]]:
        """
        Chunk entire document
        
        Returns:
            (table_chunks, text_chunks)
        """
        
    def chunk_table(
        self,
        table: TableBlock,
        page: PageContent
    ) -> TableChunk:
        """
        Process single table into chunk
        Extracts metadata from markdown
        """
        
    def chunk_text(
        self,
        text_blocks: List[TextBlock],
        page_number: int
    ) -> List[TextChunk]:
        """
        Chunk text using RecursiveCharacterTextSplitter
        Add contextual headers
        """
```

**Table Metadata Extraction:**

```python
def extract_table_metadata(markdown: str) -> Dict:
    """
    Extract structured metadata from table markdown
    
    Example input:
    ```
    Course Structure for B Tech Information Technology (Batch 2024-28)
    Year of the Programme : First Year (Academic Year 2024-25)
    Semester I
    ...
    ```
    
    Returns:
    {
        "program": "B Tech Information Technology",
        "program_type": "B Tech",
        "batch": "2024-28",
        "year": "First Year",
        "academic_year": "2024-25",
        "semester": "Semester I"
    }
    """
    patterns = {
        "program": r"Course Structure for (.+?) \(Batch",
        "batch": r"\(Batch (\d{4}-\d{2,4})\)",
        "year": r"Year of the Programme.*?(\w+ Year)",
        "academic_year": r"Academic Year (\d{4}-\d{2,4})",
        "semester": r"(Semester [IVX]+)"
    }
    
    metadata = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, markdown)
        if match:
            metadata[key] = match.group(1)
            
    return metadata
```

**Text Classification:**

```python
def classify_text_chunk(content: str) -> str:
    """
    Classify text chunk type
    
    Returns: "policy" | "guideline" | "procedure" | "general"
    """
    keywords = {
        "policy": ["policy", "rule", "must", "shall", "mandatory"],
        "guideline": ["guideline", "should", "recommended", "advised"],
        "procedure": ["procedure", "steps", "process", "apply", "submit"],
    }
    
    content_lower = content.lower()
    scores = {chunk_type: 0 for chunk_type in keywords}
    
    for chunk_type, kw_list in keywords.items():
        for keyword in kw_list:
            if keyword in content_lower:
                scores[chunk_type] += 1
                
    max_type = max(scores, key=scores.get)
    return max_type if scores[max_type] > 0 else "general"
```

**Example Usage:**

```python
chunker = SmartChunker(
    text_chunk_size=800,
    text_chunk_overlap=150
)

table_chunks, text_chunks = chunker.chunk_document(pages)

print(f"Table chunks: {len(table_chunks)}")
print(f"Text chunks: {len(text_chunks)}")

# Sample table chunk
table_chunk = table_chunks[0]
print(f"Program: {table_chunk.program}")
print(f"Semester: {table_chunk.semester}")
print(f"Credits: {table_chunk.total_credits}")
print(f"Courses: {table_chunk.course_count}")

# Output:
# Table chunks: 180
# Text chunks: 450
# Program: B Tech Information Technology
# Semester: Semester I
# Credits: 19
# Courses: 9
```

---

### Module 3: Graph Schema

**File:** `rag-core/graph/schema.py`

**Purpose:** Define knowledge graph node and relationship types

**Node Definitions:**

```python
from typing import Optional, List
from pydantic import BaseModel, Field

class CourseNode(BaseModel):
    """Represents a course in the knowledge graph"""
    id: str = Field(..., description="Unique course identifier")
    name: str = Field(..., description="Course name")
    credits: int = Field(..., ge=0, le=10)
    code: Optional[str] = Field(None, description="Course code (if available)")
    semester: str = Field(..., description="Semester (I-VIII)")
    is_elective: bool = Field(default=False)
    description: Optional[str] = None
    
    def to_cypher_create(self) -> str:
        """Generate Cypher CREATE statement"""
        return f"""
        CREATE (c:Course {{
            id: '{self.id}',
            name: '{self.name}',
            credits: {self.credits},
            semester: '{self.semester}',
            is_elective: {str(self.is_elective).lower()}
        }})
        """

class ProgramNode(BaseModel):
    """Represents an academic program"""
    id: str
    name: str
    type: str  # "B Tech" | "MBA Tech" | "M Tech" | "Diploma"
    batch: str  # "2024-28"
    department: str
    duration_years: int
    total_credits: int
    
class SemesterNode(BaseModel):
    """Represents a semester"""
    id: str
    name: str  # "Semester I"
    year_of_program: str  # "First Year"
    academic_year: Optional[str]  # "2024-25"
    
class DepartmentNode(BaseModel):
    """Represents a department"""
    id: str
    name: str
    school: str  # "MPSTME"
    
class ElectiveCategory(BaseModel):
    """Represents an elective category"""
    id: str
    name: str  # "Department Elective I"
    category_type: str  # "department" | "open"
```

**Relationship Definitions:**

```python
class Relationship(BaseModel):
    """Base relationship class"""
    type: str
    from_node: str  # Node ID
    to_node: str    # Node ID
    properties: Optional[Dict] = None
    
    def to_cypher_create(self) -> str:
        """Generate Cypher MATCH + CREATE for relationship"""
        props = ""
        if self.properties:
            props = ", ".join([f"{k}: '{v}'" for k, v in self.properties.items()])
            props = f" {{{props}}}"
            
        return f"""
        MATCH (a {{id: '{self.from_node}'}})
        MATCH (b {{id: '{self.to_node}'}})
        CREATE (a)-[:{self.type}{props}]->(b)
        """

# Specific relationship types
class PartOfRelationship(Relationship):
    """(Course)-[:PART_OF]->(Program)"""
    type: str = "PART_OF"
    
class InSemesterRelationship(Relationship):
    """(Course)-[:IN_SEMESTER]->(Semester)"""
    type: str = "IN_SEMESTER"
    
class PrerequisiteRelationship(Relationship):
    """(Course)-[:PREREQUISITE]->(Course)"""
    type: str = "PREREQUISITE"
    required: bool = True  # vs optional prerequisite
    
class IsElectiveForRelationship(Relationship):
    """(Course)-[:IS_ELECTIVE_FOR]->(Program)"""
    type: str = "IS_ELECTIVE_FOR"
    category: str  # "Department Elective I"
    
class OfferedByRelationship(Relationship):
    """(Course)-[:OFFERED_BY]->(Department)"""
    type: str = "OFFERED_BY"
```

**Cypher Query Templates:**

```python
class CypherQueries:
    """Common Cypher query templates"""
    
    @staticmethod
    def get_prerequisites(course_name: str) -> str:
        return f"""
        MATCH (c:Course {{name: '{course_name}'}})<-[:PREREQUISITE]-(prereq:Course)
        RETURN prereq.name as course_name, 
               prereq.semester as semester,
               prereq.credits as credits
        ORDER BY prereq.semester
        """
    
    @staticmethod
    def get_dependent_courses(course_name: str) -> str:
        return f"""
        MATCH (c:Course {{name: '{course_name}'}})-[:PREREQUISITE]->(dependent:Course)
        RETURN dependent.name as course_name,
               dependent.semester as semester
        """
    
    @staticmethod
    def get_program_electives(program_name: str) -> str:
        return f"""
        MATCH (c:Course)-[r:IS_ELECTIVE_FOR]->(p:Program {{name: '{program_name}'}})
        RETURN c.name as course_name,
               c.semester as semester,
               c.credits as credits,
               r.category as elective_category
        ORDER BY c.semester, r.category
        """
    
    @staticmethod
    def get_semester_courses(program_name: str, semester: str) -> str:
        return f"""
        MATCH (c:Course)-[:PART_OF]->(p:Program {{name: '{program_name}'}})
        MATCH (c)-[:IN_SEMESTER]->(s:Semester {{name: '{semester}'}})
        RETURN c.name as course_name,
               c.credits as credits,
               c.is_elective as is_elective
        ORDER BY c.name
        """
    
    @staticmethod
    def get_course_dependencies_multi_hop(course_name: str, max_hops: int = 3) -> str:
        return f"""
        MATCH path = (c:Course {{name: '{course_name}'}})<-[:PREREQUISITE*1..{max_hops}]-(prereq:Course)
        RETURN [node in nodes(path) | node.name] as course_path,
               length(path) as depth
        ORDER BY depth
        """
```

---

### Module 4: Graph Builder

**File:** `rag-core/graph/builder.py`

**Purpose:** Build knowledge graph from parsed table chunks

**Key Classes:**

```python
class GraphBuilder:
    """Build Neo4j knowledge graph from table data"""
    
    def __init__(self, neo4j_client: Neo4jManager):
        self.neo4j = neo4j_client
        self.nodes_created = {
            "Course": [],
            "Program": [],
            "Semester": [],
            "Department": []
        }
        self.relationships_created = []
        
    def build_graph(self, table_chunks: List[TableChunk]) -> Dict:
        """
        Build complete graph from table chunks
        
        Steps:
        1. Extract unique entities (courses, programs, semesters, departments)
        2. Create nodes in Neo4j
        3. Establish relationships
        4. Verify graph integrity
        
        Returns:
            Statistics dict with counts
        """
        # Step 1: Extract entities
        courses = self.extract_courses(table_chunks)
        programs = self.extract_programs(table_chunks)
        semesters = self.extract_semesters(table_chunks)
        departments = self.extract_departments(table_chunks)
        
        # Step 2: Create nodes
        self.create_course_nodes(courses)
        self.create_program_nodes(programs)
        self.create_semester_nodes(semesters)
        self.create_department_nodes(departments)
        
        # Step 3: Create relationships
        self.create_part_of_relationships(table_chunks)
        self.create_in_semester_relationships(table_chunks)
        self.create_prerequisite_relationships(table_chunks)
        self.create_elective_relationships(table_chunks)
        self.create_offered_by_relationships(table_chunks)
        
        # Step 4: Return stats
        return {
            "nodes": {k: len(v) for k, v in self.nodes_created.items()},
            "relationships": len(self.relationships_created)
        }
    
    def extract_courses(self, table_chunks: List[TableChunk]) -> List[CourseNode]:
        """Extract unique courses from all tables"""
        courses_dict = {}
        
        for chunk in table_chunks:
            for course_data in chunk.courses:
                course_id = self.generate_course_id(
                    course_data["name"],
                    chunk.program,
                    chunk.semester
                )
                
                if course_id not in courses_dict:
                    courses_dict[course_id] = CourseNode(
                        id=course_id,
                        name=course_data["name"],
                        credits=course_data["credits"],
                        semester=chunk.semester,
                        is_elective="elective" in course_data["name"].lower()
                    )
        
        return list(courses_dict.values())
    
    def detect_prerequisites(self, table_chunks: List[TableChunk]) -> List[PrerequisiteRelationship]:
        """
        Detect prerequisite relationships
        
        Heuristics:
        1. Courses in earlier semesters are potential prerequisites
        2. Course name similarity (e.g., "Calculus" → "Advanced Calculus")
        3. Topic progression (e.g., "Programming I" → "Programming II")
        """
        prerequisites = []
        
        # Build course map by program
        program_courses = defaultdict(list)
        for chunk in table_chunks:
            for course_data in chunk.courses:
                program_courses[chunk.program].append({
                    "course": course_data,
                    "semester": chunk.semester
                })
        
        # For each program, find prerequisite patterns
        for program, courses in program_courses.items():
            # Sort by semester
            courses.sort(key=lambda x: self.semester_to_number(x["semester"]))
            
            for i, later_course in enumerate(courses):
                for earlier_course in courses[:i]:
                    if self.is_prerequisite(earlier_course["course"], later_course["course"]):
                        prerequisites.append(PrerequisiteRelationship(
                            from_node=self.generate_course_id(
                                later_course["course"]["name"],
                                program,
                                later_course["semester"]
                            ),
                            to_node=self.generate_course_id(
                                earlier_course["course"]["name"],
                                program,
                                earlier_course["semester"]
                            )
                        ))
        
        return prerequisites
    
    def is_prerequisite(self, earlier: Dict, later: Dict) -> bool:
        """
        Determine if earlier course is prerequisite for later
        
        Rules:
        1. Exact name match with "Advanced" prefix
        2. Sequential naming (I, II, III)
        3. Topic progression (Data Structures → Algorithms)
        """
        earlier_name = earlier["name"].lower()
        later_name = later["name"].lower()
        
        # Rule 1: Advanced version
        if f"advanced {earlier_name}" == later_name:
            return True
            
        # Rule 2: Sequential (I → II)
        seq_map = {"i": "ii", "ii": "iii", "1": "2", "2": "3"}
        for old, new in seq_map.items():
            if earlier_name.endswith(old) and later_name.endswith(new):
                if earlier_name[:-len(old)] == later_name[:-len(new)]:
                    return True
        
        # Rule 3: Known prerequisite pairs
        known_pairs = {
            "calculus": ["linear algebra", "differential equations"],
            "programming": ["data structures", "algorithms"],
            "data structures": ["algorithms", "database"],
            "probability": ["machine learning", "statistics"]
        }
        
        for prereq_key, dependent_keys in known_pairs.items():
            if prereq_key in earlier_name:
                for dep_key in dependent_keys:
                    if dep_key in later_name:
                        return True
        
        return False
    
    def export_cypher_script(self, output_path: str):
        """Export graph as Cypher script for backup/import"""
        with open(output_path, "w") as f:
            # Write header
            f.write("// Knowledge Graph Export\n")
            f.write(f"// Generated: {datetime.now().isoformat()}\n\n")
            
            # Write node creation
            for node_type, nodes in self.nodes_created.items():
                f.write(f"// {node_type} nodes\n")
                for node in nodes:
                    f.write(node.to_cypher_create() + "\n")
                f.write("\n")
            
            # Write relationships
            f.write("// Relationships\n")
            for rel in self.relationships_created:
                f.write(rel.to_cypher_create() + "\n")
```

**Example Usage:**

```python
# Initialize
neo4j_client = Neo4jManager(uri, user, password)
builder = GraphBuilder(neo4j_client)

# Build graph
table_chunks = load_table_chunks("data/processed/tables.json")
stats = builder.build_graph(table_chunks)

print(f"Nodes created: {stats['nodes']}")
print(f"Relationships created: {stats['relationships']}")

# Export
builder.export_cypher_script("data/processed/graph_export.cypher")

# Output:
# Nodes created: {'Course': 450, 'Program': 25, 'Semester': 8, 'Department': 5}
# Relationships created: 1105
```

---

### Module 5: Hybrid Retriever

**File:** `rag-core/retrieval/hybrid_retriever.py`

**Purpose:** Combine vector and graph search results

**Key Classes:**

```python
class HybridRetriever:
    """Hybrid retrieval combining vector and graph search"""
    
    def __init__(
        self,
        vector_searcher: VectorSearcher,
        graph_searcher: GraphSearcher,
        reranker: JinaReranker,
        query_router: QueryRouter
    ):
        self.vector = vector_searcher
        self.graph = graph_searcher
        self.reranker = reranker
        self.router = query_router
        
    def retrieve(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Union[Chunk, GraphResult]]:
        """
        Hybrid retrieval combining vector and graph
        
        Steps:
        1. Classify query type
        2. Determine retrieval strategy
        3. Execute appropriate searches
        4. Merge results
        5. Rerank combined results
        6. Return top-k
        """
        # Step 1: Classify
        query_type = self.router.classify(query)
        
        # Step 2: Determine strategy
        strategy = self.determine_strategy(query_type)
        
        # Step 3: Execute searches
        vector_results = []
        graph_results = []
        
        if strategy in ["vector_only", "hybrid"]:
            vector_results = self.vector.search(query, top_k=10)
            
        if strategy in ["graph_only", "hybrid"]:
            graph_results = self.graph.search(query, top_k=10)
        
        # Step 4: Merge
        merged = self.merge_results(vector_results, graph_results, query)
        
        # Step 5: Rerank
        reranked = self.reranker.rerank(query, merged, top_k=top_k)
        
        return reranked
    
    def determine_strategy(self, query_type: str) -> str:
        """
        Determine retrieval strategy based on query type
        
        Returns: "vector_only" | "graph_only" | "hybrid"
        """
        strategy_map = {
            "COURSE_LOOKUP": "vector_only",
            "PREREQUISITE": "graph_only",
            "ELECTIVE": "graph_only",
            "COURSE_PATH": "hybrid",
            "POLICY": "vector_only",
            "PROCEDURE": "vector_only",
            "COMPARISON": "hybrid",
            "GENERAL": "hybrid"
        }
        
        return strategy_map.get(query_type, "hybrid")
    
    def merge_results(
        self,
        vector_results: List[Chunk],
        graph_results: List[GraphResult],
        query: str
    ) -> List[Union[Chunk, GraphResult]]:
        """
        Merge and deduplicate results from both sources
        
        Steps:
        1. Convert graph results to chunk format
        2. Detect duplicates (same content)
        3. Combine scores (weighted average)
        4. Sort by combined score
        """
        merged = []
        seen_content = set()
        
        # Add vector results
        for chunk in vector_results:
            content_hash = hash(chunk.content[:100])
            if content_hash not in seen_content:
                merged.append(chunk)
                seen_content.add(content_hash)
        
        # Add graph results (converted to chunks)
        for graph_result in graph_results:
            chunk = self.graph_result_to_chunk(graph_result)
            content_hash = hash(chunk.content[:100])
            if content_hash not in seen_content:
                merged.append(chunk)
                seen_content.add(content_hash)
        
        # Sort by score (if available)
        merged.sort(key=lambda x: getattr(x, "score", 0), reverse=True)
        
        return merged
    
    def graph_result_to_chunk(self, graph_result: GraphResult) -> Chunk:
        """Convert graph result to chunk format for reranking"""
        # Format graph result as text
        content = self.format_graph_result(graph_result)
        
        return Chunk(
            content=content,
            chunk_type="graph_result",
            metadata={
                "source": "neo4j",
                "query_type": graph_result.query_type
            },
            score=0.9  # High base score for graph results
        )
    
    def format_graph_result(self, result: GraphResult) -> str:
        """Format graph traversal result as human-readable text"""
        if result.query_type == "PREREQUISITE":
            courses = [f"{c['name']} ({c['semester']}, {c['credits']} credits)" 
                      for c in result.courses]
            return f"Prerequisites: {', '.join(courses)}"
        
        elif result.query_type == "ELECTIVE":
            grouped = defaultdict(list)
            for course in result.courses:
                grouped[course.get("category", "Other")].append(course)
            
            text = "Electives:\n"
            for category, courses in grouped.items():
                text += f"\n{category}:\n"
                for c in courses:
                    text += f"  - {c['name']} ({c['credits']} credits)\n"
            return text
        
        else:
            # Generic formatting
            return json.dumps(result.courses, indent=2)
```

**Retrieval Strategy Decision Tree:**

```
Query: "What courses in Semester 1?"
→ Type: COURSE_LOOKUP
→ Strategy: vector_only
→ Search: srb_course_tables with filter {semester: "Semester I"}

Query: "Prerequisites for Machine Learning?"
→ Type: PREREQUISITE
→ Strategy: graph_only
→ Search: Neo4j traversal (PREREQUISITE relationship)

Query: "What to study before AI?"
→ Type: COURSE_PATH
→ Strategy: hybrid
→ Search: Both vector (for AI course details) + graph (for prerequisites)
→ Merge: Combine prerequisite chain with course descriptions

Query: "Compare electives in IT vs CS"
→ Type: COMPARISON
→ Strategy: hybrid
→ Search: Vector (for elective descriptions) + graph (for elective lists)
→ Merge: Combine structured lists with contextual information
```

---

### Module 6: LangGraph Workflow

**File:** `rag-core/orchestration/workflow.py`

**Purpose:** Orchestrate hybrid RAG pipeline with LangGraph

**State Definition:**

```python
from typing import TypedDict, List, Dict, Optional
from langgraph.graph import StateGraph, END

class RAGState(TypedDict):
    """State passed through LangGraph workflow"""
    # Input
    query: str
    
    # Classification
    query_type: str
    retrieval_strategy: str
    
    # Embedding
    query_vector: Optional[List[float]]
    
    # Retrieval
    vector_results: List[Chunk]
    graph_results: List[GraphResult]
    merged_results: List[Chunk]
    reranked_results: List[Chunk]
    
    # Generation
    context: str
    response: str
    
    # Metadata
    metadata: Dict
    timings: Dict[str, float]
```

**Workflow Definition:**

```python
def create_rag_workflow() -> StateGraph:
    """Create LangGraph workflow for hybrid RAG"""
    
    # Initialize
    workflow = StateGraph(RAGState)
    
    # Add nodes
    workflow.add_node("classify_query", classify_query_node)
    workflow.add_node("embed_query", embed_query_node)
    workflow.add_node("hybrid_retrieve", hybrid_retrieve_node)
    workflow.add_node("rerank", rerank_node)
    workflow.add_node("build_context", build_context_node)
    workflow.add_node("generate", generate_node)
    
    # Define edges
    workflow.set_entry_point("classify_query")
    workflow.add_edge("classify_query", "embed_query")
    workflow.add_edge("embed_query", "hybrid_retrieve")
    workflow.add_edge("hybrid_retrieve", "rerank")
    workflow.add_edge("rerank", "build_context")
    workflow.add_edge("build_context", "generate")
    workflow.add_edge("generate", END)
    
    # Compile
    app = workflow.compile()
    return app
```

**Node Implementations:**

```python
# File: rag-core/orchestration/nodes.py

def classify_query_node(state: RAGState) -> RAGState:
    """Classify query and determine retrieval strategy"""
    query = state["query"]
    
    # Classify
    query_type = query_router.classify(query)
    strategy = hybrid_retriever.determine_strategy(query_type)
    
    # Update state
    state["query_type"] = query_type
    state["retrieval_strategy"] = strategy
    state["timings"]["classify"] = time.time()
    
    logger.info(f"Query classified as: {query_type}, Strategy: {strategy}")
    return state

def embed_query_node(state: RAGState) -> RAGState:
    """Embed query with Voyage"""
    query = state["query"]
    strategy = state["retrieval_strategy"]
    
    # Only embed if vector search needed
    if strategy in ["vector_only", "hybrid"]:
        vector = embedder.embed([query])[0]
        state["query_vector"] = vector
    
    state["timings"]["embed"] = time.time()
    return state

def hybrid_retrieve_node(state: RAGState) -> RAGState:
    """Execute hybrid retrieval"""
    query = state["query"]
    strategy = state["retrieval_strategy"]
    vector = state.get("query_vector")
    
    # Vector search
    if strategy in ["vector_only", "hybrid"] and vector:
        vector_results = vector_searcher.search_by_vector(vector, top_k=10)
        state["vector_results"] = vector_results
    
    # Graph search
    if strategy in ["graph_only", "hybrid"]:
        graph_results = graph_searcher.search(query, top_k=10)
        state["graph_results"] = graph_results
    
    # Merge
    merged = hybrid_retriever.merge_results(
        state.get("vector_results", []),
        state.get("graph_results", []),
        query
    )
    state["merged_results"] = merged
    
    state["timings"]["retrieve"] = time.time()
    logger.info(f"Retrieved {len(merged)} results")
    return state

def rerank_node(state: RAGState) -> RAGState:
    """Rerank merged results with Jina"""
    query = state["query"]
    merged = state["merged_results"]
    
    reranked = reranker.rerank(query, merged, top_k=5)
    state["reranked_results"] = reranked
    
    state["timings"]["rerank"] = time.time()
    logger.info(f"Reranked to top {len(reranked)} results")
    return state

def build_context_node(state: RAGState) -> RAGState:
    """Build context from reranked results"""
    query = state["query"]
    results = state["reranked_results"]
    
    context = context_builder.build(query, results)
    state["context"] = context
    
    state["timings"]["build_context"] = time.time()
    return state

def generate_node(state: RAGState) -> RAGState:
    """Generate final answer with Gemini"""
    query = state["query"]
    context = state["context"]
    
    response = llm_client.generate(
        prompt=f"Question: {query}\n\nContext:\n{context}",
        system_prompt=SYSTEM_PROMPT
    )
    
    state["response"] = response
    state["timings"]["generate"] = time.time()
    
    logger.info("Response generated")
    return state
```

**Example Usage:**

```python
# Initialize workflow
workflow = create_rag_workflow()

# Run query
initial_state = {
    "query": "What are prerequisites for Machine Learning?",
    "metadata": {},
    "timings": {}
}

final_state = workflow.invoke(initial_state)

# Access results
print(f"Query Type: {final_state['query_type']}")
print(f"Strategy: {final_state['retrieval_strategy']}")
print(f"Vector Results: {len(final_state.get('vector_results', []))}")
print(f"Graph Results: {len(final_state.get('graph_results', []))}")
print(f"\nAnswer:\n{final_state['response']}")

# Timings
timings = final_state["timings"]
print(f"\nPipeline Timings:")
for step, timestamp in timings.items():
    print(f"  {step}: {timestamp:.2f}s")
```

---

## Database Schemas

### Qdrant Collections

**Collection 1: srb_course_tables**

```python
{
    "name": "srb_course_tables",
    "vectors": {
        "size": 1024,  # Voyage-3-Large dimension
        "distance": "Cosine"
    },
    "optimizers_config": {
        "indexing_threshold": 10000
    },
    "payload_schema": {
        # Content
        "content": {
            "type": "text",
            "index": True
        },
        
        # Type
        "chunk_type": {
            "type": "keyword",
            "index": True
        },
        
        # Program metadata
        "program_type": {
            "type": "keyword",
            "index": True
        },
        "program_name": {
            "type": "keyword",
            "index": True
        },
        "department": {
            "type": "keyword",
            "index": True
        },
        "batch": {
            "type": "keyword",
            "index": True
        },
        "academic_year": {
            "type": "keyword",
            "index": True
        },
        
        # Semester metadata
        "year_of_program": {
            "type": "keyword",
            "index": True
        },
        "semester": {
            "type": "keyword",
            "index": True
        },
        
        # Course metrics
        "total_credits": {
            "type": "integer",
            "index": True
        },
        "course_count": {
            "type": "integer",
            "index": True
        },
        "has_electives": {
            "type": "bool",
            "index": True
        },
        
        # Source
        "page_number": {
            "type": "integer",
            "index": True
        },
        
        # Structured data
        "courses": {
            "type": "json"
        }
    }
}
```

**Example Query:**

```python
# Find all B.Tech IT courses in Semester 1
results = qdrant_client.search(
    collection_name="srb_course_tables",
    query_vector=query_embedding,
    query_filter={
        "must": [
            {"key": "program_name", "match": {"value": "Information Technology"}},
            {"key": "program_type", "match": {"value": "B Tech"}},
            {"key": "semester", "match": {"value": "Semester I"}}
        ]
    },
    limit=5
)
```

**Collection 2: srb_text_chunks**

```python
{
    "name": "srb_text_chunks",
    "vectors": {
        "size": 1024,
        "distance": "Cosine"
    },
    "payload_schema": {
        "content": {
            "type": "text",
            "index": True
        },
        "chunk_type": {
            "type": "keyword",  # "policy" | "guideline" | "procedure" | "general"
            "index": True
        },
        "section": {
            "type": "keyword",
            "index": True
        },
        "page_number": {
            "type": "integer",
            "index": True
        },
        "parent_id": {
            "type": "keyword",
            "index": True
        },
        "has_table_reference": {
            "type": "bool",
            "index": True
        }
    }
}
```

---

### Neo4j Graph Schema

**Indexes:**

```cypher
// Create indexes for fast lookups
CREATE INDEX course_id IF NOT EXISTS FOR (c:Course) ON (c.id);
CREATE INDEX course_name IF NOT EXISTS FOR (c:Course) ON (c.name);
CREATE INDEX program_id IF NOT EXISTS FOR (p:Program) ON (p.id);
CREATE INDEX program_name IF NOT EXISTS FOR (p:Program) ON (p.name);
CREATE INDEX semester_id IF NOT EXISTS FOR (s:Semester) ON (s.id);
CREATE INDEX department_id IF NOT EXISTS FOR (d:Department) ON (d.id);
```

**Constraints:**

```cypher
// Ensure uniqueness
CREATE CONSTRAINT course_id_unique IF NOT EXISTS 
FOR (c:Course) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT program_id_unique IF NOT EXISTS 
FOR (p:Program) REQUIRE p.id IS UNIQUE;

CREATE CONSTRAINT semester_id_unique IF NOT EXISTS 
FOR (s:Semester) REQUIRE s.id IS UNIQUE;

CREATE CONSTRAINT department_id_unique IF NOT EXISTS 
FOR (d:Department) REQUIRE d.id IS UNIQUE;
```

**Example Queries:**

```cypher
// Get all courses with their programs
MATCH (c:Course)-[:PART_OF]->(p:Program)
RETURN c.name, p.name, c.semester, c.credits
LIMIT 10;

// Find prerequisite chains
MATCH path = (ml:Course {name: "Machine Learning"})<-[:PREREQUISITE*1..3]-(prereq:Course)
RETURN [node in nodes(path) | node.name] as prerequisite_chain,
       length(path) as chain_length
ORDER BY chain_length;

// Get program statistics
MATCH (c:Course)-[:PART_OF]->(p:Program {name: "B Tech Information Technology"})
RETURN p.name as program,
       count(c) as total_courses,
       sum(c.credits) as total_credits,
       count(CASE WHEN c.is_elective THEN 1 END) as elective_count;

// Find courses offered by department
MATCH (c:Course)-[:OFFERED_BY]->(d:Department {name: "MPSTME"})
WITH d, count(c) as course_count
MATCH (c:Course)-[:OFFERED_BY]->(d)
RETURN d.name as department,
       course_count,
       collect(c.name)[0..5] as sample_courses;
```

---

## Testing Strategy

### Unit Tests

**Test Coverage Requirements:**
- Minimum 80% code coverage
- All critical paths tested
- Edge cases handled

**Test Files:**

```
tests/
├── test_llamaindex_parser.py    # LlamaIndex JSON parsing
├── test_chunker.py               # Chunking logic
├── test_embedder.py              # Voyage embedding
├── test_qdrant_client.py         # Qdrant operations
├── test_neo4j_client.py          # Neo4j operations ⭐
├── test_graph_builder.py         # Graph construction ⭐
├── test_entity_extractor.py      # Entity extraction ⭐
├── test_vector_search.py         # Vector retrieval
├── test_graph_search.py          # Graph retrieval ⭐
├── test_hybrid_retriever.py      # Hybrid retrieval ⭐
├── test_reranker.py              # Jina reranking
├── test_context_builder.py       # Context formatting
├── test_llm_client.py            # Gemini generation
└── test_workflow.py              # LangGraph orchestration
```

**Example Test Cases:**

```python
# test_hybrid_retriever.py

def test_hybrid_retrieval_prerequisite_query():
    """Test hybrid retrieval for prerequisite query"""
    retriever = HybridRetriever(...)
    
    query = "What are prerequisites for Machine Learning?"
    results = retriever.retrieve(query, top_k=5)
    
    # Should use graph_only strategy
    assert len(results) > 0
    assert any("prerequisite" in r.content.lower() for r in results)
    
def test_hybrid_retrieval_course_path_query():
    """Test hybrid retrieval for course path query"""
    retriever = HybridRetriever(...)
    
    query = "What should I study before Artificial Intelligence?"
    results = retriever.retrieve(query, top_k=5)
    
    # Should use hybrid strategy
    assert len(results) > 0
    # Should have both vector and graph results
    sources = [r.metadata.get("source") for r in results]
    assert "qdrant" in sources or "neo4j" in sources
    
def test_merge_deduplicates_results():
    """Test that merging removes duplicate content"""
    retriever = HybridRetriever(...)
    
    # Create duplicate results
    vector_results = [Chunk(content="Machine Learning course...")]
    graph_results = [GraphResult(courses=[{"name": "Machine Learning", ...}])]
    
    merged = retriever.merge_results(vector_results, graph_results, "ML")
    
    # Should have only one result after deduplication
    assert len(merged) == 1
```

### Integration Tests

**End-to-End Query Tests:**

```python
def test_e2e_prerequisite_query():
    """End-to-end test for prerequisite query"""
    workflow = create_rag_workflow()
    
    initial_state = {
        "query": "What are prerequisites for Machine Learning?",
        "metadata": {},
        "timings": {}
    }
    
    final_state = workflow.invoke(initial_state)
    
    # Verify workflow executed correctly
    assert "query_type" in final_state
    assert final_state["query_type"] == "PREREQUISITE"
    assert "response" in final_state
    assert "prerequisite" in final_state["response"].lower()
    
def test_e2e_hybrid_query():
    """End-to-end test for hybrid query"""
    workflow = create_rag_workflow()
    
    initial_state = {
        "query": "What should I study before Deep Learning in B.Tech AI?",
        "metadata": {},
        "timings": {}
    }
    
    final_state = workflow.invoke(initial_state)
    
    # Should use hybrid strategy
    assert final_state["retrieval_strategy"] == "hybrid"
    
    # Should have both vector and graph results
    assert len(final_state.get("vector_results", [])) > 0
    assert len(final_state.get("graph_results", [])) > 0
    
    # Response should mention prerequisites
    assert "prerequisite" in final_state["response"].lower() or \
           "before" in final_state["response"].lower()
```

---

## Deployment Guide

### Environment Setup

**Required API Keys:**

```bash
# Create .env file
cat > rag-core/.env << EOF
# Vector Search
VOYAGE_API_KEY=pa-xxxxx
QDRANT_URL=https://xxxxx.qdrant.io
QDRANT_API_KEY=xxxxx

# Knowledge Graph
NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=xxxxx

# LLM & Reranking
GEMINI_API_KEY=AIzaSyxxxxx
JINA_API_KEY=jina_xxxxx
EOF
```

### Database Setup

**1. Qdrant Cloud:**

```bash
# Run setup script
python scripts/setup_qdrant.py

# Expected output:
# ✓ Connected to Qdrant Cloud
# ✓ Created collection: srb_course_tables
# ✓ Created collection: srb_text_chunks
```

**2. Neo4j AuraDB:**

```bash
# Run setup script
python scripts/setup_neo4j.py

# Expected output:
# ✓ Connected to Neo4j AuraDB
# ✓ Created indexes
# ✓ Created constraints
# ✓ Graph database ready
```

### Data Ingestion

**Full Pipeline:**

```bash
# Step 1: Build knowledge graph
python scripts/build_graph.py

# Expected output:
# 📊 Building Knowledge Graph...
# ✓ Created 450 Course nodes
# ✓ Created 25 Program nodes
# ✓ Created 8 Semester nodes
# ✓ Created 5 Department nodes
# ✓ Created 1,105 relationships
# ✅ Knowledge Graph built successfully!

# Step 2: Ingest to Qdrant
python scripts/ingest_pdf.py

# Expected output:
# 📖 Loading LlamaIndex JSON...
# ✓ Loaded 121 pages
# 🔍 Parsing content...
# ✓ Extracted 180 table chunks
# ✓ Extracted 450 text chunks
# 🧮 Embedding chunks...
# ✓ Embedded 630 chunks
# 💾 Storing in Qdrant...
# ✅ Ingestion complete!
```

### Testing

**Interactive CLI:**

```bash
python scripts/test_rag.py

# Commands:
# > query <question>          - Ask a question
# > graph <question>          - Force graph search
# > hybrid <question>         - Force hybrid search
# > stats                     - Show statistics
# > graph_stats               - Show graph statistics
# > debug <question>          - Debug mode
# > exit                      - Quit
```

---

## Performance Optimization

### Vector Search Optimization

```python
# Use filters to reduce search space
results = qdrant_client.search(
    collection_name="srb_course_tables",
    query_vector=embedding,
    query_filter={
        "must": [
            {"key": "program_type", "match": {"value": "B Tech"}},
            {"key": "semester", "match": {"value": "Semester I"}}
        ]
    },
    limit=10
)

# Benefits:
# - Faster search (10-100x)
# - More relevant results
# - Reduced API costs
```

### Graph Query Optimization

```cypher
// Use indexes for fast lookups
MATCH (c:Course {name: "Machine Learning"})  // Uses index
<-[:PREREQUISITE]-(prereq:Course)
RETURN prereq.name, prereq.semester

// Limit traversal depth
MATCH path = (c:Course {name: "Machine Learning"})
<-[:PREREQUISITE*1..2]-(prereq:Course)  // Max 2 hops
RETURN path

// Use LIMIT to reduce result size
MATCH (c:Course)-[:IS_ELECTIVE_FOR]->(p:Program)
RETURN c.name, p.name
LIMIT 20  // Prevent large result sets
```

### Caching Strategy

```python
# Cache embeddings
@lru_cache(maxsize=1000)
def embed_query(query: str) -> List[float]:
    return embedder.embed([query])[0]

# Cache graph queries
@lru_cache(maxsize=500)
def get_prerequisites(course_name: str) -> List[Dict]:
    return neo4j.execute_query(
        CypherQueries.get_prerequisites(course_name)
    )

# Cache LLM responses (optional)
@lru_cache(maxsize=100)
def generate_response(query: str, context: str) -> str:
    return llm_client.generate(query, context)
```

---

## Troubleshooting

### Common Issues

**Issue: "Neo4j connection timeout"**

```bash
# Solution 1: Check Neo4j AuraDB status
# - Go to https://console.neo4j.io/
# - Verify instance is running

# Solution 2: Check firewall/network
# - Ensure port 7687 is accessible
# - Check VPN/proxy settings

# Solution 3: Verify credentials
# - Test connection in Neo4j Browser first
# - Check .env file for typos
```

**Issue: "Graph query returns no results"**

```bash
# Verify graph has data
# In Neo4j Browser:
MATCH (c:Course) RETURN count(c);  // Should return 450+

# Check entity extraction
python
>>> from rag-core.graph.entity_extractor import EntityExtractor
>>> extractor = EntityExtractor()
>>> entities = extractor.extract("Prerequisites for Machine Learning")
>>> print(entities)
# Should show: {"courses": ["Machine Learning"], ...}

# Verify course exists in graph
MATCH (c:Course) WHERE c.name CONTAINS "Machine Learning" RETURN c;
```

**Issue: "Hybrid retrieval slow (>5 seconds)"**

```python
# Profile query timing
initial_state = {"query": "...", "timings": {}}
final_state = workflow.invoke(initial_state)
print(final_state["timings"])

# Common bottlenecks:
# 1. Vector search without filters (>2s)
#    → Solution: Add metadata filters
# 2. Graph traversal too deep (>3s)
#    → Solution: Limit traversal depth to 2 hops
# 3. Reranking too many results (>1s)
#    → Solution: Reduce merged_results to top 20 before reranking
# 4. No caching (repeat queries slow)
#    → Solution: Enable caching for embeddings and graph queries
```

---

**End of Implementation Guide**

For questions or issues, refer to:
- [README.md](README.md) - Overview and getting started
- [PROJECT_TRACKER.md](PROJECT_TRACKER.md) - Implementation status
- Neo4j Browser - Visualize and debug graph
- Qdrant Dashboard - Monitor vector collections

---

**Last Updated:** 2025-10-24  
**Version:** 1.0.0 (Knowledge Graph RAG)
