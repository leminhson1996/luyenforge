"use client";

import { useEffect, useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { api, post } from "@/lib/api";

interface Msg {
  role: "user" | "assistant";
  text: string;
}

export default function Tutor({
  skillId,
  getWork,
  intro = "Stuck on the idea or your code? Ask here.",
  refusalHelp,
  workToggle,
}: {
  skillId: string;
  getWork?: () => string | undefined;
  intro?: string;
  refusalHelp?: string;
  // when set, getWork is only sent if the learner opts in with this labelled switch (off by default)
  workToggle?: string;
}) {
  const [open, setOpen] = useState(false);
  const [configured, setConfigured] = useState<boolean | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [shareWork, setShareWork] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open || configured !== null) return;
    api<{ configured: boolean; messages: Msg[] }>(`/tutor/${skillId}`)
      .then((d) => {
        setConfigured(d.configured);
        setMessages(d.messages);
      })
      .catch((e: Error) => setError(e.message));
  }, [open, configured, skillId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setBusy(true);
    setError(null);
    setMessages((m) => [...m, { role: "user", text }]);
    setInput("");
    // with a work toggle, only send getWork when the learner turned it on; otherwise always
    const work = workToggle ? (shareWork ? getWork?.() : undefined) : getWork?.();
    try {
      const r = await post<{ reply: string }>(`/tutor/${skillId}`, { message: text, work });
      setMessages((m) => [...m, { role: "assistant", text: r.reply }]);
    } catch (e) {
      setError((e as Error).message);
      setMessages((m) => m.slice(0, -1));
      setInput(text);
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    await post(`/tutor/${skillId}`, undefined, "DELETE").catch(() => {});
    setMessages([]);
  }

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="fixed bottom-5 right-5 z-30 rounded-full bg-violet-600 px-4 py-2.5 text-sm font-medium text-white shadow-lg hover:bg-violet-500"
      >
        Ask the tutor
      </button>
    );
  }

  return (
    <div className="fixed bottom-5 right-5 z-30 flex h-[32rem] w-[22rem] max-w-[calc(100vw-2rem)] flex-col rounded-xl border border-zinc-700 bg-[#14141a] shadow-2xl">
      <div className="flex items-center justify-between border-b border-zinc-800 px-3 py-2">
        <span className="text-sm font-medium text-zinc-100">Tutor</span>
        <div className="flex gap-1">
          {messages.length > 0 && (
            <button onClick={clear} className="rounded px-2 py-1 text-xs text-zinc-400 hover:bg-zinc-800">
              Clear
            </button>
          )}
          <button onClick={() => setOpen(false)} className="rounded px-2 py-1 text-xs text-zinc-400 hover:bg-zinc-800">
            Close
          </button>
        </div>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-3 text-sm">
        {configured === false && (
          <p className="rounded-md border border-amber-500/30 bg-amber-500/10 p-2 text-amber-100">
            The tutor needs Claude. Install Claude Code, run <code>claude</code> once to log in, then restart LuyenForge.
          </p>
        )}
        {configured && messages.length === 0 && (
          <p className="text-zinc-500">
            {intro} The tutor nudges and asks questions; it won&apos;t hand you the
            solution (that&apos;s what the hint ladder is for).
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "text-right" : ""}>
            <div
              className={`inline-block max-w-[90%] rounded-lg px-3 py-2 text-left ${
                m.role === "user" ? "bg-violet-600/20 text-violet-50" : "bg-zinc-800/70 text-zinc-200"
              }`}
            >
              {m.role === "assistant" ? <Markdown>{m.text}</Markdown> : m.text}
            </div>
          </div>
        ))}
        {busy && <div className="text-xs text-zinc-500">thinking…</div>}
        {error && <div className="text-xs text-red-300">{error}</div>}
        {error && refusalHelp && /declin/i.test(error) && (
          <p className="rounded-md border border-zinc-700 bg-zinc-800/50 p-2 text-xs text-zinc-300">{refusalHelp}</p>
        )}
        <div ref={endRef} />
      </div>

      {configured && (
        <div className="border-t border-zinc-800 p-2">
          {workToggle && (
            <label className="mb-1.5 flex items-center gap-2 text-xs text-zinc-400">
              <input
                type="checkbox"
                checked={shareWork}
                onChange={(e) => setShareWork(e.target.checked)}
                className="accent-violet-500"
              />
              {workToggle}
            </label>
          )}
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                send();
              }
            }}
            rows={2}
            placeholder="Ask a question…"
            className="w-full resize-none rounded-md border border-zinc-700 bg-zinc-950 p-2 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none"
          />
          <button
            onClick={send}
            disabled={busy || !input.trim()}
            className="mt-1 w-full rounded-md bg-zinc-100 py-1.5 text-sm font-medium text-zinc-900 hover:bg-white disabled:opacity-40"
          >
            Send
          </button>
        </div>
      )}
    </div>
  );
}
