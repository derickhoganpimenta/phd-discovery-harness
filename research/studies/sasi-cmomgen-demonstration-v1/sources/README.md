# Demonstration corpus sources

Status: **source approved by the investigator; corpus frozen for the first run without ICL**.

## W3C Organization Ontology (ORG)

- Specification: <https://www.w3.org/TR/vocab-org/>
- Immutable source: <https://github.com/w3c/ns/blob/4f7d7b4d497886a6209d31edc6f4869a5d0f1779/org.ttl>
- Upstream commit pinned on 2026-12-18: `4f7d7b4d497886a6209d31edc6f4869a5d0f1779`.
- Upstream Git blob SHA-1 for `org.ttl`: `5677c010475a7754803c4da6bd3f021984b8b15d`.
- Namespace: `http://www.w3.org/ns/org#`.
- Terms in the `org-term-extract.ttl` extract: `Organization`, `Membership`,
  `Role`, `memberOf`, `hasMember`, `member`, `organization`, `role`,
  `hasMembership`, `reportsTo`.
- License declared by the vocabulary: Open Data Commons Public Domain Dedication
  and Licence (PDDL) 1.0: <http://www.opendatacommons.org/licenses/pddl/1.0/>.
- Attribution: W3C Organization Ontology, Dave Reynolds et al.; retain links
  to the specification, commit, and license.
- Retrieved: 2026-12-18. The investigator approved the source and the ten terms
  on that date.

`org-term-extract.ttl` is a curated transcription, not a copy of the upstream
distribution. Local extract SHA-256:
`195c30e4c9792fb3c2a6074756f596270a78a04b97b2fbbdf8851146cf6f140d`.
This is not the upstream hash. The commit and Git blob SHA-1 are recorded
separately for audit purposes.

No model, route, field, interface, or documentation names from
`phd-pilot-base` were used to select the source or terms. Lexical overlap does
not establish semantic correspondence. The target ground truth remains outside
the worker and MCP server.

## ICL examples under review

`schema-org-icl-examples-review.json` collects candidate crosswalks from
Schema.org and ORG. Schema.org publishes its vocabulary under CC BY-SA 3.0;
retain attribution and assess redistribution terms before incorporating
derivative content: <https://schema.org/docs/terms.html>. These examples must
not enter the training corpus until they receive explicit semantic review. No
1:n pattern has been approved yet; do not create artificial compositions to
fill this gap.

The Schema.org terms are pinned to release 30.1, published on 2026-09-16, with
the local extract in `schema-org-v30.1-term-extract.json` and SHA-256
`70802b333cf1698bd9146d239995b16b37ef0ea4bdf94cde64873d25f0e2aa04`.

## First-run limitation

The initial corpus contains vocabulary but no ICL patterns. It demonstrates
term retrieval and MCP integration; it does not support claims about the
benefits of example-guided composition. Every retrieved candidate requires
review; `unresolved` remains a valid outcome.
