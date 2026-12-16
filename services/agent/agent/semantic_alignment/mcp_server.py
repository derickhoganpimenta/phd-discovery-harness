"""Read-only MCP server exposing approved semantic context resources."""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path

from agent.semantic_alignment.contract import validate_alignment
from agent.semantic_alignment.cmomgen_selection import select_lexical_combinations

CORPUS_PATH = Path(os.environ.get("SASI_ALIGNMENT_CORPUS", "/app/research/alignment-corpus.json"))


def load_corpus(path: Path = CORPUS_PATH) -> dict:
    """Load a local, versioned corpus; an absent corpus yields an empty one."""
    if not path.exists():
        return {"version": "empty", "vocabulary": [], "patterns": [], "examples": []}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("alignment corpus must be a JSON object")
    return payload


def create_server():
    """Create the MCP server lazily so the regular worker has no MCP dependency."""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError("Install the optional 'mcp' dependency to run the SASI server") from exc

    server = FastMCP(
        "sasi-semantic-context",
        host=os.environ.get("SASI_MCP_HOST", "0.0.0.0"),
        port=int(os.environ.get("SASI_MCP_PORT", "8000")),
    )

    @server.resource("sasi://corpus")
    def corpus_resource() -> str:
        return json.dumps(load_corpus(), ensure_ascii=False)

    @server.tool()
    def retrieve_candidates(query: str, limit: int = 10) -> dict:
        """Run the lexical CMOM-RS class-selection strategy on the local corpus."""
        corpus = load_corpus()
        candidates = corpus.get("vocabulary", [])
        class_sets = select_lexical_combinations(query, candidates, max_combinations=limit)
        unique = {}
        for class_set in class_sets:
            for candidate in class_set["candidates"]:
                unique.setdefault(candidate["id"], candidate)
        return {
            "corpus_version": corpus.get("version", "unknown"),
            "selection_method": "cmom-rs-lexical-full-coverage",
            "class_sets": class_sets,
            "candidate_ids": [class_set["candidate_ids"] for class_set in class_sets],
            "candidates": list(unique.values()),
        }

    @server.tool()
    def retrieve_reference_patterns(namespace_pattern: list[str], limit: int = 10) -> dict:
        """Retrieve one reference example per matching namespace pattern.

        The candidate namespace multiset must be included in the example's
        namespace multiset. Repeated namespaces are significant, as in CMOMgen.
        """
        corpus = load_corpus()
        required = Counter(str(namespace) for namespace in namespace_pattern)
        examples = list(corpus.get("examples", []))
        for pattern in corpus.get("patterns", []):
            if not isinstance(pattern, dict):
                continue
            pattern_examples = pattern.get("examples", [])
            if isinstance(pattern_examples, list):
                examples.extend({
                    **example,
                    "namespace_pattern": example.get(
                        "namespace_pattern", pattern.get("namespace_pattern", pattern.get("namespaces", []))
                    ),
                    "pattern": example.get("pattern", pattern.get("pattern")),
                } for example in pattern_examples if isinstance(example, dict))
        matches = []
        seen_patterns = set()
        for example in examples:
            if not isinstance(example, dict):
                continue
            example_namespaces = Counter(
                str(namespace)
                for namespace in example.get("namespace_pattern", example.get("namespaces", []))
            )
            if not required or not all(example_namespaces[key] >= count for key, count in required.items()):
                continue
            pattern_key = json.dumps(example.get("pattern", example.get("target_expression", {})), sort_keys=True)
            if pattern_key in seen_patterns:
                continue
            seen_patterns.add(pattern_key)
            matches.append(example)
        return {
            "corpus_version": corpus.get("version", "unknown"),
            "required_namespace_pattern": list(namespace_pattern),
            "examples": matches[: max(0, min(limit, 50))],
        }

    @server.tool()
    def validate_proposal(alignment_json: str) -> dict:
        """Validate alignment proposal structure. Does not approve semantics."""
        try:
            alignment = json.loads(alignment_json)
        except json.JSONDecodeError as exc:
            return {"valid": False, "errors": [f"invalid JSON: {exc.msg}"]}
        errors = validate_alignment(alignment)
        return {"valid": not errors, "errors": errors,
                "semantic_review_required": not errors}

    return server


def main() -> None:
    create_server().run(transport="streamable-http")


if __name__ == "__main__":
    main()
