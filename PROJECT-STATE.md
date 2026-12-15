# Project state
Version 0.1.0 — foundational development preview.
- Main is canonical.
- Static website: docs/index.html, docs/.nojekyll.
- Local inventory: Python standard library, JSONL and JSON report.
- Foundation commit: 10253a8e5307b1e43b447a7cdf65eaaac7623b27.
- Local validation: 3/3 synthetic unit tests passed on 2026-12-14. The test and implementation files were reconstructed from committed content and both Git blob hashes matched the repository exactly.
- Test coverage: deterministic relative path order, SHA-256, duplicate byte identity, total bytes, unknown narrative coverage, existing output rejection, output-inside-source rejection.
- No hosted CI initiated. Creator-PC/Windows acceptance, symlink and concurrent modification stress tests remain pending.
- GitHub Pages: configuration, rendered visual QA, accessibility conformance and live deployment not verified.
- No engine decoding, semantic search, transcription or canon management implemented.
- No license selected; no third-party corpus bundled.

## Pass 01 implementation candidate — 2026-12-14
Local prototype verified against five private ZIP corpora (no source assets committed): 328663 records, 2203 assets, 1844 distinct hashes, 534 unparsed members. SQLite integrity and foreign-key checks passed; FTS row count matched; identical import detected. Three new synthetic corpus tests passed and four loopback HTTP routes returned 200; invalid Host rejected with 403. Expected Git blob hashes of locally tested corpus and test files: ec0cb1d1cf3f903765ee4a100be1a224d5e94fb4 and e56cae1137ba34e33045528b58207cb9b7f3eb1f. Verify committed blob hashes before treating evidence as applying to main.
Not a qualified v0.5 release. Pending: robust schema migration and durable record identity, source relocation, detailed gap views, explicit document-media associations, caption/description workflows, UI visual and assistive-technology testing, Windows acceptance, security/resource-bound stress testing, and Pages verification. No hosted CI initiated.

## Pass 01 provenance increment — 2026-12-14
Four provenance-module unit tests executed locally against synthetic v1 schema fixtures: additive migration and rollback, exact path links/unresolved references, cross-database stable identity, hash-gated relocation. Local tested blob hashes: provenance.py 86be7c97058541697f09fedb78c862943a8bff4c; test_provenance.py bade4e6433a3be83d07917bb3efa0a84c5660711. Real catalog-only validation (not a full corpus reimport): AW2 583 catalog rows, 583 exact links, 0 unresolved; RCU 529 catalog rows, 525 linked rows, 568 links, 4 unresolved. No private material committed. Integrated CLI and HTTP changes are implemented but not yet end-to-end tested against committed source; local network cannot clone GitHub. Schema v2 migration, source relocation, stable references and explicit media links are candidate functionality, not a qualified release. Remaining gates: integrated regression and full v1 database migration, complete representation/fragment contract, descriptions/captions, resource stress tests, rendered accessibility, Windows acceptance, Pages verification. No hosted CI initiated.

## Pass 01 accessibility and verification increment — 2026-12-15
New access module tests executed locally (4/4): explicit finite time selectors, attributed alternative revisions and source preservation, same-count FTS content drift detection, declared archive workload limits. Tested blob hashes access.py 9eb719a8a6e79ad5e753bd6f1c5374dd42aec0ec; test_access.py 2c47408a9173ed38dea68c8c1dd2b2dafa92e5f1. Actual Quantum Break dialogue CSV: 12316 rows, 1444 with valid explicit start/end seconds; no inferred timing. Seven available ZIP inventories passed declared budget guards. These are module/catalog tests, not an integrated corpus rerun. Schema v3 migration, media details, alternative CLI and audit integration implemented; integration tests and full-corpus migration remain pending. Direct GitHub clone unavailable due DNS restriction in local container. No synchronized captions, accessibility conformance, Windows acceptance or Pages deployment verified. No private material committed, no custom hosted CI initiated.
