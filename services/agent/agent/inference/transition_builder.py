"""Build state transition hints from navigation and workflow observations."""

from __future__ import annotations


def build_transitions(observations: list[dict]) -> list[dict]:
    transitions = []
    previous = None

    for obs in observations:
        action = obs.get("action", {})
        action_type = action.get("type")

        if action_type == "workflow":
            before = obs.get("state_before") or {}
            after = obs.get("state_after") or {}
            if before.get("entity_status") and after.get("entity_status"):
                transitions.append(
                    {
                        "entity": before.get("entity") or after.get("entity"),
                        "from": before.get("entity_status"),
                        "action": action.get("operation"),
                        "to": after.get("entity_status"),
                        "source": "workflow",
                        "page_url": obs.get("page_url"),
                    }
                )
            continue

        if action_type != "navigate":
            continue

        current = {
            "from": previous,
            "to": action.get("target") or obs.get("page_url"),
            "page_url": obs.get("page_url"),
            "ui_surface": obs.get("state", {}).get("ui_surface"),
            "source": "navigate",
        }
        transitions.append(current)
        previous = current["to"]

    return transitions


def merge_catalog_transitions(model_transitions: list[dict], catalog_transitions: list[dict]) -> list[dict]:
    seen = {
        (t.get("entity"), t.get("from"), t.get("action"), t.get("to"))
        for t in model_transitions
        if t.get("entity")
    }
    merged = list(model_transitions)
    for transition in catalog_transitions:
        key = (transition.get("entity"), transition.get("from"), transition.get("action"), transition.get("to"))
        if key not in seen:
            merged.append(transition)
            seen.add(key)
    return merged
