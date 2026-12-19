"""End-to-end checks of the API against the real curriculum."""
import json
import subprocess
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from forge import ai, main
from forge.content import load_content
from forge import progress as progress_mod
from forge.scheduler import AGAIN, EASY, GOOD, HARD, CardState, schedule


def _freeze_clock(monkeypatch, day):
    """Make server timestamps fall on `day`, so streak/activity match the overridden today."""
    monkeypatch.setattr(progress_mod, "now_iso", lambda: f"{day.isoformat()}T12:00:00")

MONDAY = date(2026, 12, 14)
FRIDAY = date(2026, 12, 18)
LOCAL = {"host": "127.0.0.1", "origin": "http://127.0.0.1:3710"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGE_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("FORGE_RUNNER", "local")  # don't require Docker in tests
    monkeypatch.setenv("FORGE_AI", "off")
    main.app.dependency_overrides[main.get_today] = lambda: MONDAY
    c = TestClient(main.app, headers=LOCAL)
    yield c
    main.app.dependency_overrides.clear()


# ---------------------------------------------------------------- content

def test_curriculum_is_consistent():
    content = load_content()
    for sid in ("a0-gradients", "b5-iam-eval", "d0-unit-economics"):
        assert sid in content.lessons
    for lesson in content.lessons.values():
        assert lesson.cards and lesson.explain_prompt
        assert lesson.practice_id, f"{lesson.skill_id} has no practice"
    assert len(content.questions) >= 10
    assert content.labs and content.models and content.scenarios and content.missions
    ids = [c.id for c in content.cards.values()]
    assert len(ids) == len(set(ids))


def test_skills_report_practice_kinds(client):
    skills = {s["id"]: s for s in client.get("/api/skills").json()["skills"]}
    assert skills["a0-gradients"]["practice_kind"] == "exercise"
    assert skills["b0-linux-net"]["practice_kind"] == "lab"
    assert skills["d1-market-sizing"]["practice_kind"] == "model"
    assert skills["d3-discovery"]["practice_kind"] == "scenario"
    # a skill with no lesson yet
    assert skills["a6-ai-systems"]["status"] in ("locked", "planned")


# ---------------------------------------------------------------- security

def test_rejects_non_local_host(client):
    r = client.get("/api/today", headers={"host": "evil.example.com"})
    assert r.status_code == 403


def test_rejects_cross_site_origin_on_writes(client):
    r = client.post("/api/journal", json={"text": "x"}, headers={"origin": "http://evil.example.com"})
    assert r.status_code == 403
    # a GET from any origin is fine (no state change)
    assert client.get("/api/today", headers={"origin": "http://evil.example.com"}).status_code == 200


# ---------------------------------------------------------------- planning

def test_today_rotates_tracks(client):
    plan = client.get("/api/today").json()
    assert plan["weekday"] == "Monday"
    assert plan["track_of_day"]["id"] == "cyber"  # Monday is a cyber day
    # focus is the lowest-stage available cyber lesson
    assert plan["focus"]["track"] == "cyber"
    kinds = [b["kind"] for b in plan["blocks"]]
    assert kinds[:5] == ["review", "learn", "practice", "explain", "log"]


def test_config_reports_capabilities(client):
    cfg = client.get("/api/config").json()
    assert cfg["ai"] is False and cfg["runner"] == "local"
    assert cfg["ws_base"].startswith("ws://")


# ---------------------------------------------------------------- exercises

@pytest.mark.parametrize("skill_id", ["a0-gradients", "b5-iam-eval"])
def test_starter_code_fails_cleanly(client, skill_id):
    practice = client.get(f"/api/lessons/{skill_id}").json()["practice"]
    assert practice["kind"] == "exercise"
    r = client.post(f"/api/exercises/{practice['id']}/run", json={"code": practice["code"]}).json()
    assert r["passed"] is False and r["tests_total"] > 3 and r["tests_passed"] == 0
    assert r["sandbox"] == "local"


UNIT_ECON_REF = (
    "def _g(g):\n import math\n if not 0<=g<=1: raise ValueError\n"
    "def cac(s,n):\n if n<=0 or s<0: raise ValueError\n return s/n\n"
    "def ltv(a,g,c):\n _g(g)\n if not 0<c<=1: raise ValueError\n return a*g/c\n"
    "def payback_months(cv,a,g):\n _g(g)\n if a*g<=0: raise ValueError\n return cv/(a*g)\n"
    "def ltv_to_cac(l,c):\n if c<=0: raise ValueError\n return l/c\n"
    "def evaluate(s,n,a,g,c):\n cv=cac(s,n); l=ltv(a,g,c); r=ltv_to_cac(l,cv); p=payback_months(cv,a,g)\n"
    " v='unprofitable' if r<1 else 'healthy' if r>=3 and p<=12 else 'watch'\n"
    " return {'cac':cv,'ltv':l,'ratio':r,'payback_months':p,'verdict':v}\n"
    "def cohort_revenue(n,a,c,m): return [n*a*(1-c)**k for k in range(m)]\n"
    "def max_churn_for_ratio(t,cv,a,g): return a*g/(t*cv)\n"
)


def _practise_unit_economics(client):
    pid = client.get("/api/lessons/d0-unit-economics").json()["practice"]["id"]
    return client.post(f"/api/exercises/{pid}/run", json={"code": UNIT_ECON_REF}).json()


def test_passing_exercise_marks_practiced(client):
    r = _practise_unit_economics(client)
    assert r["passed"] is True and r["score"] == 100
    assert r["skill"]["status"] == "practiced" and r["skill"]["mastery"] == 60


def test_hints_reduce_score_and_run_out(client):
    pid = client.get("/api/lessons/a0-gradients").json()["practice"]["id"]
    scores = [client.post(f"/api/practice/{pid}/hint").json()["score_if_passed_now"] for _ in range(3)]
    assert scores == [85, 70, 55]
    assert client.post(f"/api/practice/{pid}/hint").status_code == 409


# ---------------------------------------------------------------- model exercise

def test_model_grading_catches_hardcoded(client):
    model = client.get("/api/lessons/d1-market-sizing").json()["practice"]
    good = {"sam_customers": "target_companies * have_budget_rate",
            "sam_revenue": "sam_customers * annual_price",
            "som_revenue": "sam_revenue * win_share",
            "customers_needed": "som_revenue / annual_price",
            "tam_multiple": "tam_companies * annual_price / som_revenue"}
    r = client.post(f"/api/models/{model['id']}/check", json={"formulas": good}).json()
    assert r["passed"] and r["score"] == 100 and r["skill"]["status"] == "practiced"
    bad = {**good, "sam_customers": "1800"}
    assert client.post(f"/api/models/{model['id']}/check", json={"formulas": bad}).json()["passed"] is False


# ---------------------------------------------------------------- review (FSRS)

def test_review_flow_and_scheduling(client):
    assert client.get("/api/review/due").json()["due"] == []
    client.get("/api/lessons/d0-unit-economics")
    due = client.get("/api/review/due").json()["due"]
    assert len(due) == 6 and all(c["is_new"] for c in due)
    good = client.post(f"/api/review/{due[0]['id']}", json={"grade": GOOD}).json()
    assert good["again_today"] is False and good["interval_days"] >= 1
    again = client.post(f"/api/review/{due[1]['id']}", json={"grade": AGAIN}).json()
    assert again["again_today"] is True
    assert len(client.get("/api/review/due").json()["due"]) == 5
    assert client.post(f"/api/review/{due[0]['id']}", json={"grade": 9}).status_code == 422


def test_scheduler_fsrs_properties():
    s = schedule(CardState(), GOOD, MONDAY)
    assert s.reps == 1 and s.stability > 0 and s.due > MONDAY
    harder = schedule(CardState(), HARD, MONDAY)
    assert harder.stability < s.stability < schedule(CardState(), EASY, MONDAY).stability
    # a good review later extends the interval
    nxt = schedule(s, GOOD, s.due)
    assert nxt.stability > s.stability
    lapsed = schedule(nxt, AGAIN, nxt.due)
    assert lapsed.reps == 0 and lapsed.lapses == 1 and lapsed.due == nxt.due


# ---------------------------------------------------------------- placement

def test_placement_tests_out_without_leaking_answers(client):
    data = client.get("/api/placement").json()
    assert all("answer" not in q for q in data["questions"])
    content = load_content()
    answers = {q.id: q.answer for q in content.questions}
    wrong = next(q for q in content.questions if q.skill_id == "b0-c-memory")
    answers[wrong.id] = (wrong.answer + 1) % len(wrong.options)
    res = client.post("/api/placement", json={"answers": answers}).json()
    verdict = {s["skill_id"]: s["tested_out"] for s in res["skills"]}
    assert verdict["b0-linux-net"] is True and verdict["b0-c-memory"] is False
    skills = {s["id"]: s for s in client.get("/api/skills").json()["skills"]}
    assert skills["b0-linux-net"]["status"] == "tested_out"


# ---------------------------------------------------------------- AI off

def test_explain_saved_without_ai(client):
    r = client.post("/api/skills/a0-gradients/explain", json={"text": "because the Taylor terms cancel"}).json()
    assert r["saved"] is True and r["graded"] is False and r["feedback"] is None
    assert client.get("/api/lessons/a0-gradients").json()["explanation"]["text"].startswith("because")


def test_tutor_requires_ai(client):
    assert client.get("/api/tutor/a0-gradients").json()["configured"] is False
    r = client.post("/api/tutor/a0-gradients", json={"message": "help"})
    assert r.status_code == 503


def test_scenario_say_requires_ai(client):
    start = client.post("/api/scenarios/d3-discovery-call/start").json()
    assert start["status"] == "open"
    r = client.post(f"/api/sim/{start['id']}/say", json={"text": "Tell me about your setup"})
    assert r.status_code == 503


# ---------------------------------------------------------------- AI stubbed in

def test_explain_grading_with_stub(client, monkeypatch):
    monkeypatch.setenv("FORGE_AI", "on")
    monkeypatch.setattr(ai, "configured", lambda: True)
    monkeypatch.setattr(ai, "grade_explanation", lambda lesson, text: {
        "score": 85, "verdict": "Solid.", "strengths": ["named the cancellation"], "gaps": [], "follow_up": "Why 1e-5?"})
    r = client.post("/api/skills/a0-gradients/explain", json={"text": "the h^2 terms cancel"}).json()
    assert r["graded"] and r["feedback"]["score"] == 85


def test_role_play_debrief_with_stub(client, monkeypatch):
    monkeypatch.setenv("FORGE_AI", "on")
    monkeypatch.setattr(ai, "configured", lambda: True)
    monkeypatch.setattr(ai, "scenario_reply", lambda sc, transcript: "Well, our setup is...")
    debrief = {"score": 74, "summary": "Good discovery.", "criteria": [], "facts": [],
               "best_moment": "the implication question", "missed": [], "next_time": []}
    monkeypatch.setattr(ai, "scenario_debrief", lambda sc, transcript: debrief)
    start = client.post("/api/scenarios/d3-discovery-call/start").json()
    say = client.post(f"/api/sim/{start['id']}/say", json={"text": "What triggered this?"}).json()
    assert say["reply"].startswith("Well")
    end = client.post(f"/api/sim/{start['id']}/end").json()
    assert end["status"] == "graded" and end["score"] == 74 and end["passed"] is True
    # it recorded against the skill
    skills = {s["id"]: s for s in client.get("/api/skills").json()["skills"]}
    assert skills["d3-discovery"]["exercise_score"] == 74


# ---------------------------------------------------------------- claude CLI wrapper

def _fake_cli(monkeypatch, result, returncode=0):
    calls = []

    def run(cmd, **kw):
        calls.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, returncode, stdout=json.dumps(result), stderr="")

    monkeypatch.setenv("FORGE_AI", "on")
    monkeypatch.setattr(ai.shutil, "which", lambda name: "/bin/claude")
    monkeypatch.setattr(ai.subprocess, "run", run)
    return calls


