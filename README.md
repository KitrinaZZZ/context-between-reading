# WHO GETS TO SAY “WE”? / 谁有资格说“咱们”？

An open, reproducible computational social-research project on how a celebrity wording controversy becomes a public audit of philanthropic trust, market obligation, and moral membership.

## Research question

How does a seemingly small phrase — “走个面儿” — turn accumulated philanthropic reputation into a publicly inspected, refused, defended, and sometimes revoked social relation?

The project focuses on three mechanisms:

1. **Boundary work** — who may speak as “we,” and who is expected to provide face, money, or loyalty?
2. **Trust translation** — when does philanthropic reputation carry into commercial persuasion, and when is that transfer rejected?
3. **Escalation** — how do evidence-seeking, withdrawal, defense, and moral stigmatization coexist as a “collapse” narrative develops?

## Dataset freeze: v0.2

- 65 collected comments across Weibo, Douyin, and Xiaohongshu
- 56 included in the analytic sample
- 35 safe public excerpt records
- 21 included records retained only in the restricted research set
- 7 pending manual confirmation; 2 excluded
- 10 codebook states, including X0 as a review state rather than a finding

The public repository never includes the restricted full-text dataset. See [docs/ethics_and_release.md](docs/ethics_and_release.md).

## Method

The human-coded workbook is the gold baseline. A model is used only as a blind second coder:

1. create a label-free JSONL input;
2. run an annotation pass;
3. run a critique pass without showing gold labels;
4. evaluate primary-code accuracy and macro-F1;
5. manually review every disagreement and every X0/pending record;
6. freeze the revised v0.3 dataset before building the public interaction.

## Repository map

`data/public/` publishable excerpt dataset and aggregate summary  
`codebook/` versioned analytical codebook  
`prompts/` annotation and critique prompts  
`schemas/` machine-readable input/output contracts  
`scripts/` validation, packet-building, and evaluation tools  
`docs/` research design and ethics protocol

Student-facing execution guide: [AI_AGENT_GUIDE_CN.md](AI_AGENT_GUIDE_CN.md)

Current five-day final production brief: [FINAL_BUILD_BRIEF_CN.md](FINAL_BUILD_BRIEF_CN.md)

## Quick start

```bash
python3 scripts/validate_public_data.py
python3 scripts/build_prompt_packets.py --input /path/to/annotation_input.v0.2.jsonl --output /tmp/prompt_packets.jsonl
python3 scripts/evaluate_predictions.py --gold /path/to/human_labels.v0.2.jsonl --pred /path/to/model_predictions.jsonl --out /tmp/evaluation
```

No external Python packages are required.

## Site (Vite + React + TypeScript)

The interactive research site lives in `site/`. Public JSON data is synced into
`site/public/data/` by `scripts/sync_site_data.py` (run it after each data freeze).

```bash
python3 scripts/sync_site_data.py
cd site
npm install
npm run build      # output in site/dist
npm run dev        # local development
```

The site uses a relative base so the build works on GitHub Pages sub-paths. No backend,
database, or API keys are involved; all data is local JSON.
