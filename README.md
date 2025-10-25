# NMIMS Student Resource Book (SRB) - Knowledge Graph RAG System

A production-ready **Knowledge Graph Enhanced** Retrieval Augmented Generation (RAG) system for the NMIMS Student Resource Book, enabling students to query course information, policies, and guidelines using natural language with advanced relationship understanding.

## Project Status

🟡 **Phase 1: In Progress** - Building Hybrid RAG Core System (Vector + Knowledge Graph)

See [PROJECT_TRACKER.md](PROJECT_TRACKER.md) for detailed progress tracking.

## Quick Links

- **[PROJECT_TRACKER.md](PROJECT_TRACKER.md)** - Current implementation status and progress
- **[IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md)** - Detailed technical specifications and code examples

## Architecture Overview

```
User Query → LangGraph Orchestration → Hybrid Retrieval → Gemini 2.5 Pro → Answer
                ↓                           ↓
            [Classify → Embed]      [Vector Search (Qdrant)]
                                           +
                                    [Graph Traversal (Neo4j)]
                                           ↓
                                    [Merge & Rerank]
                                           ↓
                                    [Generate Response]
```

### Tech Stack

| Component | Technology | Free Tier | Status |
|-----------|-----------|-----------|--------|
| **Embeddings** | Voyage-3-Large (1024d) | 200M tokens | ⏳ Setup Required |
| **Vector DB** | Qdrant Cloud | 1GB | ⏳ Setup Required |
| **Graph DB** | Neo4j AuraDB | Free tier | ⏳ Setup Required |
| **Reranking** | Jina Reranker v2 | 1M requests | ⏳ Setup Required |
| **LLM** | Gemini 2.5 Pro | Free tier (2M ctx) | ⏳ Setup Required |
| **Orchestration** | LangGraph | N/A | ⏳ To Implement |
| **Language** | Python 3.11+ | N/A | ✅ Ready |

## Key Features

### Vector Search Capabilities
- **Semantic Understanding**: State-of-the-art Voyage embeddings for accurate retrieval
- **Intelligent Chunking**: Preserves table structure and context
- **Metadata Filtering**: Fast filtering by program, semester, batch, credits
- **Source Citations**: All answers include page number citations

### Knowledge Graph Capabilities ⭐ NEW
- **Course Relationships**: Understand prerequisites and dependencies
- **Program Structure**: Navigate course hierarchies and electives
- **Cross-Department Links**: Find related courses across programs
- **Temporal Context**: Understand semester sequencing and year progression

### Hybrid Retrieval
- **Multi-Strategy Search**: Combines semantic (vector) and structural (graph) search
- **Entity Linking**: Automatically extracts and links course/program entities
- **Relationship Queries**: Answer "what leads to X" or "prerequisites for Y"
- **Context Enrichment**: Graph traversal adds related information to retrieved context

## Knowledge Graph Schema

```cypher
# Nodes
(Course {id, name, credits, code, semester, is_elective})
(Program {id, name, type, batch, department})
(Semester {id, name, year_of_program})
(Department {id, name, school})
(Elective {id, name, category})

# Relationships
(Course)-[:PART_OF]->(Program)
(Course)-[:IN_SEMESTER]->(Semester)
(Course)-[:OFFERED_BY]->(Department)
(Course)-[:PREREQUISITE]->(Course)
(Course)-[:IS_ELECTIVE_FOR]->(Program)
(Semester)-[:BELONGS_TO]->(Program)
(Program)-[:MANAGED_BY]->(Department)
```

### Example Graph Queries

**Q: "What are the prerequisites for Machine Learning?"**
```cypher
MATCH (ml:Course {name: "Machine Learning"})<-[:PREREQUISITE]-(prereq:Course)
RETURN prereq.name, prereq.semester
```

**Q: "Show me all AI electives in the Computer Science program"**
```cypher
MATCH (c:Course)-[:IS_ELECTIVE_FOR]->(p:Program {name: "Computer Science"})
WHERE c.name CONTAINS "AI" OR c.name CONTAINS "Intelligence"
RETURN c.name, c.semester, c.credits
```

## Project Structure