def test_cli_tutor_call(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "should-not-be-used")
    calls = _fake_cli(monkeypatch, {"is_error": False, "result": " What did you try? "})
    lesson = load_content().lessons["a0-gradients"]
    history = [{"role": "user", "text": "first question"}, {"role": "assistant", "text": "first answer"}]
    assert ai.tutor_reply(lesson, history, "I'm stuck", "x = 1") == "What did you try?"
    cmd, kw = calls[0]
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "ANTHROPIC_API_KEY" not in kw["env"]
    assert all(t in kw["input"] for t in ("first question", "first answer", "I'm stuck", "x = 1"))


def test_cli_structured_output(monkeypatch):
    calls = _fake_cli(monkeypatch, {"is_error": False, "result": "", "structured_output": {
        "score": 140, "verdict": "ok", "strengths": [], "gaps": [], "follow_up": "?"}})
    assert ai.grade_explanation(load_content().lessons["a0-gradients"], "text")["score"] == 100
    assert "--json-schema" in calls[0][0]


@pytest.mark.parametrize("result, message", [
    ({"is_error": True, "api_error_status": 401, "result": "bad token"}, "not logged in"),
    ({"is_error": True, "result": "Not logged in · Please run /login"}, "not logged in"),
    ({"is_error": True, "api_error_status": 429, "result": "resets 5pm"}, "resets 5pm"),
    ({"is_error": False, "stop_reason": "refusal", "result": ""}, "declined"),
])
def test_cli_errors_are_readable(monkeypatch, result, message):
    _fake_cli(monkeypatch, result, returncode=1 if result["is_error"] else 0)
    with pytest.raises(ai.AIError, match=message):
        ai.tutor_reply(load_content().lessons["a0-gradients"], [], "hi", None)


