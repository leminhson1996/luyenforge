"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import { post, type SkillState } from "@/lib/api";

const Editor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => <div className="p-4 text-sm text-zinc-500">Loading editor…</div>,
});

interface ExercisePractice {
  id: string;
  title: string;
  entry_file: string;
  code: string;
  hints_total: number;
  hints_revealed: string[];
}

interface TestResult {
  name: string;
  status: "passed" | "failed" | "error" | "skipped";
  message: string;
}

interface RunResult {
  passed: boolean;
  tests_passed: number;
  tests_total: number;
  timed_out: boolean;
  output: string;
  tests: TestResult[];
  sandbox: string;
  hints_used: number;
  score: number;
  skill: SkillState;
}

const btn = "rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-40";

export default function CodeExercise({
  practice,
  onCodeChange,
  onResult,
}: {
  practice: ExercisePractice;
  onCodeChange?: (code: string) => void;
  onResult?: (skill: SkillState) => void;
}) {
  const [code, setCode] = useState(practice.code);
  const [hints, setHints] = useState<string[]>(practice.hints_revealed);
  const [result, setResult] = useState<RunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saveState, setSaveState] = useState<"saved" | "saving" | "unsaved" | "failed">("saved");

  const codeRef = useRef(practice.code);
  const dirtyRef = useRef(false);
  const runRef = useRef<() => void>(() => {});
  const hintsLeft = practice.hints_total - hints.length;

  useEffect(() => {
    if (!dirtyRef.current) return;
    setSaveState("unsaved");
    const t = setTimeout(async () => {
      setSaveState("saving");
      try {
        await post(`/exercises/${practice.id}/draft`, { code }, "PUT");
        dirtyRef.current = false;
        setSaveState("saved");
      } catch {
        setSaveState("failed");
      }
    }, 1200);
    return () => clearTimeout(t);
  }, [code, practice.id]);

  const run = useCallback(async () => {
    if (running) return;
    setRunning(true);
    setError(null);
    try {
      const r = await post<RunResult>(`/exercises/${practice.id}/run`, { code: codeRef.current });
      setResult(r);
      onResult?.(r.skill);
      dirtyRef.current = false;
      setSaveState("saved");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setRunning(false);
    }
  }, [practice.id, running, onResult]);

  useEffect(() => {
    runRef.current = run;
  }, [run]);

  async function takeHint() {
    setError(null);
    try {
      const r = await post<{ hints_revealed: string[] }>(`/practice/${practice.id}/hint`);
      setHints(r.hints_revealed);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function reset() {
    if (!window.confirm("Replace your code with the starter? Your current draft is lost.")) return;
    try {
      const r = await post<{ code: string }>(`/exercises/${practice.id}/reset`);
      setCode(r.code);
      codeRef.current = r.code;
      dirtyRef.current = false;
      setSaveState("saved");
      setResult(null);
      onCodeChange?.(r.code);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="flex h-[80vh] flex-col overflow-hidden rounded-xl border border-zinc-800 bg-[#131318] lg:h-full">
      <div className="flex flex-wrap items-center gap-2 border-b border-zinc-800 px-3 py-2">
        <div className="mr-auto min-w-0">
          <div className="truncate text-sm font-medium text-zinc-100">{practice.title}</div>
          <div className="text-[11px] text-zinc-500">
            {practice.entry_file} ·{" "}
            {saveState === "saved" && "draft saved"}
            {saveState === "saving" && "saving…"}
            {saveState === "unsaved" && "unsaved changes"}
            {saveState === "failed" && <span className="text-red-300">draft not saved</span>}
          </div>
        </div>
        <button onClick={reset} className={`${btn} border border-zinc-700 text-zinc-300 hover:bg-zinc-800`}>
          Reset
        </button>
        <button
          onClick={takeHint}
          disabled={hintsLeft === 0}
          title="Each hint lowers the score for this exercise by 15 points"
          className={`${btn} border border-amber-500/40 text-amber-200 hover:bg-amber-500/10`}
        >
          {hintsLeft > 0 ? `Hint (${hintsLeft} left, −15)` : "No hints left"}
        </button>
        <button
          onClick={run}
          disabled={running}
          title="Cmd/Ctrl + Enter"
          className={`${btn} bg-emerald-500 text-emerald-950 hover:bg-emerald-400`}
        >
          {running ? "Running…" : "▶ Run tests"}
        </button>
      </div>

      <div className="min-h-0 flex-1">
        <Editor
          language="python"
          theme="vs-dark"
          value={code}
          onChange={(v) => {
            const next = v ?? "";
            codeRef.current = next;
            dirtyRef.current = true;
            setCode(next);
            onCodeChange?.(next);
          }}
          onMount={(editor, monaco) => {
            editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => runRef.current());
          }}
          options={{
            fontSize: 13,
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            tabSize: 4,
            automaticLayout: true,
            padding: { top: 10 },
          }}
        />
      </div>

      {(hints.length > 0 || result || error) && (
        <div className="max-h-[45%] overflow-y-auto border-t border-zinc-800 bg-[#0f0f13] p-3 text-sm">
          {error && <p className="mb-2 text-red-300">{error}</p>}
          {hints.length > 0 && (
            <ol className="mb-3 space-y-1.5">
              {hints.map((h, i) => (
                <li key={i} className="rounded-md border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-amber-100/90">
                  <span className="mr-2 text-xs font-semibold text-amber-300">Hint {i + 1}</span>
                  {h}
                </li>
              ))}
            </ol>
          )}
          {result && (
            <>
              <div
                className={`rounded-md border px-3 py-2 font-medium ${
                  result.passed
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                    : "border-red-500/30 bg-red-500/10 text-red-200"
                }`}
              >
                {result.passed
                  ? `All ${result.tests_total} tests passed. Score ${result.score}/100${
                      result.hints_used ? ` (${result.hints_used} hint${result.hints_used === 1 ? "" : "s"} used)` : ""
                    }.`
                  : result.timed_out
                    ? "Timed out. Check for an infinite loop."
                    : `${result.tests_passed} of ${result.tests_total} tests passed.`}
                {result.sandbox === "local" && (
                  <span className="ml-2 text-[11px] font-normal opacity-70">(local runner)</span>
                )}
              </div>
              <ul className="mt-2 space-y-1">
                {result.tests.map((t) => (
                  <li key={t.name} className="font-mono text-xs">
                    <span className={t.status === "passed" ? "text-emerald-400" : "text-red-400"}>
                      {t.status === "passed" ? "✓" : "✗"}
                    </span>{" "}
                    <span className="text-zinc-300">{t.name}</span>
                    {t.status !== "passed" && t.message && (
                      <pre className="ml-4 mt-0.5 whitespace-pre-wrap text-zinc-500">{t.message}</pre>
                    )}
                  </li>
                ))}
              </ul>
              {!result.passed && result.output && (
                <details className="mt-2">
                  <summary className="cursor-pointer text-xs text-zinc-500 hover:text-zinc-300">Full output</summary>
                  <pre className="mt-1 overflow-x-auto whitespace-pre-wrap rounded bg-black/40 p-2 font-mono text-[11px] text-zinc-400">
                    {result.output}
                  </pre>
                </details>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
