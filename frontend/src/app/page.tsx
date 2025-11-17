"use client";

import { useState } from "react";
import { fetchMetadata, uploadPresentation } from "@/lib/api";
import type { SlideMetadata } from "@/types/presentation";
import { AgentPanel } from "@/components/AgentPanel";

export default function Home() {
  const [mode, setMode] = useState<"work" | "personal">("work");
  const [fileId, setFileId] = useState<string>("");
  const [slides, setSlides] = useState<SlideMetadata[]>([]);
  const [selectedSlideIndices, setSelectedSlideIndices] = useState<number[]>([]);
  const [uploading, setUploading] = useState(false);
  const [loadingSlides, setLoadingSlides] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setErrorMessage("");
    setStatusMessage("Uploading file...");
    setSlides([]);
    setSelectedSlideIndices([]);
    try {
      const result = await uploadPresentation(file);
      setFileId(result.file_id);
      setStatusMessage(`Uploaded! File ID: ${result.file_id}`);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleLoadSlides = async () => {
    if (!fileId) {
      setErrorMessage("Upload a PPTX first.");
      return;
    }
    setLoadingSlides(true);
    setErrorMessage("");
    setStatusMessage("Loading slides...");
    try {
      const data = await fetchMetadata(fileId);
      setSlides(data.slides);
      setStatusMessage(`Loaded ${data.slides.length} slides.`);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to load slides");
    } finally {
      setLoadingSlides(false);
    }
  };

  const toggleSlideSelection = (slideIndex: number) => {
    setSelectedSlideIndices((prev) =>
      prev.includes(slideIndex) ? prev.filter((idx) => idx !== slideIndex) : [...prev, slideIndex].sort((a, b) => a - b),
    );
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-8 text-slate-900">
      <main className="mx-auto flex w-full max-w-5xl flex-col gap-8 rounded-3xl bg-white p-8 shadow-xl">
        <header className="space-y-2">
          <p className="text-sm font-medium uppercase tracking-widest text-blue-600">Cursor-like Agent</p>
          <h1 className="text-3xl font-semibold">AI Presentation Editor</h1>
          <p className="text-slate-500">Upload your deck, focus on slides, and let the agent plan & apply edits.</p>
        </header>

        <section>
          <h2 className="text-lg font-semibold">Mode</h2>
          <div className="mt-3 flex gap-4">
            {(["work", "personal"] as const).map((option) => (
              <button
                key={option}
                type="button"
                className={`rounded-xl border px-4 py-2 text-sm font-medium transition ${
                  mode === option ? "border-blue-500 bg-blue-50 text-blue-700" : "border-slate-200 bg-white text-slate-600"
                }`}
                onClick={() => setMode(option)}
              >
                {option === "work" ? "Work" : "Personal"}
              </button>
            ))}
          </div>
        </section>

        <section className="space-y-4 rounded-2xl border border-slate-100 p-6">
          <h2 className="text-lg font-semibold">1. Upload PPTX</h2>
          <input
            type="file"
            accept=".pptx"
            onChange={handleFileChange}
            disabled={uploading}
            className="w-full cursor-pointer rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600"
          />
          <button
            type="button"
            className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            onClick={handleLoadSlides}
            disabled={loadingSlides || !fileId}
          >
            {loadingSlides ? "Loading..." : "Load Slides"}
          </button>
          {fileId && <p className="text-xs text-slate-500">Current file ID: {fileId}</p>}
        </section>

        {slides.length > 0 && (
          <section className="space-y-4 rounded-2xl border border-slate-100 p-6">
            <h2 className="text-lg font-semibold">2. Choose Slides to Focus</h2>
            <div className="grid gap-3 md:grid-cols-2">
              {slides.map((slide) => (
                <label
                  key={slide.slide_index}
                  className={`flex cursor-pointer flex-col rounded-2xl border p-4 transition ${
                    selectedSlideIndices.includes(slide.slide_index)
                      ? "border-blue-400 bg-blue-50"
                      : "border-slate-200 bg-white hover:border-blue-200"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Slide {slide.slide_index + 1}
                    </span>
                    <input
                      type="checkbox"
                      className="h-4 w-4 accent-blue-600"
                      checked={selectedSlideIndices.includes(slide.slide_index)}
                      onChange={() => toggleSlideSelection(slide.slide_index)}
                    />
                  </div>
                  <p className="mt-1 text-sm font-semibold text-slate-800">{slide.title || "Untitled"}</p>
                  <p className="mt-2 line-clamp-3 text-sm text-slate-500">{slide.body || slide.notes || "No content"}</p>
                </label>
              ))}
            </div>
          </section>
        )}

        {(statusMessage || errorMessage) && (
          <section className="rounded-2xl border border-slate-100 bg-slate-50 p-4 text-sm">
            {statusMessage && <p className="text-slate-600">{statusMessage}</p>}
            {errorMessage && <p className="text-red-600">{errorMessage}</p>}
          </section>
        )}

        {slides.length > 0 && (
          <AgentPanel fileId={fileId} slides={slides} selectedSlideIndices={selectedSlideIndices} />
        )}
      </main>
    </div>
  );
}
