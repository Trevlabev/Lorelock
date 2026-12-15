# Lorelock development roadmap
Revision 2026-12-14 — consolidated delivery program. Supersedes the previous incremental release cadence; original LL identifiers remain traceable internal checkpoints.

## Delivery policy
Three substantial release candidates, not nine separate releases. Implement dependency-ready work in coherent local increments on canonical main; retain internal checkpoint tests and evidence. Consolidate hosted CI and publication at qualified pass boundaries, except essential security or critical defect remediation. No unnecessary branches, paid inference, or custom hosted CI. Keep authorized private corpora outside the public repository. Public Pages publication remains restricted to docs/ and independently rights-reviewed material. A version target is not evidence of completion or deployment.

## Pass 01 — Accessible Corpus Platform (v0.5)
LL-01, LL-02, LL-03, LL-04.
- Qualify existing inventory; versioned source/asset/representation/fragment contracts, build and language metadata.
- Import authorized legacy Remedy corpora through explicit adapters; preserve redactions, source IDs, versions, provenance and unresolved gaps.
- Hash integrity, duplicate grouping, SQLite/FTS5, migration tests, deterministic search and coverage.
- Functional local browser-based Corpus Explorer: documents, transcripts, accessible media galleries, keyboard navigation, filters and source drill-down.
- Qualification: synthetic fixtures plus authorized private local corpus when available; integrity, fidelity, search, accessibility and Windows acceptance checks. Do not claim unavailable coverage.
- Deliverable: usable local import-and-explore platform with rights-safe public landing page.

## Pass 02 — Extraction & Narrative Intelligence (v0.8)
LL-05, LL-06, LL-07; extend LL-03 as necessary.
- Versioned extraction adapter contract and initial supported Northlight workflows; document build/tool limitations and avoid access-control circumvention.
- Localization, audio, image, subtitle and document processing; accessible derivatives and explicit unresolved formats.
- Multimodal matching, confidence signals, conflict review and source locators.
- Reconstruct logical documents, conversations, quests, scenes, branching narrative structures and timelines; distinguish possible from observed execution.
- Qualification: repeatable runs, integrity checks, adapter fixtures, ambiguity handling, cross-media linkage and reconstruction regressions.
- Deliverable: supported sources become searchable, linked narrative objects with explicit provenance and limitations.

## Pass 03 — Unified Narrative Knowledge Platform (v1.0)
LL-08, LL-09, LL-10; consolidate prior checkpoints.
- Entities, relationships, evidence-backed assertions, contradictions, alternate continuities, theories and review history.
- Accessible knowledge graph alternatives and research workflows.
- Rights-aware portable exports, publication allowlists, adapter SDK and versioned interoperability contracts for GreenKappa Worlds.
- Qualification: end-to-end regression, migration/rollback, security, performance, accessibility (WCAG 2.2 AA target), usability, creator-PC acceptance and separately verified publication.
- Deliverable: independently usable integrated platform; final release contingent on qualification.

## Internal checkpoint traceability
| ID | Checkpoint | Pass | Baseline state |
| --- | --- | --- | --- |
| LL-01 | Corpus contract, repository and inventory | 01 | Initial implementation |
| LL-02 | Legacy corpus imports | 01 | Candidate: five ZIP profiles tested locally |
| LL-03 | Integrity, duplicate groups, schema, coverage | 01–02 | Integrated candidate: five real corpus imports and simulated full-data migrations, FTS audit and ZIP budget guards |
| LL-04 | Accessible local explorer and search | 01 | Integrated candidate: media alternatives, explicit timing, local HTTP and rendered-HTML layout checks passed; accessibility qualification pending |
| LL-05 | Northlight adapter, supported builds only | 02 | Planned |
| LL-06 | Multimodal associations and review queue | 02 | Planned |
| LL-07 | Document, conversation and branch reconstruction | 02 | Planned |
| LL-08 | Evidence, canon and contradictions | 03 | Planned |
| LL-09 | Research and rights-aware exports | 03 | Planned |
| LL-10 | Adapter SDK and interoperability | 03 | Planned |

## Next execution
Continue Pass 01 within the existing release boundary. Reconcile main and PROJECT-STATE; resolve remaining qualification gaps, especially synchronized captions, complete representation/fragment contracts, live browser and Windows acceptance, and accessibility qualification. Maintain README and PROJECT-STATE and checkpoint evidence throughout. Report blockers and partial completion honestly; do not defer critical defects or claim deployment without verification.
