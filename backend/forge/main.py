"""LuyenForge API. Run with ./dev.sh (or: uv run uvicorn forge.main:app --port 8710)."""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import date
from typing import Iterator, Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import ai, db, labs, progress
from .content import Content, ContentError, load_content
from .formulas import grade_model
from .runner import MAX_CODE_BYTES, run_exercise, runner_mode
from .scheduler import CardState, schedule

# ---------------------------------------------------------------- local-only guard
#
# LuyenForge runs code and opens shells, and it has no login: it relies on only being
# reachable from this machine's browser. Two checks keep other websites out:
#   Host    must be a local name, which defeats DNS rebinding.
#   Origin  when a browser sends one, must be the LuyenForge UI, which stops any
#           other site from driving the API (or the terminal WebSocket) for you.

def _allowed_hosts() -> set[str]:
    return set(os.environ.get("FORGE_ALLOWED_HOSTS", "127.0.0.1,localhost,testserver").split(","))


def _allowed_origins() -> set[str]:
    default = "http://127.0.0.1:3710,http://localhost:3710"
    return {o.rstrip("/") for o in os.environ.get("FORGE_WEB_ORIGINS", default).split(",")}


def _hostname(value: str) -> str:
    return urlsplit("//" + value).hostname or ""


def _origin_ok(origin: str | None) -> bool:
    return origin is None or origin.rstrip("/") in _allowed_origins()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    # don't leave lab containers running after the app stops
    await asyncio.to_thread(labs.stop_all)


app = FastAPI(title="LuyenForge", version="1.0.0", lifespan=lifespan)


@app.middleware("http")
async def local_only(request: Request, call_next):
    if _hostname(request.headers.get("host", "")) not in _allowed_hosts():
        return JSONResponse({"detail": "LuyenForge only answers on localhost."}, status_code=403)
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        if not _origin_ok(request.headers.get("origin")):
            return JSONResponse({"detail": "Cross-site request refused."}, status_code=403)
        # a JSON content type cannot be sent cross-site without a preflight
        has_body = request.headers.get("content-length", "0") not in ("", "0")
        if has_body and not request.headers.get("content-type", "").startswith("application/json"):
            return JSONResponse({"detail": "Send JSON."}, status_code=415)
    return await call_next(request)


# ---------------------------------------------------------------- dependencies

def get_conn() -> Iterator[sqlite3.Connection]:
    conn = db.connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def get_content() -> Content:
    try:
        return load_content()
    except ContentError as e:
        raise HTTPException(500, f"Curriculum error: {e}") from e


def get_today() -> date:
    return date.today()


class CodeBody(BaseModel):
    code: str = Field(max_length=MAX_CODE_BYTES)


class GradeBody(BaseModel):
    grade: int = Field(ge=0, le=3)


class PlacementBody(BaseModel):
    answers: dict[str, int]


class TextBody(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


class FormulasBody(BaseModel):
    formulas: dict[str, str]


class FlagBody(BaseModel):
    flag: str = Field(min_length=1, max_length=200)


class TutorBody(BaseModel):
    message: str = Field(min_length=1, max_length=8_000)
    work: str | None = Field(default=None, max_length=MAX_CODE_BYTES)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=20_000)


class SelectionBody(BaseModel):
    selection: str = Field(min_length=1, max_length=6_000)
    mode: Literal["explain", "translate", "ask"]
    lang: Literal["en", "vi"] = "en"
    question: str | None = Field(default=None, max_length=4_000)
    history: list[Turn] = Field(default_factory=list, max_length=40)


class MissionBody(BaseModel):
    outcome: str = Field(pattern="^(done|partly|skipped)$")
    reflection: str = Field(min_length=1, max_length=10_000)


def _exercise_or_404(content: Content, exercise_id: str):
    ex = content.exercises.get(exercise_id)
    if not ex:
        raise HTTPException(404, f"No exercise '{exercise_id}'")
    return ex


def _lab_or_404(content: Content, lab_id: str):
    lab = content.labs.get(lab_id)
    if not lab:
        raise HTTPException(404, f"No lab '{lab_id}'")
    return lab


def _hints_used(conn: sqlite3.Connection, practice_id: str) -> int:
    row = conn.execute("SELECT used FROM hint_usage WHERE exercise_id = ?", (practice_id,)).fetchone()
    return row["used"] if row else 0


