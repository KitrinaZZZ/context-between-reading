# Reading Between Contexts

Reading Between Contexts is a research workbench for comparing how AI interprets the same online comment when it receives different background information. The case study examines discussion around Han Hong’s film promotion, where a request for box-office support prompted debate about charity, reciprocity, and who owed whom a favor.

Keep the comment fixed and give each branch its own sources, such as a thread title, a quoted reply, or later event material. In **Compare**, read A and B side by side and see which sources changed, whom each answer takes the comment to be addressing, and which words it cites. The workbench checks whether each quotation appears in its cited source. Use **Research note** to record what the source supports and what remains open. **Export pair** saves the inputs, available answers, and note together.

## The study

The study used 35 comments with quoted replies from three Hupu threads. Adding or withholding the title, quoted reply, and later event material produced eight conditions per comment, for 280 first responses. Ten comments were run once more in all eight conditions, adding 80 repeat responses.

In one comparison, every quotation matched its source, yet the model inferred who would pay for the tickets without support in the supplied material. Across the 80 identical-input pairs, eight changed action label. These observations are specific to the sampled threads and model channel.

The portfolio shows recorded Chinese study responses in English analyst paraphrase. The public workbench ships with fictional inputs and starts with empty results. **Run** sends a fresh exploratory request using the connected inputs.

## Run locally

Use Python 3.10+, Node.js 24, and pnpm 11.19.0. Run these commands from the repository root.

```sh
cd site
pnpm install --frozen-lockfile
pnpm run build
cd ..
python3 scripts/open_context_canvas.py
```

Open [the local workbench](http://127.0.0.1:4188/canvas.html). Choose **Scratch / fictional**, then compare **Run 01** (comment only) and **Run 02** (comment plus quoted reply). You can inspect the input difference and save a note before making a model request.

Fresh responses require a compatible, authenticated Codex CLI. Python assembles the connected inputs and saves the run record locally. The OpenAI `gpt-6.1-sol` alias was recorded for the study, which sent requests through `codex exec` using the Responses protocol. The service did not expose an immutable model snapshot. See the [frozen run configuration](experiments/context-v1.4/run_config.json).

Research and interaction design by Zhetong Zhu, with mentor feedback on the interface. The canvas uses React, React Flow, and TypeScript, built with Vite. The code is available under the [MIT License](LICENSE).

See the [technical notes](TECHNICAL_README.md) for local runtime details and the [earlier research snapshot](https://github.com/KitrinaZZZ/context-between-reading/tree/ef5d3110eb5ec45eef029d99ef51c3f48c0fb0b6) for the project’s first study.
