# Lorelock

**Preserve the evidence. Reconstruct the narrative. Make knowledge accessible.**

A GreenKappa Labs Worlds initiative for local-first narrative preservation, asset discovery, accessible research and canonical integrity.

## Development status

Early foundation (0.1.0). The local inventory utility enumerates regular files, calculates SHA-256 hashes and writes a portable JSONL manifest and coverage report. Engine-specific decoding, transcription, semantic reconstruction, search interfaces and canon management are planned, not implemented.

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
