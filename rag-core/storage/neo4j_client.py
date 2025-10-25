"""
Neo4j client for managing the knowledge graph.
Handles connections, queries, and graph operations.
"""

from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase, Driver, Session
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential


class Neo4jManager:
    """
    Manages Neo4j database connections and operations for the knowledge graph.

    This class handles:
    - Connection management to Neo4j AuraDB
    - Index and constraint creation
    - Node and relationship CRUD operations
    - Cypher query execution
    - Graph statistics
    """

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        database: str = "neo4j"
    ):
        """
        Initialize Neo4j connection.

        Args:
            uri: Neo4j connection URI (e.g., neo4j+s://xxx.databases.neo4j.io)
            username: Neo4j username (usually 'neo4j')
            password: Neo4j password
            database: Database name (default: 'neo4j')
        """
        self.uri = uri
        self.username = username
        self.database = database
        self._driver: Optional[Driver] = None

        # Connect immediately
        self._driver = GraphDatabase.driver(
            uri,
            auth=(username, password)
        )
        logger.info(f"Connected to Neo4j at {uri}")

    def close(self):
        """Close the database connection."""
        if self._driver:
            self._driver.close()
            logger.info("Neo4j connection closed")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def verify_connectivity(self) -> bool:
        """
        Verify connection to Neo4j.

        Returns:
            bool: True if connection is successful

        Raises:
            Exception: If connection fails
        """
        try:
            with self._driver.session(database=self.database) as session:
                result = session.run("RETURN 1 AS num")
                record = result.single()
                if record and record["num"] == 1:
                    logger.info("✓ Neo4j connectivity verified")
                    return True
        except Exception as e:
            logger.error(f"✗ Neo4j connectivity failed: {e}")
            raise

    def create_indexes_and_constraints(self):
        """
        Create indexes and constraints for optimal performance.

        Creates:
        - Unique constraints on node IDs
        - Indexes on frequently queried properties
        """
        queries = [
            # Constraints (ensure uniqueness)
            "CREATE CONSTRAINT course_id_unique IF NOT EXISTS FOR (c:Course) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT program_id_unique IF NOT EXISTS FOR (p:Program) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT semester_id_unique IF NOT EXISTS FOR (s:Semester) REQUIRE s.id IS UNIQUE",
            "CREATE CONSTRAINT department_id_unique IF NOT EXISTS FOR (d:Department) REQUIRE d.id IS UNIQUE",
            "CREATE CONSTRAINT person_id_unique IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT committee_id_unique IF NOT EXISTS FOR (c:Committee) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT location_id_unique IF NOT EXISTS FOR (l:Location) REQUIRE l.id IS UNIQUE",
            "CREATE CONSTRAINT contact_id_unique IF NOT EXISTS FOR (c:Contact) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT policy_id_unique IF NOT EXISTS FOR (p:Policy) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT scholarship_id_unique IF NOT EXISTS FOR (s:Scholarship) REQUIRE s.id IS UNIQUE",

            # Indexes (speed up lookups)
            "CREATE INDEX course_name_idx IF NOT EXISTS FOR (c:Course) ON (c.name)",
            "CREATE INDEX course_semester_idx IF NOT EXISTS FOR (c:Course) ON (c.semester)",
            "CREATE INDEX program_name_idx IF NOT EXISTS FOR (p:Program) ON (p.name)",
            "CREATE INDEX program_type_idx IF NOT EXISTS FOR (p:Program) ON (p.type)",
            "CREATE INDEX person_name_idx IF NOT EXISTS FOR (p:Person) ON (p.name)",
            "CREATE INDEX person_designation_idx IF NOT EXISTS FOR (p:Person) ON (p.designation)",
            "CREATE INDEX person_role_type_idx IF NOT EXISTS FOR (p:Person) ON (p.role_type)",
            "CREATE INDEX committee_name_idx IF NOT EXISTS FOR (c:Committee) ON (c.name)",
            "CREATE INDEX location_name_idx IF NOT EXISTS FOR (l:Location) ON (l.name)",
            "CREATE INDEX location_type_idx IF NOT EXISTS FOR (l:Location) ON (l.type)",
            "CREATE INDEX contact_phone_idx IF NOT EXISTS FOR (c:Contact) ON (c.phone)",
            "CREATE INDEX policy_name_idx IF NOT EXISTS FOR (p:Policy) ON (p.name)",
            "CREATE INDEX policy_category_idx IF NOT EXISTS FOR (p:Policy) ON (p.category)",
            "CREATE INDEX policy_section_idx IF NOT EXISTS FOR (p:Policy) ON (p.section)",
            "CREATE INDEX scholarship_name_idx IF NOT EXISTS FOR (s:Scholarship) ON (s.name)",
            "CREATE INDEX scholarship_provider_idx IF NOT EXISTS FOR (s:Scholarship) ON (s.provider)",
            "CREATE INDEX scholarship_type_idx IF NOT EXISTS FOR (s:Scholarship) ON (s.type)",
        ]

        with self._driver.session(database=self.database) as session:
            for query in queries:
                try:
                    session.run(query)
                    logger.debug(f"Executed: {query[:50]}...")
                except Exception as e:
                    # Constraint/index might already exist, that's okay
                    logger.debug(f"Skipped: {query[:50]}... ({e})")

        logger.info("✓ Indexes and constraints created")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a Cypher query and return results.

        Args:
            query: Cypher query string
            parameters: Query parameters

        Returns:
            List of result records as dictionaries

        Raises:
            Exception: If query execution fails
        """
        parameters = parameters or {}

        try:
            with self._driver.session(database=self.database) as session:
                result = session.run(query, parameters)
                records = [record.data() for record in result]
                return records
        except Exception as e:
            logger.error(f"Query execution failed: {e}\nQuery: {query[:100]}...")
            raise

    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a write transaction (CREATE, MERGE, DELETE, etc.).

        Args:
            query: Cypher write query
            parameters: Query parameters

        Returns:
            Summary of the write operation
        """
        parameters = parameters or {}

        def _write_tx(tx):
            result = tx.run(query, parameters)
            summary = result.consume()
            return {
                "nodes_created": summary.counters.nodes_created,
                "relationships_created": summary.counters.relationships_created,
                "properties_set": summary.counters.properties_set,
            }

        try:
            with self._driver.session(database=self.database) as session:
                summary = session.execute_write(_write_tx)
                return summary
        except Exception as e:
            logger.error(f"Write transaction failed: {e}\nQuery: {query[:100]}...")
            raise

    def create_node(
        self,
        label: str,
        properties: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a single node.

        Args:
            label: Node label (e.g., "Course", "Program")
            properties: Node properties

        Returns:
            Summary of creation
        """
        # Convert enum to string if needed
        label_str = label.value if hasattr(label, 'value') else str(label)
        query = f"CREATE (n:{label_str} $props)"
        return self.execute_write(query, {"props": properties})

    def merge_node(
        self,
        label: str,
        properties: Dict[str, Any],
        merge_keys: List[str]
    ) -> Dict[str, Any]:
        """
        Merge a node (create if not exists, update if exists).

        Args:
            label: Node label
            properties: Node properties
            merge_keys: Keys to use for matching (e.g., ["id"])

        Returns:
            Summary of merge operation
        """
        # Convert enum to string if needed
        label_str = label.value if hasattr(label, 'value') else str(label)

        # Build MERGE clause with merge keys
        merge_props = {k: properties[k] for k in merge_keys if k in properties}
        set_props = {k: v for k, v in properties.items() if k not in merge_keys}

        query = f"""
        MERGE (n:{label_str} {{"""
        query += ", ".join([f"{k}: $merge.{k}" for k in merge_props.keys()])
        query += "})"

        if set_props:
            query += "\nSET " + ", ".join([f"n.{k} = $set.{k}" for k in set_props.keys()])

        return self.execute_write(query, {"merge": merge_props, "set": set_props})

    def create_relationship(
        self,
        from_label: str,
        from_id: str,
        rel_type: str,
        to_label: str,
        to_id: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a relationship between two nodes.

        Args:
            from_label: Source node label
            from_id: Source node ID
            rel_type: Relationship type (e.g., "PART_OF")
            to_label: Target node label
            to_id: Target node ID
            properties: Relationship properties

        Returns:
            Summary of relationship creation
        """
        properties = properties or {}

        # Convert enums to strings if needed
        from_label_str = from_label.value if hasattr(from_label, 'value') else str(from_label)
        to_label_str = to_label.value if hasattr(to_label, 'value') else str(to_label)
        rel_type_str = rel_type.value if hasattr(rel_type, 'value') else str(rel_type)

        query = f"""
        MATCH (from:{from_label_str} {{id: $from_id}})
        MATCH (to:{to_label_str} {{id: $to_id}})
        MERGE (from)-[r:{rel_type_str}]->(to)
        """

        if properties:
            query += "SET " + ", ".join([f"r.{k} = $props.{k}" for k in properties.keys()])

        return self.execute_write(
            query,
            {"from_id": from_id, "to_id": to_id, "props": properties}
        )

    def get_graph_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the graph.

        Returns:
            Dictionary with node counts, relationship counts, etc.
        """
        stats = {}

        # Node counts by label
        node_query = """
        MATCH (n)
        RETURN labels(n)[0] AS label, count(n) AS count
        ORDER BY count DESC
        """
        node_results = self.execute_query(node_query)
        stats["nodes"] = {r["label"]: r["count"] for r in node_results}
        stats["total_nodes"] = sum(stats["nodes"].values())

        # Relationship counts by type
        rel_query = """
        MATCH ()-[r]->()
        RETURN type(r) AS type, count(r) AS count
        ORDER BY count DESC
        """
        rel_results = self.execute_query(rel_query)
        stats["relationships"] = {r["type"]: r["count"] for r in rel_results}
        stats["total_relationships"] = sum(stats["relationships"].values())

        return stats

    def clear_graph(self, confirm: bool = False):
        """
        Delete all nodes and relationships.

        Args:
            confirm: Must be True to actually delete (safety check)

        Raises:
            ValueError: If confirm is not True
        """
        if not confirm:
            raise ValueError("Must set confirm=True to clear graph")

        query = "MATCH (n) DETACH DELETE n"
        self.execute_write(query)
        logger.warning("⚠ Graph cleared - all nodes and relationships deleted")

    def export_to_cypher(self, output_path: str):
        """
        Export the entire graph as Cypher statements.

        Args:
            output_path: Path to write Cypher file
        """
        # Get all nodes
        nodes_query = """
        MATCH (n)
        RETURN n, labels(n) AS labels
        """
        nodes = self.execute_query(nodes_query)

        # Get all relationships
        rels_query = """
        MATCH (a)-[r]->(b)
        RETURN a.id AS from_id, labels(a)[0] AS from_label,
               type(r) AS rel_type, properties(r) AS rel_props,
               b.id AS to_id, labels(b)[0] AS to_label
        """
        rels = self.execute_query(rels_query)

        # Write Cypher file
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("// Neo4j Graph Export\n")
            f.write("// Generated by SRB RAG System\n\n")

            # Write node creation statements
            f.write("// ===== NODES =====\n\n")
            for node in nodes:
                label = node["labels"][0]
                props = node["n"]
                props_str = ", ".join([f"{k}: {repr(v)}" for k, v in props.items()])
                f.write(f"CREATE (:{label} {{{props_str}}});\n")

            f.write("\n// ===== RELATIONSHIPS =====\n\n")
            for rel in rels:
                from_label = rel["from_label"]
                from_id = rel["from_id"]
                to_label = rel["to_label"]
                to_id = rel["to_id"]
                rel_type = rel["rel_type"]

                f.write(
                    f"MATCH (a:{from_label} {{id: {repr(from_id)}}}), "
                    f"(b:{to_label} {{id: {repr(to_id)}}})\n"
                    f"CREATE (a)-[:{rel_type}]->(b);\n"
                )

        logger.info(f"✓ Graph exported to {output_path}")