def _save_draft(conn: sqlite3.Connection, practice_id: str, text: str) -> None:
    conn.execute(
        "INSERT INTO draft (exercise_id, code, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(exercise_id) DO UPDATE SET code = excluded.code, updated_at = excluded.updated_at",
        (practice_id, text, progress.now_iso()),
    )


def _record_attempt(conn, practice_id: str, skill_id: str, passed: bool, got: int, total: int,
                    hints: int, work: str) -> None:
    conn.execute(
        "INSERT INTO attempt (exercise_id, skill_id, passed, tests_passed, tests_total, hints_used, code, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (practice_id, skill_id, int(passed), got, total, hints, work, progress.now_iso()),
    )


# ---------------------------------------------------------------- basics

@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config")
def config():
    port = os.environ.get("FORGE_API_PORT", "8710")
    return {
        "ai": ai.configured(),
        "runner": runner_mode(),
        "labs": labs.image_ready(),
        "ws_base": f"ws://127.0.0.1:{port}",
    }


@app.get("/api/today")
def today(content: Content = Depends(get_content), conn=Depends(get_conn), day: date = Depends(get_today)):
    return progress.today_plan(content, conn, day)


@app.get("/api/progress")
def progress_report(content: Content = Depends(get_content), conn=Depends(get_conn),
                    day: date = Depends(get_today)):
    return progress.analytics(content, conn, day)


@app.get("/api/skills")
def skills(content: Content = Depends(get_content), conn=Depends(get_conn)):
    states = progress.skill_states(content, conn)
    return {
        "tracks": [{"id": tid, **t} for tid, t in content.tracks.items()],
        "skills": [
            {
                "id": s.id, "track": s.track, "stage": s.stage, "title": s.title,
                "summary": s.summary, "prereqs": s.prereqs,
                "has_lesson": s.id in content.lessons,
                "practice_kind": content.lessons[s.id].practice_kind if s.id in content.lessons else None,
                **states[s.id],
            }
            for s in content.skills.values()
        ],
    }


# ---------------------------------------------------------------- lessons

@app.get("/api/lessons/{skill_id}")
def lesson(skill_id: str, content: Content = Depends(get_content), conn=Depends(get_conn),
           day: date = Depends(get_today)):
    les = content.lessons.get(skill_id)
    if not les:
        raise HTTPException(404, f"No lesson for skill '{skill_id}'")
    skill = content.skills[skill_id]

    # opening a lesson starts the skill and puts its flashcards into review
    conn.execute("INSERT OR IGNORE INTO lesson_open (skill_id, opened_at) VALUES (?, ?)",
                 (skill_id, progress.now_iso()))
    for c in les.cards:
        conn.execute(
            "INSERT OR IGNORE INTO card_state (card_id, skill_id, ease, interval_days, reps, lapses, due) "
            "VALUES (?, ?, 2.5, 0, 0, 0, ?)",
            (c.id, skill_id, day.isoformat()),
        )

    pid = les.practice_id
    hints = content.hints_for(pid) if pid else None
    used = min(_hints_used(conn, pid), len(hints)) if hints else 0
    practice: dict | None = None
    if pid:
        attempts = conn.execute("SELECT COUNT(*) FROM attempt WHERE exercise_id = ?", (pid,)).fetchone()[0]
        practice = {
            "kind": les.practice_kind, "id": pid, "attempts": attempts,
            "hints_total": len(hints or []), "hints_revealed": (hints or [])[:used],
        }
        draft = conn.execute("SELECT code FROM draft WHERE exercise_id = ?", (pid,)).fetchone()
        if les.exercise:
            practice.update(title=les.exercise.title, entry_file=les.exercise.entry_file,
                            code=draft["code"] if draft else les.exercise.starter)
        elif les.lab:
            session = conn.execute("SELECT solved_at FROM lab_session WHERE lab_id = ?", (pid,)).fetchone()
            practice.update(title=les.lab.title, objective=les.lab.objective,
                            solved=bool(session and session["solved_at"]))
        elif les.model:
            saved = {}
            if draft:
                try:
                    saved = json.loads(draft["code"])
                except ValueError:
                    saved = {}
            practice.update(
                title=les.model.title, intro=les.model.intro, inputs=les.model.inputs,
                cells=[{"name": c.name, "label": c.label, "unit": c.unit} for c in les.model.cells],
                formulas=saved if isinstance(saved, dict) else {},
            )
        else:
            sc = content.scenarios[pid]
            best = conn.execute(
                "SELECT MAX(score) FROM sim_session WHERE scenario_id = ? AND status = 'graded'", (pid,)
            ).fetchone()[0]
            practice.update(title=sc.title, channel=sc.channel, brief=sc.brief,
                            pass_score=sc.pass_score, best_score=best)

    explanation = conn.execute(
        "SELECT text, score, feedback, created_at FROM explanation WHERE skill_id = ? ORDER BY id DESC LIMIT 1",
        (skill_id,),
    ).fetchone()
    explanation_out = None
    if explanation:
        explanation_out = {
            "text": explanation["text"], "score": explanation["score"], "created_at": explanation["created_at"],
            "feedback": json.loads(explanation["feedback"]) if explanation["feedback"] else None,
        }
    state = progress.skill_states(content, conn)[skill_id]
    return {
        "skill": {"id": skill.id, "track": skill.track, "stage": skill.stage,
                  "track_name": content.tracks[skill.track]["name"],
                  "color": content.tracks[skill.track]["color"], **state},
        "title": les.title,
        "minutes": les.minutes,
        "body": les.body,
        "explain_prompt": les.explain_prompt,
        "explanation": explanation_out,
        "cards": len(les.cards),
        "practice": practice,
    }


