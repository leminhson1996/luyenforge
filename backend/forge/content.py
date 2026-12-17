"""Loads the curriculum (skills, lessons, exercises, cards, placement) from disk.

Content is plain files in /curriculum so it can be versioned and edited by hand.
It is re-read on every request: it is tiny, and edits show up without a restart.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def curriculum_dir() -> Path:
    return Path(os.environ.get("FORGE_CURRICULUM", REPO_ROOT / "curriculum"))


class ContentError(Exception):
    """The curriculum on disk is inconsistent."""


@dataclass
class Exercise:
    id: str
    skill_id: str
    title: str
    entry_file: str
    starter: str
    tests_dir: Path
    timeout_seconds: int
    hints: list[str]


@dataclass
class Lab:
    """A hands-on lab: a docker compose project on an internal network plus a flag to capture."""
    id: str
    skill_id: str
    title: str
    objective: str
    compose_file: Path
    shell_service: str
    shell_user: str
    hints: list[str]


@dataclass
class ModelCell:
    name: str
    label: str
    solution: str  # reference formula; graded server-side, never sent to the browser
    unit: str = ""


@dataclass
class Model:
    """A small financial model: the learner writes one formula per cell."""
    id: str
    skill_id: str
    title: str
    intro: str
    inputs: list[dict]  # {name, label, value, unit}
    cells: list[ModelCell]
    cases: list[dict]  # extra hidden input sets so hard-coded numbers fail
    hints: list[str]


@dataclass
class Scenario:
    """A role-play: Claude plays a counterpart with hidden facts; a grader scores the transcript."""
    id: str
    skill_id: str | None
    title: str
    channel: str  # call | email | meeting
    brief: str  # what the learner is told
    persona: str  # hidden: who the counterpart is and how they behave
    hidden_facts: list[dict]  # {id, fact, reveal_when}
    rubric: list[dict]  # {id, criterion, weight}
    opening: str | None  # counterpart's first line, if they speak first
    max_turns: int
    pass_score: int


@dataclass
class Mission:
    id: str
    track: str
    title: str
    task: str
    why: str
    requires: list[str]


@dataclass
class Card:
    id: str
    skill_id: str
    front: str
    back: str


@dataclass
class Lesson:
    skill_id: str
    title: str
    minutes: int
    body: str
    explain_prompt: str | None
    exercise: Exercise | None
    cards: list[Card]
    lab: Lab | None = None
    model: Model | None = None
    scenario_id: str | None = None

    @property
    def practice_id(self) -> str | None:
        if self.exercise:
            return self.exercise.id
        if self.lab:
            return self.lab.id
        if self.model:
            return self.model.id
        return self.scenario_id

    @property
    def practice_kind(self) -> str | None:
        return ("exercise" if self.exercise else "lab" if self.lab else "model" if self.model
                else "scenario" if self.scenario_id else None)

    @property
    def practice_title(self) -> str | None:
        if self.exercise:
            return self.exercise.title
        if self.lab:
            return self.lab.title
        if self.model:
            return self.model.title
        return None


@dataclass
class Skill:
    id: str
    track: str
    stage: str
    title: str
    summary: str
    prereqs: list[str]
    order: int


@dataclass
class Question:
    id: str
    skill_id: str
    question: str
    options: list[str]
    answer: int
    explanation: str


@dataclass
class Content:
    tracks: dict[str, dict]
    skills: dict[str, Skill]
    lessons: dict[str, Lesson] = field(default_factory=dict)
    questions: list[Question] = field(default_factory=list)
    scenarios: dict[str, Scenario] = field(default_factory=dict)
    missions: list[Mission] = field(default_factory=list)

    @property
    def labs(self) -> dict[str, Lab]:
        return {l.lab.id: l.lab for l in self.lessons.values() if l.lab}

    @property
    def models(self) -> dict[str, Model]:
        return {l.model.id: l.model for l in self.lessons.values() if l.model}

    def hints_for(self, practice_id: str) -> list[str] | None:
        """Hints of any practice (exercise, lab or model) by id; None if unknown."""
        for group in (self.exercises, self.labs, self.models):
            if practice_id in group:
                return group[practice_id].hints
        return None

    def skill_of_practice(self, practice_id: str) -> str | None:
        for group in (self.exercises, self.labs, self.models):
            if practice_id in group:
                return group[practice_id].skill_id
        return None

    @property
    def exercises(self) -> dict[str, Exercise]:
        return {l.exercise.id: l.exercise for l in self.lessons.values() if l.exercise}

    @property
    def cards(self) -> dict[str, Card]:
        return {c.id: c for l in self.lessons.values() for c in l.cards}


def _read_yaml(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ContentError(f"{path}: invalid YAML: {e}") from e


def _load_lesson(folder: Path, skills: dict[str, Skill]) -> Lesson:
    meta = _read_yaml(folder / "meta.yaml") or {}
    skill_id = meta.get("skill")
    if skill_id not in skills:
        raise ContentError(f"{folder}: skill '{skill_id}' is not defined in skills.yaml")
    lesson_file = folder / "lesson.md"
    if not lesson_file.exists():
        raise ContentError(f"{folder}: lesson.md is missing")

    exercise = None
    ex = meta.get("exercise")
    if ex:
        starter = folder / ex.get("starter", "starter.py")
        tests_dir = folder / ex.get("tests", "tests")
        if not starter.exists():
            raise ContentError(f"{folder}: starter file {starter.name} is missing")
        if not tests_dir.is_dir() or not list(tests_dir.glob("test_*.py")):
            raise ContentError(f"{folder}: no test_*.py files in {tests_dir.name}/")
        exercise = Exercise(
            id=ex["id"],
            skill_id=skill_id,
            title=ex.get("title", meta.get("title", skill_id)),
            entry_file=ex.get("entry_file", "solution.py"),
            starter=starter.read_text(encoding="utf-8"),
            tests_dir=tests_dir,
            timeout_seconds=int(ex.get("timeout_seconds", 20)),
            hints=[str(h) for h in ex.get("hints", [])],
        )

    lab = None
    lb = meta.get("lab")
    if lb:
        compose = folder / lb.get("compose", "lab/docker-compose.yml")
        if not compose.exists():
            raise ContentError(f"{folder}: lab compose file {compose} is missing")
        shell = lb.get("shell", {})
        lab = Lab(
            id=lb["id"], skill_id=skill_id, title=lb.get("title", meta.get("title", skill_id)),
            objective=str(lb.get("objective", "")).strip(), compose_file=compose,
            shell_service=shell.get("service", "attacker"), shell_user=shell.get("user", "hacker"),
            hints=[str(h) for h in lb.get("hints", [])],
        )

    model = None
    md = meta.get("model")
    if md:
        cells = [ModelCell(name=c["name"], label=c["label"], solution=str(c["solution"]), unit=c.get("unit", ""))
                 for c in md["cells"]]
        names = [i["name"] for i in md["inputs"]] + [c.name for c in cells]
        if len(set(names)) != len(names):
            raise ContentError(f"{folder}: model has duplicate cell or input names")
        model = Model(
            id=md["id"], skill_id=skill_id, title=md.get("title", meta.get("title", skill_id)),
            intro=str(md.get("intro", "")).strip(), inputs=list(md["inputs"]), cells=cells,
            cases=list(md.get("cases", [])), hints=[str(h) for h in md.get("hints", [])],
        )

    if sum(x is not None for x in (exercise, lab, model, meta.get("scenario"))) > 1:
        raise ContentError(f"{folder}: a lesson can have only one practice (exercise, lab, model or scenario)")

    cards = []
    cards_file = folder / "cards.yaml"
    if cards_file.exists():
        for c in _read_yaml(cards_file) or []:
            cards.append(Card(id=c["id"], skill_id=skill_id, front=str(c["front"]), back=str(c["back"])))

    return Lesson(
        skill_id=skill_id,
        title=meta.get("title", skills[skill_id].title),
        minutes=int(meta.get("minutes", 20)),
        body=lesson_file.read_text(encoding="utf-8"),
        explain_prompt=(meta.get("explain_prompt") or "").strip() or None,
        exercise=exercise,
        cards=cards,
        lab=lab,
        model=model,
        scenario_id=meta.get("scenario"),
    )


def load_content(root: Path | None = None) -> Content:
    root = root or curriculum_dir()
    graph = _read_yaml(root / "skills.yaml")
    tracks = graph["tracks"]

    skills: dict[str, Skill] = {}
    for order, s in enumerate(graph["skills"]):
        if s["id"] in skills:
            raise ContentError(f"duplicate skill id {s['id']}")
        if s["track"] not in tracks:
            raise ContentError(f"skill {s['id']}: unknown track {s['track']}")
        skills[s["id"]] = Skill(
            id=s["id"],
            track=s["track"],
            stage=str(s["stage"]),
            title=s["title"],
            summary=s.get("summary", ""),
            prereqs=list(s.get("prereqs", [])),
            order=order,
        )
    for s in skills.values():
        for p in s.prereqs:
            if p not in skills:
                raise ContentError(f"skill {s.id}: unknown prereq {p}")

    content = Content(tracks=tracks, skills=skills)

    for f in sorted((root / "scenarios").glob("*.yaml")):
        sc = _read_yaml(f) or {}
        if sc.get("skill") and sc["skill"] not in skills:
            raise ContentError(f"{f}: unknown skill {sc['skill']}")
        if sc["id"] in content.scenarios:
            raise ContentError(f"duplicate scenario id {sc['id']}")
        content.scenarios[sc["id"]] = Scenario(
            id=sc["id"], skill_id=sc.get("skill"), title=sc["title"], channel=sc.get("channel", "call"),
            brief=str(sc["brief"]).strip(), persona=str(sc["persona"]).strip(),
            hidden_facts=list(sc.get("hidden_facts", [])), rubric=list(sc["rubric"]),
            opening=(str(sc["opening"]).strip() if sc.get("opening") else None),
            max_turns=int(sc.get("max_turns", 12)), pass_score=int(sc.get("pass_score", 70)),
        )

    missions_file = root / "missions.yaml"
    if missions_file.exists():
        for m in (_read_yaml(missions_file) or {}).get("missions", []):
            if m["track"] not in tracks:
                raise ContentError(f"mission {m['id']}: unknown track {m['track']}")
            for r in m.get("requires", []):
                if r not in skills:
                    raise ContentError(f"mission {m['id']}: unknown skill {r}")
            content.missions.append(Mission(
                id=m["id"], track=m["track"], title=m["title"], task=str(m["task"]).strip(),
                why=str(m.get("why", "")).strip(), requires=list(m.get("requires", [])),
            ))

    seen_exercises: set[str] = set()
    seen_cards: set[str] = set()
    for meta_file in sorted(root.glob("*/*/meta.yaml")):
        lesson = _load_lesson(meta_file.parent, skills)
        if lesson.skill_id in content.lessons:
            raise ContentError(f"two lessons for skill {lesson.skill_id}")
        if lesson.scenario_id and lesson.scenario_id not in content.scenarios:
            raise ContentError(f"lesson {lesson.skill_id}: unknown scenario {lesson.scenario_id}")
        pid = lesson.practice_id
        if pid and lesson.practice_kind != "scenario":
            if pid in seen_exercises:
                raise ContentError(f"duplicate practice id {pid}")
            seen_exercises.add(pid)
        for c in lesson.cards:
            if c.id in seen_cards:
                raise ContentError(f"duplicate card id {c.id}")
            seen_cards.add(c.id)
        content.lessons[lesson.skill_id] = lesson

    placement_file = root / "placement.yaml"
    if placement_file.exists():
        seen_q: set[str] = set()
        for q in (_read_yaml(placement_file) or {}).get("questions", []):
            if q["id"] in seen_q:
                raise ContentError(f"duplicate placement question id {q['id']}")
            seen_q.add(q["id"])
            if q["skill"] not in skills:
                raise ContentError(f"placement {q['id']}: unknown skill {q['skill']}")
            options = [str(o) for o in q["options"]]
            answer = int(q["answer"])
            if not 0 <= answer < len(options):
                raise ContentError(f"placement {q['id']}: answer index out of range")
            content.questions.append(
                Question(
                    id=q["id"],
                    skill_id=q["skill"],
                    question=str(q["question"]).strip(),
                    options=options,
                    answer=answer,
                    explanation=str(q.get("explanation", "")).strip(),
                )
            )
    return content
