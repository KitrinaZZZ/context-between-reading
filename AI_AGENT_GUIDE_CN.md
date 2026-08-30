# AI Agent 使用说明｜盲测编码、复核与评估

> 范围说明：本文件只负责 `FINAL_BUILD_BRIEF_CN.md` 中 Day 2 的盲测编码流程。项目整体目标、资料收集和网站开发以 Final Brief 为准。

本说明用于指导学生让 AI Agent 继续执行本项目。目标不是让 AI 替代人工判断，而是把 AI 作为一名**看不到人工答案的第二编码者**，完成盲测、复核、评估和方法总结。

## 一、这次只做什么

本轮只完成以下工作：

1. 对 56 条已纳入评论进行第一轮盲测 AI 编码；
2. 在不查看人工标签的前提下，让 AI 复核自己的第一轮结果；
3. 两轮结果完成后再解锁人工标签，运行评估脚本；
4. 整理分歧案例并写方法反思；
5. 为 v0.3 数据冻结提出修改建议。

在盲测编码阶段，**不继续收集评论、不做爬虫、不同时开发网站、不判断任何指控是否属实**。

## 二、必须遵守的隔离规则

公开仓库和受限数据必须分开保存。

### AI 盲测前可以看到

- 整个公开仓库；
- `codebook/codebook.v0.2.yaml`；
- `prompts/annotation_system_v1.md`；
- `prompts/critique_system_v1.md`；
- `schemas/prediction.schema.json`；
- 受限数据包中的 `annotation_input.v0.2.jsonl`。

### AI 盲测完成前绝对不能看到

- `human_labels.v0.2.jsonl`；
- 导师审校版 Excel；
- `research_all.v0.2.json`；
- `review_queue.v0.2.json`；
- 任何已经包含人工主代码的旧 JSON。

不要只在提示词里告诉 Agent “不要看答案”。必须在文件层面隔离：新建一个公开仓库的干净本地副本，只加入 `annotation_input.v0.2.jsonl`。第一轮与第二轮完成并验证后，才能把人工标签复制进来。

受限数据、完整评论、来源链接和模型逐条预测都不得上传公开 GitHub。

## 三、推荐工作目录

```text
agent-workspace/
└── repo/                              # 解压后的公开仓库，也是 Agent 工作目录
    ├── private_input/
    │   └── annotation_input.v0.2.jsonl # 盲测阶段唯一可见的受限文件
    └── runs/
        ├── pass1/
        ├── pass2/
        └── evaluation/
```

完成两轮盲测后，再加入：

```text
private_input/
├── human_labels.v0.2.jsonl
└── review_queue.v0.2.json
```

`private_input/` 和 `runs/` 已被 `.gitignore` 排除。仍需在每次提交前用 `git status` 检查，不能使用强制添加。

## 四、启动 Agent 时先发这段

```text
你正在执行一个计算社会学研究项目。请先阅读 README.md、NEXT_STEP.md、
codebook/codebook.v0.2.yaml、schemas/prediction.schema.json，以及 prompts 目录。

你的任务是完成盲测 AI 第二编码、第二轮自我复核、结果验证和后续评估。
不要扩展研究范围，不要收集新数据，不要上网核实或判断评论中的指控是否属实，
不要推断评论者身份，也不要把受限数据写入公开仓库。

在盲测阶段，你只能读取 private_input/annotation_input.v0.2.jsonl，
不得寻找或读取人工标签、Excel、research_all 或 review_queue。

你必须实际创建文件并运行仓库中的验证脚本，不能只给我操作建议。
遇到单条编码困难时使用 X0 或降低 confidence，不要停下整个任务。
每完成一个阶段，汇报：处理条数、验证结果、输出路径和仍需人工决定的问题。
```

## 五、阶段 0：预检

让 Agent 执行：

1. 检查输入文件是否正好有 56 个不重复的 `record_id`；
2. 检查人工标签和 Excel 当前不可见；
3. 运行 `python3 scripts/validate_public_data.py`；
4. 阅读代码本与预测 Schema；
5. 创建 `runs/pass1/`、`runs/pass2/` 和 `runs/evaluation/`。

预检完成标准：公开数据验证通过，输入为 56 条，没有人工标签泄漏。

## 六、阶段 1：第一轮盲测编码

向 Agent 发送：

```text
现在进行第一轮盲测。按照 prompts/annotation_system_v1.md 和
schemas/prediction.schema.json，对 private_input/annotation_input.v0.2.jsonl
中的 56 条记录逐条编码。

每条必须输出：record_id、primary_code、secondary_codes、
contains_unverified_claim、coding_difficult、evidence_excerpt、rationale、confidence。

请分批处理，每批 8–12 条，持续追加到
runs/pass1/model_predictions_pass1.jsonl。不要读取任何人工答案，
不要根据整体标签数量强行配平。完成后运行 validate_jsonl.py。
如果验证失败，修复格式或缺失记录，直到 56 条全部通过。
```

