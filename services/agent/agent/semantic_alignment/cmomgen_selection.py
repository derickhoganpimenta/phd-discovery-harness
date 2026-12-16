"""Lexical CMOM-RS candidate selection adapted to API concepts.

The method follows the published lexical strategy: candidate target labels must
share a token with the source label, and recursively selected labels must cover
the source tokens without overlap. Candidate confidence is the product of
label weights, with a small cardinality penalty for repeated label properties.
"""

from __future__ import annotations

import re
from typing import Any

LABEL_WEIGHTS = {
    "local_name": 1.0,
    "label": 0.95,
    "exact_synonym": 0.9,
    "synonym": 0.85,
    "formula": 0.8,
}


def tokenize(value: str) -> list[str]:
    """Split identifiers, camel case, and labels into normalized word tokens."""
    expanded = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(value))
    return re.findall(r"[a-z0-9]+", expanded.lower())


def select_lexical_combinations(
    source_label: str,
    vocabulary: list[dict[str, Any]],
    *,
    max_combinations: int = 50,
    max_arity: int = 6,
) -> list[dict[str, Any]]:
    """Return ranked target-class sets that fully cover a source label.

    Vocabulary items may provide ``labels`` as typed label objects. A simple
    ``label`` field is interpreted as an asserted label for backward
    compatibility with the initial pilot corpus.
    """
    source_tokens = set(tokenize(source_label))
    if not source_tokens:
        return []

    prepared = _prepare_vocabulary(vocabulary)
    by_token: dict[str, list[dict[str, Any]]] = {}
    for item in prepared:
        for token in item["tokens"] & source_tokens:
            by_token.setdefault(token, []).append(item)

    if any(token not in by_token for token in source_tokens):
        return []

    combinations: dict[tuple[str, ...], dict[str, Any]] = {}

    def visit(selected: list[dict[str, Any]], covered: set[str], score: float) -> None:
        if source_tokens <= covered:
            ordered = sorted(selected, key=lambda item: item["id"])
            ids = tuple(item["id"] for item in ordered)
            combinations[ids] = {
                "candidate_ids": list(ids),
                "candidates": [
                    {
                        "id": item["id"],
                        "label": item["label"],
                        "kind": item.get("kind"),
                        "namespace": item.get("namespace"),
                        "label_property": item["label_property"],
                    }
                    for item in ordered
                ],
                "score": round(score, 8),
                "covered_tokens": sorted(source_tokens),
                "namespace_pattern": sorted(
                    item["namespace"] for item in ordered if item.get("namespace")
                ),
            }
            return
        if len(selected) >= max_arity:
            return

        uncovered = source_tokens - covered
        next_token = min(uncovered, key=lambda token: (len(by_token[token]), token))
        for item in by_token[next_token]:
            if item["id"] in {selected_item["id"] for selected_item in selected}:
                continue
            # CMOM-RS lexical combinations do not reuse words across classes.
            if item["tokens"] & covered:
                continue
            visit(selected + [item], covered | item["tokens"], score * item["weight"])

    visit([], set(), 1.0)
    ranked = sorted(combinations.values(), key=lambda group: (-group["score"], tuple(c["id"] for c in group["candidates"])))
    return ranked[: max(0, min(max_combinations, 200))]


def _prepare_vocabulary(vocabulary: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prepared: list[dict[str, Any]] = []
    for candidate in vocabulary:
        identifier = str(candidate.get("id", "")).strip()
        if not identifier:
            continue
        labels = _labels_for(candidate)
        property_counts = {label_property: sum(label["property"] == label_property for label in labels)
                           for label_property in LABEL_WEIGHTS}
        # Keep the highest-confidence label per concept for this lexical pass.
        choices = []
        for label in labels:
            tokens = set(tokenize(label["text"]))
            if not tokens:
                continue
            base_weight = LABEL_WEIGHTS[label["property"]]
            corrected_weight = max(base_weight - property_counts[label["property"]] / 100, 0.0)
            choices.append((corrected_weight, label, tokens))
        if not choices:
            continue
        weight, label, tokens = max(choices, key=lambda choice: choice[0])
        prepared.append({
            **candidate,
            "id": identifier,
            "label": label["text"],
            "label_property": label["property"],
            "tokens": tokens,
            "weight": weight,
        })
    return prepared


def _labels_for(candidate: dict[str, Any]) -> list[dict[str, str]]:
    labels = candidate.get("labels")
    if not isinstance(labels, list):
        label = candidate.get("label")
        return [{"text": str(label), "property": "label"}] if label else []
    result = []
    for item in labels:
        if isinstance(item, str):
            result.append({"text": item, "property": "label"})
        elif isinstance(item, dict) and item.get("text"):
            property_name = str(item.get("property", "label"))
            if property_name not in LABEL_WEIGHTS:
                property_name = "synonym"
            result.append({"text": str(item["text"]), "property": property_name})
    return result
