"""Tests for transition builder and workflows."""

from agent.inference.transition_builder import build_transitions, merge_catalog_transitions


def test_build_transitions_from_workflow_observation():
    observations = [
        {
            "action": {"type": "workflow", "operation": "membership.suspend"},
            "state_before": {"entity": "Membership", "entity_status": "active"},
            "state_after": {"entity": "Membership", "entity_status": "suspended"},
        }
    ]
    transitions = build_transitions(observations)
    assert len(transitions) == 1
    assert transitions[0]["from"] == "active"
    assert transitions[0]["to"] == "suspended"


def test_merge_catalog_transitions_deduplicates():
    observed = [{"entity": "Membership", "from": "active", "action": "membership.suspend", "to": "suspended"}]
    catalog = [{"entity": "Membership", "from": "active", "action": "membership.suspend", "to": "suspended"}]
    merged = merge_catalog_transitions(observed, catalog)
    assert len(merged) == 1
