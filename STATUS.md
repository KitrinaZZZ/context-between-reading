# STATUS｜WHO GETS TO SAY “WE”?

更新时间：2026-08-30（Day 1 + Day 2 推进中）

## Day 1：资料与结构

- [x] 阅读 Final Brief、AI_AGENT_GUIDE、代码本、schema、脚本
- [x] 建立 `data/public/source_manifest.v0.2.json`（20 条来源，含 Primary / Institutional / Reputable Media / Academic / Platform）
- [x] 建立三轨时间线 `data/public/timeline.v0.2.json`（event / institutional / discourse）
- [x] 公开数据安全检查（`scripts/validate_public_data.py`）
- [x] Vite + React + TypeScript 网站骨架（`site/`，含五板块组件与数据同步脚本；依赖安装与 build 需在有网络环境执行）
- [x] 本文件与 `DECISIONS.md`

## Day 2：AI 盲测与评估

- [x] 预检：公开数据验证、盲测输入生成（60 条“纳入”，见 DECISIONS）
- [x] 第一轮盲测编码（53 条，`agent-workspace/runs/pass1/`）
- [x] 第二轮批判性复核（修改 4 条，`agent-workspace/runs/pass2/` + self_revision_summary）
- [x] 解锁人工标签并评估两轮（一致率 54.7% / 54.7%，macro-F1 0.683 / 0.677）
- [x] 分歧复核表（38 行，`agent-workspace/runs/evaluation/disagreement_review.csv`）
- [x] `agent-workspace/runs/METHODS_MEMO.md`
- [x] 公开 AI Audit 数据（`data/public/ai_audit.v1.0.json`）

## 待学生/老师完成

1. 确认 56 vs 60 条纳入口径；
2. 逐条打开 20 条来源并否决不可靠者；
3. 在 `disagreement_review.csv` 填写“学生最终决定”；
4. 提供 `review_queue.v0.2.json`（当前以 Excel 5 条“待确认”代替）；
5. 在有网络环境运行 `cd site && npm install && npm run build` 验证构建；
6. 决定 7 条泄漏记录是否接受排除，或提供无标签输入重跑完整盲测。

## 已验证来源数量

20 条（全部经 agent 打开页面核对；其中 2 条 Platform 来源标记为 Partial，需要学生逐条确认）。

## 剩余风险

1. 样本条数口径：Brief 写 56 条纳入，当前 Excel 为 60 条纳入 + 5 条待确认，需与老师确认。
2. 盲测泄漏：公开 `comments.v0.2.json` 本身含 35 条人工主代码，构建输入时已看到 7 条（CMT-001/002/003/004/005/009/010），已从盲测样本排除并在评估中说明。
3. 原始首映视频：仅找到平台转发的片段页与解说视频，原始出处需学生确认。
4. 网站构建：沙箱无网络，无法本地安装依赖；`npm run build` 需在联网环境验证。
