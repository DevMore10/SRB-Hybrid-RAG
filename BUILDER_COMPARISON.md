# 🏗️ Knowledge Graph Builder Comparison

## Visual Architecture Comparison

### 📊 Standard Builder (Original)

```
SRB.json
    │
    ├─→ Parse JSON structure
    │       │
    │       ├─ Extract Program headers
    │       ├─ Extract Course codes/names
    │       └─ Extract Credits
    │
    └─→ Create Neo4j nodes
            │
            ├─ Course nodes
            ├─ Program nodes
            └─ Semester nodes (First sem only)

Relationships:
• Course -[BELONGS_TO]→ Program
• Course -[OFFERED_IN]→ Semester
• Program -[HAS_COURSE]→ Course

Speed: ⚡⚡⚡ Very Fast (2-3 min)
Coverage: 📊 Partial (missing continuations)
Cost: 💰 Free
```

---

### 📊 Enhanced Builder (Current Production)

```
SRB.json
    │
    ├─→ Parse JSON + detect continuations
    │       │
    │       ├─ Extract ALL semesters
    │       ├─ Handle "(Continued)" tables
    │       ├─ Track semester progression
    │       └─ Department inference
    │
    └─→ Create Neo4j nodes
            │
            ├─ Course nodes (ALL)
            ├─ Program nodes
            ├─ Semester nodes (ALL semesters)
            └─ Department nodes

Relationships:
• Course -[BELONGS_TO]→ Program
• Course -[OFFERED_IN]→ Semester
• Program -[HAS_COURSE]→ Course
• Course -[OFFERED_BY]→ Department

Speed: ⚡⚡ Fast (3-5 min)
Coverage: 📊📊📊 Complete
Cost: 💰 Free
```

---

### 🤖 LangChain Builder (New - Experimental)

```
SRB.json
    │
    ├─→ Normalize entities
    │       │
    │       └─ ML → Machine Learning
    │          AI → Artificial Intelligence
    │          DBMS → Database Management Systems
    │
    ├─→ Convert to LangChain Documents
    │       │
    │       └─ Structure: Program context + Course list
    │
    ├─→ LLMGraphTransformer (Gemini 2.5 Pro)
    │       │
    │       ├─ Entity extraction:
    │       │   • Course, Program, Semester
    │       │   • Topic, Skill (NEW)
    │       │
    │       └─ Relationship extraction:
    │           • BELONGS_TO, OFFERED_IN (explicit)
    │           • PREREQUISITE (implicit) 🆕
    │           • CO_REQUISITE (implicit) 🆕
    │           • COVERS_TOPIC (semantic) 🆕
    │           • REQUIRES_SKILL (semantic) 🆕
    │
    └─→ Create Neo4j graph
            │
            ├─ Course nodes
            ├─ Program nodes
            ├─ Semester nodes
            ├─ Department nodes
            ├─ Topic nodes 🆕
            └─ Skill nodes 🆕

Speed: ⚡ Slower (5-10 min, LLM calls)
Coverage: 📊📊📊📊 Complete + Semantic
Cost: 💰💰 ~$0.01-0.05 per build
Intelligence: 🧠🧠🧠 High
```

---

## 🔍 Query Comparison

### Standard Builder Queries

```cypher
// ✅ What courses are in B Tech IT?
MATCH (p:Program {name: "B Tech Information Technology"})-[:HAS_COURSE]->(c:Course)
RETURN c.name

// ❌ Cannot answer:
// - What are prerequisites for this course?
// - What topics does this course cover?
// - What skills will I learn?
```

### Enhanced Builder Queries

```cypher
// ✅ What courses are in B Tech IT?
MATCH (p:Program {name: "B Tech Information Technology"})-[:HAS_COURSE]->(c:Course)
RETURN c.name

// ✅ What courses in Semester 3?
MATCH (s:Semester {number: 3})<-[:OFFERED_IN]-(c:Course)
RETURN c.name

// ❌ Cannot answer:
// - What are prerequisites for this course?
// - What topics does this course cover?
```

### LangChain Builder Queries

```cypher
// ✅ What courses are in B Tech IT?
MATCH (p:Program {name: "B Tech Information Technology"})-[:HAS_COURSE]->(c:Course)
RETURN c.name

// ✅ What courses in Semester 3?
MATCH (s:Semester {number: 3})<-[:OFFERED_IN]-(c:Course)
RETURN c.name

// ✅ What are prerequisites for Machine Learning? 🆕
MATCH (c:Course {name: "Machine Learning"})<-[:PREREQUISITE]-(prereq:Course)
RETURN prereq.name

// ✅ What topics are covered in this program? 🆕
MATCH (p:Program)-[:HAS_COURSE]->(c:Course)-[:COVERS_TOPIC]->(t:Topic)
RETURN DISTINCT t.name

// ✅ What skills will I learn? 🆕
MATCH (c:Course)-[:REQUIRES_SKILL]->(s:Skill)
RETURN c.name, collect(s.name) as skills

// ✅ Find related courses by topic 🆕
MATCH (c1:Course)-[:COVERS_TOPIC]->(t:Topic)<-[:COVERS_TOPIC]-(c2:Course)
WHERE c1 <> c2
RETURN c1.name, c2.name, t.name
```

