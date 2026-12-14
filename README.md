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
