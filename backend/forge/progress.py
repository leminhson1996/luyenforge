"""Mastery model and the daily planner.

Mastery is evidence-based:
  practice   best passing attempt: 100 minus 15 per hint used (floor 40) for exercises,
             labs and models; the debrief score for role-plays
  recall     how well the skill's flashcards are retained (FSRS stability vs. 21 days)
  explain    the best AI-graded "explain it back" score, once one exists
Weights are 60/40 practice/recall, or 50/30/20 with a graded explanation.

Statuses: tested_out · mastered (>= 80) · practiced (exercise passed) ·
          in_progress · available · locked (prereqs unmet) · planned (no lesson yet)
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from .content import Content
from .scheduler import MATURE_DAYS

MASTERED_AT = 80
HINT_PENALTY = 15
MIN_PASS_SCORE = 40

# Monday=0 … Sunday=6. Sunday is catch-up / capstone day.
WEEKDAY_TRACK = ["cyber", "ai", "cloud", "ai", "bizdev", "cyber", None]
WEEKDAY_MINUTES = {"review": 10, "learn": 20, "practice": 30, "explain": 10, "log": 5}
WEEKEND_MINUTES = {"review": 15, "learn": 30, "practice": 75, "explain": 20, "log": 10}


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


ACTIVITY_TABLES = (
    ("attempt", "created_at"),
    ("review", "reviewed_at"),
    ("journal", "created_at"),
    ("explanation", "created_at"),
    ("sim_session", "created_at"),
    ("mission_log", "created_at"),
)


def iso_week(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def exercise_score(hints_used: int) -> int:
    return max(MIN_PASS_SCORE, 100 - HINT_PENALTY * hints_used)


def skill_states(content: Content, conn: sqlite3.Connection) -> dict[str, dict]:
    tested_out = {r["skill_id"] for r in conn.execute("SELECT skill_id FROM tested_out")}
    opened = {r["skill_id"] for r in conn.execute("SELECT skill_id FROM lesson_open")}

    attempted: set[str] = set()
    best: dict[str, int] = {}
    for r in conn.execute("SELECT exercise_id, skill_id, passed, hints_used, tests_passed FROM attempt"):
        attempted.add(r["skill_id"])
        if r["passed"]:
            # a role-play is scored by its debrief (stored in tests_passed, out of 100)
            score = r["tests_passed"] if r["exercise_id"] in content.scenarios else exercise_score(r["hints_used"])
            best[r["skill_id"]] = max(best.get(r["skill_id"], 0), score)

    explained: dict[str, int] = {}
    for r in conn.execute("SELECT skill_id, MAX(score) AS s FROM explanation WHERE score IS NOT NULL GROUP BY skill_id"):
        explained[r["skill_id"]] = r["s"]

    live_cards = content.cards
    retention: dict[str, list[float]] = {}
    for r in conn.execute("SELECT card_id, skill_id, stability, reps FROM card_state"):
        if r["card_id"] in live_cards:
            kept = min(r["stability"] / MATURE_DAYS, 1.0) if r["reps"] > 0 else 0.0
            retention.setdefault(r["skill_id"], []).append(kept)

    def satisfied(skill_id: str) -> bool:
        return skill_id in tested_out or best.get(skill_id, 0) > 0

    states: dict[str, dict] = {}
    for s in content.skills.values():
        lesson = content.lessons.get(s.id)
        ex = best.get(s.id, 0)
        n_cards = len(lesson.cards) if lesson else 0
        card_frac = sum(retention.get(s.id, [])) / n_cards if n_cards else 0.0

        has_practice = bool(lesson and lesson.practice_id)
        if has_practice and n_cards and s.id in explained:
            mastery = round(0.5 * ex + 0.3 * card_frac * 100 + 0.2 * explained[s.id])
        elif has_practice and n_cards:
            mastery = round(0.6 * ex + 0.4 * card_frac * 100)
        elif has_practice:
            mastery = ex
        elif lesson and n_cards:
            mastery = round(card_frac * 100)
        else:
            mastery = 0

        prereqs_met = all(satisfied(p) for p in s.prereqs)
        if s.id in tested_out:
            status, mastery = "tested_out", 100
        elif not lesson:
            status = "planned"
        elif mastery >= MASTERED_AT:
            status = "mastered"
        elif ex > 0:
            status = "practiced"
        elif not prereqs_met:
            status = "locked"
        elif s.id in opened or s.id in attempted:
            status = "in_progress"
        else:
            status = "available"

        states[s.id] = {
            "status": status,
            "mastery": mastery,
            "exercise_score": ex,
            "explain_score": explained.get(s.id),
            "cards_total": n_cards,
            "cards_retained": round(card_frac * n_cards, 1),
        }
    return states


def streak(conn: sqlite3.Connection, today: date) -> int:
    days: set[str] = set()
    for table, col in ACTIVITY_TABLES:
        days.update(r[0] for r in conn.execute(f"SELECT DISTINCT substr({col}, 1, 10) FROM {table}"))
    # a streak survives until the end of the next day
    cursor = today if today.isoformat() in days else today - timedelta(days=1)
    count = 0
    while cursor.isoformat() in days:
        count += 1
        cursor -= timedelta(days=1)
    return count


def due_count(content: Content, conn: sqlite3.Connection, today: date) -> int:
    live = content.cards
    rows = conn.execute("SELECT card_id FROM card_state WHERE due <= ?", (today.isoformat(),))
    return sum(1 for r in rows if r["card_id"] in live)


def _pick_focus(content: Content, conn: sqlite3.Connection, states: dict, today: date, track: str | None):
    """Returns (skill_id | None, off_track)."""
    day = today.isoformat()
    # whatever you already started today stays today's focus, even after you pass it
    row = conn.execute(
        """SELECT skill_id FROM (
               SELECT skill_id, created_at AS t FROM attempt WHERE substr(created_at, 1, 10) = ?
               UNION ALL
               SELECT skill_id, opened_at AS t FROM lesson_open WHERE substr(opened_at, 1, 10) = ?
           ) ORDER BY t DESC LIMIT 1""",
        (day, day),
    ).fetchone()
    if row and row["skill_id"] in content.lessons:
        skill = content.skills[row["skill_id"]]
        return skill.id, track is not None and skill.track != track

    candidates = [
        s for s in content.skills.values()
        if s.id in content.lessons and states[s.id]["status"] in ("in_progress", "available")
    ]
    if not candidates:
        return None, False

    def rank(s):
        return (
            0 if track is None or s.track == track else 1,
            0 if states[s.id]["status"] == "in_progress" else 1,
            s.order,
        )

    chosen = min(candidates, key=rank)
    return chosen.id, track is not None and chosen.track != track


def today_plan(content: Content, conn: sqlite3.Connection, today: date) -> dict:
    states = skill_states(content, conn)
    weekday = today.weekday()
    track = WEEKDAY_TRACK[weekday]
    minutes = WEEKEND_MINUTES if weekday >= 5 else WEEKDAY_MINUTES
    day = today.isoformat()

    focus_id, off_track = _pick_focus(content, conn, states, today, track)
    lesson = content.lessons.get(focus_id) if focus_id else None
    skill = content.skills.get(focus_id) if focus_id else None

    due = due_count(content, conn, today)
    reviewed_today = conn.execute(
        "SELECT COUNT(*) FROM review WHERE substr(reviewed_at, 1, 10) = ?", (day,)
    ).fetchone()[0]
    logged_today = conn.execute("SELECT COUNT(*) FROM journal WHERE day = ?", (day,)).fetchone()[0] > 0

    skill_brief = None
    opened = passed = explained = False
    if skill and lesson:
        skill_brief = {
            "id": skill.id,
            "title": lesson.title,
            "track": skill.track,
            "stage": skill.stage,
            "summary": skill.summary,
            "status": states[skill.id]["status"],
            "mastery": states[skill.id]["mastery"],
        }
        opened = conn.execute("SELECT 1 FROM lesson_open WHERE skill_id = ?", (skill.id,)).fetchone() is not None
        passed = states[skill.id]["exercise_score"] > 0
        explained = conn.execute("SELECT 1 FROM explanation WHERE skill_id = ?", (skill.id,)).fetchone() is not None

    blocks = [
        {"kind": "review", "minutes": minutes["review"], "due": due, "reviewed_today": reviewed_today,
         "done": due == 0 and reviewed_today > 0},
        {"kind": "learn", "minutes": minutes["learn"], "done": opened,
         "lesson_minutes": lesson.minutes if lesson else None},
        {"kind": "practice", "minutes": minutes["practice"], "done": passed,
         "practice_kind": lesson.practice_kind if lesson else None,
         "exercise_title": (
             (lesson.practice_title or (content.scenarios[lesson.scenario_id].title if lesson.scenario_id else None))
             if lesson else None)},
        {"kind": "explain", "minutes": minutes["explain"], "done": explained,
         "prompt": lesson.explain_prompt if lesson else None},
        {"kind": "log", "minutes": minutes["log"], "done": logged_today},
    ]

    mission = mission_of_the_week(content, conn, states, today)
    if mission and (weekday >= 5 or mission["logged"]):
        # real-world missions belong to the weekend, when there is time to leave the app
        blocks.append({"kind": "mission", "minutes": 30, "done": mission["logged"],
                       "title": mission["title"], "task": mission["task"]})

    tracks = []
    for tid, t in content.tracks.items():
        members = [s for s in content.skills.values() if s.track == tid]
        done = [s for s in members if states[s.id]["status"] in ("mastered", "tested_out", "practiced")]
        tracks.append({
            "id": tid, "name": t["name"], "color": t["color"],
            "total": len(members), "done": len(done),
            "mastery": round(sum(states[s.id]["mastery"] for s in members) / len(members)) if members else 0,
        })

    return {
        "date": day,
        "weekday": today.strftime("%A"),
        "track_of_day": ({"id": track, **content.tracks[track]} if track else None),
        "minutes_budget": sum(minutes.values()),
        "placement_taken": conn.execute("SELECT COUNT(*) FROM placement_result").fetchone()[0] > 0,
        "streak": streak(conn, today),
        "focus": skill_brief,
        "off_track": off_track,
        "blocks": blocks,
        "tracks": tracks,
        "mission": mission,
    }


def mission_of_the_week(content: Content, conn: sqlite3.Connection, states: dict, today: date) -> dict | None:
    """One real-world task per week, rotating through the missions whose skills you have practised."""
    ready = ("practiced", "mastered", "tested_out")
    eligible = [m for m in content.missions if all(states[r]["status"] in ready for r in m.requires)]
    if not eligible:
        return None
    week = iso_week(today)
    mission = eligible[today.isocalendar()[1] % len(eligible)]
    logged = conn.execute(
        "SELECT outcome FROM mission_log WHERE mission_id = ? AND week = ? ORDER BY id DESC LIMIT 1",
        (mission.id, week),
    ).fetchone()
    return {
        "id": mission.id, "track": mission.track, "title": mission.title, "task": mission.task,
        "why": mission.why, "week": week, "logged": logged is not None,
        "outcome": logged["outcome"] if logged else None,
    }


def analytics(content: Content, conn: sqlite3.Connection, today: date, days: int = 84) -> dict:
    """Numbers for the Progress page."""
    states = skill_states(content, conn)
    start = today - timedelta(days=days - 1)

    per_day: dict[str, int] = {}
    for table, col in ACTIVITY_TABLES:
        for r in conn.execute(
            f"SELECT substr({col}, 1, 10) AS d, COUNT(*) AS n FROM {table} WHERE substr({col}, 1, 10) >= ? GROUP BY d",
            (start.isoformat(),),
        ):
            per_day[r["d"]] = per_day.get(r["d"], 0) + r["n"]
    activity = [
        {"date": (start + timedelta(days=i)).isoformat(),
         "count": per_day.get((start + timedelta(days=i)).isoformat(), 0)}
        for i in range(days)
    ]

    attempts = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(passed), 0) AS p FROM attempt").fetchone()
    reviews = conn.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(grade > 0), 0) AS recalled FROM review"
    ).fetchone()
    sims = conn.execute("SELECT COUNT(*) AS n, AVG(score) AS avg FROM sim_session WHERE status = 'graded'").fetchone()

    tracks = []
    for tid, t in content.tracks.items():
        members = [s for s in content.skills.values() if s.track == tid]
        tracks.append({
            "id": tid, "name": t["name"], "color": t["color"], "total": len(members),
            "with_lesson": sum(1 for s in members if s.id in content.lessons),
            "practiced": sum(1 for s in members if states[s.id]["status"] in ("practiced", "mastered")),
            "mastered": sum(1 for s in members if states[s.id]["status"] == "mastered"),
            "tested_out": sum(1 for s in members if states[s.id]["status"] == "tested_out"),
            "mastery": round(sum(states[s.id]["mastery"] for s in members) / len(members)) if members else 0,
        })

    # weak spots: cards that keep being forgotten, and practice that is stuck
    cards = content.cards
    weak_cards = []
    for r in conn.execute("SELECT card_id, lapses, stability FROM card_state WHERE lapses >= 2 ORDER BY lapses DESC LIMIT 8"):
        c = cards.get(r["card_id"])
        if c:
            weak_cards.append({"front": c.front, "skill_id": c.skill_id,
                               "skill_title": content.skills[c.skill_id].title, "lapses": r["lapses"]})
    stuck = []
    for r in conn.execute(
        "SELECT skill_id, COUNT(*) AS n, MAX(passed) AS passed, MAX(hints_used) AS hints FROM attempt GROUP BY skill_id"
    ):
        if r["skill_id"] in content.skills and ((not r["passed"] and r["n"] >= 3) or r["hints"] >= 2):
            stuck.append({
                "skill_id": r["skill_id"], "skill_title": content.skills[r["skill_id"]].title,
                "attempts": r["n"], "passed": bool(r["passed"]), "hints": r["hints"],
            })

    return {
        "days": days,
        "activity": activity,
        "active_days": sum(1 for a in activity if a["count"] > 0),
        "streak": streak(conn, today),
        "totals": {
            "attempts": attempts["n"], "passed": attempts["p"],
            "reviews": reviews["n"],
            "recall_rate": round(100 * reviews["recalled"] / reviews["n"]) if reviews["n"] else None,
            "role_plays": sims["n"], "role_play_avg": round(sims["avg"]) if sims["avg"] is not None else None,
            "missions_done": conn.execute("SELECT COUNT(*) FROM mission_log WHERE outcome = 'done'").fetchone()[0],
            "journal_entries": conn.execute("SELECT COUNT(*) FROM journal").fetchone()[0],
        },
        "tracks": tracks,
        "weak_cards": weak_cards,
        "stuck": stuck,
    }
