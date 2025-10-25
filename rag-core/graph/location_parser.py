"""
Location Parser - Extracts locations and contacts from SRB data.

Parses emergency contact tables to extract Location and Contact nodes.
"""

import re
from typing import List, Dict, Any, Set, Tuple
from loguru import logger

from graph.schema import (
    LocationNode,
    ContactNode,
    generate_location_id,
    generate_contact_id,
)


class LocationParser:
    """
    Parses location and contact data from SRB JSON.

    Extracts Location nodes (police stations, fire brigades, hospitals) and
    Contact nodes (phone numbers) from emergency contact table on page 36.
    """

    def __init__(self):
        """Initialize the location parser."""
        self.locations: List[LocationNode] = []
        self.contacts: List[ContactNode] = []
        self.relationships: List[Tuple[str, str, str]] = []  # (location_id, rel_type, contact_id)

        # Track created entities to avoid duplicates
        self._location_ids: Set[str] = set()
        self._contact_ids: Set[str] = set()

    def parse_emergency_contacts_table(
        self,
        table: Dict[str, Any],
        page_number: int
    ) -> Tuple[List[LocationNode], List[ContactNode]]:
        """
        Parse emergency contacts table to extract locations and contacts.

        Args:
            table: Table dictionary from JSON
            page_number: Page number

        Returns:
            Tuple of (list of LocationNode objects, list of ContactNode objects)
        """
        locations = []
        contacts = []
        rows = table.get("rows", [])

        if len(rows) < 2:
            return locations, contacts

        current_category = None

        for row in rows:
            if not row or len(row) < 1:
                continue

            # Get the first cell (location/category name)
            first_cell = str(row[0]).strip()

            # Clean up
            first_cell = re.sub(r'<br/?>', ' ', first_cell)
            first_cell = re.sub(r'\s+', ' ', first_cell).strip()

            # Skip empty or header rows
            if not first_cell or first_cell.lower() in ["agency", ""]:
                continue

            # Check if this is a category header (e.g., "Police", "Fire Brigade")
            is_category = self._is_category_header(first_cell)

            if is_category:
                current_category = first_cell
                logger.debug(f"Found category: {current_category}")
                continue

            # This is a location entry
            location_name = first_cell
            location_type = current_category if current_category else "Emergency Service"

            # Extract area from location name
            area = self._extract_area(location_name)

            # Extract contact numbers from remaining cells
            contact_numbers = []
            for cell in row[1:]:
                cell_str = str(cell).strip()
                if cell_str:
                    # Clean and extract phone numbers
                    numbers = self._extract_phone_numbers(cell_str)
                    contact_numbers.extend(numbers)

            # Skip if this is just "Disaster Management Cell" with no specific location
            if "disaster management" in location_name.lower() and not contact_numbers:
                # But extract the general emergency number
                if len(row) > 3:
                    header_text = str(row[3]).strip()
                    numbers = self._extract_phone_numbers(header_text)
                    if numbers:
                        for number in numbers:
                            contact_id = generate_contact_id(number)
                            if contact_id not in self._contact_ids:
                                contact = ContactNode(
                                    id=contact_id,
                                    phone=number,
                                    contact_type="emergency",
                                    description="Disaster Management Cell"
                                )
                                contacts.append(contact)
                                self.contacts.append(contact)
                                self._contact_ids.add(contact_id)
                continue

            # Create location node
            location_id = generate_location_id(location_name)
            if location_id not in self._location_ids:
                location = LocationNode(
                    id=location_id,
                    name=location_name,
                    type=location_type,
                    area=area
                )
                locations.append(location)
                self.locations.append(location)
                self._location_ids.add(location_id)

                # Create contact nodes and relationships
                for number in contact_numbers:
                    contact_id = generate_contact_id(number)
                    if contact_id not in self._contact_ids:
                        contact = ContactNode(
                            id=contact_id,
                            phone=number,
                            contact_type="emergency",
                            description=f"{location_name} contact"
                        )
                        contacts.append(contact)
                        self.contacts.append(contact)
                        self._contact_ids.add(contact_id)

                    # Create relationship
                    self.relationships.append((location_id, "HAS_CONTACT", contact_id))

        return locations, contacts

    def _is_category_header(self, text: str) -> bool:
        """Check if text is a category header."""
        categories = [
            "police", "fire brigade", "ambulance", "hospital",
            "railway", "control room", "emergency", "helpline"
        ]
        text_lower = text.lower()
        # Category headers are usually short and match known categories
        return any(cat in text_lower for cat in categories) and len(text.split()) <= 3

    def _extract_area(self, location_name: str) -> str:
        """Extract area/locality from location name."""
        # Common area extraction patterns
        # e.g., "Juhu Police Station" -> "Juhu"
        # e.g., "D. N. Nagar, Andheri (W) Police Station" -> "Andheri (W)"

        # Remove "Police Station", "Fire Brigade", etc.
        clean_name = re.sub(r'(Police|Fire|Brigade|Station|Hospital|Helpline|Control Room)', '', location_name, flags=re.IGNORECASE)
        clean_name = clean_name.strip().strip(',').strip()

        # If there's a comma, area is usually after it
        if ',' in clean_name:
            parts = clean_name.split(',')
            # Take the part with parentheses (e.g., "(W)") or the last part
            for part in reversed(parts):
                if '(' in part or ')' in part:
                    return part.strip()
            return parts[-1].strip()

        # Otherwise, first word(s) before "Police"/"Fire" etc.
        return clean_name

    def _extract_phone_numbers(self, text: str) -> List[str]:
        """Extract phone numbers from text."""
        # Clean up
        text = re.sub(r'<br/?>', ' ', text)

        # Find phone number patterns
        # Patterns: "022 42355555", "26184432 / 26183856", "100", "108"
        numbers = []

        # Pattern 1: Standard phone numbers with area code
        pattern1 = r'\b\d{3}\s*\d{8}\b'  # e.g., "022 42355555"
        matches = re.findall(pattern1, text)
        numbers.extend([re.sub(r'\s', '', m) for m in matches])

        # Pattern 2: Local numbers (7-8 digits)
        pattern2 = r'\b\d{7,8}\b'
        matches = re.findall(pattern2, text)
        numbers.extend(matches)

        # Pattern 3: Emergency numbers (3 digits)
        pattern3 = r'\b\d{3}\b'
        matches = re.findall(pattern3, text)
        # Only include if it's a known emergency number
        for m in matches:
            if m in ['100', '101', '102', '108', '112']:
                numbers.append(m)

        # Remove duplicates while preserving order
        seen = set()
        unique_numbers = []
        for num in numbers:
            if num not in seen:
                seen.add(num)
                unique_numbers.append(num)

        return unique_numbers

    def get_stats(self) -> Dict[str, int]:
        """Get parser statistics."""
        return {
            "locations": len(self.locations),
            "contacts": len(self.contacts),
            "relationships": len(self.relationships),
        }
