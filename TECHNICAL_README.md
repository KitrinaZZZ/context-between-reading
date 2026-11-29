# Technical notes

Follow the [README](README.md#run-locally) to build and open the workbench. The Python server listens on loopback. Start it on a different port or keep it from opening a browser with `python3 scripts/open_context_canvas.py --port 4194 --no-browser`.

## Local runs

Opening the workbench loads a fictional example with empty results. **Run** sends the connected comment and context to the remote model through an authenticated Codex CLI. Use `HANHONG_CODEX_BIN` to select the executable if needed. The runner configuration records the CLI interface used in the study. Different CLI versions may require configuration adjustments.

The workbench checks the response format and looks for each quoted span in its cited input. The researcher judges whether the span supports the claim. The [frozen configuration](experiments/context-v1.4/run_config.json) records the study alias and protocol. The original research archive is held locally under restricted access.

Execution records are stored under `data/restricted/`, which Git ignores. Workspace and pair exports can contain the connected text and returned answers. Keep exports containing study materials local.

## Source files

- [Canvas](site/src/canvas/) contains the editable graph, comparison view, and workspace state.
- [Local server](scripts/serve_context_canvas.py) serves the interface and queues exploratory runs.
- [Python runner](scripts/context_patch.py) assembles requests and checks returned evidence.
- [Fictional example](site/public/data/context-canvas.public.json) contains the public starting inputs.
- [Font files and SIL OFL licenses](site/public/type-study/fonts/) include IBM Plex and Commit Mono. [IBM Plex](https://github.com/IBM/plex) · [Commit Mono](https://github.com/eigilnikolajsen/commit-mono)
