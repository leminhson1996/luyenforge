"use client";

import Link from "next/link";
import { useState } from "react";
import { Bar, ErrorBox, Loading, StatusBadge } from "@/components/ui";
import { post, useApi, type Status } from "@/lib/api";

interface Block {
  kind: "review" | "learn" | "practice" | "explain" | "log" | "mission";
  minutes: number;
  done: boolean;
  due?: number;
  reviewed_today?: number;
  lesson_minutes?: number | null;
  practice_kind?: string | null;
  exercise_title?: string | null;
  prompt?: string | null;
  title?: string;
  task?: string;
}

interface Mission {
  id: string;
  track: string;
  title: string;
  task: string;
  why: string;
  week: string;
  logged: boolean;
  outcome: string | null;
}

interface Plan {
  date: string;
  weekday: string;
  track_of_day: { id: string; name: string; color: string } | null;
  minutes_budget: number;
  placement_taken: boolean;
  streak: number;
  focus: {
    id: string;
    title: string;
    track: string;
    stage: string;
    summary: string;
    status: Status;
    mastery: number;
  } | null;
  off_track: boolean;
  blocks: Block[];
  tracks: { id: string; name: string; color: string; total: number; done: number; mastery: number }[];
  mission: Mission | null;
}

const BLOCK_TITLE: Record<Block["kind"], string> = {
  review: "Review",
  learn: "Learn",
  practice: "Practice",
  explain: "Explain it back",
  log: "Log",
  mission: "This week's mission",
};

const PRACTICE_VERB: Record<string, string> = {
  exercise: "Start exercise",
  lab: "Open lab",
  model: "Build the model",
  scenario: "Open simulator",
};

