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
