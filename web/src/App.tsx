import React, { useEffect, useState } from "react";
import { CompiledWidget, WidgetCard } from "./components/WidgetCard";

interface PreviewResponse {
  title: string;
  description: string;
  widgets: CompiledWidget[];
}

export default function App() {
  const [data, setData] = useState<PreviewResponse | null>(null);
  const [error, setError] = useState<string>("");

  const loadPreview = async () => {
    try {
      const res = await fetch("/api/preview");
      if (!res.ok) throw new Error(await res.text());
      setData(await res.json());
      setError("");
    } catch (e) {
      setError(String(e));
    }
  };

  useEffect(() => {
    loadPreview();
  }, []);

  if (!data || data.widgets.length === 0) {
    return (
      <div className="shell">
        {error && <pre style={{ color: "#f87171" }}>{error}</pre>}
      </div>
    );
  }

  return (
    <div className="shell">
      <div className="header">
        <div>
          <h1>{data.title || "Finance Analytical Dashboard"}</h1>
          <p className="subtitle">{data.description || "Business-terminology dashboard renderer"}</p>
        </div>
        <button
          onClick={loadPreview}
          style={{
            padding: "8px 14px",
            borderRadius: "8px",
            border: "1px solid #334155",
            background: "#1e293b",
            color: "#f8fafc",
            cursor: "pointer"
          }}
        >
          Refresh Preview
        </button>
      </div>

      {error && <pre style={{ color: "#f87171" }}>{error}</pre>}

      <div className="grid">
        {data.widgets.map((w) => (
          <WidgetCard key={w.id} w={w} />
        ))}
      </div>
    </div>
  );
}
