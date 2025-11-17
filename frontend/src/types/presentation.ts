"use client";

export type SlideMetadata = {
  slide_index: number;
  title: string;
  body: string;
  notes: string;
};

export type ActionOperation = {
  op:
    | "replace_text"
    | "simplify_text"
    | "summarise_bullets"
    | "add_note"
    | "add_image_suggestion"
    | "add_chart_suggestion"
    | "fix_grammar"
    | "align_headings";
  target: "title" | "body" | "notes" | "all";
  text?: string | null;
  extra?: Record<string, unknown> | null;
};

export type SlideAction = {
  slide_index: number;
  operations: ActionOperation[];
};

export type PlanEditsResponse = {
  summary: string;
  actions: SlideAction[];
};

