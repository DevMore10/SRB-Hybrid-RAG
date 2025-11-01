# NLP Project Presentation: NMIMS SRB Knowledge Graph RAG System

This document outlines the presentation for the NMIMS Student Resource Book (SRB) project.

---

## 1. Introduction

### Project Title

**NMIMS Student Resource Book (SRB): A Knowledge Graph Enhanced Retrieval Augmented Generation (RAG) System**

### The Problem

Students at NMIMS have a comprehensive Student Resource Book (SRB) that contains vital information about courses, academic policies, campus guidelines, and administrative procedures. However, navigating this large document (over 120 pages) to find specific, timely answers is often a tedious and inefficient process. Students need a way to ask questions in natural language and receive quick, accurate, and context-aware responses.

### The Solution

This project implements a production-ready, conversational AI system that acts as an intelligent query engine for the SRB. It leverages a sophisticated **Retrieval Augmented Generation (RAG)** architecture, enhanced with a **Knowledge Graph**, to understand not just the content of the document but also the complex relationships between different pieces of information.

The system allows users to ask questions like:

- "What is the attendance policy?"
- "What are the prerequisites for the Machine Learning course?"
- "Who are the members of the Anti-Ragging Committee?"

It then provides precise answers with citations, drawing from a deep understanding of the source material.

---

## 2. System Architecture

### High-Level Architecture

The system follows a multi-stage process to transform a user's query into a comprehensive answer. The core of this process is a hybrid retrieval mechanism that combines the strengths of semantic search and structured graph traversal.

```
User Query → Custom Workflow Orchestration → Hybrid Retrieval → Gemini 2.0 Pro → Answer
                ↓                                  ↓
            [Classify → Embed]             [Vector Search (Qdrant)]
                                                  +
                                           [Graph Traversal (Neo4j)]
                                                  ↓
                                           [Merge & Rerank]
                                                  ↓
                                           [Generate Response]
```

### Tech Stack

The architecture is built on a modern, robust stack of specialized tools, each chosen for its specific role in the RAG pipeline. All components are configured to use free-tier services, resulting in a **total monthly cost of $0**.

| Component         | Technology             | Role & Justification                                                                 |
| ----------------- | ---------------------- | ------------------------------------------------------------------------------------ |
| **Embeddings**    | Voyage-3-Large (1024d) | Creates high-quality numerical representations of text for semantic search.          |
| **Vector DB**     | Qdrant Cloud           | Stores and efficiently searches 738 text/table vectors based on semantic similarity. |
| **Graph DB**      | Neo4j AuraDB           | Stores 1,301 entities and 2,302 relationships to answer structural queries.          |
| **Reranking**     | Jina Reranker v2       | Improves the quality of retrieved results by re-ordering them based on relevance.    |
| **LLM**           | Gemini 2.0 Flash Exp   | Generates the final, human-readable answer based on the retrieved context.           |
| **Orchestration** | Custom Workflow        | Manages the end-to-end flow from query to response.                                  |
| **Backend**       | FastAPI                | Provides a robust, high-performance API for the system.                              |
| **Frontend**      | Next.js 15 + Bun       | Delivers a modern, real-time chat interface for user interaction.                    |
| **Language**      | Python 3.11+           | The primary language for the entire backend and data processing pipeline.            |

---

## 3. The Data Pipeline: From PDF to Knowledge

The foundation of any RAG system is the quality of its data. Our pipeline is designed to carefully process the raw `SRB.pdf` and transform it into two structured forms of knowledge: a vector database for semantic search and a knowledge graph for relational queries.

This process involves three key steps:

### Step 1: Parsing

- **Goal:** Extract raw text and structured data from the PDF.
- **Implementation:**
  - `pdf_parser.py`: Handles the initial extraction of text from the 121-page PDF.
  - `table_parser.py` & `table_parser_v2.py`: These specialized parsers identify and extract tables, which contain structured information like course lists and program details. This is crucial because standard text extraction can jumble table data.
- **Output:** A clean, machine-readable version of the document's content, separating text from tables.

### Step 2: Chunking

- **Goal:** Break down the large document into smaller, meaningful pieces (chunks) for effective retrieval.
- **Implementation:**
  - `chunker.py`: Implements an "intelligent chunking" strategy. Instead of arbitrarily splitting the text, it aims to keep related sentences and table rows together.
- **Result:** The document is divided into **738 chunks**:
  - **636 text chunks:** Paragraphs or sections of text.
  - **102 table chunks:** Entire tables or logical parts of larger tables.
- **Why it matters:** Smaller chunks provide more targeted context to the LLM, reducing noise and improving the accuracy of the final answer.

### Step 3: Embedding

- **Goal:** Convert each text chunk into a numerical representation (a vector) that captures its semantic meaning.
- **Implementation:**
  - `embedder.py`: Uses the powerful **Voyage-3-Large** model to generate a **1024-dimension vector** for each of the 738 chunks.
- **Concept:** The embedding process maps chunks with similar meanings to nearby points in a high-dimensional space. For example, a chunk about "attendance rules" will be mathematically close to a chunk about "minimum attendance requirements," even if they use different words.
- **Storage:** These vectors are then stored in the **Qdrant** vector database, ready for similarity search.

---

## 4. Core Component: The Hybrid Retrieval System

Retrieval is the heart of the RAG system. Instead of relying on a single method, our project uses a **hybrid retrieval** strategy that combines the strengths of two different database technologies: a Vector Database for semantic meaning and a Knowledge Graph for structured relationships.

