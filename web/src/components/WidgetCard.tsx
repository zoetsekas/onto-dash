import React from "react";

export interface CompiledWidget {
  id: string;
  type: "kpi" | "bar" | "line" | "table";
  title: string;
  interpretation: string;
  columns: string[];
  rows: (string | number | null)[][];
  sql: string;
  lineage: Record<string, string>;
}

function fmt(v: string | number | null): string {
  if (v === null || v === undefined) return "—";
  if (typeof v === "number") {
    return Math.abs(v) >= 1000
      ? v.toLocaleString(undefined, { maximumFractionDigits: 2 })
      : v.toLocaleString(undefined, { maximumFractionDigits: 4 });
  }
  return String(v);
}

export const WidgetCard: React.FC<{ w: CompiledWidget }> = ({ w }) => {
  const renderBody = () => {
    if (!w.rows.length) return <p className="subtitle">No rows returned.</p>;

    if (w.type === "kpi") {
      return <div className="kpi-val">{fmt(w.rows[0][w.rows[0].length - 1])}</div>;
    }

    if (w.type === "bar") {
      const vals = w.rows.map((r) => Number(r[r.length - 1]) || 0);
      const maxVal = Math.max(...vals.map((v) => Math.abs(v)), 1e-9);
      return (
        <div>
          {w.rows.map((r, i) => {
            const label = r.slice(0, -1).join(" / ");
            const v = Number(r[r.length - 1]) || 0;
            const pct = Math.min(100, (Math.abs(v) / maxVal) * 100);
            return (
              <div className="bar-row" key={i}>
                <span title={label}>{label}</span>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${pct}%` }} />
                </div>
                <span style={{ textAlign: "right" }}>{fmt(v)}</span>
              </div>
            );
          })}
        </div>
      );
    }

    if (w.type === "line") {
      const vals = w.rows.map((r) => Number(r[r.length - 1]) || 0);
      const minV = Math.min(...vals);
      const maxV = Math.max(...vals);
      const span = maxV - minV || 1;
      const pts = vals
        .map((v, i) => {
          const x = vals.length === 1 ? 150 : (i / (vals.length - 1)) * 300;
          const y = 90 - ((v - minV) / span) * 75;
          return `${x},${y}`;
        })
        .join(" ");
      return (
        <div>
          <svg viewBox="0 0 300 100" style={{ width: "100%", height: "120px" }}>
            <polyline fill="none" stroke="#38bdf8" strokeWidth="2.5" points={pts} />
          </svg>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.75rem", color: "#94a3b8" }}>
            <span>{String(w.rows[0][0])}</span>
            <span>{String(w.rows[w.rows.length - 1][0])}</span>
          </div>
        </div>
      );
    }

    return (
      <table>
        <thead>
          <tr>
            {w.columns.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {w.rows.map((r, idx) => (
            <tr key={idx}>
              {r.map((cell, ci) => (
                <td key={ci}>{fmt(cell)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    );
  };

  return (
    <div className="card">
      <div className="card-head">
        <h3 className="card-title">{w.title}</h3>
        <span className="badge">{w.type}</span>
      </div>
      <p className="interp">{w.interpretation}</p>
      {renderBody()}
      <details>
        <summary>SQL & Lineage</summary>
        <pre>{w.sql}</pre>
        <pre>{JSON.stringify(w.lineage, null, 2)}</pre>
      </details>
    </div>
  );
};
