"use client";

import Link from "next/link";
import { Bar, ErrorBox, Loading } from "@/components/ui";
import { useApi } from "@/lib/api";

interface ActivityDay {
  date: string;
  count: number;
}

interface Totals {
  attempts: number;
  passed: number;
  reviews: number;
  recall_rate: number | null;
  role_plays: number;
  role_play_avg: number | null;
  missions_done: number;
  journal_entries: number;
}

interface TrackProgress {
  id: string;
  name: string;
  color: string;
  total: number;
  with_lesson: number;
  practiced: number;
  mastered: number;
  tested_out: number;
  mastery: number;
}

interface WeakCard {
  front: string;
  skill_id: string;
  skill_title: string;
  lapses: number;
}

interface Stuck {
  skill_id: string;
  skill_title: string;
  attempts: number;
  passed: boolean;
  hints: number;
}

interface Progress {
  days: number;
  activity: ActivityDay[];
  active_days: number;
  streak: number;
  totals: Totals;
  tracks: TrackProgress[];
  weak_cards: WeakCard[];
  stuck: Stuck[];
}

function Stat({ value, label }: { value: React.ReactNode; label: string }) {
  return (
    <div>
      <div className="text-2xl font-bold text-zinc-50">{value}</div>
      <div className="text-xs text-zinc-500">{label}</div>
    </div>
  );
}

// 0 = no activity, then rising intensity (green) up to violet for the busiest days.
function cellColor(count: number, max: number): string {
  if (count <= 0) return "";
  const ratio = max > 0 ? count / max : 0;
  if (ratio <= 0.25) return "#14532d";
  if (ratio <= 0.5) return "#15803d";
  if (ratio <= 0.75) return "#22c55e";
  return "#a78bfa";
}

function Heatmap({ activity }: { activity: ActivityDay[] }) {
  const max = activity.reduce((m, d) => Math.max(m, d.count), 0);
  // Pad the first column so each row is a fixed weekday (0 = Sunday).
  const lead = activity.length > 0 ? new Date(activity[0].date + "T00:00:00").getDay() : 0;
  const cells: (ActivityDay | null)[] = [...Array(lead).fill(null), ...activity];

  return (
    <div className="overflow-x-auto pb-1">
      <div
        className="grid w-max grid-flow-col gap-1"
        style={{ gridTemplateRows: "repeat(7, minmax(0, 1fr))" }}
      >
        {cells.map((cell, i) => {
          if (!cell) return <div key={`pad-${i}`} className="h-3 w-3" />;
          const bg = cellColor(cell.count, max);
          const nice = new Date(cell.date + "T00:00:00").toLocaleDateString("en-GB", {
            weekday: "short",
            day: "numeric",
            month: "short",
          });
          return (
            <div
              key={cell.date}
              title={`${nice}: ${cell.count} ${cell.count === 1 ? "activity" : "activities"}`}
              className={`h-3 w-3 rounded-sm ${bg ? "" : "bg-zinc-800"}`}
              style={bg ? { background: bg } : undefined}
            />
          );
        })}
      </div>
    </div>
  );
}

export default function ProgressPage() {
  const { data, error } = useApi<Progress>("/progress");
  if (error) return <ErrorBox message={error} />;
  if (!data) return <Loading />;

  const t = data.totals;

  return (
    <div className="mx-auto max-w-5xl pt-8">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-50">Progress</h1>
      <p className="mt-1 text-sm text-zinc-500">
        How your practice is going across the last {data.days} days.
      </p>

      <div className="mt-6 flex flex-wrap gap-x-10 gap-y-5 rounded-xl border border-zinc-800 bg-zinc-900/40 p-5">
        <Stat value={data.streak} label="day streak" />
        <Stat value={`${data.active_days}/${data.days}`} label="active days" />
        <Stat value={`${t.passed}/${t.attempts}`} label="exercises passed" />
        <Stat
          value={t.recall_rate === null ? "—" : `${t.recall_rate}%`}
          label="flashcard recall"
        />
        <Stat
          value={
            t.role_play_avg === null
              ? data.totals.role_plays
              : `${t.role_plays} · ${t.role_play_avg}`
          }
          label={t.role_play_avg === null ? "role-plays" : "role-plays · avg"}
        />
        <Stat value={t.missions_done} label="missions done" />
        <Stat value={t.journal_entries} label="journal entries" />
      </div>

      <section className="mt-8">
        <h2 className="mb-3 text-sm font-medium uppercase tracking-wider text-zinc-500">Activity</h2>
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-5">
          <Heatmap activity={data.activity} />
          <div className="mt-3 flex items-center gap-2 text-xs text-zinc-500">
            <span>Less</span>
            <span className="h-3 w-3 rounded-sm bg-zinc-800" />
            <span className="h-3 w-3 rounded-sm" style={{ background: "#14532d" }} />
            <span className="h-3 w-3 rounded-sm" style={{ background: "#15803d" }} />
            <span className="h-3 w-3 rounded-sm" style={{ background: "#22c55e" }} />
            <span className="h-3 w-3 rounded-sm" style={{ background: "#a78bfa" }} />
            <span>More</span>
          </div>
        </div>
      </section>

      <section className="mt-8">
        <h2 className="mb-3 text-sm font-medium uppercase tracking-wider text-zinc-500">Tracks</h2>
        <div className="space-y-3">
          {data.tracks.map((tr) => (
            <div key={tr.id} className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ background: tr.color }} />
                  <span className="font-medium text-zinc-100">{tr.name}</span>
                </div>
                <span className="text-xs text-zinc-500">{tr.mastery}% mastery</span>
              </div>
              <div className="mt-3">
                <Bar value={tr.mastery} color={tr.color} />
              </div>
              <div className="mt-2 text-xs text-zinc-500">
                {tr.practiced} practised · {tr.mastered} mastered · {tr.tested_out} tested out of{" "}
                {tr.total} ({tr.with_lesson} have lessons)
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-8 grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
          <h3 className="font-semibold text-zinc-50">Cards you keep forgetting</h3>
          {data.weak_cards.length === 0 ? (
            <p className="mt-2 text-sm text-zinc-500">Nothing here yet. Your cards are sticking.</p>
          ) : (
            <ul className="mt-3 space-y-3">
              {data.weak_cards.map((c, i) => (
                <li key={`${c.skill_id}-${i}`} className="text-sm">
                  <div className="text-zinc-200">{c.front}</div>
                  <div className="mt-0.5 text-xs text-zinc-500">
                    {c.skill_title} · {c.lapses}× forgotten
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4">
          <h3 className="font-semibold text-zinc-50">Practice that&apos;s stuck</h3>
          {data.stuck.length === 0 ? (
            <p className="mt-2 text-sm text-zinc-500">Nothing stuck right now. Keep going.</p>
          ) : (
            <ul className="mt-3 space-y-3">
              {data.stuck.map((s, i) => (
                <li key={`${s.skill_id}-${i}`} className="text-sm">
                  <Link href={`/lesson/${s.skill_id}`} className="text-zinc-200 hover:underline">
                    {s.skill_title}
                  </Link>
                  <div className="mt-0.5 text-xs text-zinc-500">
                    {s.attempts} attempt{s.attempts === 1 ? "" : "s"} ·{" "}
                    {s.passed ? "passed" : "not passed"} · {s.hints} hint
                    {s.hints === 1 ? "" : "s"} used
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