### Vector Search (Qdrant)

- **What it does:** Finds information based on _semantic similarity_. It's excellent for broad, content-based questions like "What is the policy on attendance?".
- **How it works:**
  1.  The user's query is converted into a 1024-dimension vector using the same `Voyage-3-Large` model.
  2.  **Similarity Score:** Qdrant calculates the **cosine similarity** between the query vector and all 738 chunk vectors stored in the database. This score measures the "angle" between vectors; a smaller angle means a higher similarity.
  3.  The chunks with the highest similarity scores are retrieved as the most relevant context.
- **Implementation:** `retrieval/vector_retriever.py` manages the interaction with Qdrant.

### Knowledge Graph (Neo4j)

- **What it does:** Stores entities and their explicit relationships. It's designed to answer questions about structure and connections, such as "What are the prerequisites for Machine Learning?".
- **Implementation:**
  - **Schema:** The graph contains **10 entity types** (e.g., `Course`, `Program`, `Person`, `Policy`) and **2,302 relationships** (e.g., `PART_OF`, `PREREQUISITE`, `MEMBER_OF`). This structure is defined in `graph/schema.py`.
  - **Building the Graph:** A series of custom parsers (`committee_parser.py`, `policy_parser.py`, etc.) extract these entities and relationships from the source text and populate the Neo4j database.
  - **Querying:** When a query requires relational understanding, the system uses `retrieval/graph_retriever.py` to execute a **Cypher query** against the graph to find the exact nodes and edges that answer the question.

### The Hybrid Approach & Reranking

- **Intelligent Routing:** The system doesn't always use both retrievers. The `orchestration/workflow.py` first classifies the user's query to determine the best strategy:
  - **Vector Search:** For general content questions.
  - **Graph Search:** For specific relationship questions (e.g., involving "prerequisites", "members").
  - **Hybrid Search:** For complex questions that need both ("What should I study before taking Artificial Intelligence?").
- **Fusion and Reranking:**
  1.  When both retrievers are used, their results are merged.
  2.  `retrieval/reranker.py` then uses the **Jina Reranker v2** model to re-evaluate the combined list of results.
  3.  This final step ensures that only the most relevant and high-quality context is passed to the language model, significantly improving the final answer's accuracy.

---

## 5. Generation: Creating the Answer

Once the best possible context has been retrieved and ranked, the final step is to generate a human-readable answer.

- **LLM:** The retrieved context, along with the original user query, is passed to Google's **Gemini 2.0 Flash Exp** model.
- **Prompting:** A carefully crafted system prompt (defined in `generation/prompts.py`) instructs the LLM to act as a helpful assistant for the NMIMS SRB, to use only the provided context to formulate its answer, and to cite its sources.
- **Response:** The LLM synthesizes the information and generates a coherent answer. The `generation/llm_client.py` handles the communication with the Gemini API.
- **Source Attribution:** Crucially, the final response includes citations (like page numbers) that link back to the original source document, providing transparency and allowing users to verify the information.

---

## 6. User Interface

The system is exposed to the end-user through a modern, responsive web application.

- **Backend API:** A **FastAPI** server (`api/app.py`) provides 8 robust RESTful endpoints for everything from querying and chatting to session management and health checks. It includes automatic OpenAPI (Swagger) documentation.
- **Frontend Application:** A **Next.js 15** application provides the user interface. Key features include:
  - **Real-time Chat:** A familiar chat interface where responses are streamed in real-time.
  - **Source Display:** Interactive cards show the sources used for each answer, along with page numbers.
  - **Session Management:** The application maintains conversation history for follow-up questions.
  - **Responsive Design:** The UI is built with Tailwind CSS and is fully functional on both desktop and mobile devices.

---

## 7. Results & Evaluation

The project is not only functional but also highly efficient and cost-effective.

### Knowledge Base Statistics

- **Knowledge Graph (Neo4j):**
  - **1,301** nodes
  - **2,302** relationships
  - **10** distinct entity types
- **Vector Database (Qdrant):**
  - **738** vectors
  - **1024** dimensions per vector (from Voyage-3-Large)

### End-to-End Performance

- **Graph-only Query:** ~8-10 seconds
- **Simple Vector Query:** ~10-12 seconds
- **Complex Hybrid Query:** ~12-15 seconds

### Monthly Cost

- **Total Estimated Cost: $0**
- All services (Qdrant, Neo4j, Voyage, Jina, Gemini) are configured to operate within their generous free tiers, making this a highly economical solution.

---

## 8. Challenges & Future Work

### Challenges Overcome

- **Database Connectivity:** Initial setup required careful configuration of credentials and network rules for both Qdrant and Neo4j cloud instances.
- **Data Modeling:** Designing the knowledge graph schema and the logic for the 5 custom parsers was an iterative process to ensure accurate data representation.
- **API Rate Limiting:** Implemented caching for embeddings to avoid hitting API rate limits during development and repeated testing.
- **CORS and Integration:** Ensuring seamless communication between the Python backend and the Next.js frontend required proper Cross-Origin Resource Sharing (CORS) policies.

### Future Work

The current system provides a strong foundation. The project roadmap includes several exciting enhancements:

- **Advanced Features:**
  - Multi-user authentication (JWT).
  - An analytics dashboard to track query types and performance.
  - A course recommendation engine based on user profiles and course dependencies.
- **UI/UX Improvements:**
  - In-app visualization of the knowledge graph to explore relationships.
  - The ability to export chat history.
- **New Modalities:**
  - Voice input and output for hands-free interaction.
