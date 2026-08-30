import { useJson } from "../useJson";
import type { SummaryFile } from "../types";

interface Props {
  onNavigate: (section: "trace" | "explore" | "audit" | "methods") => void;
}

export default function Opening({ onNavigate }: Props) {
  const { data: summary } = useJson<SummaryFile>("./data/summary.v0.2.json");

  return (
    <section className="opening">
      <p className="kicker">WHO GETS TO SAY “WE”?</p>
      <h1>
        谁有资格说
        <span className="h1-we">“咱们”</span>？
      </h1>
      <p className="lede">
        一句“走个面儿”，如何从电影首映礼的一句话，变成一场对公益信任、关系义务与道德成员资格的公共审计？
      </p>
      <blockquote className="thesis">
        当公益人物把既有声誉带入商业动员时，公众并不会自动接受这种信任转换。评论区由此成为一个临时的公共审计现场：
        人们重新划定“我们”的边界，追问信任的适用范围，并决定是否继续支持、暂缓判断或进行惩罚。
      </blockquote>

      <div className="opening-actions">
        <button onClick={() => onNavigate("trace")}>看争议如何扩散 →</button>
        <button onClick={() => onNavigate("explore")}>谁在说“我们” →</button>
        <button onClick={() => onNavigate("audit")}>AI 与人工在哪里分歧 →</button>
      </div>

      <dl className="sample-facts">
        <div>
          <dt>样本性质</dt>
          <dd>小样本质性—计算研究，不代表总体民意</dd>
        </div>
        <div>
          <dt>研究对象</dt>
          <dd>评论中的社会动作，不裁定指控真伪</dd>
        </div>
        <div>
          <dt>公开规则</dt>
          <dd>仅展示安全的短证据片段与编码信息</dd>
        </div>
        {summary && (
          <div>
            <dt>当前版本</dt>
            <dd>
              v{summary.dataset_version.replace("v", "")} · 收集 {summary.total_collected} 条 · 纳入{" "}
              {summary.included} 条 · 公开展示 {summary.public_excerpt_records} 条
            </dd>
          </div>
        )}
      </dl>
    </section>
  );
}
