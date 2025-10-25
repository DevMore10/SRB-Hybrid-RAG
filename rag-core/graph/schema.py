"""
Graph schema definitions for the Knowledge Graph.

Defines node types, relationships, and Cypher query templates for the SRB knowledge graph.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class NodeLabel(str, Enum):
    """Node labels in the knowledge graph."""
    COURSE = "Course"
    PROGRAM = "Program"
    SEMESTER = "Semester"
    DEPARTMENT = "Department"
    PERSON = "Person"
    COMMITTEE = "Committee"
    LOCATION = "Location"
    CONTACT = "Contact"
    POLICY = "Policy"
    SCHOLARSHIP = "Scholarship"


class RelationType(str, Enum):
    """Relationship types in the knowledge graph."""
    PART_OF = "PART_OF"  # Course -> Program
    IN_SEMESTER = "IN_SEMESTER"  # Course -> Semester
    PREREQUISITE = "PREREQUISITE"  # Course -> Course (prerequisite)
    IS_ELECTIVE_FOR = "IS_ELECTIVE_FOR"  # Course -> Program (elective)
    OFFERED_BY = "OFFERED_BY"  # Course/Program -> Department
    BELONGS_TO = "BELONGS_TO"  # Semester -> Program
    CHAIRS = "CHAIRS"  # Person -> Committee
    MEMBER_OF = "MEMBER_OF"  # Person -> Committee
    REPORTS_TO = "REPORTS_TO"  # Person -> Person
    HAS_CONTACT = "HAS_CONTACT"  # Location -> Contact
    PROVIDES_SERVICE = "PROVIDES_SERVICE"  # Location -> Service Type
    APPLIES_TO = "APPLIES_TO"  # Policy -> Program/Department
    ENFORCED_BY = "ENFORCED_BY"  # Policy -> Committee/Person
    RELATED_TO = "RELATED_TO"  # Policy -> Policy (related policies)
    ELIGIBLE_FOR = "ELIGIBLE_FOR"  # Person/Program -> Scholarship
    AWARDED_BY = "AWARDED_BY"  # Scholarship -> Organization/Committee


@dataclass
class CourseNode:
    """
    Represents a Course node in the knowledge graph.

    Attributes:
        id: Unique identifier (program_code + course_name + semester)
        name: Course name
        credits: Number of credits
        code: Course code (optional)
        semester: Semester identifier (e.g., "Semester I", "Semester II")
        is_elective: Whether this is an elective course
        program_id: ID of the program this course belongs to
        page_number: Page number in SRB where this course appears
    """
    id: str
    name: str
    credits: int
    semester: str
    is_elective: bool = False
    code: Optional[str] = None
    program_id: Optional[str] = None
    page_number: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "credits": self.credits,
            "semester": self.semester,
            "is_elective": self.is_elective,
            "code": self.code or "",
            "program_id": self.program_id or "",
            "page_number": self.page_number or 0,
        }


@dataclass
class ProgramNode:
    """
    Represents a Program node in the knowledge graph.

    Attributes:
        id: Unique identifier (type + name + batch)
        name: Program name (e.g., "Information Technology", "Computer Science")
        type: Program type (e.g., "B Tech", "M Tech", "MBA Tech", "Diploma")
        batch: Batch year (e.g., "2024-28", "2023-27")
        department: Department name
        total_credits: Total credits for the program (optional)
        duration_years: Duration in years
    """
    id: str
    name: str
    type: str
    batch: str
    department: str
    total_credits: Optional[int] = None
    duration_years: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "batch": self.batch,
            "department": self.department,
            "total_credits": self.total_credits or 0,
            "duration_years": self.duration_years or 0,
        }


@dataclass
class SemesterNode:
    """
    Represents a Semester node in the knowledge graph.

    Attributes:
        id: Unique identifier (e.g., "Semester_I", "Semester_II")
        name: Semester name (e.g., "Semester I")
        year_of_program: Year in program (1, 2, 3, etc.)
        academic_year: Academic year (e.g., "2024-25")
    """
    id: str
    name: str
    year_of_program: int
    academic_year: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "year_of_program": self.year_of_program,
            "academic_year": self.academic_year or "",
        }


@dataclass
class DepartmentNode:
    """
    Represents a Department node in the knowledge graph.

    Attributes:
        id: Unique identifier (normalized department name)
        name: Department name
        school: School name (if applicable)
    """
    id: str
    name: str
    school: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "school": self.school or "",
        }


# Cypher Query Templates
class CypherTemplates:
    """
    Cypher query templates for common graph operations.
    """

    @staticmethod
    def get_course_prerequisites(course_name: str) -> str:
        """Get all prerequisites for a course."""
        return f"""
        MATCH (c:Course {{name: $course_name}})<-[:PREREQUISITE]-(prereq:Course)
        RETURN prereq.name AS name, prereq.semester AS semester, prereq.credits AS credits
        ORDER BY prereq.semester
        """

    @staticmethod
    def get_courses_requiring_prerequisite(course_name: str) -> str:
        """Get all courses that require this course as prerequisite."""
        return f"""
        MATCH (c:Course {{name: $course_name}})-[:PREREQUISITE]->(dependent:Course)
        RETURN dependent.name AS name, dependent.semester AS semester, dependent.credits AS credits
        ORDER BY dependent.semester
        """

    @staticmethod
    def get_program_electives(program_id: str) -> str:
        """Get all elective courses for a program."""
        return f"""
        MATCH (c:Course)-[:IS_ELECTIVE_FOR]->(p:Program {{id: $program_id}})
        RETURN c.name AS name, c.semester AS semester, c.credits AS credits
        ORDER BY c.semester, c.name
        """

    @staticmethod
    def get_semester_courses(semester_name: str, program_id: str) -> str:
        """Get all courses in a specific semester for a program."""
        return f"""
        MATCH (c:Course)-[:IN_SEMESTER]->(s:Semester {{name: $semester_name}})
        MATCH (c)-[:PART_OF]->(p:Program {{id: $program_id}})
        RETURN c.name AS name, c.credits AS credits, c.is_elective AS is_elective
        ORDER BY c.name
        """

    @staticmethod
    def get_course_dependency_chain(course_name: str, max_hops: int = 3) -> str:
        """Get the full dependency chain for a course (multi-hop)."""
        return f"""
        MATCH path = (c1:Course)-[:PREREQUISITE*1..{max_hops}]->(c2:Course {{name: $course_name}})
        RETURN path
        """

    @staticmethod
    def get_courses_by_department(department_name: str) -> str:
        """Get all courses offered by a department."""
        return f"""
        MATCH (c:Course)-[:OFFERED_BY]->(d:Department {{name: $department_name}})
        RETURN c.name AS name, c.credits AS credits, c.semester AS semester
        ORDER BY c.semester, c.name
        """

    @staticmethod
    def find_courses_by_keyword(keyword: str) -> str:
        """Find courses containing a keyword in their name."""
        return f"""
        MATCH (c:Course)
        WHERE toLower(c.name) CONTAINS toLower($keyword)
        RETURN c.name AS name, c.credits AS credits, c.semester AS semester,
               c.program_id AS program_id, c.is_elective AS is_elective
        ORDER BY c.name
        """

    @staticmethod
    def get_program_structure(program_id: str) -> str:
        """Get complete course structure for a program."""
        return f"""
        MATCH (c:Course)-[:PART_OF]->(p:Program {{id: $program_id}})
        MATCH (c)-[:IN_SEMESTER]->(s:Semester)
        RETURN s.name AS semester,
               collect({{name: c.name, credits: c.credits, is_elective: c.is_elective}}) AS courses
        ORDER BY s.year_of_program
        """

    @staticmethod
    def compare_program_electives(program_id1: str, program_id2: str) -> str:
        """Compare elective offerings between two programs."""
        return f"""
        MATCH (c1:Course)-[:IS_ELECTIVE_FOR]->(p1:Program {{id: $program_id1}})
        MATCH (c2:Course)-[:IS_ELECTIVE_FOR]->(p2:Program {{id: $program_id2}})
        RETURN p1.name AS program1, collect(DISTINCT c1.name) AS electives1,
               p2.name AS program2, collect(DISTINCT c2.name) AS electives2
        """


# Helper functions for ID generation
def generate_course_id(program_id: str, course_name: str, semester: str) -> str:
    """
    Generate a unique course ID.

    Args:
        program_id: Program identifier
        course_name: Course name
        semester: Semester name

    Returns:
        Unique course ID
    """
    # Normalize and create ID
    normalized_name = course_name.lower().replace(" ", "_").replace("/", "_")
    normalized_semester = semester.lower().replace(" ", "_")
    return f"{program_id}_{normalized_semester}_{normalized_name}"


def generate_program_id(program_type: str, program_name: str, batch: str) -> str:
    """
    Generate a unique program ID.

    Args:
        program_type: Program type (e.g., "B Tech")
        program_name: Program name (e.g., "Information Technology")
        batch: Batch year (e.g., "2024-28")

    Returns:
        Unique program ID
    """
    normalized_type = program_type.lower().replace(" ", "_")
    normalized_name = program_name.lower().replace(" ", "_")
    normalized_batch = batch.replace("-", "_")
    return f"{normalized_type}_{normalized_name}_{normalized_batch}"


def generate_semester_id(semester_name: str) -> str:
    """
    Generate a unique semester ID.

    Args:
        semester_name: Semester name (e.g., "Semester I")

    Returns:
        Unique semester ID
    """
    return semester_name.lower().replace(" ", "_")


def generate_department_id(department_name: str) -> str:
    """
    Generate a unique department ID.

    Args:
        department_name: Department name

    Returns:
        Unique department ID
    """
    return department_name.lower().replace(" ", "_").replace("&", "and")


@dataclass
class PersonNode:
    """
    Represents a Person node in the knowledge graph.

    Attributes:
        id: Unique identifier (normalized name)
        name: Full name
        designation: Job title/role
        email: Email address (optional)
        contact: Phone number (optional)
        department: Department name (optional)
        role_type: Type of role (e.g., "Faculty", "Staff", "Administrator")
    """
    id: str
    name: str
    designation: str
    email: Optional[str] = None
    contact: Optional[str] = None
    department: Optional[str] = None
    role_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "designation": self.designation,
            "email": self.email or "",
            "contact": self.contact or "",
            "department": self.department or "",
            "role_type": self.role_type or "",
        }


@dataclass
class CommitteeNode:
    """
    Represents a Committee node in the knowledge graph.

    Attributes:
        id: Unique identifier (normalized committee name)
        name: Committee name
        purpose: Committee purpose/description (optional)
        page_number: Page number in SRB where this committee appears
    """
    id: str
    name: str
    purpose: Optional[str] = None
    page_number: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "purpose": self.purpose or "",
            "page_number": self.page_number or 0,
        }


def generate_person_id(name: str) -> str:
    """
    Generate a unique person ID from name.

    Args:
        name: Person's full name

    Returns:
        Unique person ID
    """
    import re
    # Remove titles like Dr., Prof., Mr., Ms., etc.
    name_clean = re.sub(r'^(Dr\.|Prof\.|Mr\.|Ms\.|Mrs\.)\s+', '', name, flags=re.IGNORECASE)
    # Normalize: lowercase, replace spaces with underscores, remove special chars
    normalized = name_clean.lower().replace(" ", "_")
    normalized = re.sub(r'[^a-z0-9_]', '', normalized)
    return f"person_{normalized}"


def generate_committee_id(committee_name: str) -> str:
    """
    Generate a unique committee ID.

    Args:
        committee_name: Committee name

    Returns:
        Unique committee ID
    """
    normalized = committee_name.lower().replace(" ", "_").replace("&", "and")
    normalized = normalized.replace("-", "_").replace("/", "_")
    return f"committee_{normalized}"


@dataclass
class LocationNode:
    """
    Represents a Location node in the knowledge graph.

    Attributes:
        id: Unique identifier (normalized name)
        name: Location name (e.g., "Juhu Police Station")
        type: Location type (e.g., "Police", "Fire Brigade", "Hospital")
        area: Area/locality (e.g., "Juhu", "Vile Parle")
        address: Full address (optional)
    """
    id: str
    name: str
    type: str
    area: Optional[str] = None
    address: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "area": self.area or "",
            "address": self.address or "",
        }


@dataclass
class ContactNode:
    """
    Represents a Contact node in the knowledge graph.

    Attributes:
        id: Unique identifier
        phone: Phone number
        contact_type: Type of contact (e.g., "emergency", "helpline")
        description: Description (optional)
    """
    id: str
    phone: str
    contact_type: str = "general"
    description: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "phone": self.phone,
            "contact_type": self.contact_type,
            "description": self.description or "",
        }


def generate_location_id(location_name: str) -> str:
    """
    Generate a unique location ID from name.

    Args:
        location_name: Location name

    Returns:
        Unique location ID
    """
    import re
    normalized = location_name.lower().replace(" ", "_")
    normalized = re.sub(r'[^a-z0-9_]', '', normalized)
    return f"location_{normalized}"


def generate_contact_id(phone: str) -> str:
    """
    Generate a unique contact ID from phone number.

    Args:
        phone: Phone number

    Returns:
        Unique contact ID
    """
    import re
    # Remove all non-digits
    digits_only = re.sub(r'\D', '', phone)
    return f"contact_{digits_only}"


@dataclass
class PolicyNode:
    """
    Represents a Policy node in the knowledge graph.

    Attributes:
        id: Unique identifier (normalized policy name)
        name: Policy name
        category: Policy category (e.g., "Attendance", "Examination", "Academic")
        description: Policy description/summary
        page_number: Page number in SRB document
        section: Section number (e.g., "3.2", "4.1")
        content: Full policy text content
        applies_to: Who the policy applies to (e.g., "All Students", "B.Tech")
        metadata: Additional metadata
    """
    id: str
    name: str
    category: str
    description: Optional[str] = None
    page_number: Optional[int] = None
    section: Optional[str] = None
    content: Optional[str] = None
    applies_to: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description or "",
            "page_number": self.page_number or 0,
            "section": self.section or "",
            "content": self.content or "",
            "applies_to": self.applies_to or "",
        }


def generate_policy_id(policy_name: str) -> str:
    """
    Generate a unique policy ID from name.

    Args:
        policy_name: Policy name

    Returns:
        Unique policy ID
    """
    import re
    normalized = policy_name.lower().replace(" ", "_")
    normalized = re.sub(r'[^a-z0-9_]', '', normalized)
    return f"policy_{normalized}"


@dataclass
class ScholarshipNode:
    """
    Represents a Scholarship node in the knowledge graph.

    Attributes:
        id: Unique identifier (normalized scholarship name)
        name: Scholarship name
        provider: Provider/awarding organization
        type: Scholarship type (Merit, Need-based, Merit-cum-Means, etc.)
        description: Scholarship description
        eligibility: Eligibility criteria
        amount: Scholarship amount (optional)
        website: Application website/URL (optional)
        metadata: Additional metadata
    """
    id: str
    name: str
    provider: str
    type: str = "General"
    description: Optional[str] = None
    eligibility: Optional[str] = None
    amount: Optional[str] = None
    website: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Neo4j."""
        return {
            "id": self.id,
            "name": self.name,
            "provider": self.provider,
            "type": self.type,
            "description": self.description or "",
            "eligibility": self.eligibility or "",
            "amount": self.amount or "",
            "website": self.website or "",
        }


def generate_scholarship_id(scholarship_name: str) -> str:
    """
    Generate a unique scholarship ID from name.

    Args:
        scholarship_name: Scholarship name

    Returns:
        Unique scholarship ID
    """
    import re
    normalized = scholarship_name.lower().replace(" ", "_")
    normalized = re.sub(r'[^a-z0-9_]', '', normalized)
    return f"scholarship_{normalized}"
