from __future__ import annotations

import re

FORBIDDEN_UNLESS_EXPLICIT = [
    r"authorized to work", r"work authorization", r"citizen of", r"permanent resident",
    r"security clearance", r"sponsorship (?:is|will be) not required",
]

def validate_generated_text(text: str, explicit_authorization: dict | None = None) -> tuple[bool, list[str]]:
    """Lightweight pre-submit guard. Semantic validation remains an agent responsibility."""
    explicit_authorization = explicit_authorization or {}
    issues=[]
    for pattern in FORBIDDEN_UNLESS_EXPLICIT:
        if re.search(pattern, text, flags=re.I):
            if not explicit_authorization:
                issues.append(f"Potential legal/authorization claim: {pattern}")
    return (not issues, issues)