---

## 📈 Feature Matrix

| Feature                    | Standard | Enhanced | LangChain   |
| -------------------------- | -------- | -------- | ----------- |
| **Basic Structure**        |
| Courses                    | ✅       | ✅       | ✅          |
| Programs                   | ✅       | ✅       | ✅          |
| Semesters                  | Partial  | ✅ All   | ✅ All      |
| Departments                | ❌       | ✅       | ✅          |
| **Semantic Understanding** |
| Topics                     | ❌       | ❌       | ✅          |
| Skills                     | ❌       | ❌       | ✅          |
| Prerequisites              | ❌       | ❌       | ✅          |
| Co-requisites              | ❌       | ❌       | ✅          |
| **Data Quality**           |
| Entity normalization       | ❌       | ❌       | ✅          |
| Duplicate prevention       | Basic    | Good     | Excellent   |
| **Performance**            |
| Build time                 | 2-3 min  | 3-5 min  | 5-10 min    |
| Query speed                | Fast     | Fast     | Fast        |
| **Cost**                   |
| Build cost                 | $0       | $0       | ~$0.01-0.05 |
| API calls                  | 0        | 0        | ~50-100     |
| **Maintenance**            |
| Code complexity            | Low      | Medium   | Medium      |
| Dependency count           | Minimal  | Minimal  | +2 packages |

---

## 🎯 Which Builder Should You Use?

### Use **Standard** if:

- ✅ You need fast iteration during development
- ✅ You only care about first semesters
- ✅ You want zero API costs
- ✅ Simple queries are enough

### Use **Enhanced** if:

- ✅ You need complete semester coverage
- ✅ You want reliable, predictable results
- ✅ You don't need semantic relationships
- ✅ Production RAG system (current choice)

### Use **LangChain** if:

- ✅ You need prerequisite tracking
- ✅ You want topic/skill extraction
- ✅ You need semantic relationship discovery
- ✅ You're okay with ~$0.05 rebuild cost
- ✅ You need advanced query capabilities

### Use **Hybrid Approach** (Recommended):

- ✅ Enhanced for daily dev/testing (fast, free)
- ✅ LangChain for production graph (rich, semantic)
- ✅ Rebuild weekly/monthly with LangChain
- ✅ Best of both worlds

---

## 🚀 Migration Path

```
Current: Enhanced Builder
    ↓
[Test LangChain]
    ↓
Compare results
    ↓
    ├─ Good? → Use LangChain for production
    │           Keep Enhanced for dev
    │
    └─ Bad?  → Stick with Enhanced
               Wait for LlamaIndex option
```

---

## 📊 Expected Results (Example)

### Standard Builder

```
Nodes:
  Course: 180
  Program: 12
  Semester: 12

Relationships:
  BELONGS_TO: 180
  OFFERED_IN: 180
  HAS_COURSE: 180

Total: 204 nodes, 540 relationships
```

### Enhanced Builder

```
Nodes:
  Course: 234
  Program: 12
  Semester: 48
  Department: 8

Relationships:
  BELONGS_TO: 234
  OFFERED_IN: 234
  HAS_COURSE: 234
  OFFERED_BY: 234

Total: 302 nodes, 936 relationships
```

### LangChain Builder (Expected)

```
Nodes:
  Course: 234
  Program: 12
  Semester: 48
  Department: 8
  Topic: 45 🆕
  Skill: 28 🆕

Relationships:
  BELONGS_TO: 234
  OFFERED_IN: 234
  HAS_COURSE: 234
  OFFERED_BY: 234
  PREREQUISITE: 67 🆕
  CO_REQUISITE: 23 🆕
  COVERS_TOPIC: 312 🆕
  REQUIRES_SKILL: 156 🆕

Total: 375 nodes, 1,494 relationships
```

---

## 🎓 Learning Resources

### LangChain Graph Resources

- [LLMGraphTransformer Docs](https://python.langchain.com/docs/use_cases/graph/constructing)
- [Neo4j + LangChain Guide](https://neo4j.com/labs/genai-ecosystem/langchain/)

### Your Implementation

- Code: `rag-core/graph/builder_langchain.py`
- Testing: `rag-core/graph/TESTING_GUIDE.md`
- Config: `rag-core/utils/model_config.py`

---

**Ready to test!** 🎯

Next command:

```bash
python scripts/build_graph.py --clear --mode langchain
```
