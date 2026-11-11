# Context workbench — technical distribution

Editable context nodes feed multiple independent model-run branches. The canvas uses React, TypeScript and React Flow; Python validates inputs, runs an authenticated model CLI, checks exact quotation membership and stores separate versioned records.

## Build and run

Requirements: Python 3.10+, Node.js 20+, pnpm, and a compatible authenticated Codex CLI for live inference. No model is trained and no inference runs when opening the tool.

```sh
cd site
pnpm install --frozen-lockfile
pnpm run build
cd ..
python3 scripts/open_context_canvas.py
```

Open http://127.0.0.1:4188/canvas.html. Use `--port 4194 --no-browser` for an isolated service. `HANHONG_CODEX_BIN` can select the CLI executable; credentials are managed outside the repository. The included command configuration records the CLI interface used by the implementation and may require adjustment for another installed CLI version.

## Operations

- Edit source text; connect one source to several branches.
- Run explicitly to create an actual response in a fresh model context.
- Compare supplied blocks, readings and quotations side by side.
- Attach notes to exact input pairs; export pairs or Save/Open workspaces.
- Inputs edited during a run cannot inherit that run's answer.

The fixture contains fictional input and no prefilled model answers. A `Not run` result is intentional. This export includes source code, technical configuration, schemas, local font assets and their licenses. Research briefs, application material, study reports, real comments, reader forms and runtime logs are not added by this update. The earlier repository history is preserved.

## Runtime boundaries

Inference uses a remote model via the local authenticated CLI. Inputs are capped and tools/search are disabled by the included runner configuration. Format and exact quotation checks do not establish semantic correctness. New execution files are written beneath ignored `data/restricted/`; workspace exports may contain user-supplied material and should remain local when sensitive. Pending server jobs are held in memory; a restart is not database-style job recovery.

Font sources: IBM Plex at https://github.com/IBM/plex and Commit Mono at https://github.com/eigilnikolajsen/commit-mono . Original font files and SIL OFL license text are retained in `site/public/type-study/fonts/`.
