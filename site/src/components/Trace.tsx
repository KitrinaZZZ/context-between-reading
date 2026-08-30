import { useJson } from "../useJson";
import type { TimelineFile, SourceManifestFile } from "../types";

const TRACK_ORDER = ["event", "institutional", "discourse"];

export default function Trace() {
  const timeline = useJson<TimelineFile>("./data/timeline.v0.2.json");
  const manifest = useJson<SourceManifestFile>("./data/source_manifest.v0.2.json");

  if (timeline.loading || manifest.loading) {
    return <section className="page"><p className="loading">正在加载时间线…</p></section>;
  }
  if (timeline.error || manifest.error) {
    return (
      <section className="page">
        <p className="error">数据加载失败：{timeline.error ?? manifest.error}</p>
      </section>
    );
  }

  const tl = timeline.data!;
  const sources = new Map(manifest.data!.sources.map((s) => [s.source_id, s]));

  const tracks = TRACK_ORDER.map((id) => tl.tracks.find((t) => t.id === id)).filter(
    (t): t is NonNullable<typeof t> => Boolean(t),
  );

  return (
    <section className="page trace">
      <p className="kicker">TRACE</p>
      <h2>争议如何扩散：三轨时间线</h2>
      <p className="page-intro">
        每个节点都标注来源等级并链接到可核验出处；没有可靠来源的节点不进入公开时间线。未经核验的指控只作为“评论中的说法”研究，不作为项目事实。
      </p>

      <div className="timeline">
        {tracks.map((track) => (
          <div className="timeline-track" key={track.id}>
            <h3 className={`track-name track-${track.id}`}>{track.name}</h3>
            <p className="track-desc">{track.description}</p>
            <ul className="track-nodes">
              {tl.nodes
                .filter((n) => n.track === track.id)
                .sort((a, b) => a.date.localeCompare(b.date))
                .map((node) => (
                  <li className="node" key={node.id}>
                    <span className="node-date">{node.date}</span>
                    <div className="node-body">
                      <h4>{node.title}</h4>
                      <p>{node.summary}</p>
                      <div className="node-meta">
                        <span className={`badge badge-${node.rating}`}>{node.rating}</span>
                        {node.source_ids.map((sid) => {
                          const src = sources.get(sid);
                          if (!src) return <span key={sid} className="source-ref">{sid}</span>;
                          return (
                            <a key={sid} className="source-link" href={src.url} target="_blank" rel="noreferrer">
                              {sid} · {src.author_org}
                            </a>
                          );
                        })}
                        {node.url && (
                          <a className="node-url" href={node.url} target="_blank" rel="noreferrer">
                            出处 ↗
                          </a>
                        )}
                      </div>
                    </div>
                  </li>
                ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}
