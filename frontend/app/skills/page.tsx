"use client";

import Link from "next/link";
import { Bar, ErrorBox, Loading, StatusBadge } from "@/components/ui";
import { useApi, type SkillState, type Track } from "@/lib/api";

interface Skill extends SkillState {
  id: string;
  track: string;
  stage: string;
  title: string;
  summary: string;
  prereqs: string[];
  has_lesson: boolean;
}

export default function SkillsPage() {
  const { data, error } = useApi<{ tracks: Track[]; skills: Skill[] }>("/skills");
  if (error) return <ErrorBox message={error} />;
  if (!data) return <Loading />;

  const titles = Object.fromEntries(data.skills.map((s) => [s.id, s.title]));

  return (
    <div className="pt-8">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-50">Skill tree</h1>
      <p className="mt-1 max-w-2xl text-sm text-zinc-400">
        A skill unlocks when you have passed the exercise of every skill it needs, or tested out of it.
        Mastery also needs the flashcards to stick for three weeks.
      </p>

      {data.tracks.map((track) => {
        const skills = data.skills.filter((s) => s.track === track.id);
        return (
          <section key={track.id} className="mt-8">
            <h2 className="flex items-center gap-2 text-lg font-semibold text-zinc-50">
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: track.color }} />
              {track.name}
            </h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {skills.map((s) => {
                const openable = s.has_lesson && s.status !== "locked";
                const dim = s.status === "locked" || s.status === "planned";
                const card = (
                  <div
                    className={`flex h-full flex-col rounded-xl border p-4 transition-colors ${
                      dim ? "border-zinc-800/70 bg-zinc-900/20" : "border-zinc-800 bg-zinc-900/50"
                    } ${openable ? "hover:border-zinc-600" : ""}`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-[11px] text-zinc-400">{s.stage}</span>
                      <StatusBadge status={s.status} />
                    </div>
                    <h3 className={`mt-2 font-medium ${dim ? "text-zinc-400" : "text-zinc-50"}`}>{s.title}</h3>
                    <p className="mt-1 flex-1 text-xs leading-relaxed text-zinc-500">{s.summary}</p>
                    {s.prereqs.length > 0 && (
                      <p className="mt-2 text-[11px] text-zinc-600">
                        Needs: {s.prereqs.map((p) => titles[p] ?? p).join(" · ")}
                      </p>
                    )}
                    {s.has_lesson && (
                      <div className="mt-3 flex items-center gap-2">
                        <div className="flex-1">
                          <Bar value={s.mastery} color={track.color} />
                        </div>
                        <span className="text-[11px] text-zinc-500">{s.mastery}%</span>
                      </div>
                    )}
                  </div>
                );
                return openable ? (
                  <Link key={s.id} href={`/lesson/${s.id}`}>
                    {card}
                  </Link>
                ) : (
                  <div key={s.id}>{card}</div>
                );
              })}
            </div>
          </section>
        );
      })}
    </div>
  );
}
