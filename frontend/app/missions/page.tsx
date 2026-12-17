"use client";

import { useState } from "react";
import { ErrorBox, Loading } from "@/components/ui";
import { post, useApi } from "@/lib/api";

type Outcome = "done" | "partly" | "skipped";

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

interface LogEntry {
  mission_id: string;
  title: string;
  week: string;
  outcome: Outcome;
  reflection: string;
  created_at: string;
}

interface MissionsData {
  current: Mission | null;
  log: LogEntry[];
  total: number;
}

const OUTCOMES: { value: Outcome; label: string }[] = [
  { value: "done", label: "Done" },
  { value: "partly", label: "Partly" },
  { value: "skipped", label: "Skipped" },
];

const OUTCOME_CHIP: Record<Outcome, string> = {
  done: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  partly: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  skipped: "bg-zinc-800/60 text-zinc-500 border-zinc-700",
};

const btn =
  "inline-block rounded-md bg-zinc-100 px-3 py-1.5 text-sm font-medium text-zinc-900 hover:bg-white";

function OutcomeChip({ outcome }: { outcome: Outcome }) {
  return (
    <span
      className={`inline-block whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${OUTCOME_CHIP[outcome]}`}
    >
      {outcome}
    </span>
  );
}

function CurrentMission({ mission, onSaved }: { mission: Mission; onSaved: () => void }) {
  const [outcome, setOutcome] = useState<Outcome>((mission.outcome as Outcome) ?? "done");
  const [reflection, setReflection] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    if (!reflection.trim()) return;
    setSaving(true);
    setError(null);
    try {
      await post(`/missions/${mission.id}/log`, { outcome, reflection });
      setReflection("");
      onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="mt-6 rounded-xl border border-violet-500/30 bg-violet-500/10 p-5">
      <p className="text-xs font-medium uppercase tracking-wider text-violet-300/80">
        This week&apos;s mission · {mission.week}
      </p>
      <div className="mt-2 flex items-center gap-2">
        <span className="h-2.5 w-2.5 rounded-full" style={{ background: "#a78bfa" }} />
        <h2 className="text-xl font-semibold text-zinc-50">{mission.title}</h2>
      </div>
      <p className="mt-2 text-sm text-zinc-200">{mission.task}</p>
      <p className="mt-1 text-sm text-zinc-500">{mission.why}</p>

      {mission.logged && mission.outcome && (
        <p className="mt-3 text-xs text-zinc-400">
          Already logged as{" "}
          <OutcomeChip outcome={mission.outcome as Outcome} />. You can update it below.
        </p>
      )}

      <div className="mt-4">
        <div className="flex flex-wrap gap-2">
          {OUTCOMES.map((o) => (
            <button
              key={o.value}
              onClick={() => setOutcome(o.value)}
              className={`rounded-md border px-3 py-1.5 text-sm font-medium ${
                outcome === o.value
                  ? "border-zinc-100 bg-zinc-100 text-zinc-900"
                  : "border-zinc-700 text-zinc-200 hover:bg-zinc-800"
              }`}
            >
              {o.label}
            </button>
          ))}
        </div>
        <textarea
          value={reflection}
          onChange={(e) => setReflection(e.target.value)}
          rows={3}
          placeholder="What happened? What did you learn from doing it for real?"
          className="mt-3 w-full rounded-md border border-zinc-700 bg-zinc-950 p-2 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none"
        />
        <div className="mt-2 flex items-center gap-3">
          <button
            onClick={save}
            disabled={saving || !reflection.trim()}
            className={`${btn} disabled:opacity-40`}
          >
            {saving ? "Saving…" : "Save outcome"}
          </button>
          {error && <span className="text-xs text-red-300">{error}</span>}
        </div>
      </div>
    </section>
  );
}

export default function MissionsPage() {
  const { data, error, reload } = useApi<MissionsData>("/missions");
  if (error) return <ErrorBox message={error} />;
  if (!data) return <Loading />;

  const log = [...data.log].sort((a, b) => b.created_at.localeCompare(a.created_at));

  return (
    <div className="mx-auto max-w-4xl pt-8">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-50">Missions</h1>
      <p className="mt-1 text-sm text-zinc-500">
        Missions are real-world tasks you do outside the app: send real outreach, interview a
        customer, threat-model a system you built. One surfaces each week once you&apos;ve practised
        the skills it needs, and you log how it went.
      </p>

      {data.current ? (
        <CurrentMission mission={data.current} onSaved={reload} />
      ) : (
        <section className="mt-6 rounded-xl border border-zinc-800 bg-zinc-900/40 p-5">
          <p className="text-sm text-zinc-400">
            No mission is active yet. Practise more skills to unlock one: missions open up once
            their required skills have been practised.
          </p>
          <p className="mt-2 text-xs text-zinc-500">{data.total} missions exist in all.</p>
        </section>
      )}

      <section className="mt-8">
        <h2 className="mb-3 text-sm font-medium uppercase tracking-wider text-zinc-500">Log</h2>
        {log.length === 0 ? (
          <p className="text-sm text-zinc-500">
            No missions logged yet. Your first outcome shows up here.
          </p>
        ) : (
          <ul className="space-y-3">
            {log.map((entry, i) => (
              <li
                key={`${entry.mission_id}-${i}`}
                className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium text-zinc-100">{entry.title}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-zinc-500">{entry.week}</span>
                    <OutcomeChip outcome={entry.outcome} />
                  </div>
                </div>
                {entry.reflection && (
                  <p className="mt-2 text-sm text-zinc-400">{entry.reflection}</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
