"""
Committee Parser - Extracts people and committees from SRB data.

Parses committee tables to extract Person and Committee nodes with relationships.
"""

import re
from typing import List, Dict, Any, Set, Tuple, Optional
from loguru import logger

from graph.schema import (
    PersonNode,
    CommitteeNode,
    generate_person_id,
    generate_committee_id,
)


class CommitteeParser:
    """
    Parses committee data from SRB JSON.

    Extracts Person nodes (faculty, staff, administrators) and Committee nodes
    from committee tables on pages 31-37.
    """

    def __init__(self):
        """Initialize the committee parser."""
        self.people: List[PersonNode] = []
        self.committees: List[CommitteeNode] = []
        self.relationships: List[Tuple[str, str, str]] = []  # (person_id, rel_type, committee_id)

        # Track created entities to avoid duplicates
        self._person_ids: Set[str] = set()
        self._committee_ids: Set[str] = set()

    # Known committee mapping based on chairpersons (from SRB pages 31-32)
    COMMITTEE_MAPPING = {
        "Dr. Bala Krishnamoorthy": ("University Level Anti-Ragging Squad", 31),
        "Prof. Sangita Kher": ("Internal Complaints Committee", 31),
        "Dr. Meena Galliara": ("Women Grievance Redressal Cell", 32),
        "Dr. Hari Kumar Iyer": ("University Student Grievance Redressal Committee", 32),
        "Dr. Meena Chintamaneni": ("Caste Based Discrimination Committee (SC/ST/OBC)", 32),
    }

    def extract_committee_name(self, text: str) -> Optional[str]:
        """
        Extract committee name from heading or table text.

        Args:
            text: Text containing committee name

        Returns:
            Committee name or None
        """
        # Common patterns for committee names
        patterns = [
            r"(?:Anti[- ])?Ragging\s+(?:Squad|Committee)",
            r"Internal\s+Complaint(?:s)?\s+Committee",
            r"Student\s+Grievance\s+(?:Redressal\s+)?Committee",
            r"Disciplinary\s+Committee",
            r"Women(?:'s)?\s+Grievance\s+(?:Redressal\s+)?(?:Cell|Committee)",
            r"University\s+Level",  # For University Level Anti-Ragging Squad
            r"Caste\s+Based\s+Discrimination",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)

        return None

    def infer_committee_from_chairperson(self, chairperson_name: str, page_number: int) -> Optional[str]:
        """
        Infer committee name from chairperson based on known mappings.

        Args:
            chairperson_name: Name of the chairperson
            page_number: Page number

        Returns:
            Committee name or None
        """
        # Normalize name for comparison
        normalized_chair = re.sub(r'(Dr\.|Prof\.|Mr\.|Ms\.|Mrs\.)\s+', '', chairperson_name, flags=re.IGNORECASE)
        normalized_chair = normalized_chair.split(',')[0].strip()  # Remove designations after comma

        for known_chair, (committee_name, known_page) in self.COMMITTEE_MAPPING.items():
            known_normalized = re.sub(r'(Dr\.|Prof\.|Mr\.|Ms\.|Mrs\.)\s+', '', known_chair, flags=re.IGNORECASE)

            # Check if names match and page is close
            if known_normalized.lower() in normalized_chair.lower() or normalized_chair.lower() in known_normalized.lower():
                if abs(page_number - known_page) <= 1:  # Allow +/- 1 page tolerance
                    return committee_name

        return None

    def parse_committee_table(
        self,
        table: Dict[str, Any],
        page_number: int,
        committee_name: Optional[str] = None
    ) -> Tuple[List[PersonNode], Optional[CommitteeNode]]:
        """
        Parse a committee table to extract people and committee info.

        Args:
            table: Table dictionary from JSON
            page_number: Page number
            committee_name: Pre-identified committee name (optional)

        Returns:
            Tuple of (list of PersonNode objects, CommitteeNode or None)
        """
        people = []
        rows = table.get("rows", [])

        if len(rows) < 2:
            return people, None

        # Try to identify committee from first row if not provided
        if not committee_name:
            header_text = " ".join(str(cell) for cell in rows[0])
            committee_name = self.extract_committee_name(header_text)

        # Create committee node if we have a name
        committee_node = None
        if committee_name:
            committee_id = generate_committee_id(committee_name)
            if committee_id not in self._committee_ids:
                committee_node = CommitteeNode(
                    id=committee_id,
                    name=committee_name,
                    page_number=page_number
                )
                self.committees.append(committee_node)
                self._committee_ids.add(committee_id)
            else:
                # Find existing committee
                committee_node = next(
                    (c for c in self.committees if c.id == committee_id),
                    None
                )

        # Parse member rows
        # Expected columns: Sr. No, Name, Designation, Email, Contact
        # NOTE: Row 0 often contains BOTH headers AND first person data in same row
        chairperson_name = None

        # Check if row 0 has data embedded in headers
        start_row = 1
        if len(rows) > 0:
            first_row = rows[0]
            # Check if row 0 contains actual person data (look across all cells)
            row_text = " ".join(str(cell).lower() for cell in first_row)
            # If we see titles + chairperson together, this row has data
            if ("chairperson" in row_text or "member" in row_text) and ("dr." in row_text or "prof." in row_text or "mr." in row_text or "ms." in row_text):
                start_row = 0

        for row in rows[start_row:]:
            if not row or len(row) < 2:
                continue

            # Skip pure header rows
            first_cell = str(row[0]).strip().lower()
            if first_cell in ["sr. no.", "sr. no"] and "dr." not in first_cell and "prof." not in first_cell:
                continue

            # Extract person details
            # Column structure varies, but typically:
            # [Sr. No, Name, Designation, Email, Contact]
            # or [Name, Designation, Email, Contact] (no Sr. No)

            name = ""
            designation = ""
            email = ""
            contact = ""

            # Determine structure
            if len(row) >= 5:
                # Has Sr. No
                name = str(row[1]).strip()
                designation = str(row[2]).strip()
                email = str(row[3]).strip() if len(row) > 3 else ""
                contact = str(row[4]).strip() if len(row) > 4 else ""
            elif len(row) >= 4:
                # No Sr. No
                name = str(row[0]).strip()
                designation = str(row[1]).strip()
                email = str(row[2]).strip() if len(row) > 2 else ""
                contact = str(row[3]).strip() if len(row) > 3 else ""
            elif len(row) >= 2:
                # Minimal structure (name, designation)
                name = str(row[0]).strip()
                designation = str(row[1]).strip()

            # Handle header+data combined rows (e.g., "Name<br/>Prof. Sangita Kher")
            # Split by <br/> and take the part AFTER the header
            if "<br/>" in name or "<br>" in name:
                parts = re.split(r'<br/?>', name)
                # Take the last non-empty part (the actual data)
                name = next((p.strip() for p in reversed(parts) if p.strip() and p.strip().lower() not in ["name", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9."]), name)

            if "<br/>" in designation or "<br>" in designation:
                parts = re.split(r'<br/?>', designation)
                designation = next((p.strip() for p in reversed(parts) if p.strip() and p.strip().lower() not in ["designation", ""]), designation)

            # Skip if no valid name
            if not name or name.isdigit() or len(name) < 3:
                continue

            # Clean up name (remove remaining line breaks, extra spaces)
            name = re.sub(r'<br/?>', ' ', name)
            name = re.sub(r'\s+', ' ', name).strip()

            # Clean designation
            designation = re.sub(r'<br/?>', ' ', designation)
            designation = re.sub(r'\s+', ' ', designation).strip()

            # Skip invalid entries
            if not designation or designation.lower() in ["designation", "", "name"]:
                continue

            # Check if this is the chairperson (first member with Chair* designation)
            if not chairperson_name and ("chair" in designation.lower() or "i/c dean" in designation.lower()):
                chairperson_name = name

            # Determine role type from designation
            role_type = self._infer_role_type(designation)

            # Generate person ID
            person_id = generate_person_id(name)

            # Create or update person node
            if person_id not in self._person_ids:
                person = PersonNode(
                    id=person_id,
                    name=name,
                    designation=designation,
                    email=email if email and "@" in email else None,
                    contact=contact if contact and len(contact) > 5 else None,
                    role_type=role_type,
                )
                people.append(person)
                self.people.append(person)
                self._person_ids.add(person_id)

                # Create relationship if committee exists
                if committee_node:
                    # Determine relationship type based on designation
                    if "chair" in designation.lower() or "i/c dean" in designation.lower():
                        rel_type = "CHAIRS"
                    else:
                        rel_type = "MEMBER_OF"

                    self.relationships.append((person_id, rel_type, committee_node.id))

        # If we still don't have a committee name but have a chairperson, try to infer it
        if not committee_node and chairperson_name:
            inferred_committee = self.infer_committee_from_chairperson(chairperson_name, page_number)
            if inferred_committee:
                committee_id = generate_committee_id(inferred_committee)
                if committee_id not in self._committee_ids:
                    committee_node = CommitteeNode(
                        id=committee_id,
                        name=inferred_committee,
                        page_number=page_number
                    )
                    self.committees.append(committee_node)
                    self._committee_ids.add(committee_id)

                    # Now create relationships for all people in this table
                    for person in people:
                        if "chair" in person.designation.lower():
                            rel_type = "CHAIRS"
                        else:
                            rel_type = "MEMBER_OF"
                        self.relationships.append((person.id, rel_type, committee_node.id))

        return people, committee_node

    def _infer_role_type(self, designation: str) -> str:
        """
        Infer role type from designation.

        Args:
            designation: Job title/role

        Returns:
            Role type (Faculty, Staff, Administrator, Leadership)
        """
        designation_lower = designation.lower()

        if any(title in designation_lower for title in ["professor", "faculty", "hod", "dean"]):
            return "Faculty"
        elif any(title in designation_lower for title in ["vice chancellor", "pro vice-chancellor", "registrar"]):
            return "Leadership"
        elif any(title in designation_lower for title in ["deputy registrar", "officer", "dy. registrar", "additional registrar"]):
            return "Administrator"
        else:
            return "Staff"

    def parse_leadership_table(
        self,
        table: Dict[str, Any],
        page_number: int
    ) -> List[PersonNode]:
        """
        Parse university leadership table (Page 37).

        Args:
            table: Table dictionary from JSON
            page_number: Page number

        Returns:
            List of PersonNode objects
        """
        people = []
        rows = table.get("rows", [])

        if len(rows) < 2:
            return people

        # Skip header row
        for row in rows[1:]:
            if not row or len(row) < 2:
                continue

            name = str(row[0]).strip()
            designation = str(row[1]).strip()

            # Skip invalid entries
            if not name or not designation or name.lower() in ["name", ""]:
                continue

            # Clean up
            name = re.sub(r'<br/?>', ' ', name)
            name = re.sub(r'\s+', ' ', name).strip()
            designation = re.sub(r'<br/?>', ' ', designation)
            designation = re.sub(r'\s+', ' ', designation).strip()

            # Generate person ID
            person_id = generate_person_id(name)

            # Create person node
            if person_id not in self._person_ids:
                person = PersonNode(
                    id=person_id,
                    name=name,
                    designation=designation,
                    role_type="Leadership",
                )
                people.append(person)
                self.people.append(person)
                self._person_ids.add(person_id)

        return people

    def identify_reporting_relationships(self):
        """
        Identify reporting relationships based on organizational hierarchy.

        Creates REPORTS_TO relationships:
        - Faculty/Staff -> HOD/Dean
        - HOD/Dean -> Pro Vice-Chancellor
        - Pro Vice-Chancellor -> Vice Chancellor
        """
        # Find key positions
        vice_chancellor = None
        pro_vice_chancellors = []
        deans = []
        hods = []

        for person in self.people:
            designation_lower = person.designation.lower()

            if "vice chancellor" in designation_lower and "pro" not in designation_lower:
                vice_chancellor = person
            elif "pro vice-chancellor" in designation_lower:
                pro_vice_chancellors.append(person)
            elif "dean" in designation_lower or "i/c dean" in designation_lower:
                deans.append(person)
            elif "hod" in designation_lower or "head" in designation_lower:
                hods.append(person)

        # Create reporting relationships
        # Pro VCs report to VC
        if vice_chancellor:
            for pvc in pro_vice_chancellors:
                self.relationships.append((pvc.id, "REPORTS_TO", vice_chancellor.id))

            # Deans report to VC (or Pro VC if exists)
            for dean in deans:
                if pro_vice_chancellors:
                    self.relationships.append((dean.id, "REPORTS_TO", pro_vice_chancellors[0].id))
                else:
                    self.relationships.append((dean.id, "REPORTS_TO", vice_chancellor.id))

        logger.info(f"Created {len(self.relationships)} reporting relationships")

    def get_stats(self) -> Dict[str, int]:
        """Get parser statistics."""
        return {
            "people": len(self.people),
            "committees": len(self.committees),
            "relationships": len(self.relationships),
        }
