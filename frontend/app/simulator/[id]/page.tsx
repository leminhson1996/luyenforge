"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { Bar, ErrorBox, Loading } from "@/components/ui";
import { api, post } from "@/lib/api";
import { NotConfiguredNotice } from "../page";

type Channel = "call" | "email" | "meeting";

const CHANNEL_LABEL: Record<Channel, string> = {
  call: "Call",
  email: "Email",
  meeting: "Meeting",
};

interface Turn {
  role: "you" | "them";
  text: string;
}

interface Criterion {
  id: string;
  criterion: string;
  weight: number;
  score: number;
  evidence: string;
}

interface Fact {
  id: string;
  fact: string;
  uncovered: boolean;
}

interface Debrief {
  score: number;
  summary: string;
  criteria: Criterion[];
  facts: Fact[];
  best_moment: string;
  missed: string[];
  next_time: string[];
}

interface Session {
  id: string;
  scenario_id: string;
  status: "open" | "graded";
  transcript: Turn[];
  score: number | null;
  debrief: Debrief | null;
  max_turns: number;
  pass_score: number;
  passed: boolean;
}

interface Scenario {
  id: string;
  title: string;
  channel: Channel;
  brief: string;
  pass_score: number;
  max_turns: number;
  rubric: string[];
}

interface Past {
  id: string;
  score: number;
  ended_at: string;
}

interface Data {
  configured: boolean;
  scenario: Scenario;
  session: Session | null;
  past: Past[];
}