# ---------------------------------------------------------------- translation + selected text

def test_translation_is_made_once_and_saved(client, monkeypatch):
    url = "/api/lessons/a0-gradients/translation/vi"
    assert client.get(url).json()["body"] is None
    assert client.post(url).status_code == 503  # AI is off
    calls = []
    monkeypatch.setattr(ai, "translate_lesson", lambda les, lang: calls.append(lang) or "# Bài học")
    assert client.post(url).json()["body"] == "# Bài học"
    assert client.post(url).json()["body"] == "# Bài học"
    assert client.get(url).json()["body"] == "# Bài học"
    assert calls == ["vi"]
    # editing the English lesson makes the saved translation stale
    monkeypatch.setattr(main, "_body_hash", lambda les: "changed")
    assert client.get(url).json()["body"] is None
    assert client.get("/api/lessons/nope/translation/vi").status_code == 404


def test_translation_rejects_a_truncated_answer(monkeypatch):
    lesson = load_content().lessons["a0-gradients"]
    _fake_cli(monkeypatch, {"is_error": False, "result": lesson.body[: len(lesson.body) // 2]})
    with pytest.raises(ai.AIError, match="incomplete"):
        ai.translate_lesson(lesson, "vi")


def test_selection(client, monkeypatch):
    url = "/api/lessons/a0-gradients/selection"
    assert client.post(url, json={"selection": "loss", "mode": "ask"}).status_code == 422
    assert client.post(url, json={"selection": "loss", "mode": "explain"}).status_code == 503
    calls = _fake_cli(monkeypatch, {"is_error": False, "result": "Giải thích"})
    history = [{"role": "user", "text": "earlier"}, {"role": "assistant", "text": "reply"}]
    r = client.post(url, json={"selection": "learning rate", "mode": "explain", "lang": "vi", "history": history})
    assert r.json()["reply"] == "Giải thích"
    sent = calls[0][1]["input"]
    assert "learning rate" in sent and "Vietnamese" in sent and "earlier" in sent


# ---------------------------------------------------------------- missions, journal, progress

def test_mission_appears_after_prereqs_and_logs(client, monkeypatch):
    main.app.dependency_overrides[main.get_today] = lambda: FRIDAY
    _freeze_clock(monkeypatch, FRIDAY)
    # no mission until a prerequisite skill is practised
    assert client.get("/api/missions").json()["current"] is None
    # practising unit economics unlocks the teardown mission (which requires it)
    assert _practise_unit_economics(client)["passed"] is True
    cur = client.get("/api/missions").json()["current"]
    assert cur and cur["track"] == "bizdev"
    r = client.post(f"/api/missions/{cur['id']}/log", json={"outcome": "done", "reflection": "sent 5, 2 replied"})
    assert r.json()["saved"]
    assert client.get("/api/missions").json()["current"]["logged"] is True


def test_progress_report(client, monkeypatch):
    _freeze_clock(monkeypatch, MONDAY)
    client.get("/api/lessons/d0-unit-economics")
    client.post("/api/journal", json={"text": "day one"})
    rep = client.get("/api/progress").json()
    assert rep["streak"] >= 1 and len(rep["tracks"]) == 5
    assert rep["totals"]["journal_entries"] == 1
    assert len(rep["activity"]) == rep["days"]


def test_learner_profile_is_optional(client, tmp_path):
    from forge import ai

    assert ai._learner() == ai.DEFAULT_LEARNER
    (tmp_path / "learner.md").write_text("Knows {maths}, new to the cloud.", encoding="utf-8")
    assert ai._learner() == "Knows {maths}, new to the cloud."
    # braces in the profile must survive prompt formatting
    assert "{maths}" in ai.TUTOR_SYSTEM.format(learner=ai._learner(), title="t", body="b", lab="")


def test_lab_tutor_sees_the_terminal(monkeypatch):
    from forge import ai
    from forge.content import load_content

    sent = {}

    def fake_run(*, system, messages, effort, schema=None):
        sent["system"], sent["prompt"] = system, messages[-1]["content"]
        return {"result": "Which port did the scan show?"}

    monkeypatch.setattr(ai, "_run", fake_run)
    lab = load_content().lessons["b0-linux-net"]
    out = "x" * 30_000 + "\nhacker@attacker:~$ curl box:8080\ncurl: (7) Failed to connect"
    assert ai.tutor_reply(lab, [], "why does this fail?", out) == "Which port did the scan show?"
    assert lab.lab.objective[:40] in sent["system"] and "<lab_objective>" in sent["system"]
    assert "<my_terminal>" in sent["prompt"] and "Failed to connect" in sent["prompt"], "keep the END of the output"

    exercise = load_content().lessons["a0-gradients"]
    ai.tutor_reply(exercise, [], "help", "x = 1")
    assert "<lab_objective>" not in sent["system"] and "<my_current_work>" in sent["prompt"]
