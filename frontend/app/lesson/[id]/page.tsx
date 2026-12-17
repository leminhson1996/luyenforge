"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useRef, useState } from "react";
import CodeExercise from "@/components/CodeExercise";
import LessonBody from "@/components/LessonBody";
import ModelGrid from "@/components/ModelGrid";
import SelectionHelper from "@/components/SelectionHelper";
import Tutor from "@/components/Tutor";
import { Bar, ErrorBox, Loading, StatusBadge } from "@/components/ui";
import { post, useApi, type SkillState } from "@/lib/api";

interface Feedback {
  score: number;
  verdict: string;
  strengths: string[];
  gaps: string[];
  follow_up: string;
}

interface Practice {
  kind: "exercise" | "lab" | "model" | "scenario";
  id: string;
  title: string;
  attempts: number;
  hints_total: number;
  hints_revealed: string[];
  // exercise
  entry_file?: string;
  code?: string;
  // lab
  objective?: string;
  solved?: boolean;
  // model
  intro?: string;
  inputs?: { name: string; label: string; value: number; unit: string }[];
  cells?: { name: string; label: string; unit: string }[];
  formulas?: Record<string, string>;
  // scenario
  channel?: string;
  brief?: string;
  pass_score?: number;
  best_score?: number | null;
}

interface Lesson {
  skill: SkillState & { id: string; track: string; stage: string; track_name: string; color: string };
  title: string;
  minutes: number;
  body: string;
  explain_prompt: string | null;
  explanation: { text: string; score: number | null; created_at: string; feedback: Feedback | null } | null;
  cards: number;
  practice: Practice | null;
}

const btn = "rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-40";

function PracticePanel({ skillId, practice, onResult, codeRef }: {
  skillId: string;
  practice: Practice;
  onResult: (s: SkillState) => void;
  codeRef: React.MutableRefObject<string | undefined>;
}) {
  if (practice.kind === "exercise") {
    return (
      <CodeExercise
        practice={{
          id: practice.id, title: practice.title, entry_file: practice.entry_file!,
          code: practice.code!, hints_total: practice.hints_total, hints_revealed: practice.hints_revealed,
        }}
        onCodeChange={(c) => (codeRef.current = c)}
        onResult={onResult}
      />
    );
  }
  if (practice.kind === "model") {
    return (
      <ModelGrid
        practice={{
          id: practice.id, intro: practice.intro ?? "", inputs: practice.inputs ?? [],
          cells: practice.cells ?? [], formulas: practice.formulas ?? {},
          hints_total: practice.hints_total, hints_revealed: practice.hints_revealed,
        }}
        onResult={onResult}
      />
    );
  }
  if (practice.kind === "lab") {
    return (
      <div className="rounded-xl border border-zinc-800 bg-[#131318] p-5">
        <h3 className="font-semibold text-zinc-50">{practice.title}</h3>
        <p className="mt-2 text-sm text-zinc-400">{practice.objective}</p>
        <p className="mt-3 text-sm text-zinc-500">
          This is a hands-on lab. It runs locally in Docker on an isolated network, with a terminal in your
          browser. Capture the flag, then submit it there.
        </p>
        <Link
          href={`/labs/${skillId}`}
          className={`mt-4 inline-block ${btn} bg-emerald-500 text-emerald-950 hover:bg-emerald-400`}
        >
          {practice.solved ? "Reopen lab" : "Open the lab →"}
        </Link>
      </div>
    );
  }
  // scenario
  return (
    <div className="rounded-xl border border-zinc-800 bg-[#131318] p-5">
      <div className="flex items-center gap-2">
        <h3 className="font-semibold text-zinc-50">{practice.title}</h3>
        <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-[11px] text-zinc-400">{practice.channel}</span>
      </div>
      <p className="mt-2 text-sm text-zinc-400">{practice.brief}</p>
      <p className="mt-3 text-sm text-zinc-500">
        This is a role-play. A counterpart played by Claude has a hidden situation; draw it out, and the debrief
        afterwards scores how much you uncovered.
        {practice.best_score != null && ` Your best so far: ${practice.best_score}/100.`}
      </p>
      <Link
        href={`/simulator/${practice.id}`}
        className={`mt-4 inline-block ${btn} bg-emerald-500 text-emerald-950 hover:bg-emerald-400`}
      >
        Open the simulator →
      </Link>
    </div>
  );
}

