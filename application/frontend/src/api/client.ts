import axios from "axios";

const baseURL =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.DEV ? "" : "http://127.0.0.1:8000");

export const api = axios.create({ baseURL, timeout: 120000 });

export function setApiBaseUrl(url: string) {
  api.defaults.baseURL = import.meta.env.DEV && !url ? "" : url.replace(/\/$/, "");
}

export interface GraphNode {
  id: string;
  type: string;
  x: number;
  y: number;
  label: string;
}

export interface GraphEdge {
  source: string;
  target: string;
}

export interface ProcessResult {
  session_id: string;
  status: string;
  tikz_code: string;
  styles_code: string;
  standalone_code: string;
  graph: { nodes: GraphNode[]; edges: GraphEdge[] };
  metrics: Record<string, number | string>;
}

export async function uploadImage(file: File): Promise<string> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post<{ session_id: string }>("/api/v1/upload", form);
  return data.session_id;
}

export async function processSync(sessionId: string): Promise<ProcessResult> {
  const { data } = await api.post<ProcessResult>(`/api/v1/process-sync/${sessionId}`);
  return data;
}

export async function processAsync(sessionId: string): Promise<void> {
  await api.post(`/api/v1/process/${sessionId}`);
}

export async function getStatus(sessionId: string) {
  const { data } = await api.get<{
    status: string;
    progress: number;
    message: string;
  }>(`/api/v1/status/${sessionId}`);
  return data;
}

export async function getResult(sessionId: string): Promise<ProcessResult> {
  const { data } = await api.get<ProcessResult>(`/api/v1/result/${sessionId}`);
  return data;
}

export async function getPreview(sessionId: string): Promise<string> {
  const { data } = await api.get<{ image_base64: string }>(
    `/api/v1/preview/${sessionId}`
  );
  return data.image_base64;
}

export async function pollUntilDone(
  sessionId: string,
  onProgress?: (p: number, msg: string) => void
): Promise<ProcessResult> {
  for (;;) {
    const st = await getStatus(sessionId);
    onProgress?.(st.progress, st.message);
    if (st.status === "completed") return getResult(sessionId);
    if (st.status === "error") throw new Error(st.message || "Erreur de traitement");
    await new Promise((r) => setTimeout(r, 500));
  }
}
