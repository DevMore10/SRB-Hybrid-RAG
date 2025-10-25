"""
Policy Parser for extracting policy information from SRB text document.

Parses policies from the Student Resource Book text document and creates
Policy nodes for the knowledge graph.
"""

import re
from typing import List, Tuple, Optional, Dict, Any
from loguru import logger

from graph.schema import PolicyNode, generate_policy_id


class PolicyParser:
    """
    Parser for extracting policy information from SRB text.

    Extracts:
    - Policy name (from headings/section titles)
    - Policy category (Attendance, Examination, Academic, etc.)
    - Section numbers (e.g., "3.2", "4.1")
    - Content (full policy text)
    - Page numbers
    """

    def __init__(self):
        """Initialize the policy parser."""
        self.policies: List[PolicyNode] = []
        self.policy_map: Dict[str, PolicyNode] = {}

        # Define policy categories based on known sections
        self.category_keywords = {
            "Attendance": ["attendance", "present", "absent"],
            "Examination": ["examination", "exam", "assessment", "test", "grading"],
            "Academic": ["academic", "credit", "course", "curriculum"],
            "Admission": ["admission", "enrollment", "fee", "payment"],
            "Library": ["library", "book", "resource"],
            "Computing": ["computing", "computer", "IT", "system"],
            "Scholarship": ["scholarship", "award", "prize"],
            "Grievance": ["grievance", "complaint", "redressal"],
            "Safety": ["safety", "emergency", "fire", "flood"],
            "Convocation": ["convocation", "graduation"],
            "General": ["guideline", "rule", "regulation"],
        }

    def parse_policy_from_text(
        self,
        section_number: str,
        heading: str,
        content: str,
        page_number: Optional[int] = None
    ) -> Optional[PolicyNode]:
        """
        Parse a single policy from extracted text.

        Args:
            section_number: Section number (e.g., "3.2")
            heading: Policy heading/title
            content: Full policy text
            page_number: Page number in SRB

        Returns:
            PolicyNode if valid, None otherwise
        """
        if not heading or len(heading.strip()) < 5:
            return None

        # Clean heading
        heading = heading.strip()
        heading = re.sub(r'^\d+\.?\d*\s*', '', heading)  # Remove leading numbers
        heading = re.sub(r'\s+', ' ', heading)  # Normalize whitespace

        # Determine category
        category = self._determine_category(heading, content)

        # Generate ID
        policy_id = generate_policy_id(heading)

        # Extract description (first sentence or first 200 chars)
        description = self._extract_description(content)

        # Determine who it applies to
        applies_to = self._extract_applies_to(content)

        policy = PolicyNode(
            id=policy_id,
            name=heading,
            category=category,
            description=description,
            page_number=page_number,
            section=section_number,
            content=content.strip(),
            applies_to=applies_to,
            metadata={
                "word_count": len(content.split()),
                "char_count": len(content)
            }
        )

        self.policies.append(policy)
        self.policy_map[policy_id] = policy

        logger.debug(f"Parsed policy: {heading} (Section {section_number}, Category: {category})")

        return policy

    def _determine_category(self, heading: str, content: str) -> str:
        """
        Determine policy category based on heading and content.

        Args:
            heading: Policy heading
            content: Policy content

        Returns:
            Category name
        """
        combined_text = (heading + " " + content[:500]).lower()

        # Count keyword matches for each category
        category_scores = {}
        for category, keywords in self.category_keywords.items():
            score = sum(1 for keyword in keywords if keyword in combined_text)
            if score > 0:
                category_scores[category] = score

        if category_scores:
            # Return category with highest score
            return max(category_scores, key=category_scores.get)

        return "General"

    def _extract_description(self, content: str) -> str:
        """
        Extract a brief description from policy content.

        Args:
            content: Full policy text

        Returns:
            Description (first sentence or first 200 chars)
        """
        if not content:
            return ""

        # Try to get first sentence
        sentences = re.split(r'[.!?]\s+', content.strip())
        if sentences and len(sentences[0]) > 10:
            first_sentence = sentences[0].strip()
            if len(first_sentence) <= 200:
                return first_sentence + "."
            return first_sentence[:197] + "..."

        # Fallback: first 200 chars
        if len(content) <= 200:
            return content.strip()
        return content[:197].strip() + "..."

    def _extract_applies_to(self, content: str) -> str:
        """
        Extract who the policy applies to from content.

        Args:
            content: Policy content

        Returns:
            Who it applies to (e.g., "All Students", "B.Tech Students")
        """
        content_lower = content.lower()

        # Check for specific mentions
        if "all students" in content_lower or "all schools" in content_lower:
            return "All Students"
        if "b.tech" in content_lower or "b tech" in content_lower:
            return "B.Tech Students"
        if "mba" in content_lower:
            return "MBA Students"
        if "m.tech" in content_lower or "m tech" in content_lower:
            return "M.Tech Students"
        if "undergraduate" in content_lower:
            return "Undergraduate Students"
        if "postgraduate" in content_lower:
            return "Postgraduate Students"
        if "faculty" in content_lower:
            return "Faculty"

        return "All Students"

    def parse_policies_from_srb_text(self, text_file_path: str) -> List[PolicyNode]:
        """
        Parse all policies from the SRB.txt file.

        Args:
            text_file_path: Path to SRB.txt file

        Returns:
            List of PolicyNode objects
        """
        logger.info(f"Parsing policies from {text_file_path}...")

        with open(text_file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # Parse major policy sections
        current_section = None
        current_heading = None
        current_content = []
        current_page = None

        section_pattern = re.compile(r'^(\d+\.?\d*)\s+(.+)$')

        for i, line in enumerate(lines):
            line = line.strip()

            # Skip empty lines and separators
            if not line or line == '---' or line.startswith('SVKM') or line.startswith('NMIMS'):
                continue

            # Check for section headings (e.g., "3.2 Attendance rules for all schools")
            match = section_pattern.match(line)
            if match and len(line) > 10 and len(line) < 100:
                # Save previous policy if exists
                if current_heading and current_content:
                    content_text = '\n'.join(current_content)
                    self.parse_policy_from_text(
                        current_section or "",
                        current_heading,
                        content_text,
                        current_page
                    )

                # Start new policy
                current_section = match.group(1).strip()
                current_heading = match.group(2).strip()
                current_content = []
                current_page = None

                logger.debug(f"Found section: {current_section} - {current_heading}")
            else:
                # Add to current content
                if current_heading:
                    current_content.append(line)

                    # Try to extract page number
                    if line.isdigit() and len(line) <= 3:
                        try:
                            page_num = int(line)
                            if 1 <= page_num <= 200:
                                current_page = page_num
                        except ValueError:
                            pass

        # Save last policy
        if current_heading and current_content:
            content_text = '\n'.join(current_content)
            self.parse_policy_from_text(
                current_section or "",
                current_heading,
                content_text,
                current_page
            )

        logger.info(f"Parsed {len(self.policies)} policies")

        return self.policies

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about parsed policies.

        Returns:
            Dictionary with statistics
        """
        categories = {}
        for policy in self.policies:
            cat = policy.category
            categories[cat] = categories.get(cat, 0) + 1

        return {
            "total_policies": len(self.policies),
            "categories": categories,
        }
