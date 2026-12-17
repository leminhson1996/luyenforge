"use client";

import { useEffect, useState } from "react";
import Markdown from "@/components/Markdown";
import { api, post } from "@/lib/api";

const KEY = "forge-lesson-lang";

/** Lesson text with an English / Vietnamese switch. Translations are made once, then saved. */
export default function LessonBody({ skillId, body }: { skillId: string; body: string }) {
  const [lang, setLang] = useState<"en" | "vi">("en");
  const [translated, setTranslated] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // reopen in Vietnamese if that was the last choice and this lesson is already translated
  useEffect(() => {
    if (localStorage.getItem(KEY) !== "vi") return;
    let alive = true;
    api<{ body: string | null }>(`/lessons/${skillId}/translation/vi`)
      .then((r) => {
        if (alive && r.body) {
          setTranslated(r.body);
          setLang("vi");
        }
      })
      .catch(() => {}); // English is already on screen
    return () => {
      alive = false;
    };
  }, [skillId]);

  async function choose(next: "en" | "vi") {
    localStorage.setItem(KEY, next);
    setError(null);
    if (next === "en" || translated) {
      setLang(next);
      return;
    }
    setBusy(true);
    try {
      const r = await post<{ body: string }>(`/lessons/${skillId}/translation/vi`);
      setTranslated(r.body);
      setLang("vi");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const tab = (active: boolean) =>
    `rounded px-2.5 py-1 text-xs font-medium disabled:opacity-50 ${
      active ? "bg-zinc-100 text-zinc-900" : "text-zinc-400 hover:bg-zinc-800"
    }`;

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center gap-3 text-xs text-zinc-500">
        <div role="group" aria-label="Lesson language" className="flex gap-1 rounded-md border border-zinc-800 p-0.5">
          <button className={tab(lang === "en")} aria-pressed={lang === "en"} onClick={() => choose("en")}>English</button>
          <button className={tab(lang === "vi")} aria-pressed={lang === "vi"} disabled={busy} onClick={() => choose("vi")}>
            {busy ? "Đang dịch…" : "Tiếng Việt"}
          </button>
        </div>
        <span role="status">
          {busy
            ? "Translating the whole lesson. This can take a minute or two, and is saved for next time."
            : "Select any text to explain, translate or ask about it."}
        </span>
        {error && <span className="text-red-300">{error}</span>}
      </div>
      <div lang={lang}>
        <Markdown>{lang === "vi" && translated ? translated : body}</Markdown>
      </div>
    </>
  );
}