第一轮完成标准：

- 恰好 56 行有效 JSONL；
- `record_id` 无缺失、无重复；
- 每条只有一个主代码、最多两个次代码；
- 证据片段来自原评论；
- 验证脚本通过。

## 七、阶段 2：第二轮批判性复核

第二轮可以看到原始输入和第一轮预测，但仍不能看到人工标签。

向 Agent 发送：

```text
现在进行第二轮复核。阅读 prompts/critique_system_v1.md，逐条比较原始输入与
runs/pass1/model_predictions_pass1.jsonl。

重点检查：是否把情绪误当成社会动作；T1 是否真的连接了两个领域；
E1 是否存在索要、比较或核验动作；H1 是否属于整体人格降格；
X0 是否被滥用；evidence_excerpt 是否真正支持主代码。

把完整的第二轮结果写入 runs/pass2/model_predictions_pass2.jsonl，
保留未修改记录，也必须保证最终仍为 56 条。完成后运行验证脚本。
同时生成 runs/pass2/self_revision_summary.md，统计哪些记录被修改、
从什么代码改到什么代码，以及修改理由。
```

第二轮完成标准：第二份 56 行 JSONL 验证通过，并有自我修改摘要。

## 八、阶段 3：解锁人工标签并评估

只有前两轮文件均通过验证后，学生才把以下文件复制进 `private_input/`：

- `human_labels.v0.2.jsonl`；
- `review_queue.v0.2.json`。

然后向 Agent 发送：

```text
两轮盲测已经锁定，现在允许读取 human_labels.v0.2.jsonl 和 review_queue.v0.2.json。
不得修改人工标签文件。

分别使用 scripts/evaluate_predictions.py 评估 pass1 和 pass2，输出到：
runs/evaluation/pass1/ 与 runs/evaluation/pass2/。

检查每个目录都生成 metrics.json、confusion_matrix.csv 和 disagreement.csv。
比较两轮 primary_accuracy、macro_f1、各代码 F1、缺失 ID 数量和分歧数量。
不要把冒烟测试或人工标签自比结果当成真实模型成绩。
```

## 九、阶段 4：分歧复核

让 Agent 建立 `runs/evaluation/disagreement_review.csv`，每行包含：

- `record_id`；
- 人工主代码；
- 第一轮主代码；
- 第二轮主代码；
- 模型置信度；
- 最短证据片段；
- 分歧类型；
- Agent 的复核建议；
- 学生最终决定；
- 是否需要修改代码本。

必须纳入：

1. 所有人工—模型主代码分歧；
2. 所有 `confidence < 0.70` 的结果；
3. `review_queue.v0.2.json` 中的 9 条记录；
4. 所有 X0。

Agent 只能提出建议，不能自行覆盖人工标签。`学生最终决定`必须由学生填写。

## 十、阶段 5：方法反思与 v0.3 建议

最后让 Agent 根据真实评估结果起草 `runs/METHODS_MEMO.md`，内容控制在 300–500 字，回答：

1. 哪些代码最容易被模型混淆？
2. 这些错误是语言理解问题、上下文不足，还是代码本边界不清？
3. 第二轮批判性复核是否真的改善结果？
4. H1 的加入是否减少了 X0？
5. v0.3 应修改哪些定义、标签或公开规则？

Agent 不得编造指标、案例或结论。所有数字必须来自 `metrics.json`，所有案例必须能回到对应 `record_id`。

## 十一、学生最后应提交什么

```text
runs/
├── pass1/model_predictions_pass1.jsonl
├── pass2/model_predictions_pass2.jsonl
├── pass2/self_revision_summary.md
├── evaluation/pass1/metrics.json
├── evaluation/pass1/confusion_matrix.csv
├── evaluation/pass1/disagreement.csv
├── evaluation/pass2/metrics.json
├── evaluation/pass2/confusion_matrix.csv
├── evaluation/pass2/disagreement.csv
├── evaluation/disagreement_review.csv
└── METHODS_MEMO.md
```

同时提交一张终端截图，显示两份预测文件均通过验证。

## 十二、禁止事项

- 不得把人工标签提前交给 Agent；
- 不得让 Agent 修改原始人工标签来提高分数；
- 不得只挑选容易的评论运行；
- 不得把未经核验的指控写成项目事实；
- 不得上传受限数据、完整评论、评论对应的直接社媒链接或逐条模型预测；
- 不得把小样本结果描述为总体民意；
- 不得在本轮开始开发网站或继续扩采。

完成以上文件后，才进入 v0.3 数据冻结和互动网站开发。