```
srb-rag-project/
├── README.md                      ✅ You are here
├── PROJECT_TRACKER.md             ✅ Implementation tracking
├── IMPLEMENTATION_GUIDE.md        ✅ Technical details
│
├── rag-core/                      📁 Main application
│   ├── .env.example              ✅ Template (copy to .env)
│   ├── .env                      ⏳ You create this
│   ├── config.py                 ✅ Configuration management
│   ├── requirements.txt          ✅ Python dependencies
│   │
│   ├── ingestion/                📁 Data processing
│   │   ├── llamaindex_parser.py  ⏳ Parse LlamaIndex JSON
│   │   ├── chunker.py            ⏳ Smart chunking logic
│   │   └── embedder.py           ⏳ Voyage embeddings
│   │
│   ├── storage/                  📁 Databases
│   │   ├── qdrant_client.py      ⏳ Vector DB operations
│   │   ├── schemas.py            ⏳ Collection schemas
│   │   └── neo4j_client.py       ⏳ Graph DB operations ⭐ NEW
│   │
│   ├── graph/                    📁 Knowledge Graph ⭐ NEW
│   │   ├── schema.py             ⏳ Node/relationship definitions
│   │   ├── builder.py            ⏳ Build graph from tables
│   │   ├── entity_extractor.py   ⏳ Extract entities from queries
│   │   └── traversal.py          ⏳ Cypher query templates
│   │
│   ├── retrieval/                📁 Hybrid search
│   │   ├── vector_search.py      ⏳ Query Qdrant
│   │   ├── graph_search.py       ⏳ Query Neo4j ⭐ NEW
│   │   ├── hybrid_retriever.py   ⏳ Merge vector + graph ⭐ NEW
│   │   ├── reranker.py           ⏳ Jina reranking
│   │   └── query_router.py       ⏳ Query classification
│   │
│   ├── generation/               📁 LLM response
│   │   ├── llm_client.py         ⏳ Gemini client
│   │   ├── prompts.py            ⏳ System prompts
│   │   └── context_builder.py    ⏳ Context formatting
│   │
│   ├── orchestration/            📁 LangGraph workflow
│   │   ├── workflow.py           ⏳ State machine
│   │   └── nodes.py              ⏳ Graph nodes
│   │
│   ├── scripts/                  📁 CLI tools
│   │   ├── setup_qdrant.py       ⏳ Initialize Qdrant
│   │   ├── setup_neo4j.py        ⏳ Initialize Neo4j ⭐ NEW
│   │   ├── build_graph.py        ⏳ Build knowledge graph ⭐ NEW
│   │   ├── ingest_pdf.py         ⏳ Run ingestion
│   │   └── test_rag.py           ⏳ Interactive CLI
│   │
│   └── tests/                    📁 Unit tests
│       ├── test_llamaindex_parser.py
│       ├── test_chunker.py
│       ├── test_graph_builder.py  ⭐ NEW
│       ├── test_hybrid_retrieval.py ⭐ NEW
│       └── test_retrieval.py
│
└── data/
    ├── raw/
    │   └── SRB.pdf               ✅ Original PDF
    └── processed/
        ├── SRB.json              ✅ LlamaIndex parsed (4MB)
        ├── SRB.md                ✅ Markdown (426KB)
        ├── SRB.txt               ✅ Plain text
        ├── chunks.json           ⏳ Will generate
        ├── tables.json           ⏳ Will generate
        └── graph_export.cypher   ⏳ Neo4j import script ⭐ NEW
```

## Getting Started

### Prerequisites

