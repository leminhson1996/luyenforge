"use client";

import Link from "next/link";
import { ErrorBox, Loading } from "@/components/ui";
import { useApi } from "@/lib/api";

type Channel = "call" | "email" | "meeting";

interface Scenario {
  id: string;
  title: string;
  channel: Channel;
  brief: string;
  skill_id: string;
  skill_title: string | null;
  pass_score: number;
  max_turns: number;
  attempts: number;
  best_score: number | null;
}

const CHANNEL_LABEL: Record<Channel, string> = {
  call: "Call",
  email: "Email",
  meeting: "Meeting",
};

function ChannelChip({ channel }: { channel: Channel }) {
  return (
    <span className="inline-block whitespace-nowrap rounded-full border border-zinc-700 bg-zinc-800/60 px-2 py-0.5 text-[11px] font-medium text-zinc-300">
      {CHANNEL_LABEL[channel] ?? channel}
    </span>
  );
}

export function NotConfiguredNotice() {
  return (
    <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-100">
      The simulator needs Claude. Install Claude Code, run <code>claude</code> once to log in, then restart
      LuyenForge. You can read the scenarios below, but you can&apos;t start one
      until it&apos;s set up.
    </div>
  );
}

export default function SimulatorPage() {
  const { data, error } = useApi<{ configured: boolean; scenarios: Scenario[] }>("/scenarios");
  if (error) return <ErrorBox message={error} />;
  if (!data) return <Loading />;

  return (
    <div className="mx-auto max-w-3xl pt-8">
      <h1 className="text-3xl font-bold tracking-tight text-zinc-50">Simulator</h1>
      <p className="mt-1 max-w-2xl text-sm text-zinc-400">
        AI role-plays where a counterpart has a hidden situation you have to draw out. A low score shows which
        question you missed.
      </p>

      {!data.configured && (
        <div className="mt-6">
          <NotConfiguredNotice />
        </div>
      )}

      {data.scenarios.length === 0 ? (
        <p className="mt-8 text-sm text-zinc-500">No scenarios yet.</p>
      ) : (
        <div className="mt-6 space-y-3">
          {data.scenarios.map((s) => (
            <Link
              key={s.id}
              href={`/simulator/${s.id}`}
              className="block rounded-xl border border-zinc-800 bg-zinc-900/40 p-5 transition-colors hover:border-zinc-600"
            >
              <div className="flex items-start justify-between gap-3">
                <h2 className="font-medium text-zinc-50">{s.title}</h2>
                <ChannelChip channel={s.channel} />
              </div>
              {s.skill_title && (
                <p className="mt-1 text-xs text-zinc-500">Skill: {s.skill_title}</p>
              )}
              <p className="mt-2 text-sm leading-relaxed text-zinc-400">{s.brief}</p>
              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-zinc-500">
                <span>Pass score: {s.pass_score}</span>
                {s.attempts > 0 && <span>Attempts: {s.attempts}</span>}
                {s.best_score != null && (
                  <span className="text-zinc-400">Best: {s.best_score}</span>
                )}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
