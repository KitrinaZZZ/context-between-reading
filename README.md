# Reading Between Contexts

Reading Between Contexts is a research and interaction design project about using AI to read online discussion. It asks what changes when a model reads the same comment with a thread title, a quoted reply, or later information about the event. The project grew out of a debate around Han Hong’s film promotion. It brings together a completed study of 35 comments and a local workbench for comparing model readings, checking evidence, and recording a researcher’s judgment.

[How the project started](#how-the-project-started) · [Study design](#study-design) · [Findings](#what-the-study-found) · [Current status](#current-status) · [Run locally](#run-locally)

## How the project started

On June 17, 2026, the film *抓特务* premiered in Beijing. Han Hong, who wrote music for the film and is widely associated with charitable work, appealed for box-office support. In a June 30 apology, she singled out her wording, “走个面,” a colloquial appeal involving showing up or giving face. Discussion around the remark brought ticket sales, goodwill earned through charity, and expectations of returning a favor into the same conversation. On July 2, her foundation issued a statement distinguishing its charitable operations from her cultural and promotional work. The study treats the apology and foundation statement as attributed accounts, and many of the comments were written before either appeared. [Premiere coverage](https://www.xinhuanet.com/ent/20260618/c628f5d3989f4d548f5d91c6129632ce/c.html) · [Han Hong’s apology](https://m.thepaper.cn/newsDetail_forward_33485189) · [Foundation statement](https://m.gmw.cn/2026-07/02/content_1304517578.htm)

The first version of the project, *Who Gets to Say “We”?*, traced how people invoked trust and obligation in the debate and used a codebook to describe actions such as criticism, refusal, and support. That work raised a practical problem. Two comments can both sound critical while addressing different things. One may criticize Han Hong, another may reject the idea that charitable work creates an obligation to buy a ticket, and a third may simply be rebutting the previous commenter. A short reply can also explain someone’s wording while keeping a critical tone. To study those differences, the project began preserving the immediate exchange and testing what happened when a model could see it. [Earlier research snapshot](https://github.com/KitrinaZZZ/context-between-reading/tree/ef5d3110eb5ec45eef029d99ef51c3f48c0fb0b6)

Desk research helped define what the tool needed to show. Apple’s pause of news and entertainment notification summaries provided a product example of the stakes of generated language. Research on summary faithfulness gave a reason to check the whole claim against the source, and work on stance detection showed that outside information can worsen classification in some settings. Those examples informed two design choices here. Keep the source beside the model’s reading, and vary context one source at a time. [Apple’s iOS 18.3 release notes](https://support.apple.com/en-us/121161) · [Maynez et al., 2020](https://aclanthology.org/2020.acl-main.173/) · [Nguyen and Kim, 2025](https://aclanthology.org/2025.findings-acl.764/)

## Study design

**Research question.** When the comment stays fixed, how do different kinds of context change what the model thinks the comment is doing, whom it addresses, and what evidence the model can cite? Repeating some inputs helps show how much a reading can change between calls even when the source text stays the same.

### From the collection to the study sample

| Stage | Count | What it represents |
| --- | ---: | --- |
| Registered | 213 | Records logged across the earlier collection and later expansion |
| Retained | 100 | 95 forum replies and five discussion posts kept after screening |
| Complete comments | 53 | Comments with enough visible material to keep for analysis |
| Included in this study | 35 | All complete comments with a captured quoted reply, from three Hupu threads |

The collection kept the comment, visible quoted reply, and thread title in separate fields. Related provenance, including the location in the thread and capture details, stayed with the source record. Deleted or unrecoverable replies and unclear images could make a record incomplete. The 18 complete comments without a visible quote stayed outside this experiment because they could only support a different kind of comparison. One additional thread was kept separately because its title introduced an unverified claim.

### Eight conditions for each comment

The comment stayed fixed. Three sources could be present or absent independently. The **thread title** provided the framing of the discussion, the **quoted reply** showed the immediate statement being answered, and **later event material** provided attributed background from the apology and foundation statement. The eight combinations ranged from comment alone to comment with all three sources. The event condition tests what a model does with later information, which earlier commenters may never have seen.

The 35 comments produced **280 first responses**. Ten comments were run a second time in each of the eight conditions, producing **80 additional responses** and **360 responses in total**. Requests used independent sessions and the same Chinese-language instructions. The saved response includes a main reading, action label, target, claims with cited spans, an alternative reading, unresolved information, and the model’s own assessment of the evidence.

![Diagram of eight input combinations and the split between 280 first responses and 80 repeats](docs/images/experiment-settings.webp)

*From the project introduction video. Each node represents one combination of title, reply, and later event material. The same 35 comments appear in every combination.*

## What the study found

The table compares each single source against the same comment-only baseline. In each row the other two sources are absent.

| Source added | First responses with a changed action label |
| --- | ---: |
| Quoted reply | 11 of 35 |
| Thread title | 8 of 35 |
| Later event material | 3 of 35 |

The label also changed in **8 of 80 identical-input repeat pairs**. That variation makes it important to inspect the readings themselves and to treat the reported counts as observations from this sample and model channel.

**A reply can clarify the question.** In N028, the quoted reply supplied a question about why Beijing kept being mentioned. The model moved from an undetermined reading to a possible explanation about belonging to a particular circle. The people being referred to and the possibility of a critical tone remained open.

![N028 side by side. The comment-only answer is undetermined, while the answer with the reply suggests an explanation](docs/images/n028-matched-readings.webp)

*N028 from the introduction video. The two readings are English analyst paraphrases of saved Chinese responses.*

**A label can stay fixed while the target changes.** In N002, both readings were labeled criticism or refusal. The reply helped the model identify a more specific target. That difference would disappear in a table of labels alone.

**A matching quotation can sit alongside an unsupported inference.** All 1,055 cited spans in the study matched supplied text. In N024, however, one reading inferred that a proposed ticket reimbursement would come from personal funds. The inputs gave no funding source. A repeat of the same input treated the proposal as hypothetical and left out the funding detail.

![N024 evidence check. All three quoted spans match, but the response adds an unsupported self-funded qualifier](docs/images/n024-quotation-check.webp)

*N024 from the introduction video. The comparison is shown in English analyst paraphrase. The quotation check and the unsupported funding detail are visible together.*

**Added context can leave ambiguity intact.** In N035, the reply made an ironic interpretation more plausible, while the target of the irony remained open. Both readings retained the undetermined label.

After the run, an inspection with access to the model responses flagged places where the interpretation needed a closer look. Two readers also provided 30 qualitative readings across 15 comments. Their readings showed how plausible interpretations could diverge, including over the target of sarcasm. These materials serve as qualitative references. The formal study covers one model channel and a purposive sample from three threads. Population-level opinion, author intention, and comparative accuracy remain outside that evidence.

## How the workbench took shape

The first Python console put inputs, execution records, and evidence on one screen. It made the run inspectable, but the technical detail made it hard to follow a change in meaning. A browser walkthrough made a single comparison clearer while fixing the route through the case. A factorial atlas made all eight conditions visible. The editable workbench kept that structure and let the researcher choose which sources to connect and which two runs to compare.

![Workbench canvas with one fictional comment feeding three branches and additional sources connected by wires](docs/images/fictional-workbench.webp)

*Workbench demonstration from the introduction video. Three branches share a fictional comment. The second adds a reply, and the third adds a reply and event background. The answers shown were generated for the video demonstration.*

The canvas is designed for the point between receiving a model answer and using it in analysis. A researcher can connect the same comment to two branches, add one source to B, and open **Compare**. The view shows the input differences alongside the two readings. The researcher can locate a quoted span, decide whether it supports the full claim, and record a judgment in **Research note**. Notes and responses are matched to their exact inputs, so editing the text does not carry an earlier judgment onto a different comparison. **Export pair** records the inputs, available responses, and the note together.

React, React Flow, TypeScript, and Vite build the interface. Python assembles requests from the connected sources, validates the output structure, checks quoted spans against the cited source, and stores run records locally. The study used the OpenAI `gpt-6.1-sol` alias via the authenticated `codex exec` CLI and the Responses protocol. The run configuration records the alias, and an immutable server snapshot was unavailable. [Frozen run configuration](experiments/context-v1.4/run_config.json) · [Technical notes](TECHNICAL_README.md)

## Current status

The 360-response study, quotation checks, and qualitative reader comparison are complete for this case. The workbench is available as a local prototype. The published repository has been checked with a fresh dependency install, a production build, and a local launch using the fictional fixture.

The portfolio illustrates saved Chinese study responses using English analyst paraphrases. The public repository supplies fictional starting material, and its outputs are empty until a visitor runs the example. **Run** generates a new exploratory response under a separate English-language protocol. Original comments, direct comment links, and formal response records remain in the restricted archive.

The next study is an observation of people using the interface. A researcher new to the tool would build a matched pair, find a quoted span, and point out an inference that goes beyond one source. Watching where they hesitate would show what needs to change in the comparison or evidence view. The two reading forms were completed outside the tool. Usability, transfer to other discussions, and behavior across different models remain open questions.

## Run locally

Use Python 3.10+, Node.js 24, and pnpm 11. The project pins pnpm 11.19.0. Run these commands from the repository root.

```sh
cd site
pnpm install --frozen-lockfile
pnpm run build
cd ..
python3 scripts/open_context_canvas.py
```

Open the local workbench and choose **Scratch / fictional**. Open **Compare** with **Run 01** as A (comment only) and **Run 02** as B (comment plus quoted reply). You can see the one input difference, write a note, and export the pair before making a model request. For fresh responses, use a compatible, authenticated Codex CLI and run both branches under the same exploratory protocol. [Open the local workbench](http://127.0.0.1:4188/canvas.html)

Research and interaction design by Zhetong Zhu, with mentor feedback on the interface. The source code is available under the [MIT License](LICENSE).
