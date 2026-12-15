# Lorelock

**Preserve the evidence. Reconstruct the narrative. Make knowledge accessible.**

A GreenKappa Labs Worlds initiative for local-first narrative preservation, asset discovery, accessible research and canonical integrity.

## Development status

Early foundation (0.1.0). The local inventory utility enumerates regular files, calculates SHA-256 hashes and writes a portable JSONL manifest and coverage report. A private local corpus import and search candidate is also available. Engine-specific decoding, transcription, semantic reconstruction and canon management remain planned.

## Start here

Requires Python 3.10+; no third-party dependencies for the initial inventory.

```powershell
git clone https://github.com/Trevlabev/Lorelock.git
cd Lorelock
python -m lorelock inventory "C:\Path\To\Authorized\Assets" --output "C:\Path\To\New\Lorelock-Inventory"
python -m unittest discover -s tests -v
```

Choose a new output directory outside the source tree. Inventory reads source files without changing them. It does not decode proprietary archives or copy source content. Keep generated manifests private: paths and filenames may expose sensitive information.

## Architecture

Preservation → extraction → accessibility → normalization → narrative reconstruction → knowledge → presentation.

See [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), and [contributor instructions](AGENTS.md).

## Website

The static landing page lives in [docs/](docs/index.html). To preview locally, run `python -m http.server 8000 --directory docs` and open http://localhost:8000.

For GitHub Pages, select Settings → Pages → Deploy from a branch → main → /docs → Save. The expected project URL is https://trevlabev.github.io/Lorelock/ after successful deployment. Only the docs directory is intended for publication.

## Research and rights

Remedy Connected Universe materials are a proposed private reference corpus, not bundled content. Lorelock is an independent tool, not affiliated with Remedy Entertainment or any other rights holder. Use only sources you are authorized to access; do not bypass access controls or redistribute protected assets without authorization. No private corpus, raw game assets or credentials belong in this public repository.

Copyright GreenKappa Labs; no open-source license has yet been selected.

## Pass 01 local explorer candidate

Requires Python with SQLite FTS5 support. Keep the database and archives outside the public checkout. Import authorized ZIP packages individually, optionally specifying work, build and language. Unknown values remain blank.

```powershell
python -m lorelock.corpus import "C:\Private\Corpus.zip" --db "C:\Private\Lorelock.sqlite"
python -m lorelock.corpus serve --db "C:\Private\Lorelock.sqlite"
```

Open http://127.0.0.1:8765/ on the same machine. Stop with Ctrl+C. Keep source ZIP files at their original paths for media access. The server is local-only, not an authenticated multiuser service. Supported profiles: AW2 master NDJSON, Quantum Break selected CSV tables, RCU vault, Resonant and transcript ZIPs, generic CSV/NDJSON/TXT/Markdown. Non-selected members are inventoried, not decoded. The local explorer supports search, type filters, source drill-down and media links; semantic grouping, complete galleries, captions and accessibility qualification remain incomplete.

### Existing databases and relocated archives

Stop the explorer and back up the SQLite database before migration. Schema v2 adds source-record identifiers and exact document-media references without changing existing records or full-text index rows.

```powershell
python -m lorelock.corpus migrate --db "C:\Private\Lorelock.sqlite"
python -m lorelock.corpus relocate --db "C:\Private\Lorelock.sqlite" --source-id 1 "D:\Private\Corpus.zip"
```

New imports automatically initialize or migrate the schema. Source relocation requires the complete archive SHA-256 to match; the source ID is shown on the Sources page. Stable record links identify an exact archive/version/member/locator, not the same narrative object across changed archive versions. Original document images are linked only by explicit source paths. Unresolved references remain visible; image descriptions are not inferred.

### Accessible media and integrity audit (schema v3 candidate)

Back up the database and stop the explorer before migration. Run `python -m lorelock.corpus migrate --db "C:\Private\Lorelock.sqlite"` before serving an existing v1/v2 database.

```powershell
python -m lorelock.corpus audit --db "C:\Private\Lorelock.sqlite"
python -m lorelock.corpus alternative --db "C:\Private\Lorelock.sqlite" --asset-id 1 --kind description --language en --attribution "Reviewer" "C:\Private\description.txt"
```

Use the asset ID shown in a media detail page. Supply authorized UTF-8 plain text, with description or transcript and explicit attribution. Existing alternatives are retained; no original record is overwritten. Timing is displayed only when explicit valid start_seconds/end_seconds fields exist. Audio/video controls and attributed alternatives are provided; synchronized captions and formal accessibility qualification are pending. The audit compares FTS contents, foreign keys and stable-key coverage, not just counts. Import guardrails: 100,000 ZIP entries, 512 MiB per declared member, 8 GiB declared expanded total, 16 Mi characters for whole-text members. These are not a sandbox; use trusted archives only.

The integrated candidate has been exercised against five private legacy archives and passed the full-text content audit. Synthetic HTTP integration and rendered-HTML layout checks are documented in PROJECT-STATE.md; these do not establish WCAG conformance or Windows acceptance. No corpus content is included.
