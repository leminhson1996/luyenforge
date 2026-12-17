"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorBox, Loading } from "@/components/ui";
import { api, post } from "@/lib/api";

interface Card {
  id: string;
  front: string;
  back: string;
  skill_title: string;
  color: string;
  is_new: boolean;
}

const GRADES = [
  { grade: 0, label: "Again", hint: "forgot", cls: "border-red-500/40 text-red-200 hover:bg-red-500/15" },
  { grade: 1, label: "Hard", hint: "barely", cls: "border-amber-500/40 text-amber-200 hover:bg-amber-500/15" },
  { grade: 2, label: "Good", hint: "recalled", cls: "border-emerald-500/40 text-emerald-200 hover:bg-emerald-500/15" },
  { grade: 3, label: "Easy", hint: "instantly", cls: "border-sky-500/40 text-sky-200 hover:bg-sky-500/15" },
];

export default function ReviewPage() {
  const [queue, setQueue] = useState<Card[] | null>(null);
  const [totalCards, setTotalCards] = useState(0);
  const [shown, setShown] = useState(false);
  const [done, setDone] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<{ due: Card[]; total_cards: number }>("/review/due")
      .then((d) => {
        setQueue(d.due);
        setTotalCards(d.total_cards);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error && !queue) return <ErrorBox message={error} />;
  if (!queue) return <Loading />;

  const card = queue[0];

  async function grade(g: number) {
    if (!card || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ again_today: boolean }>(`/review/${card.id}`, { grade: g });
      setQueue((q) => {
        const rest = (q ?? []).slice(1);
        return r.again_today ? [...rest, card] : rest;
      });
      if (!r.again_today) setDone((d) => d + 1);
      setShown(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (!card) {
    return (
      <div className="mx-auto max-w-xl pt-20 text-center">
        <h1 className="text-2xl font-bold text-zinc-50">
          {done > 0 ? `Done. ${done} card${done === 1 ? "" : "s"} reviewed.` : "No cards due"}
        </h1>
        <p className="mt-2 text-sm text-zinc-400">
          {totalCards === 0
            ? "Flashcards are added when you open a lesson."
            : "Come back tomorrow. The schedule spaces each card further out as you remember it."}
        </p>
        <Link href="/" className="mt-6 inline-block rounded-md bg-zinc-100 px-4 py-2 text-sm font-medium text-zinc-900 hover:bg-white">
          Back to today
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl pt-10">
      <div className="flex items-center justify-between text-sm text-zinc-500">
        <span className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full" style={{ background: card.color }} />
          {card.skill_title}
          {card.is_new && <span className="rounded bg-violet-500/20 px-1.5 text-[11px] text-violet-200">new</span>}
        </span>
        <span>{queue.length} left</span>
      </div>

      <div className="mt-3 min-h-64 rounded-2xl border border-zinc-800 bg-zinc-900/60 p-8">
        <p className="text-lg leading-relaxed text-zinc-50">{card.front}</p>
        {shown && (
          <div className="mt-6 border-t border-zinc-800 pt-6">
            <p className="leading-relaxed text-zinc-300">{card.back}</p>
          </div>
        )}
      </div>

      {error && <p className="mt-3 text-sm text-red-300">{error}</p>}

      {!shown ? (
        <button
          onClick={() => setShown(true)}
          className="mt-4 w-full rounded-lg bg-zinc-100 py-3 text-sm font-medium text-zinc-900 hover:bg-white"
        >
          Show answer
        </button>
      ) : (
        <div className="mt-4 grid grid-cols-4 gap-2">
          {GRADES.map((g) => (
            <button
              key={g.grade}
              disabled={busy}
              onClick={() => grade(g.grade)}
              className={`rounded-lg border py-2.5 text-sm font-medium disabled:opacity-50 ${g.cls}`}
            >
              {g.label}
              <span className="block text-[11px] font-normal opacity-70">{g.hint}</span>
            </button>
          ))}
        </div>
      )}
      <p className="mt-4 text-center text-xs text-zinc-600">Say the answer out loud before you reveal it.</p>
    </div>
  );
}