def _lesson_or_404(content: Content, skill_id: str):
    les = content.lessons.get(skill_id)
    if not les:
        raise HTTPException(404, f"No lesson for skill '{skill_id}'")
    return les


def _saved_translation(conn, les, lang: str) -> str | None:
    row = conn.execute(
        "SELECT body FROM lesson_translation WHERE skill_id = ? AND lang = ? AND source_hash = ?",
        (les.skill_id, lang, _body_hash(les)),
    ).fetchone()
    return row["body"] if row else None


def _body_hash(les) -> str:
    return hashlib.sha256(les.body.encode("utf-8")).hexdigest()


@app.get("/api/lessons/{skill_id}/translation/{lang}")
def get_translation(skill_id: str, lang: Literal["vi"], content: Content = Depends(get_content),
                    conn=Depends(get_conn)):
    """The saved translation, or null. Never calls Claude."""
    return {"body": _saved_translation(conn, _lesson_or_404(content, skill_id), lang)}


@app.post("/api/lessons/{skill_id}/translation/{lang}")
def make_translation(skill_id: str, lang: Literal["vi"], content: Content = Depends(get_content),
                     conn=Depends(get_conn)):
    les = _lesson_or_404(content, skill_id)
    body = _saved_translation(conn, les, lang)
    if body is None:
        try:
            body = ai.translate_lesson(les, lang)
        except ai.AIError as e:
            raise HTTPException(503, str(e)) from e
        conn.execute(
            "INSERT OR REPLACE INTO lesson_translation (skill_id, lang, source_hash, body, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (skill_id, lang, _body_hash(les), body, progress.now_iso()),
        )
    return {"body": body}


@app.post("/api/lessons/{skill_id}/selection")
def ask_about_selection(skill_id: str, body: SelectionBody, content: Content = Depends(get_content)):
    les = _lesson_or_404(content, skill_id)
    question = (body.question or "").strip()
    if not body.selection.strip() or (body.mode == "ask" and not question):
        raise HTTPException(422, "Select some text and write a question first.")
    try:
        reply = ai.explain_selection(les, body.selection.strip(), body.mode, body.lang, question,
                                     [t.model_dump() for t in body.history])
    except ai.AIError as e:
        raise HTTPException(503, str(e)) from e
    return {"reply": reply}


