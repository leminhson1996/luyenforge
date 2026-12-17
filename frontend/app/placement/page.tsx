"use client";

import Link from "next/link";
import { useState } from "react";
import { ErrorBox, Loading } from "@/components/ui";
import { post, useApi } from "@/lib/api";

interface Question {
  id: string;
  skill_id: string;
  skill_title: string;
  color: string;
  question: string;
  options: string[];
}

interface Result {
  correct: number;
  total: number;
  results: { id: string; chosen: number | null; correct: boolean; answer: number; explanation: string }[];
  skills: { skill_id: string; title: string; correct: number; total: number; tested_out: boolean }[];
}

export default function PlacementPage() {
  const { data, error } = useApi<{
    questions: Question[];
    last_result: { correct: number; total: number; created_at: string } | null;
  }>("/placement");
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [result, setResult] = useState<Result | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  if (error) return <ErrorBox message={error} />;
  if (!data) return <Loading />;

  const answered = Object.keys(answers).length;
  const graded = result ? Object.fromEntries(result.results.map((r) => [r.id, r])) : null;

  async function submit() {
    setSubmitting(true);
    setSubmitError(null);
    try {
      setResult(await post<Result>("/placement", { answers }));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setSubmitError((e as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl pt-8">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-50">Placement test</h1>
      <p className="mt-1 text-sm text-zinc-400">
        {data.questions.length} questions. You test out of a skill only if you get every question for it
        right, so don&apos;t guess: leave a question blank if you don&apos;t know.
      </p>
      {data.last_result && !result && (
        <p className="mt-2 text-xs text-zinc-500">
          Last attempt: {data.last_result.correct}/{data.last_result.total} on{" "}
          {data.last_result.created_at.slice(0, 10)}. Retaking replaces that result.
        </p>
      )}

      {result && (
        <div className="mt-6 rounded-xl border border-zinc-800 bg-zinc-900/60 p-5">
          <h2 className="text-xl font-semibold text-zinc-50">
            {result.correct} of {result.total} correct
          </h2>
          <ul className="mt-3 space-y-1.5 text-sm">
            {result.skills.map((s) => (
              <li key={s.skill_id} className="flex items-center justify-between gap-3">
                <span className="text-zinc-300">{s.title}</span>
                <span className={s.tested_out ? "text-sky-300" : "text-zinc-500"}>
                  {s.correct}/{s.total} · {s.tested_out ? "tested out" : "stays in your plan"}
                </span>
              </li>
            ))}
          </ul>
          <Link href="/" className="mt-4 inline-block rounded-md bg-zinc-100 px-3 py-1.5 text-sm font-medium text-zinc-900 hover:bg-white">
            Go to today&apos;s plan
          </Link>
        </div>
      )}

      <ol className="mt-6 space-y-4">
        {data.questions.map((q, i) => {
          const g = graded?.[q.id];
          return (
            <li key={q.id} className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-5">
              <div className="flex items-center gap-2 text-xs text-zinc-500">
                <span className="h-2 w-2 rounded-full" style={{ background: q.color }} />
                {q.skill_title}
              </div>
              <p className="mt-2 text-zinc-100">
                <span className="mr-2 text-zinc-500">{i + 1}.</span>
                {q.question}
              </p>
              <div className="mt-3 space-y-2">
                {q.options.map((opt, idx) => {
                  const chosen = answers[q.id] === idx;
                  let cls = chosen ? "border-violet-500 bg-violet-500/10" : "border-zinc-800 hover:border-zinc-600";
                  if (g) {
                    if (idx === g.answer) cls = "border-emerald-500/60 bg-emerald-500/10";
                    else if (chosen) cls = "border-red-500/60 bg-red-500/10";
                    else cls = "border-zinc-800 opacity-60";
                  }
                  return (
                    <label key={idx} className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 text-sm ${cls}`}>
                      <input
                        type="radio"
                        name={q.id}
                        className="mt-0.5 accent-violet-500"
                        checked={chosen}
                        disabled={!!result}
                        onChange={() => setAnswers((a) => ({ ...a, [q.id]: idx }))}
                      />
                      <span className="text-zinc-200">{opt}</span>
                    </label>
                  );
                })}
              </div>
              {g && (
                <p className={`mt-3 text-sm ${g.correct ? "text-emerald-300" : "text-zinc-300"}`}>
                  <strong>{g.correct ? "Correct. " : g.chosen == null ? "Skipped. " : "Not quite. "}</strong>
                  {g.explanation}
                </p>
              )}
            </li>
          );
        })}
      </ol>

      {!result && (
        <div className="sticky bottom-0 mt-6 flex items-center justify-between gap-4 border-t border-zinc-800 bg-[#0b0b0f] py-4">
          <span className="text-sm text-zinc-500">
            {answered} of {data.questions.length} answered
            {submitError && <span className="ml-3 text-red-300">{submitError}</span>}
          </span>
          <button
            onClick={submit}
            disabled={submitting || answered === 0}
            className="rounded-md bg-zinc-100 px-4 py-2 text-sm font-medium text-zinc-900 hover:bg-white disabled:opacity-40"
          >
            {submitting ? "Grading…" : "Submit"}
          </button>
        </div>
      )}
    </div>
  );
}
