"use client";

import { useMemo, useState } from "react";
import { applyActions, planEdits } from "@/lib/api";
import type { SlideAction, SlideMetadata } from "@/types/presentation";

const tones = [
  { label: "Formal", value: "formal" },
  { label: "Conversational", value: "conversational" },
  { label: "Technical", value: "technical" },
];

const defaultConstraints = ["Max 5 bullets per slide"];

type AgentPanelProps = {
  fileId: string;
  slides: SlideMetadata[];
  selectedSlideIndices: number[];
};

const operationLabel = (operation: SlideAction["operations"][number]) => {
  switch (operation.op) {
    case "replace_text":
      return `Replace ${operation.target} with: ${operation.text ?? ""}`;
    case "simplify_text":
      return `Simplify ${operation.target}`;
    case "summarise_bullets":
      return `Summarise bullets in ${operation.target}`;
    case "add_note":
      return `Add note: ${operation.text ?? ""}`;
    case "add_image_suggestion":
      return "Suggest imagery ideas";
    case "add_chart_suggestion":
      return "Suggest chart/visual";
    case "fix_grammar":
      return `Fix grammar in ${operation.target}`;
    case "align_headings":
      return "Align heading formatting";
    default:
      return operation.op;
  }
};

export function AgentPanel({ fileId, slides, selectedSlideIndices }: AgentPanelProps) {
  const [instruction, setInstruction] = useState("");
  const [tone, setTone] = useState<string>(tones[0].value);
  const [planSummary, setPlanSummary] = useState("");
  const [rawActions, setRawActions] = useState<SlideAction[]>([]);
  const [disabledOps, setDisabledOps] = useState<Set<string>>(new Set());
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [downloadPath, setDownloadPath] = useState("");
  const [planning, setPlanning] = useState(false);
  const [applying, setApplying] = useState(false);

  const selectedSlides = useMemo(
    () => slides.filter((slide) => selectedSlideIndices.includes(slide.slide_index)),
    [slides, selectedSlideIndices],
  );

  const hasSelection = fileId && selectedSlides.length > 0;

  const operationId = (slideIndex: number, opIndex: number) => `${slideIndex}-${opIndex}`;

  const filteredActions = useMemo<SlideAction[]>(() => {
    return rawActions
      .map((action) => ({
        slide_index: action.slide_index,
        operations: action.operations.filter((_, idx) => !disabledOps.has(operationId(action.slide_index, idx))),
      }))
      .filter((action) => action.operations.length > 0);
  }, [rawActions, disabledOps]);

  const handlePlan = async () => {
    if (!fileId) {
      setErrorMessage("Upload a deck first.");
      return;
    }
    if (selectedSlideIndices.length === 0) {
      setErrorMessage("Select at least one slide.");
      return;
    }
    if (!instruction.trim()) {
      setErrorMessage("Describe what you want the agent to do.");
      return;
    }

    setPlanning(true);
    setErrorMessage("");
    setStatusMessage("Planning edits...");
    setDownloadPath("");
    setPlanSummary("");
    setRawActions([]);
    setDisabledOps(new Set());

    try {
      const response = await planEdits({
        file_id: fileId,
        slide_indices: selectedSlideIndices,
        user_goal: instruction,
        tone,
        constraints: defaultConstraints,
      });
      setPlanSummary(response.summary || "");
      setRawActions(response.actions || []);
      setStatusMessage(`Received ${response.actions?.length ?? 0} slide plans.`);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to plan edits");
    } finally {
      setPlanning(false);
    }
  };

  const handleToggle = (slideIndex: number, opIdx: number, enabled: boolean) => {
    setDisabledOps((prev) => {
      const next = new Set(prev);
      const id = operationId(slideIndex, opIdx);
      if (!enabled) {
        next.add(id);
      } else {
        next.delete(id);
      }
      return next;
    });
  };

  const handleApply = async () => {
    if (!fileId) {
      setErrorMessage("Upload a deck first.");
      return;
    }
    if (filteredActions.length === 0) {
      setErrorMessage("No actions to apply. Toggle at least one operation on.");
      return;
    }

    setApplying(true);
    setErrorMessage("");
    setStatusMessage("Applying edits...");
    try {
      const response = await applyActions({ file_id: fileId, actions: filteredActions });
      setDownloadPath(response.output_path);
      setStatusMessage("Edits applied successfully.");
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to apply edits");
    } finally {
      setApplying(false);
    }
  };

  const downloadHref = downloadPath?.startsWith("http") ? downloadPath : undefined;

  return (
    <section className="space-y-5 rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">4. Agent Loop</h2>
        {planning && <span className="text-xs font-semibold uppercase tracking-widest text-blue-500">🤖 thinking…</span>}
      </div>

      <textarea
        className="h-32 w-full rounded-2xl border border-slate-200 p-4 text-sm text-slate-700"
        placeholder="Describe what you want the agent to do..."
        value={instruction}
        onChange={(e) => setInstruction(e.target.value)}
      />

      <div className="flex flex-wrap gap-4">
        <label className="text-sm font-semibold text-slate-600">
          Tone
          <select
            className="ml-3 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            value={tone}
            onChange={(e) => setTone(e.target.value)}
          >
            {tones.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        <p className="text-xs text-slate-500">Constraints: {defaultConstraints.join(", ")}</p>
      </div>

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
          onClick={handlePlan}
          disabled={!hasSelection || planning}
        >
          {planning ? "Planning…" : "Plan Edits"}
        </button>
        <button
          type="button"
          className="rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 disabled:opacity-60"
          onClick={handleApply}
          disabled={applying || filteredActions.length === 0}
        >
          {applying ? "Applying…" : "Apply Edits"}
        </button>
        {downloadHref && (
          <a
            href={downloadHref}
            target="_blank"
            rel="noreferrer"
            className="rounded-xl border border-emerald-300 px-4 py-2 text-sm font-semibold text-emerald-700"
          >
            Download PPTX
          </a>
        )}
      </div>

      {statusMessage && <p className="text-sm text-slate-600">{statusMessage}</p>}
      {errorMessage && <p className="text-sm text-red-600">{errorMessage}</p>}

      {planSummary && (
        <div className="rounded-2xl border border-blue-100 bg-blue-50/70 p-4 text-sm text-blue-900">
          <p className="text-xs font-semibold uppercase tracking-widest">LLM summary</p>
          <p className="mt-1">{planSummary}</p>
        </div>
      )}

      {rawActions.length > 0 ? (
        <div className="space-y-4">
          {rawActions.map((action) => {
            const slideMeta = slides.find((slide) => slide.slide_index === action.slide_index);
            return (
              <div key={action.slide_index} className="rounded-2xl border border-slate-100 p-4">
                <div className="flex flex-col gap-1 md:flex-row md:items-center md:justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">
                      Slide {action.slide_index + 1}
                    </p>
                    <p className="text-base font-semibold text-slate-900">{slideMeta?.title || "Untitled slide"}</p>
                  </div>
                  <p className="text-xs text-slate-500 md:w-1/2">
                    {slideMeta ? slideMeta.body || slideMeta.notes || "No slide text" : "Not loaded"}
                  </p>
                </div>

                <div className="mt-4 space-y-3">
                  {action.operations.map((operation, idx) => {
                    const enabled = !disabledOps.has(operationId(action.slide_index, idx));
                    return (
                      <div key={`${action.slide_index}-${idx}`} className="rounded-xl border border-slate-200 p-3">
                        <label className="flex items-start gap-3 text-sm text-slate-700">
                          <input
                            type="checkbox"
                            className="mt-1 h-4 w-4 accent-blue-600"
                            checked={enabled}
                            onChange={(event) => handleToggle(action.slide_index, idx, event.target.checked)}
                          />
                          <span>{operationLabel(operation)}</span>
                        </label>
                        <pre className="mt-3 overflow-auto rounded-xl bg-slate-900/90 p-3 text-xs text-slate-100">
                          {JSON.stringify(operation, null, 2)}
                        </pre>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="text-sm text-slate-400">
          {planning ? "Generating plan…" : "Plan edits to see per-slide operations here."}
        </p>
      )}
    </section>
  );
}