@app.post("/api/practice/{practice_id}/hint")
def next_hint(practice_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    hints = content.hints_for(practice_id)
    if hints is None:
        raise HTTPException(404, f"No practice '{practice_id}'")
    used = _hints_used(conn, practice_id)
    if used >= len(hints):
        raise HTTPException(409, "No more hints here")
    used += 1
    conn.execute(
        "INSERT INTO hint_usage (exercise_id, used) VALUES (?, ?) "
        "ON CONFLICT(exercise_id) DO UPDATE SET used = excluded.used",
        (practice_id, used),
    )
    return {"hints_revealed": hints[:used], "hints_total": len(hints),
            "score_if_passed_now": progress.exercise_score(used)}


# ---------------------------------------------------------------- code exercises

@app.put("/api/exercises/{exercise_id}/draft")
def save_draft(exercise_id: str, body: CodeBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    _exercise_or_404(content, exercise_id)
    _save_draft(conn, exercise_id, body.code)
    return {"saved": True}


@app.post("/api/exercises/{exercise_id}/reset")
def reset_exercise(exercise_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    ex = _exercise_or_404(content, exercise_id)
    conn.execute("DELETE FROM draft WHERE exercise_id = ?", (exercise_id,))
    return {"code": ex.starter}


@app.post("/api/exercises/{exercise_id}/run")
def run(exercise_id: str, body: CodeBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    ex = _exercise_or_404(content, exercise_id)
    result = run_exercise(ex, body.code)
    used = min(_hints_used(conn, exercise_id), len(ex.hints))
    _save_draft(conn, exercise_id, body.code)
    _record_attempt(conn, exercise_id, ex.skill_id, result.passed, result.tests_passed, result.tests_total,
                    used, body.code)
    return {
        **result.to_dict(),
        "hints_used": used,
        "score": progress.exercise_score(used) if result.passed else 0,
        "skill": progress.skill_states(content, conn)[ex.skill_id],
    }


# ---------------------------------------------------------------- model exercises

@app.post("/api/models/{model_id}/check")
def check_model(model_id: str, body: FormulasBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    model = content.models.get(model_id)
    if not model:
        raise HTTPException(404, f"No model '{model_id}'")
    formulas = {k: v[:400] for k, v in body.formulas.items() if k in {c.name for c in model.cells}}
    result = grade_model(model, formulas)
    used = min(_hints_used(conn, model_id), len(model.hints))
    work = json.dumps(formulas)
    _save_draft(conn, model_id, work)
    _record_attempt(conn, model_id, model.skill_id, result["passed"], result["correct"], result["total"], used, work)
    return {
        **result,
        "hints_used": used,
        "score": progress.exercise_score(used) if result["passed"] else 0,
        "skill": progress.skill_states(content, conn)[model.skill_id],
    }


# ---------------------------------------------------------------- labs

def _lab_status(lab, conn) -> dict:
    session = conn.execute("SELECT started_at, solved_at FROM lab_session WHERE lab_id = ?", (lab.id,)).fetchone()
    services = labs.running_services(lab) if session else []
    return {
        "id": lab.id,
        "running": lab.shell_service in services,
        "services": services,
        "started_at": session["started_at"] if session else None,
        "solved": bool(session and session["solved_at"]),
    }


@app.get("/api/labs/{lab_id}")
def lab_status(lab_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    return _lab_status(_lab_or_404(content, lab_id), conn)


@app.post("/api/labs/{lab_id}/start")
def lab_start(lab_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    lab = _lab_or_404(content, lab_id)
    flag = labs.new_flag()
    try:
        labs.start(lab, flag)
    except labs.LabError as e:
        raise HTTPException(503, str(e)) from e
    conn.execute(
        "INSERT INTO lab_session (lab_id, flag, started_at, solved_at) VALUES (?, ?, ?, NULL) "
        "ON CONFLICT(lab_id) DO UPDATE SET flag = excluded.flag, started_at = excluded.started_at, solved_at = NULL",
        (lab_id, flag, progress.now_iso()),
    )
    return _lab_status(lab, conn)


@app.post("/api/labs/{lab_id}/stop")
def lab_stop(lab_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    lab = _lab_or_404(content, lab_id)
    try:
        labs.stop(lab)
    except labs.LabError as e:
        raise HTTPException(503, str(e)) from e
    return _lab_status(lab, conn)


@app.post("/api/labs/{lab_id}/flag")
def lab_flag(lab_id: str, body: FlagBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    lab = _lab_or_404(content, lab_id)
    session = conn.execute("SELECT flag, solved_at FROM lab_session WHERE lab_id = ?", (lab_id,)).fetchone()
    if not session:
        raise HTTPException(409, "Start the lab first")
    correct = labs.flags_match(body.flag, session["flag"])
    used = min(_hints_used(conn, lab_id), len(lab.hints))
    if correct and not session["solved_at"]:
        conn.execute("UPDATE lab_session SET solved_at = ? WHERE lab_id = ?", (progress.now_iso(), lab_id))
    if correct or not session["solved_at"]:
        _record_attempt(conn, lab_id, lab.skill_id, correct, int(correct), 1, used, "")
    return {
        "correct": correct,
        "hints_used": used,
        "score": progress.exercise_score(used) if correct else 0,
        "skill": progress.skill_states(content, conn)[lab.skill_id],
    }


@app.websocket("/ws/labs/{lab_id}/terminal")
async def lab_terminal(ws: WebSocket, lab_id: str):
    # browsers do not apply the same-origin policy to WebSockets: check it here
    origin = ws.headers.get("origin")
    if origin is None or not _origin_ok(origin) or _hostname(ws.headers.get("host", "")) not in _allowed_hosts():
        await ws.close(code=4403)
        return
    try:
        lab = load_content().labs.get(lab_id)
    except ContentError:
        lab = None
    if not lab or lab.shell_service not in await asyncio.to_thread(labs.running_services, lab):
        await ws.accept()
        await ws.close(code=4404, reason="lab is not running")
        return

    await ws.accept()
    term = labs.Terminal(lab)

    async def pump_output():
        while True:
            data = await term.read()
            if not data:
                break
            await ws.send_bytes(data)
        await ws.close(code=1000)

    output = asyncio.create_task(pump_output())
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            if msg.get("type") == "input" and isinstance(msg.get("data"), str):
                term.write(msg["data"].encode("utf-8")[:65536])
            elif msg.get("type") == "resize":
                term.resize(int(msg.get("rows", 24)), int(msg.get("cols", 80)))
    except (WebSocketDisconnect, RuntimeError, ValueError, TypeError):
        pass
    finally:
        output.cancel()
        term.close()


# ---------------------------------------------------------------- review

@app.get("/api/review/due")
def review_due(content: Content = Depends(get_content), conn=Depends(get_conn), day: date = Depends(get_today)):
    cards = content.cards
    rows = conn.execute(
        "SELECT card_id, reps, stability FROM card_state WHERE due <= ? ORDER BY due, card_id",
        (day.isoformat(),),
    ).fetchall()
    due = []
    for r in rows:
        c = cards.get(r["card_id"])
        if not c:
            continue
        skill = content.skills[c.skill_id]
        due.append({
            "id": c.id, "front": c.front, "back": c.back,
            "skill_id": c.skill_id, "skill_title": skill.title,
            "track": skill.track, "color": content.tracks[skill.track]["color"],
            "is_new": r["reps"] == 0 and r["stability"] == 0,
        })
    total = conn.execute("SELECT COUNT(*) FROM card_state").fetchone()[0]
    return {"due": due, "total_cards": total}


@app.post("/api/review/{card_id}")
def review_card(card_id: str, body: GradeBody, content: Content = Depends(get_content),
                conn=Depends(get_conn), day: date = Depends(get_today)):
    if card_id not in content.cards:
        raise HTTPException(404, f"No card '{card_id}'")
    row = conn.execute("SELECT * FROM card_state WHERE card_id = ?", (card_id,)).fetchone()
    if not row:
        raise HTTPException(409, "Open the card's lesson before reviewing it")
    new = schedule(
        CardState(
            row["stability"], row["difficulty"], row["reps"], row["lapses"], date.fromisoformat(row["due"]),
            date.fromisoformat(row["last_review"]) if row["last_review"] else None,
        ),
        body.grade, day,
    )
    conn.execute(
        "UPDATE card_state SET stability = ?, difficulty = ?, interval_days = ?, reps = ?, lapses = ?, due = ?, "
        "last_review = ? WHERE card_id = ?",
        (new.stability, new.difficulty, new.stability, new.reps, new.lapses, new.due.isoformat(),
         new.last_review.isoformat(), card_id),
    )
    conn.execute("INSERT INTO review (card_id, grade, reviewed_at) VALUES (?, ?, ?)",
                 (card_id, body.grade, progress.now_iso()))
    return {"due": new.due.isoformat(), "interval_days": (new.due - day).days, "again_today": new.due <= day}


# ---------------------------------------------------------------- placement

@app.get("/api/placement")
def placement(content: Content = Depends(get_content), conn=Depends(get_conn)):
    last = conn.execute(
        "SELECT correct, total, created_at FROM placement_result ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return {
        "questions": [
            {
                "id": q.id, "skill_id": q.skill_id, "skill_title": content.skills[q.skill_id].title,
                "track": content.skills[q.skill_id].track,
                "color": content.tracks[content.skills[q.skill_id].track]["color"],
                "question": q.question, "options": q.options,
            }
            for q in content.questions
        ],
        "last_result": dict(last) if last else None,
    }


@app.post("/api/placement")
def submit_placement(body: PlacementBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    if not content.questions:
        raise HTTPException(404, "No placement test defined")
    results, by_skill = [], {}
    for q in content.questions:
        chosen = body.answers.get(q.id)
        correct = chosen == q.answer
        results.append({"id": q.id, "chosen": chosen, "correct": correct,
                        "answer": q.answer, "explanation": q.explanation})
        by_skill.setdefault(q.skill_id, []).append(correct)

    now = progress.now_iso()
    skills_out = []
    for skill_id, marks in by_skill.items():
        passed = all(marks)
        # a retake replaces the earlier verdict for the skills it covers
        conn.execute("DELETE FROM tested_out WHERE skill_id = ?", (skill_id,))
        if passed:
            conn.execute("INSERT INTO tested_out (skill_id, created_at) VALUES (?, ?)", (skill_id, now))
        skills_out.append({
            "skill_id": skill_id, "title": content.skills[skill_id].title,
            "track": content.skills[skill_id].track,
            "correct": sum(marks), "total": len(marks), "tested_out": passed,
        })

    n_correct = sum(r["correct"] for r in results)
    conn.execute(
        "INSERT INTO placement_result (correct, total, answers, created_at) VALUES (?, ?, ?, ?)",
        (n_correct, len(results), json.dumps(body.answers), now),
    )
    return {"correct": n_correct, "total": len(results), "results": results, "skills": skills_out}


# ---------------------------------------------------------------- explain it back + tutor

@app.post("/api/skills/{skill_id}/explain")
def explain(skill_id: str, body: TextBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    les = content.lessons.get(skill_id)
    if not les:
        raise HTTPException(404, f"No lesson for skill '{skill_id}'")
    text = body.text.strip()
    feedback, ai_error = None, None
    if les.explain_prompt and ai.configured():
        try:
            feedback = ai.grade_explanation(les, text)
        except ai.AIError as e:
            ai_error = str(e)
    conn.execute(
        "INSERT INTO explanation (skill_id, text, created_at, score, feedback) VALUES (?, ?, ?, ?, ?)",
        (skill_id, text, progress.now_iso(), feedback["score"] if feedback else None,
         json.dumps(feedback) if feedback else None),
    )
    return {
        "saved": True, "graded": feedback is not None, "feedback": feedback, "ai_error": ai_error,
        "skill": progress.skill_states(content, conn)[skill_id],
    }


@app.get("/api/tutor/{skill_id}")
def tutor_history(skill_id: str, conn=Depends(get_conn)):
    rows = conn.execute(
        "SELECT role, text FROM tutor_message WHERE skill_id = ? ORDER BY id", (skill_id,)
    ).fetchall()
    return {"configured": ai.configured(), "messages": [dict(r) for r in rows]}


@app.post("/api/tutor/{skill_id}")
def tutor_say(skill_id: str, body: TutorBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    les = content.lessons.get(skill_id)
    if not les:
        raise HTTPException(404, f"No lesson for skill '{skill_id}'")
    history = [dict(r) for r in conn.execute(
        "SELECT role, text FROM tutor_message WHERE skill_id = ? ORDER BY id", (skill_id,)
    )]
    try:
        reply = ai.tutor_reply(les, history, body.message.strip(), body.work)
    except ai.AIError as e:
        raise HTTPException(503, str(e)) from e
    now = progress.now_iso()
    conn.execute("INSERT INTO tutor_message (skill_id, role, text, created_at) VALUES (?, 'user', ?, ?)",
                 (skill_id, body.message.strip(), now))
    conn.execute("INSERT INTO tutor_message (skill_id, role, text, created_at) VALUES (?, 'assistant', ?, ?)",
                 (skill_id, reply, now))
    return {"reply": reply}


@app.delete("/api/tutor/{skill_id}")
def tutor_clear(skill_id: str, conn=Depends(get_conn)):
    conn.execute("DELETE FROM tutor_message WHERE skill_id = ?", (skill_id,))
    return {"cleared": True}


# ---------------------------------------------------------------- role-play simulator

def _session_out(row, scenario) -> dict:
    return {
        "id": row["id"], "scenario_id": row["scenario_id"], "status": row["status"],
        "transcript": json.loads(row["transcript"]), "score": row["score"],
        "debrief": json.loads(row["debrief"]) if row["debrief"] else None,
        "max_turns": scenario.max_turns, "pass_score": scenario.pass_score,
        "passed": row["score"] is not None and row["score"] >= scenario.pass_score,
    }


def _session_or_404(conn, content: Content, session_id: int):
    row = conn.execute("SELECT * FROM sim_session WHERE id = ?", (session_id,)).fetchone()
    if not row or row["scenario_id"] not in content.scenarios:
        raise HTTPException(404, "No such role-play session")
    return row, content.scenarios[row["scenario_id"]]


@app.get("/api/scenarios")
def scenarios(content: Content = Depends(get_content), conn=Depends(get_conn)):
    stats = {r["scenario_id"]: r for r in conn.execute(
        "SELECT scenario_id, COUNT(*) AS n, MAX(score) AS best FROM sim_session WHERE status = 'graded' "
        "GROUP BY scenario_id"
    )}
    return {
        "configured": ai.configured(),
        "scenarios": [
            {
                "id": s.id, "title": s.title, "channel": s.channel, "brief": s.brief,
                "skill_id": s.skill_id,
                "skill_title": content.skills[s.skill_id].title if s.skill_id else None,
                "pass_score": s.pass_score, "max_turns": s.max_turns,
                "attempts": stats[s.id]["n"] if s.id in stats else 0,
                "best_score": stats[s.id]["best"] if s.id in stats else None,
            }
            for s in content.scenarios.values()
        ],
    }


@app.get("/api/scenarios/{scenario_id}")
def scenario(scenario_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    sc = content.scenarios.get(scenario_id)
    if not sc:
        raise HTTPException(404, f"No scenario '{scenario_id}'")
    open_row = conn.execute(
        "SELECT * FROM sim_session WHERE scenario_id = ? AND status = 'open' ORDER BY id DESC LIMIT 1",
        (scenario_id,),
    ).fetchone()
    past = conn.execute(
        "SELECT id, score, ended_at FROM sim_session WHERE scenario_id = ? AND status = 'graded' ORDER BY id DESC LIMIT 10",
        (scenario_id,),
    ).fetchall()
    return {
        "configured": ai.configured(),
        "scenario": {"id": sc.id, "title": sc.title, "channel": sc.channel, "brief": sc.brief,
                     "pass_score": sc.pass_score, "max_turns": sc.max_turns,
                     "rubric": [r["criterion"] for r in sc.rubric]},
        "session": _session_out(open_row, sc) if open_row else None,
        "past": [dict(r) for r in past],
    }


@app.post("/api/scenarios/{scenario_id}/start")
def scenario_start(scenario_id: str, content: Content = Depends(get_content), conn=Depends(get_conn)):
    sc = content.scenarios.get(scenario_id)
    if not sc:
        raise HTTPException(404, f"No scenario '{scenario_id}'")
    # an unfinished attempt is abandoned, not graded
    conn.execute("DELETE FROM sim_session WHERE scenario_id = ? AND status = 'open'", (scenario_id,))
    transcript = [{"role": "them", "text": sc.opening}] if sc.opening else []
    cur = conn.execute(
        "INSERT INTO sim_session (scenario_id, transcript, status, created_at) VALUES (?, ?, 'open', ?)",
        (scenario_id, json.dumps(transcript), progress.now_iso()),
    )
    row = conn.execute("SELECT * FROM sim_session WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _session_out(row, sc)


@app.get("/api/sim/{session_id}")
def sim_get(session_id: int, content: Content = Depends(get_content), conn=Depends(get_conn)):
    row, sc = _session_or_404(conn, content, session_id)
    return _session_out(row, sc)


@app.post("/api/sim/{session_id}/say")
def sim_say(session_id: int, body: TextBody, content: Content = Depends(get_content), conn=Depends(get_conn)):
    row, sc = _session_or_404(conn, content, session_id)
    if row["status"] != "open":
        raise HTTPException(409, "This role-play has ended")
    transcript = json.loads(row["transcript"])
    if sum(1 for t in transcript if t["role"] == "you") >= sc.max_turns:
        raise HTTPException(409, "You have used every turn. End the conversation to get your debrief.")
    transcript.append({"role": "you", "text": body.text.strip()[:6000]})
    try:
        reply = ai.scenario_reply(sc, transcript)
    except ai.AIError as e:
        raise HTTPException(503, str(e)) from e
    transcript.append({"role": "them", "text": reply})
    conn.execute("UPDATE sim_session SET transcript = ? WHERE id = ?", (json.dumps(transcript), session_id))
    turns = sum(1 for t in transcript if t["role"] == "you")
    return {"reply": reply, "turns_used": turns, "turns_left": sc.max_turns - turns}


@app.post("/api/sim/{session_id}/end")
def sim_end(session_id: int, content: Content = Depends(get_content), conn=Depends(get_conn)):
    row, sc = _session_or_404(conn, content, session_id)
    if row["status"] != "open":
        return _session_out(row, sc)
    transcript = json.loads(row["transcript"])
    if not any(t["role"] == "you" for t in transcript):
        raise HTTPException(409, "Say something first: there is nothing to debrief yet.")
    try:
        debrief = ai.scenario_debrief(sc, transcript)
    except ai.AIError as e:
        raise HTTPException(503, str(e)) from e
    conn.execute(
        "UPDATE sim_session SET status = 'graded', score = ?, debrief = ?, ended_at = ? WHERE id = ?",
        (debrief["score"], json.dumps(debrief), progress.now_iso(), session_id),
    )
    if sc.skill_id:
        _record_attempt(conn, sc.id, sc.skill_id, debrief["score"] >= sc.pass_score, debrief["score"], 100, 0,
                        row["transcript"])
    row = conn.execute("SELECT * FROM sim_session WHERE id = ?", (session_id,)).fetchone()
    return _session_out(row, sc)


# ---------------------------------------------------------------- missions + journal

@app.get("/api/missions")
def missions(content: Content = Depends(get_content), conn=Depends(get_conn), day: date = Depends(get_today)):
    states = progress.skill_states(content, conn)
    by_id = {m.id: m for m in content.missions}
    log = conn.execute(
        "SELECT mission_id, week, outcome, reflection, created_at FROM mission_log ORDER BY id DESC LIMIT 50"
    ).fetchall()
    return {
        "current": progress.mission_of_the_week(content, conn, states, day),
        "log": [{**dict(r), "title": by_id[r["mission_id"]].title if r["mission_id"] in by_id else r["mission_id"]}
                for r in log],
        "total": len(content.missions),
    }


@app.post("/api/missions/{mission_id}/log")
def mission_log(mission_id: str, body: MissionBody, content: Content = Depends(get_content),
                conn=Depends(get_conn), day: date = Depends(get_today)):
    if mission_id not in {m.id for m in content.missions}:
        raise HTTPException(404, f"No mission '{mission_id}'")
    conn.execute(
        "INSERT INTO mission_log (mission_id, week, outcome, reflection, created_at) VALUES (?, ?, ?, ?, ?)",
        (mission_id, progress.iso_week(day), body.outcome, body.reflection.strip(), progress.now_iso()),
    )
    return {"saved": True}


@app.get("/api/journal")
def journal(conn=Depends(get_conn)):
    rows = conn.execute("SELECT id, day, text, created_at FROM journal ORDER BY id DESC LIMIT 60").fetchall()
    return {"entries": [dict(r) for r in rows]}


@app.post("/api/journal")
def add_journal(body: TextBody, conn=Depends(get_conn), day: date = Depends(get_today)):
    conn.execute("INSERT INTO journal (day, text, created_at) VALUES (?, ?, ?)",
                 (day.isoformat(), body.text.strip(), progress.now_iso()))
    return {"saved": True}
