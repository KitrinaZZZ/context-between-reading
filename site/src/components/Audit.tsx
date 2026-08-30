import { useJson } from "../useJson";
import type { AuditFile } from "../types";

function fmt(n: number | undefined): string {
  return n === undefined ? "—" : (n * 100).toFixed(1) + "%";
}

export default function Audit() {
  const { data, loading, error } = useJson<AuditFile>("./data/ai_audit.v1.0.json");

  return (
    <section className="page audit">
      <p className="kicker">AUDIT</p>
      <h2>人类和 AI 在哪里意见不同</h2>
      <p className="page-intro">
        AI 作为看不到人工答案的第二编码者，完成两轮盲测编码。这里展示两轮结果与人工标签的一致率、macro-F1、
        各代码 F1 与分歧说明。重点不是证明 AI 很准，而是展示社会学分类中哪些边界无法被关键词轻易解决。
      </p>

      {loading && <p className="loading">正在加载评估结果…</p>}
      {error && (
        <div className="placeholder-box">
          <p>AI 评估数据尚未生成。</p>
          <p>
            该板块将在 Day 2 盲测与评估完成后，由 <code>runs/evaluation/</code> 的指标自动生成
            <code> ai_audit.v1.0.json</code> 后显示真实结果。
          </p>
        </div>
      )}

      {data && (
        <>
          <div className="metric-grid">
            {(["pass1", "pass2"] as const).map((pass) => {
              const m = data[pass];
              return (
                <div className="metric-card" key={pass}>
                  <h3>{pass === "pass1" ? "第一轮盲测" : "第二轮批判性复核"}</h3>
                  <dl>
                    <div><dt>主代码一致率</dt><dd>{fmt(m.primary_accuracy)}</dd></div>
                    <div><dt>macro-F1</dt><dd>{fmt(m.macro_f1)}</dd></div>
                    <div><dt>配对记录</dt><dd>{m.paired}</dd></div>
                    <div><dt>缺失 ID</dt><dd>{m.missing_ids.length}</dd></div>
                  </dl>
                </div>
              );
            })}
          </div>

          <table className="perlabel">
            <thead>
              <tr>
                <th>代码</th>
                <th>人工支持数</th>
                <th>P1 精确率</th>
                <th>P1 F1</th>
                <th>P2 精确率</th>
                <th>P2 F1</th>
              </tr>
            </thead>
            <tbody>
              {Object.keys(data.pass2.per_label).map((label) => {
                const p1 = data.pass1.per_label[label];
                const p2 = data.pass2.per_label[label];
                if (!p1 || !p2) return null;
                return (
                  <tr key={label}>
                    <td>{label}</td>
                    <td>{p2.support}</td>
                    <td>{fmt(p1.precision)}</td>
                    <td>{fmt(p1.f1)}</td>
                    <td>{fmt(p2.precision)}</td>
                    <td>{fmt(p2.f1)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>

          {data.notes.length > 0 && (
            <div className="audit-notes">
              <h3>方法说明</h3>
              <ul>
                {data.notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </section>
  );
}