export default function SimulatorSessionPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;

  const [data, setData] = useState<Data | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [session, setSession] = useState<Session | null>(null);

  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!id) return;
    let alive = true;
    api<Data>(`/scenarios/${id}`)
      .then((d) => {
        if (!alive) return;
        setData(d);
        setSession(d.session);
      })
      .catch((e: Error) => {
        if (alive) setLoadError(e.message);
      });
    return () => {
      alive = false;
    };
  }, [id]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [session?.transcript, busy]);

  if (loadError) return <ErrorBox message={loadError} />;
  if (!data) return <Loading />;

  const { configured, scenario, past } = data;
  const turnsUsed = session ? session.transcript.filter((t) => t.role === "you").length : 0;
  const turnsLeft = Math.max(0, scenario.max_turns - turnsUsed);
  const open = session?.status === "open";
  const graded = session?.status === "graded";

  async function start() {
    setBusy(true);
    setActionError(null);
    try {
      const s = await post<Session>(`/scenarios/${id}/start`);
      setSession(s);
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function send() {
    const text = input.trim();
    if (!text || busy || !session) return;
    setBusy(true);
    setActionError(null);
    setSession((s) => (s ? { ...s, transcript: [...s.transcript, { role: "you", text }] } : s));
    setInput("");
    try {
      const r = await post<{ reply: string; turns_used: number; turns_left: number }>(
        `/sim/${session.id}/say`,
        { text },
      );
      setSession((s) =>
        s ? { ...s, transcript: [...s.transcript, { role: "them", text: r.reply }] } : s,
      );
    } catch (e) {
      setActionError((e as Error).message);
      setSession((s) => (s ? { ...s, transcript: s.transcript.slice(0, -1) } : s));
      setInput(text);
    } finally {
      setBusy(false);
    }
  }

  async function end() {
    if (!session || busy) return;
    setBusy(true);
    setActionError(null);
    try {
      const s = await post<Session>(`/sim/${session.id}/end`);
      setSession(s);
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const btn =
    "rounded-md bg-zinc-100 px-3 py-1.5 text-sm font-medium text-zinc-900 hover:bg-white disabled:opacity-40";
  const ghostBtn =
    "rounded-md border border-zinc-700 px-3 py-1.5 text-sm font-medium text-zinc-300 hover:border-zinc-500 disabled:opacity-40";

  return (
    <div className="mx-auto max-w-3xl pt-8">
      <Link href="/simulator" className="text-sm text-zinc-500 hover:text-zinc-300">
        ← All scenarios
      </Link>

      <div className="mt-3 flex items-start justify-between gap-3">
        <h1 className="text-3xl font-bold tracking-tight text-zinc-50">{scenario.title}</h1>
        <span className="mt-1 inline-block whitespace-nowrap rounded-full border border-zinc-700 bg-zinc-800/60 px-2 py-0.5 text-[11px] font-medium text-zinc-300">
          {CHANNEL_LABEL[scenario.channel] ?? scenario.channel}
        </span>
      </div>

      <div className="mt-4 rounded-xl border border-zinc-800 bg-zinc-900/40 p-5">
        <p className="text-sm leading-relaxed text-zinc-300">{scenario.brief}</p>
        {scenario.rubric.length > 0 && (
          <div className="mt-4 border-t border-zinc-800 pt-4">
            <p className="text-xs font-medium text-zinc-400">What you&apos;ll be scored on</p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-zinc-400">
              {scenario.rubric.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>
        )}
        <p className="mt-4 text-[11px] text-zinc-500">
          Pass score: {scenario.pass_score} · Max turns: {scenario.max_turns}
        </p>
      </div>

      {!configured && (
        <div className="mt-6">
          <NotConfiguredNotice />
        </div>
      )}

      {/* Conversation */}
      {configured && open && session && (
        <div className="mt-6">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
            <div className="space-y-3">
              {session.transcript.length === 0 && (
                <p className="text-sm text-zinc-500">Open the conversation with your first message.</p>
              )}
              {session.transcript.map((t, i) => (
                <div key={i} className={t.role === "you" ? "text-right" : ""}>
                  <div
                    className={`inline-block max-w-[90%] rounded-lg px-3 py-2 text-left text-sm ${
                      t.role === "you" ? "bg-violet-600/20 text-violet-50" : "bg-zinc-800/70 text-zinc-200"
                    }`}
                  >
                    {t.text}
                  </div>
                </div>
              ))}
              {busy && <div className="text-xs text-zinc-500">…</div>}
              <div ref={endRef} />
            </div>
          </div>

          <div className="mt-2 flex items-center justify-between text-xs text-zinc-500">
            <span>
              {turnsUsed} of {scenario.max_turns} turns used · {turnsLeft} left
            </span>
          </div>

          {turnsLeft === 0 ? (
            <p className="mt-2 rounded-md border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-100">
              You&apos;re out of turns. End the role-play to get your debrief.
            </p>
          ) : (
            <div className="mt-2">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    send();
                  }
                }}
                rows={3}
                placeholder="Type your message… (Enter to send, Shift+Enter for a new line)"
                disabled={busy}
                className="w-full resize-none rounded-md border border-zinc-700 bg-zinc-950 p-2 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none disabled:opacity-60"
              />
              <div className="mt-1 flex justify-end">
                <button onClick={send} disabled={busy || !input.trim()} className={btn}>
                  Send
                </button>
              </div>
            </div>
          )}

          {actionError && <p className="mt-2 text-sm text-red-300">{actionError}</p>}

          <div className="mt-3 flex gap-2">
            <button onClick={start} disabled={busy} className={ghostBtn}>
              Start over
            </button>
            <button onClick={end} disabled={busy} className={btn}>
              End &amp; get debrief
            </button>
          </div>
        </div>
      )}

      {/* No open session: start */}
      {configured && !open && !graded && (
        <div className="mt-6">
          {actionError && <p className="mb-2 text-sm text-red-300">{actionError}</p>}
          <button onClick={start} disabled={busy} className={btn}>
            {busy ? "Starting…" : "Start role-play"}
          </button>
        </div>
      )}

      {/* Debrief */}
      {graded && session && session.debrief && (
        <Debrief session={session} debrief={session.debrief} onRetry={start} busy={busy} btn={btn} />
      )}

      {/* Past attempts */}
      {past.length > 0 && (
        <div className="mt-8">
          <h2 className="text-sm font-medium text-zinc-400">Past attempts</h2>
          <ul className="mt-2 space-y-1 text-sm">
            {past.map((p) => (
              <li key={p.id} className="flex items-center justify-between text-zinc-400">
                <span className={p.score >= scenario.pass_score ? "text-emerald-300" : "text-zinc-300"}>
                  {p.score} {p.score >= scenario.pass_score ? "· passed" : "· not passed"}
                </span>
                <span className="text-zinc-600">{p.ended_at.slice(0, 10)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function Debrief({
  session,
  debrief,
  onRetry,
  busy,
  btn,
}: {
  session: Session;
  debrief: Debrief;
  onRetry: () => void;
  busy: boolean;
  btn: string;
}) {
  const passColor = session.passed ? "text-emerald-300" : "text-red-300";
  return (
    <div className="mt-6 rounded-xl border border-zinc-800 bg-zinc-900/40 p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-xl font-semibold text-zinc-50">Debrief</h2>
        <span className={`text-lg font-semibold ${passColor}`}>
          {debrief.score} / <span className="text-zinc-500">{session.pass_score} to pass</span>
        </span>
      </div>
      <p className={`mt-1 text-sm font-medium ${passColor}`}>{session.passed ? "Passed" : "Not passed"}</p>

      {debrief.summary && (
        <div className="mt-3 text-sm text-zinc-300">
          <Markdown>{debrief.summary}</Markdown>
        </div>
      )}

      {debrief.criteria.length > 0 && (
        <div className="mt-5">
          <p className="text-xs font-medium text-zinc-400">Scored on</p>
          <ul className="mt-2 space-y-3">
            {debrief.criteria.map((c) => (
              <li key={c.id}>
                <div className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-zinc-200">{c.criterion}</span>
                  <span className="text-zinc-400">{c.score}/10</span>
                </div>
                <div className="mt-1">
                  <Bar value={c.score * 10} color="#a78bfa" />
                </div>
                {c.evidence && <p className="mt-1 text-xs text-zinc-500">{c.evidence}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {debrief.facts.length > 0 && (
        <div className="mt-5">
          <p className="text-xs font-medium text-zinc-400">Hidden situation</p>
          <ul className="mt-2 space-y-1.5 text-sm">
            {debrief.facts.map((f) => (
              <li key={f.id} className="flex items-start gap-2">
                <span className={f.uncovered ? "text-emerald-400" : "text-zinc-600"}>
                  {f.uncovered ? "✓" : "○"}
                </span>
                <span className={f.uncovered ? "text-zinc-300" : "text-zinc-500"}>{f.fact}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {debrief.best_moment && (
        <div className="mt-5">
          <p className="text-xs font-medium text-zinc-400">Best moment</p>
          <p className="mt-1 text-sm text-zinc-300">{debrief.best_moment}</p>
        </div>
      )}

      {debrief.missed.length > 0 && (
        <div className="mt-5">
          <p className="text-xs font-medium text-zinc-400">Missed opportunities</p>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-zinc-300">
            {debrief.missed.map((m, i) => (
              <li key={i}>{m}</li>
            ))}
          </ul>
        </div>
      )}

      {debrief.next_time.length > 0 && (
        <div className="mt-5">
          <p className="text-xs font-medium text-zinc-400">Next time</p>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-zinc-300">
            {debrief.next_time.map((n, i) => (
              <li key={i}>{n}</li>
            ))}
          </ul>
        </div>
      )}

      <button onClick={onRetry} disabled={busy} className={`mt-6 ${btn}`}>
        {busy ? "Starting…" : "Try again"}
      </button>
    </div>
  );
}
