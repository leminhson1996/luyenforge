"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import Tutor from "@/components/Tutor";
import { ErrorBox, Loading } from "@/components/ui";
import { api, getConfig, post, type ConfigInfo, type SkillState } from "@/lib/api";
import "@xterm/xterm/css/xterm.css";

interface LabPractice {
  kind: "lab";
  id: string;
  title: string;
  objective: string;
  solved: boolean;
  hints_total: number;
  hints_revealed: string[];
  attempts: number;
}

interface Lesson {
  skill: SkillState & { id: string; stage: string; track_name: string; color: string };
  title: string;
  practice: ({ kind: string } & Partial<LabPractice>) | null;
}

interface LabStatus {
  id: string;
  running: boolean;
  services: string[];
  started_at: string | null;
  solved: boolean;
}

interface FlagResult {
  correct: boolean;
  hints_used: number;
  score: number;
  skill: SkillState;
}

// the tutor sees this much of the terminal: the last screens of output
const TERMINAL_LINES = 200;

const btn = "rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-40";

export default function LabPage() {
  const { id } = useParams<{ id: string }>();

  const [config, setConfig] = useState<ConfigInfo | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [status, setStatus] = useState<LabStatus | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [starting, setStarting] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [dockerMessage, setDockerMessage] = useState<string | null>(null);

  const [hints, setHints] = useState<string[]>([]);
  const [hintsTotal, setHintsTotal] = useState(0);
  const [flag, setFlag] = useState("");
  const [flagResult, setFlagResult] = useState<FlagResult | null>(null);
  const [solved, setSolved] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const readTerminal = useRef<(() => string) | null>(null);

  // load lesson (for lab id, objective, hints), lab status and config
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const cfg = await getConfig();
        if (!alive) return;
        setConfig(cfg);

        const l = await api<Lesson>(`/lessons/${id}`);
        if (!alive) return;
        setLesson(l);

        const practice = l.practice;
        if (!practice || practice.kind !== "lab" || !practice.id) {
          setLoadError("This skill doesn't have a lab.");
          return;
        }
        setHints(practice.hints_revealed ?? []);
        setHintsTotal(practice.hints_total ?? 0);
        setSolved(Boolean(practice.solved));

        const st = await api<LabStatus>(`/labs/${practice.id}`);
        if (!alive) return;
        setStatus(st);
        if (st.solved) setSolved(true);
      } catch (e) {
        if (alive) setLoadError((e as Error).message);
      }
    })();
    return () => {
      alive = false;
    };
  }, [id]);

  const labId = lesson?.practice?.id;

  async function start() {
    if (!labId || starting) return;
    setStarting(true);
    setActionError(null);
    setDockerMessage(null);
    try {
      const st = await post<LabStatus>(`/labs/${labId}/start`);
      setStatus(st);
    } catch (e) {
      const msg = (e as Error).message;
      // Docker / image not available comes back here (e.g. HTTP 503)
      setDockerMessage(msg);
    } finally {
      setStarting(false);
    }
  }

  async function stop() {
    if (!labId || stopping) return;
    setStopping(true);
    setActionError(null);
    try {
      const st = await post<LabStatus>(`/labs/${labId}/stop`);
      setStatus(st);
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setStopping(false);
    }
  }

  async function restart() {
    await stop();
    await start();
  }

  async function takeHint() {
    if (!labId) return;
    setActionError(null);
    try {
      const r = await post<{ hints_revealed: string[]; hints_total: number }>(`/practice/${labId}/hint`);
      setHints(r.hints_revealed);
      setHintsTotal(r.hints_total);
    } catch (e) {
      setActionError((e as Error).message);
    }
  }

  async function submitFlag() {
    if (!labId || submitting || !flag.trim()) return;
    setSubmitting(true);
    setActionError(null);
    try {
      const r = await post<FlagResult>(`/labs/${labId}/flag`, { flag: flag.trim() });
      setFlagResult(r);
      if (r.correct) setSolved(true);
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loadError) return <ErrorBox message={loadError} />;
  if (!lesson || !status || !config) return <Loading />;

  const practice = lesson.practice as LabPractice;
  const running = status.running;
  const hintsLeft = Math.max(0, hintsTotal - hints.length);
  const dockerUnavailable = !config.labs || dockerMessage !== null;

  return (
    <div className="pt-6 pb-12">
      {/* header */}
      <div className="mb-4 flex flex-wrap items-center gap-2 text-sm text-zinc-500">
        <Link href="/labs" className="hover:text-zinc-200">
          Labs
        </Link>
        <span>/</span>
        <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-xs text-zinc-400">{lesson.skill.stage}</span>
        <Link href={`/lesson/${id}`} className="ml-auto text-xs hover:text-zinc-200">
          Full lesson →
        </Link>
      </div>

      <h1 className="text-2xl font-bold tracking-tight text-zinc-50">{practice.title || lesson.title}</h1>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-zinc-300">{practice.objective}</p>

      {solved && (
        <div className="mt-4 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm text-emerald-200">
          You&apos;ve solved this lab. Nice work.
        </div>
      )}

      {/* controls panel */}
      <div className="mt-6 rounded-xl border border-zinc-800 bg-[#131318]">
        <div className="flex flex-wrap items-center gap-2 border-b border-zinc-800 px-3 py-2">
          <div className="mr-auto min-w-0 text-[13px]">
            {running ? (
              <span className="text-emerald-300">● Running</span>
            ) : (
              <span className="text-zinc-500">● Stopped</span>
            )}
            {running && status.services.length > 0 && (
              <span className="ml-2 text-zinc-500">services: {status.services.join(", ")}</span>
            )}
          </div>

          {!running ? (
            <button
              onClick={start}
              disabled={starting || (dockerUnavailable && !config.labs)}
              className={`${btn} bg-emerald-500 text-emerald-950 hover:bg-emerald-400`}
            >
              {starting ? "Starting… (10-20s)" : "Start lab"}
            </button>
          ) : (
            <>
              <button
                onClick={restart}
                disabled={starting || stopping}
                className={`${btn} border border-zinc-700 text-zinc-300 hover:bg-zinc-800`}
              >
                {starting || stopping ? "Working…" : "Restart"}
              </button>
              <button
                onClick={stop}
                disabled={stopping}
                className={`${btn} border border-zinc-700 text-zinc-300 hover:bg-zinc-800`}
              >
                {stopping ? "Stopping…" : "Stop lab"}
              </button>
            </>
          )}
        </div>

        {dockerUnavailable ? (
          <div className="p-4 text-sm text-amber-200">
            {dockerMessage ?? (
              <>
                Docker isn&apos;t ready. Start Docker Desktop and run{" "}
                <code className="rounded bg-black/30 px-1">docker/build.sh</code>, then reload.
              </>
            )}
          </div>
        ) : running ? (
          <LabTerminal labId={practice.id} wsBase={config.ws_base} readerRef={readTerminal} />
        ) : (
          <div className="p-8 text-center text-sm text-zinc-500">
            Start the lab to open a terminal into the isolated network.
          </div>
        )}

        {actionError && <p className="border-t border-zinc-800 px-4 py-2 text-sm text-red-300">{actionError}</p>}
      </div>

      {/* hints */}
      <div className="mt-6 rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-semibold text-zinc-50">Hints</h2>
          <button
            onClick={takeHint}
            disabled={hintsLeft === 0}
            title="Each hint lowers your score by 15"
            className={`${btn} border border-amber-500/40 text-amber-200 hover:bg-amber-500/10`}
          >
            {hintsLeft > 0 ? `Hint (−15, ${hintsLeft} left)` : "No hints left"}
          </button>
        </div>
        {hints.length > 0 ? (
          <ol className="mt-3 space-y-1.5">
            {hints.map((h, i) => (
              <li key={i} className="rounded-md border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-sm text-amber-100/90">
                <span className="mr-2 text-xs font-semibold text-amber-300">Hint {i + 1}</span>
                {h}
              </li>
            ))}
          </ol>
        ) : (
          <p className="mt-2 text-sm text-zinc-500">No hints revealed. Try the lab first.</p>
        )}
      </div>

      {/* flag submission */}
      <div className="mt-6 rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
        <h2 className="font-semibold text-zinc-50">Submit the flag</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          <input
            value={flag}
            onChange={(e) => {
              setFlag(e.target.value);
              setFlagResult(null);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter") submitFlag();
            }}
            placeholder="flag{…}"
            className="min-w-0 flex-1 rounded-md border border-zinc-700 bg-zinc-950 px-3 py-1.5 font-mono text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-emerald-500 focus:outline-none"
          />
          <button
            onClick={submitFlag}
            disabled={submitting || !flag.trim()}
            className={`${btn} bg-zinc-100 text-zinc-900 hover:bg-white`}
          >
            {submitting ? "Checking…" : "Submit"}
          </button>
        </div>
        {flagResult && (
          <p
            className={`mt-3 rounded-md border px-3 py-2 text-sm ${
              flagResult.correct
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                : "border-amber-500/30 bg-amber-500/10 text-amber-200"
            }`}
          >
            {flagResult.correct
              ? `Correct. Score ${flagResult.score}/100${
                  flagResult.hints_used ? ` (${flagResult.hints_used} hint${flagResult.hints_used === 1 ? "" : "s"} used)` : ""
                }.`
              : "Not the flag — keep going."}
          </p>
        )}
      </div>

      <Tutor
        skillId={id}
        getWork={() => (running ? readTerminal.current?.() || undefined : undefined)}
        workToggle="Let the tutor read my terminal for this question"
        intro="Stuck in the lab? Ask about a concept (“what is setuid?”) or why something works. By default the tutor doesn’t see your screen — tick the box below if you want it to read your recent terminal (handy for a failed command, but it can make Claude’s safety check decline attack-stage questions). For the exact next command, use the Hints below."
        refusalHelp="Claude’s safety check blocked this. It’s more likely when your terminal is shared and shows an exploit — untick the box and ask about the concept (what something is or why it works). The Hints below give the exact command."
      />
    </div>
  );
}

