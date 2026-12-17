"use client";

import { useEffect, useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { post } from "@/lib/api";

type Mode = "explain" | "translate" | "ask";
type Lang = "en" | "vi";

interface Msg {
  role: "user" | "assistant";
  text: string;
}

interface Picked {
  text: string;
  top: number;
  bottom: number;
  left: number;
}

const MAX_SELECTION = 6000;
const CARD_W = 400;
const CARD_H = 420;
const BLOCKS = "p, li, h1, h2, h3, pre, tr, blockquote";

/** Selected text inside `root`, with rendered formulas turned back into $LaTeX$. */
function readSelection(root: HTMLElement): Picked | null {
  const sel = window.getSelection();
  if (!sel || sel.isCollapsed || sel.rangeCount === 0) return null;
  const range = sel.getRangeAt(0).cloneRange();
  if (!root.contains(range.commonAncestorContainer)) return null;

  // a formula is either fully selected or not at all
  const formulaAt = (n: Node) => (n instanceof Element ? n : n.parentElement)?.closest(".katex");
  const first = formulaAt(range.startContainer);
  const last = formulaAt(range.endContainer);
  if (first) range.setStartBefore(first);
  if (last) range.setEndAfter(last);

  const box = document.createElement("div");
  box.append(range.cloneContents());
  box.querySelectorAll(".katex").forEach((k) => {
    const tex = k.querySelector("annotation")?.textContent;
    k.replaceWith(tex ? `$${tex}$` : (k.textContent ?? ""));
  });
  box.querySelectorAll("td, th").forEach((c) => c.append(" "));
  box.querySelectorAll(BLOCKS).forEach((b) => b.append("\n"));
  const text = (box.textContent ?? "").replace(/\n{2,}/g, "\n").trim();
  if (!text) return null;

  const r = range.getBoundingClientRect();
  return { text: text.slice(0, MAX_SELECTION), top: r.top, bottom: r.bottom, left: r.left };
}

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(v, Math.max(lo, hi)));

