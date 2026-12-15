# Lorelock architecture — v0.1
## Layers
1. Preservation: original asset references, checksums and source registry.
2. Extraction: versioned format/engine adapters, read-only source access.
3. Accessibility: faithful transcriptions, captions, descriptions and readable editions.
4. Normalization: stable IDs, language, media type, native identifiers, provenance.
5. Reconstruction: group fragments into documents, conversations, scenes, quests and branching events.
6. Knowledge: entities, assertions, relationships, contradictions and continuity.
7. Presentation: accessible libraries, search and portable exports.

## Contracts
A Source identifies an origin and version. An Asset is a physical resource; a Representation is a derivative; a Fragment is an addressable text span, image region or media interval. A NarrativeObject groups fragments. Entity, Event, Relationship, Assertion and Annotation model knowledge. ExtractionRun and CoverageGap record processing and unknowns.
Separate technical format from narrative function. Preserve exact native identifiers, language and build context. Content hashes identify bytes, not narrative identity. Distinct paths can share a hash. Keep original redaction markers, ambiguous speakers and unresolved references.

## Evidence
Source authority, extraction fidelity, lifecycle, runtime availability, continuity, assertion status, confidence, review and rights are separate dimensions. A string present in a game archive does not prove it occurs in released gameplay. Semantic matches are candidates pending review.

## Adapter contract (planned)
Discover → inventory → prioritize → extract → decode → convert → normalize → associate → reconstruct → validate → index → present.
Adapters declare input types, version, supported build range, tool dependencies, outputs, errors and coverage limitations. No access-control circumvention.

## Storage
Keep private corpus roots outside the repository: control manifests, originals, extracted, accessible, normalized, narrative, knowledge, research, publication and unresolved. JSONL interchange and SQLite/FTS5 are planned. Publication is allowlisted and never automatic from a corpus.

## Standards
Design targets: WCAG 2.2 AA, W3C PROV-O, PREMIS, IIIF, Web Annotation, BagIt. Adoption is incremental, not conformance certification.

## Initial implementation
The inventory CLI writes relative paths, extension, size and SHA-256 for successfully read regular files and explicit failure records for skipped/unreadable paths. It does not decode, classify canon or copy source assets. IDs for logical narrative records remain future work.

## Pass 01 corpus candidate
SQLite schema version 1 stores source archive digest and private path, archive-member hashes and byte counts, addressable member row/line/file locators, retained original row metadata and explicit unparsed-member gaps. Search uses FTS5 with literal token queries. Integer record IDs are database-local, not durable global identifiers. The loopback read-only HTTP explorer exposes source-backed records, media links and coverage summaries, with no external scripts. Media reads are capped at 64 MiB and checked against the stored digest. No raw archive extraction to filesystem or automatic publication. Full representation and fragment contracts, schema migration, association semantics and accessibility verification are future qualification tasks.

## Schema v2 provenance increment
Additive transactional v1-to-v2 migration introduces record_keys, asset_links and association_gaps. Stable keys hash a canonical JSON tuple of archive digest, profile, work, build, language, member and record locator. Local integer IDs and FTS rows are preserved. Stable references are version-specific; semantic identity across releases is deferred. Exact links use AW2 document catalog asset_path and RCU SourcePaths/RelativePath fields; no basename or fuzzy match. Source relocation is hash-gated. The local reader surfaces stable references, linked source images and unresolved source paths. Back up databases before migration.

## Schema v3 candidate
Add an alternatives table to retain supplied UTF-8 descriptions and transcripts as separate attributed derivatives, with input-byte SHA-256 and deduplicated revisions. Original source content and prior stable keys are unchanged. Media details display original imagery or native audio/video controls and separate alternatives. Explicit seconds selectors are validated; missing or malformed timing stays unknown. The database audit checks SQLite integrity, foreign keys, FTS content parity, orphan FTS rows and stable-key coverage. ZIP workload limits are based on declared uncompressed sizes and do not constitute complete hostile-input isolation. Synchronized captions, durable derivative IDs and a full fragment/representation model are deferred.
