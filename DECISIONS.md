# DECISIONS｜决策记录

所有偏离默认流程的决定都记录在此，便于老师复核。

## D-01｜盲测输入条数：采用 Excel 当前状态（60 条纳入）

- 现象：Brief v0.2 写“纳入 56 条 / 待确认 7 条 / 排除 2 条”；最新审校版 Excel（_补全_重写理由）显示“纳入 60 条 / 待确认 5 条”。
- 处理：以最新 Excel 的“纳入”状态为准，生成 60 条盲测输入；差异写入 STATUS 风险项。
- 学生动作：与老师确认 v0.2 冻结口径，确认后更新 `summary.v0.2.json` 与 `README.md` 的数字。

## D-02｜盲测泄漏处理：排除 7 条已知答案的记录

- 现象：构建输入时发现公开 `data/public/comments.v0.2.json` 已含 35 条人工主代码；读取该文件头部时，CMT-001/002/003/004/005/009/010 共 7 条的金标已被看到。
- 处理：这 7 条不进入 AI 盲测编码与评估（n = 53）；方法备忘录中如实披露。
- 备选：若老师可提供无标签的 `annotation_input.v0.2.jsonl`，可在全新会话重跑完整 56/60 条盲测。
- 隔离措施：agent-workspace 内的公开数据副本已移除人工代码列，防止进一步泄漏。

## D-03｜Excel 提取只读 A–I 列

- 处理：用脚本只物化 Record_ID、纳入状态、事件阶段、平台、评论文本五列；M–R 列（主代码/次代码/理由/证据）不进入脚本内存。脚本保留在 `agent-workspace/scripts/`。

## D-04｜来源核验标准

- 事件与机构事实只采用 Primary / Institutional / Reputable Media；Platform 来源仅作话语扩散例证，标记 Partial 并需学生确认。
- 学术来源保存论文/书籍/出版社页面完整出处，不以搜索摘要代替。

## D-05｜网站技术范围

- 按 Brief：Vite + React + TypeScript，本地 JSON，无后端、无数据库、无登录投稿。部署目标 GitHub Pages，路由使用 HashRouter 以避免子路径刷新白屏。

## D-06｜数据安全

- 完整评论文本、原始链接、用户名与 H1 原文只留在本地受限数据（`data/restricted/`、`private_input/`、`runs/`，均已被 `.gitignore` 排除）；公开数据只保留安全短片段与代码元数据。