function Step({
  n,
  block,
  children,
  action,
}: {
  n: number;
  block: Block;
  children: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <li className="flex gap-4 rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border text-sm font-semibold ${
          block.done
            ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
            : "border-zinc-700 text-zinc-400"
        }`}
      >
        {block.done ? "✓" : n}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-baseline gap-x-3">
          <h3 className="font-semibold text-zinc-50">{BLOCK_TITLE[block.kind]}</h3>
          <span className="text-xs text-zinc-500">{block.minutes} min</span>
        </div>
        <div className="mt-1 text-sm text-zinc-400">{children}</div>
      </div>
      {action && <div className="shrink-0 self-center">{action}</div>}
    </li>
  );
}

const btn =
  "inline-block rounded-md bg-zinc-100 px-3 py-1.5 text-sm font-medium text-zinc-900 hover:bg-white";
const btnGhost =
  "inline-block rounded-md border border-zinc-700 px-3 py-1.5 text-sm text-zinc-200 hover:bg-zinc-800";

export default function TodayPage() {
  const { data: plan, error, reload } = useApi<Plan>("/today");
  const [log, setLog] = useState("");
  const [saving, setSaving] = useState(false);
  const [logError, setLogError] = useState<string | null>(null);

  if (error) return <ErrorBox message={error} />;
  if (!plan) return <Loading />;

  const byKind = Object.fromEntries(plan.blocks.map((b) => [b.kind, b])) as Record<Block["kind"], Block>;
  const focus = plan.focus;
  const lessonHref = focus ? `/lesson/${focus.id}` : "/skills";
  const doneCount = plan.blocks.filter((b) => b.done).length;
  const niceDate = new Date(plan.date + "T00:00:00").toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
  });

  async function saveLog() {
    if (!log.trim()) return;
    setSaving(true);
    setLogError(null);
    try {
      await post("/journal", { text: log });
      setLog("");
      reload();
    } catch (e) {
      setLogError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl pt-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm text-zinc-500">
            {plan.weekday}, {niceDate}
          </p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight text-zinc-50">
            {plan.track_of_day ? (
              <>
                <span style={{ color: plan.track_of_day.color }}>{plan.track_of_day.name}</span> day
              </>
            ) : (
              "Catch-up & capstone day"
            )}
          </h1>
        </div>
        <div className="flex gap-6 text-right">
          <div>
            <div className="text-2xl font-bold text-zinc-50">{plan.streak}</div>
            <div className="text-xs text-zinc-500">day streak</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-zinc-50">
              {doneCount}/{plan.blocks.length}
            </div>
            <div className="text-xs text-zinc-500">steps done</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-zinc-50">{plan.minutes_budget}</div>
            <div className="text-xs text-zinc-500">minutes today</div>
          </div>
        </div>
      </div>

      {!plan.placement_taken && (
        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-violet-500/30 bg-violet-500/10 p-4">
          <div className="text-sm text-violet-100">
            <strong className="text-white">Start with the placement test.</strong> 15 questions, about 15
            minutes. Skills you already know are marked as tested out so the plan skips them.
          </div>
          <Link href="/placement" className={btn}>
            Take placement test
          </Link>
        </div>
      )}

      <section className="mt-6 rounded-xl border border-zinc-800 bg-zinc-900/60 p-5">
        <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">Today&apos;s focus</p>
        {focus ? (
          <>
            <div className="mt-2 flex flex-wrap items-center gap-3">
              <h2 className="text-xl font-semibold text-zinc-50">{focus.title}</h2>
              <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-xs text-zinc-400">{focus.stage}</span>
              <StatusBadge status={focus.status} />
            </div>
            <p className="mt-1 text-sm text-zinc-400">{focus.summary}</p>
            {plan.off_track && plan.track_of_day && (
              <p className="mt-2 text-xs text-amber-300/90">
                No open {plan.track_of_day.name} lesson right now, so today continues another track.
              </p>
            )}
            <div className="mt-4 flex items-center gap-3">
              <div className="flex-1">
                <Bar value={focus.mastery} color="#a78bfa" />
              </div>
              <span className="w-24 text-right text-xs text-zinc-500">{focus.mastery}% mastery</span>
            </div>
          </>
        ) : (
          <p className="mt-2 text-sm text-zinc-400">
            You&apos;ve practised every lesson that exists so far. Keep your reviews going, and new lessons
            arrive with the next phase.
          </p>
        )}
      </section>

      <ol className="mt-4 space-y-3">
        <Step
          n={1}
          block={byKind.review}
          action={
            (byKind.review.due ?? 0) > 0 ? (
              <Link href="/review" className={btn}>
                Review {byKind.review.due}
              </Link>
            ) : undefined
          }
        >
          {(byKind.review.due ?? 0) > 0
            ? `${byKind.review.due} flashcard${byKind.review.due === 1 ? "" : "s"} due across all tracks.`
            : (byKind.review.reviewed_today ?? 0) > 0
              ? "All caught up for today."
              : "No cards due. Cards appear after you open your first lesson."}
        </Step>

        <Step
          n={2}
          block={byKind.learn}
          action={
            focus ? (
              <Link href={lessonHref} className={byKind.learn.done ? btnGhost : btn}>
                {byKind.learn.done ? "Reopen lesson" : "Open lesson"}
              </Link>
            ) : undefined
          }
        >
          {focus ? `Read "${focus.title}" (about ${byKind.learn.lesson_minutes} min).` : "Nothing new to read."}
        </Step>

        <Step
          n={3}
          block={byKind.practice}
          action={
            focus && byKind.practice.exercise_title ? (
              <Link href={`${lessonHref}#practice`} className={byKind.practice.done ? btnGhost : btn}>
                {byKind.practice.done ? "Done" : PRACTICE_VERB[byKind.practice.practice_kind ?? "exercise"] ?? "Practice"}
              </Link>
            ) : undefined
          }
        >
          {byKind.practice.exercise_title
            ? byKind.practice.practice_kind === "scenario"
              ? `${byKind.practice.exercise_title}. A role-play, scored by the debrief.`
              : byKind.practice.practice_kind === "lab"
                ? `${byKind.practice.exercise_title}. A hands-on lab; capture the flag.`
                : `${byKind.practice.exercise_title}. Graded automatically; each hint costs 15 points.`
            : "No practice today."}
        </Step>

        <Step
          n={4}
          block={byKind.explain}
          action={
            focus && byKind.explain.prompt ? (
              <Link href={`${lessonHref}#explain`} className={btnGhost}>
                {byKind.explain.done ? "Edit" : "Write"}
              </Link>
            ) : undefined
          }
        >
          {byKind.explain.prompt ?? "Nothing to explain today."}
        </Step>

        <Step n={5} block={byKind.log}>
          <p>What did you learn, and what is still unclear? Two or three lines.</p>
          <textarea
            value={log}
            onChange={(e) => setLog(e.target.value)}
            rows={3}
            placeholder={byKind.log.done ? "Logged today. Add another note if you like." : "Today I…"}
            className="mt-2 w-full rounded-md border border-zinc-700 bg-zinc-950 p-2 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none"
          />
          <div className="mt-2 flex items-center gap-3">
            <button onClick={saveLog} disabled={saving || !log.trim()} className={`${btn} disabled:opacity-40`}>
              {saving ? "Saving…" : "Save log"}
            </button>
            {logError && <span className="text-xs text-red-300">{logError}</span>}
          </div>
        </Step>

        {byKind.mission && (
          <Step
            n={6}
            block={byKind.mission}
            action={
              <Link href="/missions" className={byKind.mission.done ? btnGhost : btn}>
                {byKind.mission.done ? "Logged" : "Open mission"}
              </Link>
            }
          >
            <p className="font-medium text-zinc-200">{byKind.mission.title}</p>
            <p className="mt-1">{byKind.mission.task}</p>
          </Step>
        )}
      </ol>

      <section className="mt-8">
        <div className="mb-3 flex items-baseline justify-between">
          <h2 className="text-sm font-medium uppercase tracking-wider text-zinc-500">Tracks</h2>
          <Link href="/skills" className="text-sm text-violet-300 hover:underline">
            Open skill tree →
          </Link>
        </div>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          {plan.tracks.map((t) => (
            <div key={t.id} className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
              <div className="text-sm font-medium text-zinc-100">{t.name}</div>
              <div className="mt-1 text-xs text-zinc-500">
                {t.done} of {t.total} skills
              </div>
              <div className="mt-3">
                <Bar value={t.mastery} color={t.color} />
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