/* ---------- terminal ---------- */

function LabTerminal({
  labId,
  wsBase,
  readerRef,
}: {
  labId: string;
  wsBase: string;
  readerRef: React.RefObject<(() => string) | null>;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [disconnected, setDisconnected] = useState(false);
  const [token, setToken] = useState(0);

  const reconnect = useCallback(() => {
    setDisconnected(false);
    setToken((t) => t + 1);
  }, []);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let cancelled = false;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    let term: any = null;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    let fit: any = null;
    let ws: WebSocket | null = null;
    let onWindowResize: (() => void) | null = null;

    (async () => {
      const { Terminal } = await import("@xterm/xterm");
      const { FitAddon } = await import("@xterm/addon-fit");
      if (cancelled) return;

      term = new Terminal({
        convertEol: true,
        cursorBlink: true,
        fontFamily:
          'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace',
        fontSize: 13,
        theme: { background: "#0f0f13", foreground: "#e4e4e7", cursor: "#34d399" },
      });
      fit = new FitAddon();
      term.loadAddon(fit);
      term.open(container);
      readerRef.current = () => {
        const buf = term.buffer.active;
        const lines: string[] = [];
        for (let i = Math.max(0, buf.length - TERMINAL_LINES); i < buf.length; i++) {
          lines.push(buf.getLine(i)?.translateToString(true) ?? "");
        }
        return lines.join("\n").trim();
      };
      try {
        fit.fit();
      } catch {
        /* container not measured yet */
      }

      const url = `${wsBase}/ws/labs/${labId}/terminal`;
      ws = new WebSocket(url);
      ws.binaryType = "arraybuffer";

      ws.onmessage = (event: MessageEvent) => {
        if (event.data instanceof ArrayBuffer) {
          term.write(new Uint8Array(event.data));
        } else if (typeof event.data === "string") {
          term.write(event.data);
        }
      };

      ws.onopen = () => {
        try {
          fit.fit();
        } catch {
          /* ignore */
        }
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "resize", rows: term.rows, cols: term.cols }));
        }
      };

      ws.onclose = () => {
        if (!cancelled) setDisconnected(true);
      };

      term.onData((d: string) => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "input", data: d }));
        }
      });

      term.onResize(({ rows, cols }: { rows: number; cols: number }) => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "resize", rows, cols }));
        }
      });

      onWindowResize = () => {
        try {
          fit.fit();
        } catch {
          /* ignore */
        }
      };
      window.addEventListener("resize", onWindowResize);
    })();

    return () => {
      cancelled = true;
      readerRef.current = null;
      if (onWindowResize) window.removeEventListener("resize", onWindowResize);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
      if (term) term.dispose();
    };
  }, [labId, wsBase, token, readerRef]);

  return (
    <div className="relative">
      <div ref={containerRef} className="h-[420px] w-full bg-[#0f0f13] p-2" />
      {disconnected && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-[#0f0f13]/90 text-sm text-zinc-300">
          <p>Terminal disconnected — is the lab running?</p>
          <button onClick={reconnect} className={`${btn} bg-emerald-500 text-emerald-950 hover:bg-emerald-400`}>
            Reconnect
          </button>
        </div>
      )}
    </div>
  );
}
