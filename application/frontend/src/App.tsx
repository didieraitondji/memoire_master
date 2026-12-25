import { useEffect, useRef, useState } from "react";
import {
  api,
  getPreview,
  pollUntilDone,
  processAsync,
  processSync,
  setApiBaseUrl,
  uploadImage,
} from "./api/client";
import { useAppStore } from "./store/useAppStore";

type Tab = "tikz" | "detection" | "graph";

export default function App() {
  const [tab, setTab] = useState<Tab>("tikz");
  const [useAsync, setUseAsync] = useState(false);
  const [sourceFile, setSourceFile] = useState<File | null>(null);
  const [detectionMode, setDetectionMode] = useState<string>("…");
  const fileInputRef = useRef<HTMLInputElement>(null);
  const store = useAppStore();

  useEffect(() => {
    api
      .get<{ detection_mode: string }>("/api/v1/health")
      .then((r) => setDetectionMode(r.data.detection_mode))
      .catch(() => setDetectionMode("backend hors ligne"));
  }, []);

  const applyFile = (file: File | null) => {
    if (!file) return;
    store.reset();
    setSourceFile(file);
    store.setImagePreview(URL.createObjectURL(file));
  };

  useEffect(() => {
    const onPaste = (event: ClipboardEvent) => {
      const item = [...(event.clipboardData?.items ?? [])].find((i) =>
        i.type.startsWith("image/")
      );
      const file = item?.getAsFile();
      if (file) applyFile(file);
    };
    window.addEventListener("paste", onPaste);
    return () => window.removeEventListener("paste", onPaste);
  }, []);

  const analyze = async () => {
    const file = sourceFile ?? fileInputRef.current?.files?.[0] ?? null;
    if (!file) {
      store.setError("Sélectionnez une image (ou collez-la avec Ctrl+V).");
      return;
    }
    store.setError(null);
    store.setLoading(true);
    store.setProgress(0, "Envoi…");
    setApiBaseUrl(import.meta.env.DEV ? "" : store.apiUrl);
    try {
      const sessionId = await uploadImage(file);
      store.setSession(sessionId);
      let result;
      if (useAsync) {
        await processAsync(sessionId);
        result = await pollUntilDone(sessionId, (p, msg) =>
          store.setProgress(p, msg)
        );
      } else {
        store.setProgress(50, "Traitement…");
        result = await processSync(sessionId);
        store.setProgress(100, "Terminé");
      }
      store.setResult(result);
      try {
        const b64 = await getPreview(sessionId);
        store.setDetectionPreview(b64);
      } catch {
        /* aperçu optionnel */
      }
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Erreur inconnue";
      store.setError(msg);
    } finally {
      store.setLoading(false);
    }
  };

  const fullDocument = () =>
    store.result?.standalone_code ||
    (store.result
      ? [
          "\\documentclass[tikz,border=8mm]{standalone}",
          "\\usepackage{tikz}",
          "\\usetikzlibrary{arrows.meta,shapes.geometric,positioning,calc}",
          "\\begin{document}",
          store.result.styles_code,
          store.result.tikz_code,
          "\\end{document}",
        ].join("\n")
      : "");

  const copyTikz = () => {
    const text = fullDocument();
    if (text) void navigator.clipboard.writeText(text);
  };

  const copyFragment = () => {
    if (!store.result) return;
    const fragment = [store.result.styles_code, store.result.tikz_code]
      .filter(Boolean)
      .join("\n\n");
    void navigator.clipboard.writeText(fragment);
  };

  const downloadTikz = () => {
    const text = fullDocument();
    if (!text) return;
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "topology.tex";
    a.click();
  };

  return (
    <div className="app">
      <header>
        <h1>TikZ Network Generator</h1>
        <p>
          Capture Packet Tracer ou figure réseau → code TikZ pour le mémoire IFRI
        </p>
        <p className="metrics">Mode de détection : {detectionMode}</p>
      </header>

      <div className="card row">
        <div className="col">
          <h3>1. Image source</h3>
          <input
            ref={fileInputRef}
            id="file-input"
            type="file"
            accept="image/png,image/jpeg,image/bmp"
            onChange={(e) => applyFile(e.target.files?.[0] ?? null)}
          />
          <p className="metrics">Astuce : copiez une capture et collez-la ici (Ctrl+V).</p>
          {store.imagePreview && (
            <img src={store.imagePreview} alt="Source" className="preview-img" />
          )}
        </div>
        <div className="col">
          <h3>2. Analyse</h3>
          <label style={{ display: "block", marginBottom: "0.75rem" }}>
            <input
              type="checkbox"
              checked={useAsync}
              onChange={(e) => setUseAsync(e.target.checked)}
            />{" "}
            Mode asynchrone
          </label>
          <button onClick={() => void analyze()} disabled={store.loading}>
            {store.loading ? "Traitement…" : "Analyser et générer TikZ"}
          </button>
          {store.loading && (
            <>
              <div className="progress">
                <div
                  className="progress-bar"
                  style={{ width: `${store.progress}%` }}
                />
              </div>
              <p className="metrics">{store.statusMessage}</p>
            </>
          )}
          {store.error && <p className="error">{store.error}</p>}
        </div>
      </div>

      {store.result && (
        <div className="card">
          <div className="tabs">
            <button
              className={tab === "tikz" ? "active" : ""}
              onClick={() => setTab("tikz")}
            >
              Code TikZ
            </button>
            <button
              className={tab === "detection" ? "active" : ""}
              onClick={() => setTab("detection")}
            >
              Détections
            </button>
            <button
              className={tab === "graph" ? "active" : ""}
              onClick={() => setTab("graph")}
            >
              Graphe
            </button>
          </div>

          {tab === "tikz" && (
            <>
              <p className="metrics">
                Document LaTeX autonome (compilable dans TeXstudio). Le fragment
                sans préambule sert à l&apos;inclusion dans le mémoire.
              </p>
              <textarea readOnly value={fullDocument()} />
              <div style={{ marginTop: "0.75rem", display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                <button type="button" onClick={copyTikz}>
                  Copier le document
                </button>
                <button type="button" className="secondary" onClick={downloadTikz}>
                  Télécharger .tex
                </button>
                <button type="button" className="secondary" onClick={copyFragment}>
                  Copier le fragment (mémoire)
                </button>
              </div>
            </>
          )}

          {tab === "detection" && (
            <>
              {store.detectionPreview ? (
                <img
                  src={store.detectionPreview}
                  alt="Détections"
                  className="preview-img"
                />
              ) : (
                <p className="metrics">Aperçu non disponible.</p>
              )}
            </>
          )}

          {tab === "graph" && (
            <pre style={{ fontSize: "0.8rem", overflow: "auto" }}>
              {JSON.stringify(store.result.graph, null, 2)}
            </pre>
          )}

          <p className="metrics" style={{ marginTop: "1rem" }}>
            Temps : {String(store.result.metrics.total_time_ms ?? "—")} ms · Nœuds :{" "}
            {String(store.result.metrics.node_count ?? "—")} · Arêtes :{" "}
            {String(store.result.metrics.edge_count ?? "—")}
          </p>
        </div>
      )}
    </div>
  );
}
