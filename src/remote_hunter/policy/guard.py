from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ActionDecision:
    allowed: bool
    requires_human: bool
    reason: str

class PolicyGuard:
    def __init__(self, source_policies: dict):
        self.policies = source_policies.get("sources", {})
        self.default = source_policies.get("default", {})

    def decide(self, source: str, action: str) -> ActionDecision:
        policy = self.policies.get(source, self.default)
        if action in {"captcha", "challenge", "unknown_question", "identity_question", "legal_question"}:
            return ActionDecision(False, True, "Human checkpoint required")
        if action == "discover":
            value = policy.get("discovery", "manual_or_public")
            allowed = value in {"allowed_public_get", "allowed_if_public", "manual_or_public"}
            return ActionDecision(allowed, not allowed, f"Discovery policy: {value}")
        if action == "submit":
            value = policy.get("automated_submission", "forbidden")
            if value == "allowed":
                return ActionDecision(True, False, "Automated submission explicitly allowed")
            return ActionDecision(False, True, f"Submission not explicitly permitted: {value}")
        return ActionDecision(False, True, "Unknown action defaults to human review")