- Python 3.11 or higher
- API keys (all free tiers available):
  - Voyage AI ([sign up](https://www.voyageai.com/))
  - Google Gemini ([get key](https://ai.google.dev/))
  - Jina AI ([sign up](https://jina.ai/))
  - Qdrant Cloud ([create cluster](https://cloud.qdrant.io/))
  - Neo4j AuraDB ([create free instance](https://console.neo4j.io/)) ⭐ NEW

### Installation

1. **Clone the repository**
   ```bash
   cd srb-rag-project
   ```

2. **Create virtual environment**
   ```bash
   cd rag-core
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   # Copy example config
   cp .env.example .env

   # Edit .env and add your API keys
   ```

   Required variables in `.env`:
   ```env
   # Vector Search
   VOYAGE_API_KEY=your_voyage_key
   QDRANT_URL=https://your-cluster.qdrant.io
   QDRANT_API_KEY=your_qdrant_key
   
   # Knowledge Graph ⭐ NEW
   NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_password
   
   # LLM & Reranking
   GEMINI_API_KEY=your_gemini_key
   JINA_API_KEY=your_jina_key
   ```

### Setup Vector Database (Qdrant)

```bash
python scripts/setup_qdrant.py
```

Expected output:
```
✓ Connected to Qdrant Cloud
✓ Created collection: srb_course_tables
✓ Created collection: srb_text_chunks
✓ Collections ready for ingestion
```

### Setup Knowledge Graph (Neo4j) ⭐ NEW

```bash
python scripts/setup_neo4j.py
```

Expected output:
```
✓ Connected to Neo4j AuraDB
✓ Created indexes on Course(id), Program(id)
✓ Created constraints for uniqueness
✓ Graph database ready
```

### Build Knowledge Graph ⭐ NEW

```bash
python scripts/build_graph.py
```

This will:
1. Load parsed table data from `data/processed/SRB.json`
2. Extract courses, programs, semesters, departments
3. Create nodes in Neo4j
4. Establish relationships (PART_OF, IN_SEMESTER, PREREQUISITE, etc.)
5. Export Cypher script to `data/processed/graph_export.cypher`

Expected output:
```
📊 Building Knowledge Graph...
✓ Loaded 180 table chunks

🔨 Creating nodes...
✓ Created 450 Course nodes
✓ Created 25 Program nodes
✓ Created 8 Semester nodes
✓ Created 5 Department nodes

🔗 Creating relationships...
✓ Created 450 PART_OF relationships
✓ Created 450 IN_SEMESTER relationships
✓ Created 120 PREREQUISITE relationships
✓ Created 85 IS_ELECTIVE_FOR relationships

✅ Knowledge Graph built successfully!
   Total nodes: 488
   Total relationships: 1,105
```

### Ingest PDF Data

```bash
python scripts/ingest_pdf.py
```

This will:
1. Load `data/processed/SRB.json` (LlamaIndex parsed data)
2. Parse tables and text blocks
3. Chunk content intelligently
4. Embed with Voyage-3-Large
5. Store in Qdrant
6. Save intermediate outputs

Expected output:
```
📖 Loading LlamaIndex JSON...
✓ Loaded 121 pages

🔍 Parsing content...
✓ Found 72 pages with tables
✓ Extracted 180 table chunks
✓ Extracted 450 text chunks

🧮 Embedding chunks...
✓ Embedded 180 table chunks [████████████████████] 100%
✓ Embedded 450 text chunks [████████████████████] 100%

💾 Storing in Qdrant...
✓ Stored 180 table chunks in srb_course_tables
✓ Stored 450 text chunks in srb_text_chunks

✅ Ingestion complete!
   Total chunks: 630
   Total pages processed: 121
   Tables extracted: 72+
```

### Test Hybrid RAG System

```bash
python scripts/test_rag.py
```

Interactive CLI commands:
```
# Standard queries (vector search)
> query What courses are in Semester 1 of B.Tech IT?

# Relationship queries (graph search) ⭐ NEW
> graph What are prerequisites for Machine Learning?
> graph Show me all electives in the Data Science program

# Hybrid queries (vector + graph) ⭐ NEW
> hybrid What courses should I take before Deep Learning?

# Statistics
> stats          # Show collection statistics
> graph_stats    # Show graph statistics ⭐ NEW

# Debugging
> debug What is the attendance policy?
> exit
```

## Example Queries

### Standard Queries (Vector Search)

1. **Course Information**
   ```
   What courses are in Semester 1 of B.Tech Information Technology?
   ```

2. **Policies**
   ```
   What is the attendance policy?
   ```

### Relationship Queries (Graph Search) ⭐ NEW

3. **Prerequisites**
   ```
   What are the prerequisites for Machine Learning?
   ```

4. **Course Dependencies**
   ```
   Which courses lead to the Deep Learning course?
   ```

5. **Electives**
   ```
   Show me all AI electives in the Computer Science program
   ```

### Hybrid Queries (Vector + Graph) ⭐ NEW

6. **Complex Navigation**
   ```
   What should I study before taking Artificial Intelligence?
   ```

7. **Program Comparison**
   ```
   Compare electives between B.Tech IT and B.Tech CS programs
   ```

8. **Course Path Planning**
   ```
   What's the learning path for specializing in Machine Learning?
   ```

## Architecture Decisions

### Why Knowledge Graph?

**Benefits:**
- ✅ **Relationship Understanding**: Answer "what leads to X" or "prerequisites for Y"
- ✅ **Structured Navigation**: Traverse course dependencies systematically
- ✅ **Reduced Hallucination**: Graph constraints prevent invalid relationships
- ✅ **Impressive for NLP Project**: Shows advanced RAG techniques
- ✅ **Visual Debugging**: Neo4j browser for exploring course structures

**Trade-offs:**
- ⚠️ Additional complexity (~1.5-2 weeks vs 1 week)
- ⚠️ Requires domain modeling (nodes, relationships)
- ⚠️ More components to debug (vector + graph)

### Hybrid Retrieval Strategy

**For Different Query Types:**

| Query Type | Strategy | Example |
|------------|----------|---------|
| **Course Content** | Vector Only | "What topics are covered in OS?" |
| **Prerequisites** | Graph Only | "Prerequisites for ML?" |
| **Course Planning** | Hybrid (Vector + Graph) | "What to study before AI?" |
| **Policies** | Vector Only | "Attendance policy?" |
| **Electives** | Graph + Metadata Filter | "All AI electives in B.Tech CS" |

### Two-Database Strategy

**Qdrant (Vector DB):**
- Semantic search for course content, policies, guidelines
- Metadata filtering for fast program/semester filtering
- Each table as single chunk with rich metadata

**Neo4j (Graph DB):**
- Structural queries for course relationships
- Prerequisite chains and dependency graphs
- Program hierarchies and elective mappings
- Cross-department course discovery

## Development Workflow

### Current Phase: Implementation (Week 1-2)

1. Check [PROJECT_TRACKER.md](PROJECT_TRACKER.md) for current step
2. Implement module following [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md)
3. Write unit tests
4. Update PROJECT_TRACKER.md status
5. Commit with descriptive message
6. Move to next step

### Testing

Run all tests:
```bash
pytest tests/ -v
```

Test specific modules:
```bash
pytest tests/test_graph_builder.py -v
pytest tests/test_hybrid_retrieval.py -v
```

## Troubleshooting

### Issue: "Cannot connect to Neo4j"

**Solution:**
1. Verify Neo4j AuraDB instance is running
2. Check `NEO4J_URI` format: `neo4j+s://xxxxx.databases.neo4j.io`
3. Ensure password is correct (check Neo4j console)
4. Test connection with Neo4j Browser first

### Issue: "Graph build failed - missing relationships"

**Solution:**
1. Verify LlamaIndex JSON has complete table data
2. Check `data/processed/SRB.json` for table structures
3. Run `python scripts/build_graph.py --verbose` for debug logs
4. Inspect Neo4j Browser to see created nodes/relationships

### Issue: "Hybrid retrieval returning empty results"

**Solution:**
1. Verify both Qdrant and Neo4j have data (check stats commands)
2. Test vector search separately: `query What courses...`
3. Test graph search separately: `graph Prerequisites for...`
4. Check logs for entity extraction issues

## Roadmap

### 🟡 Phase 1: Hybrid RAG Core (Weeks 1-2, In Progress)
- [ ] Ingestion pipeline (LlamaIndex JSON parser)
- [ ] Vector storage (Qdrant)
- [ ] Knowledge graph construction (Neo4j)
- [ ] Hybrid retrieval system
- [ ] Generation system (Gemini)
- [ ] LangGraph orchestration

### ⏳ Phase 2: FastAPI Backend (Week 3)
- REST API endpoints
- Hybrid query endpoints
- Graph visualization endpoint
- Query caching
- Rate limiting

### ⏳ Phase 3: Frontend (Week 3-4)
- Next.js 15 with Bun
- Chat interface with streaming
- Graph visualization (vis.js or cytoscape.js)
- Citation highlighting
- User feedback

### ⏳ Phase 4: Advanced Features (Optional)
- Multi-turn conversation memory
- Query refinement with graph context
- Course recommendation engine
- Analytics dashboard
- Export graph as PNG/PDF

## Knowledge Graph Visualization

Access Neo4j Browser to visualize the knowledge graph:
```
https://console.neo4j.io/
```

Example Cypher queries to explore:
```cypher
// View all programs
MATCH (p:Program) RETURN p

// See course structure for B.Tech IT
MATCH (c:Course)-[:PART_OF]->(p:Program {name: "B Tech Information Technology"})
RETURN c, p

// Find all prerequisites chains
MATCH path = (c1:Course)-[:PREREQUISITE*]->(c2:Course)
RETURN path LIMIT 20

// Electives by department
MATCH (c:Course)-[:IS_ELECTIVE_FOR]->(p:Program)
MATCH (c)-[:OFFERED_BY]->(d:Department)
RETURN d.name, count(c) as elective_count
```

## Contributing

This is currently a solo project for Phase 1. Contributions will be welcome in Phase 2+.

## License

MIT License - See LICENSE file for details

## Contact

For questions or feedback, please open an issue on GitHub.

---

**Status:** 🟡 Phase 1 Development - Hybrid RAG Core (Vector + Knowledge Graph)

**Architecture:** Knowledge Graph Enhanced RAG with Hybrid Retrieval

**Last Updated:** 2025-10-24

*Check [PROJECT_TRACKER.md](PROJECT_TRACKER.md) for real-time implementation status*