/** Select text in the lesson to have it explained, translated, or to ask about it. */
export default function SelectionHelper({ skillId, children }: { skillId: string; children: React.ReactNode }) {
  const rootRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const requestRef = useRef(0);
  const [picked, setPicked] = useState<Picked | null>(null); // selection with the small toolbar
  const [card, setCard] = useState<Picked | null>(null); // selection with the answer card
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function close() {
    requestRef.current++; // ignore an answer that is still on its way
    setCard(null);
    setBusy(false);
  }

  useEffect(() => {
    const update = (e: Event) => {
      if (cardRef.current?.contains(e.target as Node)) return;
      const t = e.target as HTMLElement | null;
      if (t?.closest?.("textarea, input, [data-selection-toolbar]")) return;
      // the browser updates the selection after the event
      setTimeout(() => setPicked(rootRef.current ? readSelection(rootRef.current) : null), 0);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setPicked(null);
        close();
      } else if (e.shiftKey || e.key === "Shift") {
        update(e);
      }
    };
    const hide = (e: Event) => {
      // only scrolling that moves the lesson, not the code editor or the card
      if (e.target instanceof Node && e.target.contains(rootRef.current)) setPicked(null);
    };
    document.addEventListener("pointerup", update);
    document.addEventListener("keyup", onKey);
    window.addEventListener("scroll", hide, true);
    return () => {
      document.removeEventListener("pointerup", update);
      document.removeEventListener("keyup", onKey);
      window.removeEventListener("scroll", hide, true);
    };
  }, []);

  useEffect(() => {
    // show the start of a new answer, not its end
    const list = listRef.current;
    const question = [...(list?.querySelectorAll<HTMLElement>("[data-question]") ?? [])].at(-1);
    if (list && question) list.scrollTop = question.offsetTop - list.offsetTop - 12;
  }, [messages]);

  async function request(target: Picked, history: Msg[], mode: Mode, lang: Lang, label: string) {
    const id = ++requestRef.current;
    setBusy(true);
    setError(null);
    setMessages([...history, { role: "user", text: label }]);
    try {
      const r = await post<{ reply: string }>(`/lessons/${skillId}/selection`, {
        selection: target.text, mode, lang, question: mode === "ask" ? label : undefined, history: history.slice(-40),
      });
      if (id === requestRef.current) setMessages((m) => [...m, { role: "assistant", text: r.reply }]);
    } catch (e) {
      if (id !== requestRef.current) return;
      setError((e as Error).message);
      setMessages(history);
      if (mode === "ask") setInput(label);
    } finally {
      if (id === requestRef.current) setBusy(false);
    }
  }

  function openCard(mode: Mode, lang: Lang, label: string) {
    if (!picked) return;
    const target = picked;
    requestRef.current++;
    setPicked(null);
    setCard(target);
    setMessages([]);
    setInput("");
    setError(null);
    setBusy(false);
    window.getSelection()?.removeAllRanges();
    if (mode !== "ask") request(target, [], mode, lang, label);
  }

  function ask() {
    const text = input.trim();
    if (!text || busy || !card) return;
    setInput("");
    request(card, messages, "ask", "en", text);
  }

  const tool = "rounded px-2.5 py-1.5 text-xs font-medium text-zinc-100 hover:bg-zinc-700";

  return (
    <>
      <div ref={rootRef}>{children}</div>

      {picked && (
        <div
          data-selection-toolbar
          role="toolbar"
          aria-label="Selected text"
          onMouseDown={(e) => e.preventDefault()} // keep the text selected
          className="fixed z-40 flex gap-0.5 rounded-lg border border-zinc-600 bg-zinc-800 p-1 shadow-2xl"
          style={{
            top: picked.top > 110 ? picked.top - 46 : clamp(picked.bottom + 8, 8, window.innerHeight - 50),
            left: clamp(picked.left, 8, window.innerWidth - 330),
          }}
        >
          <button className={tool} onClick={() => openCard("explain", "en", "Explain this")}>Explain</button>
          <button className={tool} onClick={() => openCard("explain", "vi", "Giải thích đoạn này")}>Giải thích</button>
          <button className={tool} onClick={() => openCard("translate", "vi", "Dịch sang tiếng Việt")}>Dịch</button>
          <button className={tool} onClick={() => openCard("ask", "en", "")}>Ask…</button>
        </div>
      )}

      {card && (
        <div
          ref={cardRef}
          role="dialog"
          aria-label="About the selected text"
          className="fixed z-40 flex max-w-[calc(100vw-1rem)] flex-col rounded-xl border border-zinc-600 bg-[#14141a] shadow-2xl"
          style={{
            width: CARD_W,
            maxHeight: `min(${CARD_H}px, calc(100vh - 1rem))`,
            top: clamp(card.bottom + 8, 8, window.innerHeight - CARD_H - 8),
            left: clamp(card.left, 8, window.innerWidth - CARD_W - 8),
          }}
        >
          <div className="flex items-start gap-2 border-b border-zinc-800 px-3 py-2">
            <p className="line-clamp-2 flex-1 text-xs italic text-zinc-400">“{card.text}”</p>
            <button onClick={close} className="rounded px-2 py-0.5 text-xs text-zinc-400 hover:bg-zinc-800">
              Close
            </button>
          </div>
          <div ref={listRef} className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3 text-sm" aria-live="polite">
            {messages.map((m, i) =>
              m.role === "assistant" ? (
                <Markdown key={i}>{m.text}</Markdown>
              ) : (
                <p key={i} data-question className="text-xs font-medium text-violet-300">{m.text}</p>
              ),
            )}
            {busy && <p className="text-xs text-zinc-500">thinking…</p>}
            {error && <p className="text-xs text-red-300">{error}</p>}
          </div>
          <div className="flex gap-2 border-t border-zinc-800 p-2">
            <textarea
              autoFocus
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                // isComposing: Enter may only be confirming a Vietnamese input-method word
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  ask();
                }
              }}
              placeholder="Ask more, in English or tiếng Việt…"
              aria-label="Question about the selected text"
              className="flex-1 resize-none rounded-md border border-zinc-700 bg-zinc-950 p-2 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none"
            />
            <button
              onClick={ask}
              disabled={busy || !input.trim()}
              className="rounded-md bg-zinc-100 px-3 text-sm font-medium text-zinc-900 hover:bg-white disabled:opacity-40"
            >
              Ask
            </button>
          </div>
        </div>
      )}
    </>
  );
}
