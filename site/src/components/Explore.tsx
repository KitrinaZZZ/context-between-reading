import { useMemo, useState } from "react";
import { useJson } from "../useJson";
import type { CommentRecord, CommentsFile } from "../types";

const CODE_ORDER = ["B1", "F1", "C1", "T1", "E1", "P1", "D1", "U1", "H1", "X0"];
const CODE_LABELS: Record<string, string> = {
  B1: "代词边界",
  F1: "面子拒绝",
  C1: "圈层区分",
  T1: "信任跨界",
  E1: "证据劳动",
  P1: "惩罚行动",
  D1: "反向辩护",
  U1: "悬置判断",
  H1: "道德污名化",
  X0: "暂无法编码",
};

function phaseKey(phase: string): string {
  return phase.trim().charAt(0);
}

const PHASE_ORDER = ["A", "B", "C"];

export default function Explore() {
  const { data, loading, error } = useJson<CommentsFile>("./data/comments.v0.2.json");
  const [platform, setPlatform] = useState("全部");
  const [phase, setPhase] = useState("全部");
  const [code, setCode] = useState("全部");
  const [selected, setSelected] = useState<CommentRecord | null>(null);

  const records = data?.records ?? [];
  const platforms = useMemo(
    () => ["全部", ...Array.from(new Set(records.map((r) => r.platform)))],
    [records],
  );
  const phases = useMemo(
    () => ["全部", ...Array.from(new Set(records.map((r) => phaseKey(r.phase))))],
    [records],
  );

  const filtered = useMemo(() => {
    return records.filter((r) => {
      if (platform !== "全部" && r.platform !== platform) return false;
      if (phase !== "全部" && phaseKey(r.phase) !== phase) return false;
      if (code !== "全部" && r.primary_code !== code) return false;
      return true;
    });
  }, [records, platform, phase, code]);

  if (loading) return <section className="page"><p className="loading">正在加载评论数据…</p></section>;
  if (error || !data) {
    return (
      <section className="page">
        <p className="error">数据加载失败：{error ?? "无数据"}</p>
      </section>
    );
  }

  const rows = CODE_ORDER.filter((c) => filtered.some((r) => r.primary_code === c));
  const cols = PHASE_ORDER.filter((p) => filtered.some((r) => phaseKey(r.phase) === p));

  return (
    <section className="page explore">
      <p className="kicker">EXPLORE</p>
      <h2>谁在说“我们”：时间 × 社会动作</h2>
      <p className="page-intro">
        每个点是一条公开安全的评论片段。颜色是社会动作代码，横轴是事件阶段，纵轴是代码。点击任意点查看短证据片段与研究者编码理由。
        出于伦理限制，不展示完整评论、用户名或评论对应的直接链接。
      </p>

      <div className="controls">
        <label>
          平台
          <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
            {platforms.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        </label>
        <label>
          阶段
          <select value={phase} onChange={(e) => setPhase(e.target.value)}>
            {phases.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        </label>
        <label>
          主代码
          <select value={code} onChange={(e) => setCode(e.target.value)}>
            <option value="全部">全部</option>
            {CODE_ORDER.filter((c) => records.some((r) => r.primary_code === c)).map((c) => (
              <option key={c} value={c}>
                {c} {CODE_LABELS[c]}
              </option>
            ))}
          </select>
        </label>
      </div>

      <p className="sample-note">
        当前显示 {filtered.length} / {records.length} 条公开安全片段 · 样本为有目的抽样，不估计总体民意
      </p>

      <div className="dotgrid-wrap">
        <div className="dotgrid">
          <div className="dotgrid-head">
            <span className="dotgrid-corner">代码＼阶段</span>
            {cols.map((c) => (
              <span key={c} className="dotgrid-col">{c}</span>
            ))}
          </div>
          {rows.map((rowCode) => (
            <div className="dotgrid-row" key={rowCode}>
              <span className="dotgrid-label">
                {rowCode} <small>{CODE_LABELS[rowCode]}</small>
              </span>
              {cols.map((col) => {
                const inCell = filtered.filter(
                  (r) => r.primary_code === rowCode && phaseKey(r.phase) === col,
                );
                return (
                  <span className="dotgrid-cell" key={col}>
                    {inCell.map((r) => (
                      <button
                        key={r.record_id}
                        className={`dot dot-${rowCode}${selected?.record_id === r.record_id ? " selected" : ""}`}
                        title={`${r.record_id} · ${r.excerpt}`}
                        onClick={() => setSelected(r)}
                        aria-label={`${r.record_id}：${r.excerpt}`}
                      />
                    ))}
                  </span>
                );
              })}
            </div>
          ))}
        </div>
      </div>

      <div className="legend">
        {CODE_ORDER.filter((c) => records.some((r) => r.primary_code === c)).map((c) => (
          <span className="legend-item" key={c}>
            <span className={`swatch swatch-${c}`} /> {c} {CODE_LABELS[c]}
          </span>
        ))}
      </div>

      {selected ? (
        <div className="detail-card">
          <div className="detail-head">
            <span className={`badge badge-code`}>{selected.primary_code} {CODE_LABELS[selected.primary_code]}</span>
            <span className="detail-id">{selected.record_id}</span>
            {selected.coding_difficult && <span className="badge badge-warn">边界案例</span>}
          </div>
          <blockquote className="detail-excerpt">“{selected.excerpt}”</blockquote>
          <p className="detail-meta">
            {selected.phase} · {selected.platform} · 采集于 {selected.captured_date}
            {selected.secondary_codes.length > 0 && (
              <> · 次代码：{selected.secondary_codes.join("、")}</>
            )}
          </p>
          <p className="detail-rationale">研究者编码理由：{selected.coding_rationale}</p>
        </div>
      ) : (
        <p className="detail-hint">点击任意圆点查看该条评论的短证据片段与编码理由。</p>
      )}
    </section>
  );
}
