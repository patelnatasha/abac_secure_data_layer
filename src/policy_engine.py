"""Small, configuration-driven ABAC policy decision point (PDP)."""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any
import json
from pathlib import Path


@dataclass
class Decision:
    allowed: bool
    effect: str
    policy_id: str
    reason: str
    evaluated_at: str

    def to_dict(self):
        return asdict(self)


class PolicyEngine:
    def __init__(self, policy_path: str | Path):
        with open(policy_path, encoding="utf-8") as file:
            self.config = json.load(file)

    @staticmethod
    def _get_fact(context: dict, path: str) -> Any:
        value: Any = context
        for part in path.split("."):
            if not isinstance(value, dict) or part not in value:
                return None
            value = value[part]
        return value

    def _condition_matches(self, condition: dict, context: dict) -> bool:
        actual = self._get_fact(context, condition["fact"])
        expected = condition.get("value")
        op = condition["op"]
        if op == "eq_fact":
            expected = self._get_fact(context, expected)
            return actual is not None and expected is not None and actual == expected
        if op == "eq": return actual == expected
        if op == "ne": return actual != expected
        if op == "in": return actual in expected if actual is not None else False
        if op == "gte": return actual is not None and actual >= expected
        if op == "lte": return actual is not None and actual <= expected
        if op == "contains": return expected in actual if actual is not None else False
        raise ValueError(f"Unsupported policy operator: {op}")

    def evaluate(self, subject: dict, resource: dict, action: str, environment: dict) -> Decision:
        context = {"subject": subject, "resource": resource, "action": action, "environment": environment}
        # Deny takes precedence if a matching deny policy is added in future.
        matched = []
        for policy in self.config.get("policies", []):
            if action not in policy.get("actions", []):
                continue
            conditions = policy.get("conditions", {}).get("all", [])
            if all(self._condition_matches(item, context) for item in conditions):
                matched.append(policy)
        denies = [p for p in matched if p["effect"].lower() == "deny"]
        allows = [p for p in matched if p["effect"].lower() == "allow"]
        if denies:
            policy = denies[0]
            allowed, reason = False, policy["description"]
        elif allows:
            policy = allows[0]
            allowed, reason = True, policy["description"]
        else:
            policy = None
            allowed, reason = False, "No policy matched; default deny applied"
        return Decision(allowed, "allow" if allowed else "deny", policy["id"] if policy else "DEFAULT_DENY",
                        reason, datetime.now(timezone.utc).isoformat())
