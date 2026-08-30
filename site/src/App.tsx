import { useState } from "react";
import Opening from "./components/Opening";
import Trace from "./components/Trace";
import Explore from "./components/Explore";
import Audit from "./components/Audit";
import Methods from "./components/Methods";

type SectionId = "opening" | "trace" | "explore" | "audit" | "methods";

const NAV: { id: SectionId; label: string }[] = [
  { id: "opening", label: "OPENING" },
  { id: "trace", label: "TRACE" },
  { id: "explore", label: "EXPLORE" },
  { id: "audit", label: "AUDIT" },
  { id: "methods", label: "METHODS" },
];

export default function App() {
  const [section, setSection] = useState<SectionId>("opening");

  return (
    <div className="app">
      <header className="site-header">
        <div className="brand" onClick={() => setSection("opening")}>
          <span className="brand-mark">WE?</span>
          <span className="brand-title">WHO GETS TO SAY “WE”?</span>
        </div>
        <nav className="site-nav" aria-label="主导航">
          {NAV.map((item) => (
            <button
              key={item.id}
              className={section === item.id ? "nav-link active" : "nav-link"}
              onClick={() => setSection(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
      </header>

      <main>
        {section === "opening" && <Opening onNavigate={setSection} />}
        {section === "trace" && <Trace />}
        {section === "explore" && <Explore />}
        {section === "audit" && <Audit />}
        {section === "methods" && <Methods />}
      </main>

      <footer className="site-footer">
        <p>小样本质性—计算研究，不代表总体民意。项目研究评论中的社会动作，不裁定指控真伪。</p>
        <p>v0.2 · 2026-08 · 公开数据仅含安全短片段</p>
      </footer>
    </div>
  );
}
