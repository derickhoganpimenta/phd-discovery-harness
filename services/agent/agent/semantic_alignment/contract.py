"""Versioned alignment proposal contract and evidence validation."""

from __future__ import annotations

from typing import Any

ALIGNMENT_SCHEMA_VERSION = "1.0"
RELATIONS = {"equivalent", "subsumed_by", "composed_from", "unresolved"}
SOURCE_TYPES = {"entity", "operation", "parameter", "transition"}


def validate_alignment(
    alignment: dict[str, Any],
    *,
    observations: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Return validation errors; an empty list means structurally valid.

    Evidence references use observation sequence numbers. This deliberately
    validates provenance without asserting that the proposed semantics are true.
    """
    errors: list[str] = []
    if not isinstance(alignment, dict):
        return ["alignment must be an object"]

    if alignment.get("schema_version") != ALIGNMENT_SCHEMA_VERSION:
        errors.append(f"schema_version must be {ALIGNMENT_SCHEMA_VERSION}")
    if alignment.get("relation") not in RELATIONS:
        errors.append(f"relation must be one of: {', '.join(sorted(RELATIONS))}")

    source = alignment.get("source")
    if not isinstance(source, dict):
        errors.append("source must be an object")
    elif source.get("type") not in SOURCE_TYPES or not isinstance(source.get("id"), str) or not source["id"].strip():
        errors.append("source requires a supported type and non-empty string id")

    target = alignment.get("target_expression")
    if alignment.get("relation") != "unresolved" and not isinstance(target, dict):
        errors.append("target_expression must be an object unless relation is unresolved")
    if isinstance(target, dict):
        errors.extend(_validate_expression(target, "target_expression"))
        if target.get("operator", "and") not in {"and", "or", "not"}:
            errors.append("target_expression.operator must be and, or, or not")

    confidence = alignment.get("confidence")
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
        errors.append("confidence must be a number between 0 and 1")

    refs = alignment.get("evidence_refs")
    if not isinstance(refs, list) or any(not isinstance(ref, int) or isinstance(ref, bool) for ref in refs):
        errors.append("evidence_refs must be a list of observation sequence integers")
    elif observations is not None:
        sequences = {obs.get("sequence") for obs in observations}
        missing = sorted(set(refs) - sequences)
        if missing:
            errors.append(f"evidence_refs do not exist in observations: {missing}")

    if not isinstance(alignment.get("retrieval_ids", []), list):
        errors.append("retrieval_ids must be a list")
    if not isinstance(alignment.get("corpus_version"), str) or not alignment["corpus_version"].strip():
        errors.append("corpus_version must be a non-empty string")
    return errors


def _validate_expression(expression: dict[str, Any], path: str) -> list[str]:
    """Validate nested boolean target expressions used for complex mappings."""
    errors = []
    operator = expression.get("operator", "and")
    if operator not in {"and", "or", "not"}:
        errors.append(f"{path}.operator must be and, or, or not")
    terms = expression.get("terms")
    if not isinstance(terms, list) or not terms:
        return errors + [f"{path}.terms must be a non-empty list"]
    for index, term in enumerate(terms):
        if isinstance(term, str) and term.strip():
            continue
        if isinstance(term, dict):
            errors.extend(_validate_expression(term, f"{path}.terms[{index}]"))
        else:
            errors.append(f"{path}.terms[{index}] must be a non-empty string or expression")
    return errors


def validate_alignment_set(
    alignments: list[dict[str, Any]],
    *,
    observations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Validate proposals and attach validation status without changing them."""
    known_sequences = {obs.get("sequence") for obs in observations}
    normalized_observations = list(observations)
    for alignment in alignments:
        refs = alignment.get("evidence_refs", []) if isinstance(alignment, dict) else []
        errors = validate_alignment(alignment, observations=normalized_observations)
        if not isinstance(alignment, dict):
            continue
        if not refs and alignment.get("relation") != "unresolved":
            errors.append("at least one evidence_ref is required")
        alignment["validation"] = {
            "valid": not errors,
            "errors": errors,
            "evidence_sequences_present": all(ref in known_sequences for ref in refs),
            "semantic_review_required": not errors,
        }
    return alignments
