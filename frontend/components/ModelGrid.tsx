"use client";

import { useState } from "react";
import { post, type SkillState } from "@/lib/api";

interface Cell {
  name: string;
  label: string;
  unit: string;
}

interface ModelPractice {
  id: string;
  intro: string;
  inputs: { name: string; label: string; value: number; unit: string }[];
  cells: Cell[];
  formulas: Record<string, string>;
  hints_total: number;
  hints_revealed: string[];
}

interface CheckResult {
  cells: { name: string; correct: boolean; value: number | null; error: string | null }[];
  correct: number;
  total: number;
  passed: boolean;
  score: number;
  skill: SkillState;
}

function fmt(n: number): string {
  if (!isFinite(n)) return "—";
  if (Math.abs(n) >= 1000) return n.toLocaleString("en-US", { maximumFractionDigits: 0 });
  // small values such as a price per GB (0.045) need more digits
  return n.toLocaleString("en-US", { maximumFractionDigits: Math.abs(n) < 1 ? 4 : 2 });
}

export default function ModelGrid({
  practice,
  onResult,
}: {
  practice: ModelPractice;
  onResult?: (skill: SkillState) => void;
}) {
  const [formulas, setFormulas] = useState<Record<string, string>>(() =>
    Object.fromEntries(practice.cells.map((c) => [c.name, practice.formulas[c.name] ?? ""])),
  );
  const [result, setResult] = useState<CheckResult | null>(null);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const byName = (n: string) => result?.cells.find((c) => c.name === n);

  async function check() {
    setChecking(true);
    setError(null);
    try {
      const r = await post<CheckResult>(`/models/${practice.id}/check`, { formulas });
      setResult(r);
      onResult?.(r.skill);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setChecking(false);
    }
  }

  return (
    <div className="rounded-xl border border-zinc-800 bg-[#131318] p-4">
      <p className="mb-4 text-sm text-zinc-400">{practice.intro}</p>

      <div className="mb-4">
        <h4 className="mb-2 text-xs font-medium uppercase tracking-wider text-zinc-500">Inputs</h4>
        <div className="grid gap-2 sm:grid-cols-2">
          {practice.inputs.map((i) => (
            <div key={i.name} className="flex items-center justify-between rounded-md bg-zinc-900/60 px-3 py-2 text-sm">
              <span className="text-zinc-400">{i.label}</span>
              <span className="font-mono text-zinc-100">
                {fmt(i.value)}
                {i.unit && i.unit !== "$" ? ` ${i.unit}` : ""}
              </span>
            </div>
          ))}
        </div>
        <p className="mt-2 text-xs text-zinc-600">
          Reference these by name: {practice.inputs.map((i) => i.name).join(", ")}. Earlier cells too.
        </p>
      </div>

      <h4 className="mb-2 text-xs font-medium uppercase tracking-wider text-zinc-500">Your formulas</h4>
      <div className="space-y-2">
        {practice.cells.map((c) => {
          const r = byName(c.name);
          const border = !r
            ? "border-zinc-700"
            : r.correct
              ? "border-emerald-500/50"
              : "border-red-500/50";
          return (
            <div key={c.name} className="rounded-md border border-zinc-800 bg-zinc-900/40 p-2">
              <div className="flex items-baseline justify-between gap-2">
                <label className="text-sm text-zinc-200">
                  <span className="font-mono text-violet-300">{c.name}</span> — {c.label}
                </label>
                {r && (
                  <span className={`text-xs ${r.correct ? "text-emerald-400" : "text-red-400"}`}>
                    {r.correct ? "✓" : r.value != null ? `= ${fmt(r.value)}` : r.error}
                  </span>
                )}
              </div>
              <input
                value={formulas[c.name]}
                onChange={(e) => setFormulas((f) => ({ ...f, [c.name]: e.target.value }))}
                onKeyDown={(e) => {
                  if (e.key === "Enter") check();
                }}
                placeholder={`= …   (${c.unit || "number"})`}
                spellCheck={false}
                className={`mt-1 w-full rounded border ${border} bg-zinc-950 px-2 py-1.5 font-mono text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none`}
              />
            </div>
          );
        })}
      </div>

      <div className="mt-3 flex items-center gap-3">
        <button
          onClick={check}
          disabled={checking}
          className="rounded-md bg-emerald-500 px-3 py-1.5 text-sm font-medium text-emerald-950 hover:bg-emerald-400 disabled:opacity-40"
        >
          {checking ? "Checking…" : "Check formulas"}
        </button>
        {result && (
          <span className={`text-sm ${result.passed ? "text-emerald-300" : "text-zinc-400"}`}>
            {result.passed
              ? `All ${result.total} cells correct. Score ${result.score}/100.`
              : `${result.correct} of ${result.total} correct. Each is checked on hidden inputs too, so reference the cells, don't type a number.`}
          </span>
        )}
        {error && <span className="text-sm text-red-300">{error}</span>}
      </div>
    </div>
  );
}
