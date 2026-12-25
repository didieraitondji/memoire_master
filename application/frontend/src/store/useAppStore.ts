import { create } from "zustand";
import type { ProcessResult } from "../api/client";

interface AppState {
  apiUrl: string;
  sessionId: string | null;
  imagePreview: string | null;
  detectionPreview: string | null;
  result: ProcessResult | null;
  progress: number;
  statusMessage: string;
  loading: boolean;
  error: string | null;
  setApiUrl: (url: string) => void;
  setImagePreview: (url: string | null) => void;
  setSession: (id: string | null) => void;
  setResult: (r: ProcessResult | null) => void;
  setProgress: (p: number, msg?: string) => void;
  setLoading: (v: boolean) => void;
  setError: (e: string | null) => void;
  setDetectionPreview: (b64: string | null) => void;
  reset: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  apiUrl: localStorage.getItem("apiUrl") || "http://127.0.0.1:8000",
  sessionId: null,
  imagePreview: null,
  detectionPreview: null,
  result: null,
  progress: 0,
  statusMessage: "",
  loading: false,
  error: null,
  setApiUrl: (url) => {
    localStorage.setItem("apiUrl", url);
    set({ apiUrl: url });
  },
  setImagePreview: (url) => set({ imagePreview: url }),
  setSession: (id) => set({ sessionId: id }),
  setResult: (r) => set({ result: r }),
  setProgress: (p, msg) =>
    set((s) => ({ progress: p, statusMessage: msg ?? s.statusMessage })),
  setLoading: (v) => set({ loading: v }),
  setError: (e) => set({ error: e }),
  setDetectionPreview: (b64) =>
    set({ detectionPreview: b64 ? `data:image/png;base64,${b64}` : null }),
  reset: () =>
    set({
      sessionId: null,
      imagePreview: null,
      detectionPreview: null,
      result: null,
      progress: 0,
      statusMessage: "",
      error: null,
    }),
}));
