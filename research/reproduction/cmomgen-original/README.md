# CMOMgen upstream reproduction workspace

This directory contains only a revision lock and a preflight report. Upstream
source and biomedical data are not copied into the harness repository.

Pinned upstream: commit `d406ded287b40b3ec110d83d51befb497a49e2eb`, tree
`8b3c3f77527a61becbbeb5fa854d70b8d0cb990f`. The isolated inspection checkout
was placed under `/private/tmp/cmomgen-upstream`; its source is not part of this
repository.

## Reproduce the inspection

```sh
git clone https://github.com/liseda-lab/CMOMgen.git /tmp/cmomgen-upstream
git -C /tmp/cmomgen-upstream checkout --detach d406ded287b40b3ec110d83d51befb497a49e2eb
python3 scripts/research/cmomgen_preflight.py /tmp/cmomgen-upstream \
  --output research/reproduction/cmomgen-original/preflight.json
```

The preflight is read-only with respect to the upstream checkout. It does not
compile Java, install dependencies, download ontologies, or call a model API.
It records blockers found in this exact revision. In particular, no root
`LICENSE`/`COPYING` file, Java build descriptor, or `liseda.matcha.*` dependency
is present in the tracked tree; `main.java` also refers to local files that are
not included (`llm_1to1.rdf`, `owl_doc.tsv`, and
`run_prompts_just-ours.py`). The upstream prompt script hard-codes
`gpt-4o-mini`, uses seed 42, and sends API requests. A full run needs an explicit
model-call authorization and additional dependency/data setup; it has not been
run here.

The original pipeline and evaluator remain unmodified. Do not describe the
SASI lexical selector or the current MCP adapter as a reproduction of CMOMgen.
