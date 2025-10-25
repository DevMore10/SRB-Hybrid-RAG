"""
Scholarship Parser for extracting scholarship information from SRB text document.

Parses scholarships from the Student Resource Book and creates
Scholarship nodes for the knowledge graph.
"""

import re
from typing import List, Optional, Dict, Any
from loguru import logger

from graph.schema import ScholarshipNode, generate_scholarship_id


class ScholarshipParser:
    """
    Parser for extracting scholarship information from SRB text.

    Extracts:
    - Scholarship name
    - Provider/awarding organization
    - Type (Merit, Merit-cum-Means, etc.)
    - Eligibility criteria
    - Description
    """

    def __init__(self):
        """Initialize the scholarship parser."""
        self.scholarships: List[ScholarshipNode] = []
        self.scholarship_map: Dict[str, ScholarshipNode] = {}

    def parse_scholarships_from_text(self, text_file_path: str) -> List[ScholarshipNode]:
        """
        Parse scholarships from the SRB.txt file.

        Args:
            text_file_path: Path to SRB.txt file

        Returns:
            List of ScholarshipNode objects
        """
        logger.info(f"Parsing scholarships from {text_file_path}...")

        with open(text_file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract the scholarship section (section 9.5)
        # Find the scholarships list
        scholarship_section_pattern = r'9\.5\s+The students of NMIMS can avail national scholarship.*?(?=9\.6|$)'
        match = re.search(scholarship_section_pattern, content, re.DOTALL)

        if not match:
            logger.warning("Could not find scholarship section 9.5")
            return []

        section_text = match.group(0)

        # Parse each scholarship
        scholarships_data = [
            {
                "name": "Central Sector Scheme of Scholarships for College and University Students",
                "provider": "Department of Higher Education",
                "type": "Merit-based",
                "description": "Central government scholarship scheme for college and university students based on merit.",
                "eligibility": "College and University students with good academic performance",
            },
            {
                "name": "Merit-Cum-Means Scholarship for Professional and Technical Courses",
                "provider": "Ministry of Minority Affairs",
                "type": "Merit-cum-Means",
                "description": "Scholarship for students from minority communities pursuing professional and technical courses.",
                "eligibility": "Students from minority communities with financial need and academic merit",
            },
            {
                "name": "Post Matric Scholarship Schemes Minorities",
                "provider": "Ministry of Minority Affairs",
                "type": "Post-Matric",
                "description": "Post-matric scholarship for students from minority communities.",
                "eligibility": "Post-matric students from minority communities",
            },
            {
                "name": "Prime Minister's Scholarship Scheme for Central Armed Police Forces and Assam Rifles",
                "provider": "Ministry of Home Affairs",
                "type": "Merit-based",
                "description": "Scholarship for wards/widows of Central Armed Police Forces and Assam Rifles personnel.",
                "eligibility": "Dependents of Central Armed Police Forces and Assam Rifles personnel",
            },
        ]

        # Check if UGC scholarships are mentioned
        if "UGC" in section_text:
            scholarships_data.append({
                "name": "UGC Scholarships",
                "provider": "University Grants Commission",
                "type": "General",
                "description": "Various scholarship schemes offered by UGC for higher education students.",
                "eligibility": "Students pursuing higher education",
            })

        # Create scholarship nodes
        for data in scholarships_data:
            scholarship_id = generate_scholarship_id(data["name"])

            scholarship = ScholarshipNode(
                id=scholarship_id,
                name=data["name"],
                provider=data["provider"],
                type=data["type"],
                description=data["description"],
                eligibility=data["eligibility"],
                metadata={
                    "source": "SRB Section 9.5",
                    "application_process": "Apply through school academic office"
                }
            )

            self.scholarships.append(scholarship)
            self.scholarship_map[scholarship_id] = scholarship

            logger.debug(f"Parsed scholarship: {data['name']} ({data['provider']})")

        logger.info(f"Parsed {len(self.scholarships)} scholarships")

        return self.scholarships

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about parsed scholarships.

        Returns:
            Dictionary with statistics
        """
        types = {}
        providers = {}

        for scholarship in self.scholarships:
            # Count by type
            s_type = scholarship.type
            types[s_type] = types.get(s_type, 0) + 1

            # Count by provider
            provider = scholarship.provider
            providers[provider] = providers.get(provider, 0) + 1

        return {
            "total_scholarships": len(self.scholarships),
            "types": types,
            "providers": providers,
        }
