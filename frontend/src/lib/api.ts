"use client";

import type { PlanEditsResponse, SlideAction, SlideMetadata } from "@/types/presentation";
import { useCallback, useState } from "react";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ||
  "http://localhost:8000/api/v1/presentation";

const jsonHeaders = {
  "Content-Type": "application/json",
};

export async function uploadPresentation(file: File) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/upload`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`Upload failed: ${await res.text()}`);
  }

  return (await res.json()) as { file_id: string; path: string };
}

export async function fetchMetadata(fileId: string) {
  const res = await fetch(`${API_BASE}/metadata/${fileId}`);
  if (!res.ok) {
    throw new Error(`Metadata fetch failed: ${await res.text()}`);
  }
  return res.json() as Promise<{ slides: SlideMetadata[] }>;
}

export async function planEdits(body: {
  file_id: string;
  slide_indices: number[];
  user_goal: string;
  tone: string;
  constraints: string[];
}): Promise<PlanEditsResponse> {
  const res = await fetch(`${API_BASE}/plan_edits`, {
    method: "POST",
    headers: jsonHeaders,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(`Plan failed: ${await res.text()}`);
  }
  const data = await res.json().catch(() => ({}));
  return {
    summary: typeof data.summary === "string" ? data.summary : "",
    actions: Array.isArray(data.actions) ? data.actions : [],
  };
}

export async function applyActions(body: { file_id: string; actions: SlideAction[] }) {
  const res = await fetch(`${API_BASE}/apply_actions`, {
    method: "POST",
    headers: jsonHeaders,
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(`Apply failed: ${await res.text()}`);
  }
  const data = await res.json().catch(() => ({}));
  return {
    status: typeof data.status === "string" ? data.status : "ok",
    output_path: typeof data.output_path === "string" ? data.output_path : "",
  };
}

export function usePlanEditsApi() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runPlan = useCallback(
    async (payload: {
      file_id: string;
      slide_indices: number[];
      user_goal: string;
      tone: string;
      constraints: string[];
    }) => {
      setLoading(true);
      setError(null);
      try {
        return await planEdits(payload);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Failed to plan edits";
        setError(message);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  return { loading, error, runPlan };
}

export function useApplyActionsApi() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runApply = useCallback(
    async (payload: { file_id: string; actions: SlideAction[] }) => {
      setLoading(true);
      setError(null);
      try {
        return await applyActions(payload);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Failed to apply edits";
        setError(message);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  return { loading, error, runApply };
}

