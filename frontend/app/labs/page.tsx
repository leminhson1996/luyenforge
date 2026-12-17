"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorBox, Loading, StatusBadge } from "@/components/ui";
import { getConfig, useApi, type SkillState } from "@/lib/api";

interface Skill extends SkillState {
  id: string;
  track: string;
  stage: string;
  title: string;
  summary: string;
  prereqs: string[];
  has_lesson: boolean;
  practice_kind: "exercise" | "lab" | "model" | "scenario" | null;
}

export default function LabsPage() {
  const { data, error } = useApi<{ skills: Skill[] }>("/skills");
  const [labsReady, setLabsReady] = useState<boolean | null>(null);

  useEffect(() => {
    getConfig().then((c) => setLabsReady(c.labs));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!data) return <Loading />;

  const labs = data.skills.filter((s) => s.practice_kind === "lab");
  const titles = Object.fromEntries(data.skills.map((s) => [s.id, s.title]));

  return (
    <div className="pt-8 pb-12">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-50">Labs</h1>
      <p className="mt-1 max-w-2xl text-sm text-zinc-400">
        Hands-on labs run locally in Docker on an isolated network with no internet. Break into the target,
        find the flag, and submit it.
      </p>

      {labsReady === false && (
        <div className="mt-5 rounded-lg border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">
          Docker isn&apos;t ready. Start Docker Desktop and run <code className="rounded bg-black/30 px-1">docker/build.sh</code>,
          then reload this page.
        </div>
      )}

      {labs.length === 0 ? (
        <p className="mt-8 text-sm text-zinc-500">No labs yet. Check back soon.</p>
      ) : (
        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {labs.map((s) => {
            const locked = s.status === "locked";
            const card = (
              <div
                className={`flex h-full flex-col rounded-xl border p-4 transition-colors ${
                  locked ? "border-zinc-800/70 bg-zinc-900/20" : "border-zinc-800 bg-zinc-900/50 hover:border-zinc-600"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-[11px] text-zinc-400">{s.stage}</span>
                  <StatusBadge status={s.status} />
                </div>
                <h3 className={`mt-2 font-medium ${locked ? "text-zinc-400" : "text-zinc-50"}`}>{s.title}</h3>
                <p className="mt-1 flex-1 text-xs leading-relaxed text-zinc-500">{s.summary}</p>
                {s.prereqs.length > 0 && (
                  <p className="mt-2 text-[11px] text-zinc-600">
                    Needs: {s.prereqs.map((p) => titles[p] ?? p).join(" · ")}
                    {locked && " — finish these first"}
                  </p>
                )}
              </div>
            );
            return (
              <Link key={s.id} href={`/labs/${s.id}`} className="block">
                {card}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
