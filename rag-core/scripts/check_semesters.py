import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

driver = GraphDatabase.driver(
    os.getenv('NEO4J_URI'), 
    auth=(os.getenv('NEO4J_USERNAME'), os.getenv('NEO4J_PASSWORD'))
)

session = driver.session()

print("=== Semester Nodes ===")
result = session.run('MATCH (s:Semester) RETURN s.name as name, s.id as id')
for r in result:
    print(f"{r['name']} | {r['id']}")

print("\n=== Sample Courses with IN_SEMESTER ===")
result = session.run('MATCH (c:Course)-[:IN_SEMESTER]->(s:Semester) RETURN c.name as course, s.name as semester LIMIT 10')
for r in result:
    print(f"{r['course']} -> {r['semester']}")

print("\n=== Calculus Course Relationships ===")
result = session.run("""
    MATCH (c:Course)
    WHERE toLower(c.name) CONTAINS 'calculus'
    OPTIONAL MATCH (c)-[r]->(related)
    RETURN c.name as course, c.id as course_id, type(r) as relationship, 
           labels(related)[0] as related_type, related.name as related_name
    LIMIT 20
""")
for r in result:
    rel = r['relationship'] if r['relationship'] else 'NO_REL'
    related_type = r['related_type'] if r['related_type'] else 'N/A'
    related_name = r['related_name'] if r['related_name'] else ''
    print(f"{r['course']} --[{rel}]--> {related_type}: {related_name}")

print("\n=== Check BELONGS_TO relationships ===")
result = session.run('MATCH (c:Course)-[:BELONGS_TO]->(p:Program) RETURN c.name as course, p.name as program LIMIT 10')
count = 0
for r in result:
    print(f"{r['course']} -> {r['program']}")
    count += 1
print(f"Total BELONGS_TO relationships found: {count}")

session.close()
driver.close()
