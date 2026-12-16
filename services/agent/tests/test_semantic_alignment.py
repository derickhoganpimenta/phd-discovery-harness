import json

from agent.semantic_alignment.contract import validate_alignment
from agent.semantic_alignment.cmomgen_selection import select_lexical_combinations
from agent.semantic_alignment.mcp_server import load_corpus


def valid_proposal():
    return {
        "schema_version": "1.0",
        "source": {"type": "operation", "id": "membership.cancel"},
        "target_expression": {"operator": "and", "terms": ["resource.cancel", "event.notification"]},
        "relation": "composed_from",
        "confidence": 0.82,
        "evidence_refs": [2],
        "retrieval_ids": ["pattern-1"],
        "corpus_version": "pilot-v1",
    }


def test_alignment_contract_accepts_proposal_with_existing_evidence():
    assert validate_alignment(valid_proposal(), observations=[{"sequence": 2}]) == []


def test_alignment_contract_rejects_unknown_evidence_and_invalid_confidence():
    proposal = valid_proposal()
    proposal["confidence"] = 1.2
    proposal["evidence_refs"] = [9]

    errors = validate_alignment(proposal, observations=[{"sequence": 2}])

    assert any("confidence" in error for error in errors)
    assert any("do not exist" in error for error in errors)


def test_alignment_contract_allows_unresolved_without_target_expression():
    proposal = valid_proposal()
    proposal["relation"] = "unresolved"
    proposal.pop("target_expression")

    assert validate_alignment(proposal) == []


def test_missing_corpus_returns_empty_versioned_corpus(tmp_path):
    corpus = load_corpus(tmp_path / "missing.json")

    assert corpus == {"version": "empty", "vocabulary": [], "patterns": [], "examples": []}


def test_corpus_requires_json_object(tmp_path):
    corpus_file = tmp_path / "corpus.json"
    corpus_file.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")

    try:
        load_corpus(corpus_file)
    except ValueError as exc:
        assert "JSON object" in str(exc)
    else:
        raise AssertionError("expected invalid corpus shape to fail")


def test_cmom_rs_lexical_selection_returns_full_coverage_composition():
    vocabulary = [
        {"id": "person.member", "label": "member person", "kind": "entity"},
        {"id": "resource.list", "label": "list resource", "kind": "operation"},
    ]

    candidates = select_lexical_combinations("member.list", vocabulary)

    assert candidates[0]["candidate_ids"] == ["person.member", "resource.list"]
    assert candidates[0]["covered_tokens"] == ["list", "member"]


def test_cmom_rs_lexical_selection_rejects_partial_or_overlapping_coverage():
    partial = select_lexical_combinations(
        "member.list",
        [{"id": "person.member", "label": "member person"}],
    )
    overlapping = select_lexical_combinations(
        "member.person.list",
        [
            {"id": "a", "label": "member person"},
            {"id": "b", "label": "person list"},
        ],
    )

    assert partial == []
    assert overlapping == []
