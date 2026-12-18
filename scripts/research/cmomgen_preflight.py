#!/usr/bin/env python3
"""Read-only inventory for the pinned CMOMgen upstream checkout."""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_COMMIT = "d406ded287b40b3ec110d83d51befb497a49e2eb"
EXPECTED_TREE = "8b3c3f77527a61becbbeb5fa854d70b8d0cb990f"
TRACKED_FILES = [
    "README.md",
    "main.java",
    "run_prompts.py",
    "evaluate.py",
    "reference_alignments/hp_ref.owl",
    "reference_alignments/mp_ref.owl",
    "reference_alignments/wbp_ref.owl",
]
EXPECTED_LOCAL_INPUTS = ["llm_1to1.rdf", "owl_doc.tsv", "run_prompts_just-ours.py"]
LICENSE_NAMES = ["LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "COPYING.LESSER"]
BUILD_NAMES = ["pom.xml", "build.gradle", "build.gradle.kts", "gradlew", "mvnw"]


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="path to the isolated CMOMgen clone")
    parser.add_argument("--output", type=Path, help="optional JSON report path")
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    if not (checkout / ".git").exists():
        parser.error(f"not a Git checkout: {checkout}")

    commit = git(checkout, "rev-parse", "HEAD")
    tree = git(checkout, "rev-parse", "HEAD^{tree}")
    status = git(checkout, "status", "--porcelain")
    tracked = set(git(checkout, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
    license_found = any(name in tracked for name in LICENSE_NAMES)
    build_found = any(name in tracked for name in BUILD_NAMES)
    missing_repo_files = [name for name in TRACKED_FILES if name not in tracked]
    missing_local_inputs = [name for name in EXPECTED_LOCAL_INPUTS if name not in tracked]

    result = {
        "status": "ready_for_manual_dependency_review",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "checkout_location": "isolated temporary checkout",
        "expected_commit": EXPECTED_COMMIT,
        "expected_tree": EXPECTED_TREE,
        "actual_commit": commit,
        "actual_tree": tree,
        "pinned_revision_matches": commit == EXPECTED_COMMIT and tree == EXPECTED_TREE,
        "working_tree_clean": not status,
        "root_license_file_found": license_found,
        "java_build_descriptor_found": build_found,
        "missing_expected_pipeline_files": missing_repo_files,
        "referenced_local_files_missing_from_checkout": missing_local_inputs,
        "external_java_package_required": "liseda.matcha.* (imports in main.java)",
        "model_api_calls_executed": False,
        "interpretation": "Read-only inventory only; no compile, data download, or model call was performed.",
    }
    if not result["pinned_revision_matches"]:
        result["status"] = "failed_revision_check"
    elif missing_repo_files:
        result["status"] = "blocked_missing_pipeline_files"
    elif not license_found or not build_found or missing_local_inputs:
        result["status"] = "blocked_pending_upstream_dependencies_and_reproducibility_inputs"

    serialized = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    else:
        print(serialized, end="")
    return 0 if result["pinned_revision_matches"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