function ExplainBack({ skillId, prompt, saved, onGraded }: {
  skillId: string;
  prompt: string;
  saved: Lesson["explanation"];
  onGraded: (s: SkillState) => void;
}) {
  const [text, setText] = useState(saved?.text ?? "");
  const [feedback, setFeedback] = useState<Feedback | null>(saved?.feedback ?? null);
  const [state, setState] = useState<"idle" | "saving" | "done">("idle");
  const [notice, setNotice] = useState<string | null>(null);

  async function submit() {
    if (!text.trim()) return;
    setState("saving");
    setNotice(null);
    try {
      const r = await post<{ graded: boolean; feedback: Feedback | null; ai_error: string | null; skill: SkillState }>(
        `/skills/${skillId}/explain`,
        { text },
      );
      setFeedback(r.feedback);
      onGraded(r.skill);
      setNotice(
        r.graded
          ? null
          : r.ai_error ?? "Saved. Set up the tutor (log in to Claude Code) to get it graded.",
      );
      setState("done");
    } catch (e) {
      setNotice((e as Error).message);
      setState("idle");
    }
  }

  return (
    <section id="explain" className="mt-10 scroll-mt-16 rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
      <h2 className="font-semibold text-zinc-50">Explain it back</h2>
      <p className="mt-1 text-sm text-zinc-400">{prompt}</p>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={7}
        placeholder="Write it in your own words, without looking at the lesson."
        className="mt-3 w-full rounded-md border border-zinc-700 bg-zinc-950 p-3 text-sm text-zinc-100 placeholder:text-zinc-600 focus:border-violet-500 focus:outline-none"
      />
      <div className="mt-2 flex items-center gap-3">
        <button
          onClick={submit}
          disabled={!text.trim() || state === "saving"}
          className={`${btn} bg-zinc-100 text-zinc-900 hover:bg-white`}
        >
          {state === "saving" ? "Grading…" : feedback ? "Re-submit" : "Submit for feedback"}
        </button>
        {notice && <span className="text-xs text-amber-300">{notice}</span>}
      </div>

      {feedback && (
        <div className="mt-4 rounded-lg border border-zinc-800 bg-zinc-950/60 p-4">
          <div className="flex items-center gap-3">
            <div
              className={`text-2xl font-bold ${
                feedback.score >= 80 ? "text-emerald-300" : feedback.score >= 50 ? "text-amber-300" : "text-red-300"
              }`}
            >
              {feedback.score}
            </div>
            <div className="flex-1">
              <Bar value={feedback.score} color="#a78bfa" />
            </div>
          </div>
          <p className="mt-3 text-sm text-zinc-200">{feedback.verdict}</p>
          {feedback.strengths.length > 0 && (
            <div className="mt-3">
              <p className="text-xs font-medium uppercase tracking-wider text-emerald-400">Strengths</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-zinc-300">
                {feedback.strengths.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          )}
          {feedback.gaps.length > 0 && (
            <div className="mt-3">
              <p className="text-xs font-medium uppercase tracking-wider text-amber-400">Gaps to close</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-zinc-300">
                {feedback.gaps.map((g, i) => <li key={i}>{g}</li>)}
              </ul>
            </div>
          )}
          {feedback.follow_up && (
            <p className="mt-3 text-sm text-zinc-400">
              <span className="font-medium text-zinc-300">Test yourself:</span> {feedback.follow_up}
            </p>
          )}
        </div>
      )}
    </section>
  );
}

export default function LessonPage() {
  const { id } = useParams<{ id: string }>();
  const { data: lesson, error } = useApi<Lesson>(`/lessons/${id}`);
  const [skill, setSkill] = useState<SkillState | null>(null);
  const codeRef = useRef<string | undefined>(undefined);

  if (error) return <ErrorBox message={error} />;
  if (!lesson) return <Loading />;

  const state = skill ?? lesson.skill;
  const practice = lesson.practice;
  const splitView = practice?.kind === "exercise" || practice?.kind === "model";

  const lessonColumn = (
    <div className="min-w-0 pb-10">
      <div className="mb-4 flex flex-wrap items-center gap-2 text-sm text-zinc-500">
        <Link href="/skills" className="hover:text-zinc-200">Skill tree</Link>
        <span>/</span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full" style={{ background: lesson.skill.color }} />
          {lesson.skill.track_name}
        </span>
        <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-xs text-zinc-400">{lesson.skill.stage}</span>
        <StatusBadge status={state.status} />
        <span className="ml-auto text-xs">{lesson.minutes} min read · {state.mastery}% mastery</span>
      </div>

      <SelectionHelper key={id} skillId={id}>
        <LessonBody skillId={id} body={lesson.body} />
      </SelectionHelper>

      {!splitView && practice && (
        <section id="practice" className="mt-8 scroll-mt-16">
          <h2 className="mb-3 font-semibold text-zinc-50">Practice</h2>
          <PracticePanel skillId={id} practice={practice} onResult={setSkill} codeRef={codeRef} />
        </section>
      )}

      {lesson.explain_prompt && (
        <ExplainBack skillId={id} prompt={lesson.explain_prompt} saved={lesson.explanation} onGraded={setSkill} />
      )}

      <p className="mt-6 text-xs text-zinc-600">
        Opening this lesson added {lesson.cards} flashcards to your{" "}
        <Link href="/review" className="underline hover:text-zinc-400">review queue</Link>.
      </p>
    </div>
  );

  return (
    <>
      {splitView ? (
        <div className="grid gap-6 pt-6 lg:grid-cols-2">
          {lessonColumn}
          <div id="practice" className="scroll-mt-16 lg:sticky lg:top-[4.5rem] lg:h-[calc(100vh-6rem)]">
            <PracticePanel skillId={id} practice={practice!} onResult={setSkill} codeRef={codeRef} />
          </div>
        </div>
      ) : (
        <div className="mx-auto max-w-3xl pt-6">{lessonColumn}</div>
      )}
      <Tutor skillId={id} getWork={() => codeRef.current} />
    </>
  );
}
