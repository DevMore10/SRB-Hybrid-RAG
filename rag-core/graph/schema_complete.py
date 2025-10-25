"""
Complete Knowledge Graph Schema for NMIMS Student Resource Book.

Extends the course-centric schema to include:
- People & Roles (Faculty, Staff, Committees)
- Organizational Structure (Schools, Departments, Offices)
- Events & Deadlines
- Forms & Processes
- Contacts & Locations
- Policies & Rules
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime, date


# ==================== ENUMS ====================

class NodeLabel(str, Enum):
    """All node types in the complete knowledge graph."""
    # Academic entities
    COURSE = "Course"
    PROGRAM = "Program"
    SEMESTER = "Semester"
    DEPARTMENT = "Department"
    SCHOOL = "School"

    # People & Roles
    PERSON = "Person"
    FACULTY = "Faculty"
    STAFF = "Staff"
    COMMITTEE = "Committee"

    # Administrative
    OFFICE = "Office"
    FORM = "Form"
    PROCESS = "Process"
    POLICY = "Policy"
    RULE = "Rule"

    # Events & Time
    EVENT = "Event"
    DEADLINE = "Deadline"
    ACADEMIC_YEAR = "AcademicYear"

    # Resources & Locations
    LOCATION = "Location"
    FACILITY = "Facility"
    CONTACT = "Contact"
    SCHOLARSHIP = "Scholarship"


class RelationType(str, Enum):
    """All relationship types."""
    # Course relationships
    PART_OF = "PART_OF"
    IN_SEMESTER = "IN_SEMESTER"
    PREREQUISITE = "PREREQUISITE"
    IS_ELECTIVE_FOR = "IS_ELECTIVE_FOR"

    # Organizational relationships
    OFFERED_BY = "OFFERED_BY"
    BELONGS_TO = "BELONGS_TO"
    REPORTS_TO = "REPORTS_TO"
    WORKS_AT = "WORKS_AT"

    # People relationships
    TEACHES = "TEACHES"
    ADVISES = "ADVISES"
    CHAIRS = "CHAIRS"
    MEMBER_OF = "MEMBER_OF"
    COORDINATED_BY = "COORDINATED_BY"

    # Process relationships
    HANDLES = "HANDLES"
    REQUIRES_FORM = "REQUIRES_FORM"
    SUBMITS_TO = "SUBMITS_TO"
    APPROVED_BY = "APPROVED_BY"
    ELIGIBLE_FOR = "ELIGIBLE_FOR"

    # Policy relationships
    APPLIES_TO = "APPLIES_TO"
    GOVERNED_BY = "GOVERNED_BY"
    ENFORCED_BY = "ENFORCED_BY"

    # Event relationships
    SCHEDULED_ON = "SCHEDULED_ON"
    OCCURS_AT = "OCCURS_AT"
    APPLICABLE_FOR = "APPLICABLE_FOR"

    # Contact relationships
    CONTACTED_AT = "CONTACTED_AT"
    HAS_CONTACT = "HAS_CONTACT"
    LOCATED_AT = "LOCATED_AT"


class PersonRole(str, Enum):
    """Roles a person can have."""
    FACULTY = "Faculty"
    PROFESSOR = "Professor"
    ASSOCIATE_PROFESSOR = "Associate Professor"
    ASSISTANT_PROFESSOR = "Assistant Professor"
    DEAN = "Dean"
    HOD = "Head of Department"
    COORDINATOR = "Coordinator"
    REGISTRAR = "Registrar"
    DIRECTOR = "Director"
    LIBRARIAN = "Librarian"
    ADMIN_STAFF = "Administrative Staff"


# ==================== ACADEMIC NODES ====================

@dataclass
class CourseNode:
    """Course entity (already exists, keeping for reference)."""
    id: str
    name: str
    credits: int
    semester: str
    code: Optional[str] = None
    is_elective: bool = False
    program_id: Optional[str] = None
    page_number: Optional[int] = None


@dataclass
class ProgramNode:
    """Program entity."""
    id: str
    name: str
    type: str  # B Tech, M Tech, Diploma, etc.
    batch: str
    department: str
    duration_years: Optional[int] = None
    total_credits: Optional[int] = None


@dataclass
class SchoolNode:
    """School/Faculty entity."""
    id: str
    name: str  # e.g., "School of Technology"
    dean: Optional[str] = None  # Person ID
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


@dataclass
class DepartmentNode:
    """Department entity."""
    id: str
    name: str
    school_id: Optional[str] = None
    hod: Optional[str] = None  # Person ID
    contact_email: Optional[str] = None


# ==================== PEOPLE NODES ====================

@dataclass
class PersonNode:
    """Person entity (Faculty, Staff, Admin)."""
    id: str
    name: str
    role: PersonRole
    email: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[str] = None
    office_location: Optional[str] = None
    designation: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role.value if hasattr(self.role, 'value') else self.role,
            "email": self.email or "",
            "phone": self.phone or "",
            "department_id": self.department_id or "",
            "office_location": self.office_location or "",
            "designation": self.designation or "",
        }


@dataclass
class CommitteeNode:
    """Committee entity (Anti-Ragging, Grievance, etc.)."""
    id: str
    name: str
    purpose: str
    chairperson_id: Optional[str] = None  # Person ID
    members: List[str] = field(default_factory=list)  # List of Person IDs
    contact_email: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "purpose": self.purpose,
            "chairperson_id": self.chairperson_id or "",
            "contact_email": self.contact_email or "",
        }


# ==================== ADMINISTRATIVE NODES ====================

@dataclass
class OfficeNode:
    """Office/Department entity."""
    id: str
    name: str  # e.g., "Examination Office", "Accounts Office"
    location: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    head_id: Optional[str] = None  # Person ID

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location or "",
            "contact_email": self.contact_email or "",
            "contact_phone": self.contact_phone or "",
            "head_id": self.head_id or "",
        }


@dataclass
class FormNode:
    """Form/Document entity."""
    id: str
    name: str
    purpose: str
    office_id: Optional[str] = None  # Which office handles it
    submission_deadline: Optional[str] = None
    required_documents: List[str] = field(default_factory=list)
    eligibility_criteria: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "purpose": self.purpose,
            "office_id": self.office_id or "",
            "submission_deadline": self.submission_deadline or "",
            "eligibility_criteria": self.eligibility_criteria or "",
        }


@dataclass
class ProcessNode:
    """Process/Procedure entity."""
    id: str
    name: str  # e.g., "Leave Application Process", "Exam Re-evaluation"
    description: str
    steps: List[str] = field(default_factory=list)
    handling_office_id: Optional[str] = None
    duration_days: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "handling_office_id": self.handling_office_id or "",
            "duration_days": self.duration_days or 0,
        }


# ==================== POLICY NODES ====================

@dataclass
class PolicyNode:
    """Policy entity."""
    id: str
    name: str
    category: str  # e.g., "Attendance", "Grading", "Discipline"
    description: str
    applies_to: List[str] = field(default_factory=list)  # Program IDs or "All"
    enforced_by: Optional[str] = None  # Office/Committee ID
    page_reference: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "enforced_by": self.enforced_by or "",
            "page_reference": self.page_reference or 0,
        }


@dataclass
class RuleNode:
    """Rule entity (specific rule under a policy)."""
    id: str
    name: str
    policy_id: str
    description: str
    violation_consequence: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "policy_id": self.policy_id,
            "description": self.description,
            "violation_consequence": self.violation_consequence or "",
        }


# ==================== EVENT NODES ====================

@dataclass
class EventNode:
    """Event entity (academic calendar events)."""
    id: str
    name: str
    event_type: str  # e.g., "Exam", "Holiday", "Registration", "Semester Start"
    start_date: Optional[str] = None  # ISO format: YYYY-MM-DD
    end_date: Optional[str] = None
    applies_to: List[str] = field(default_factory=list)  # Program IDs or "All"
    location: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "event_type": self.event_type,
            "start_date": self.start_date or "",
            "end_date": self.end_date or "",
            "location": self.location or "",
        }


@dataclass
class DeadlineNode:
    """Deadline entity."""
    id: str
    name: str
    deadline_date: str  # ISO format
    related_process_id: Optional[str] = None
    applies_to: List[str] = field(default_factory=list)
    penalty_for_late: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "deadline_date": self.deadline_date,
            "related_process_id": self.related_process_id or "",
            "penalty_for_late": self.penalty_for_late or "",
        }


# ==================== RESOURCE NODES ====================

@dataclass
class LocationNode:
    """Physical location entity."""
    id: str
    name: str
    building: Optional[str] = None
    floor: Optional[str] = None
    campus: Optional[str] = None  # Mumbai, Navi Mumbai, Shirpur
    type: Optional[str] = None  # Office, Classroom, Lab, Library

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "building": self.building or "",
            "floor": self.floor or "",
            "campus": self.campus or "",
            "type": self.type or "",
        }


@dataclass
class ContactNode:
    """Contact information entity."""
    id: str
    entity_id: str  # ID of Person/Office/Department
    contact_type: str  # Email, Phone, Extension
    value: str  # actual email/phone

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "entity_id": self.entity_id,
            "contact_type": self.contact_type,
            "value": self.value,
        }


@dataclass
class ScholarshipNode:
    """Scholarship entity."""
    id: str
    name: str
    amount: Optional[float] = None
    eligibility_criteria: Optional[str] = None
    application_process_id: Optional[str] = None
    deadline_id: Optional[str] = None
    contact_office_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "amount": self.amount or 0.0,
            "eligibility_criteria": self.eligibility_criteria or "",
            "application_process_id": self.application_process_id or "",
            "deadline_id": self.deadline_id or "",
            "contact_office_id": self.contact_office_id or "",
        }


# ==================== HELPER FUNCTIONS ====================

def generate_person_id(name: str) -> str:
    """Generate unique person ID."""
    return f"person_{name.lower().replace(' ', '_').replace('.', '')}"


def generate_office_id(name: str) -> str:
    """Generate unique office ID."""
    return f"office_{name.lower().replace(' ', '_')}"


def generate_committee_id(name: str) -> str:
    """Generate unique committee ID."""
    return f"committee_{name.lower().replace(' ', '_')}"


def generate_policy_id(name: str) -> str:
    """Generate unique policy ID."""
    return f"policy_{name.lower().replace(' ', '_')}"


def generate_event_id(name: str, date: str) -> str:
    """Generate unique event ID."""
    return f"event_{name.lower().replace(' ', '_')}_{date.replace('-', '')}"


def generate_location_id(name: str) -> str:
    """Generate unique location ID."""
    return f"location_{name.lower().replace(' ', '_')}"
