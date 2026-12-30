"""Subscription catalog boundary. No billing or paid activation is connected."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    key: str
    features: frozenset[str]


BASE_FEATURES = frozenset({"recruiting", "screening", "analytics", "comparison"})
PLANS = {key: Plan(key, BASE_FEATURES) for key in ("trial", "starter", "professional", "enterprise")}


def entitlements(settings: dict | None):
    # New workspaces start on the local trial. Plan changes require a future billing integration.
    plan = PLANS.get((settings or {}).get("plan", "trial"), PLANS["trial"])
    return {"plan": plan.key, "features": sorted(plan.features), "billing_active": False}
