# LuyenForge

A daily learning system built around practice, not reading, across five tracks:

- **AI from foundations** — gentle maths warm-ups → math → classical ML → an autograd engine → transformers → LLM training
- **Cybersecurity** — cloud security, web attacks, exploitation, detection
- **Cloud solutions architect** — availability → network design → cost → requirements → architecture review
- **Business development** — unit economics → market sizing → outreach → sales → negotiation
- **Build, secure & sell AI** — where they meet

Every skill runs the same loop: **learn → practise (graded) → explain it back → review later**, and the
daily planner picks what you do each day from what is due, unlocked and weak.

Free and open source under the [MIT License](LICENSE). It runs on your own computer and keeps your progress there.
Some skills are still marked "coming soon"; [contributions](CONTRIBUTING.md) are welcome.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node 20.9+ and, for the sandbox and labs, Docker. Use macOS, Linux or WSL.

```bash
git clone https://github.com/leminhson1996/luyenforge.git
cd luyenforge
./dev.sh
```

Open <http://127.0.0.1:3710>. The first start installs the dependencies, so it takes a few minutes.
First load fetches the code editor from a CDN, so it needs internet once.

Ports: `FORGE_API_PORT` (default 8710), `FORGE_WEB_PORT` (default 3710).

### Optional: the AI tutor and role-play simulator

The Socratic tutor, explain-back grading and the sales/negotiation role-plays run through the `claude`
command (Claude Code) and count against the account it is logged in to; no API key is needed. They are
optional: without it everything else works, and those features show a clear "set me up" message. To
enable them, install Claude Code, run `claude` once to log in, then restart LuyenForge. Set `FORGE_MODEL`
to change the model, or `FORGE_AI=off` to force them off.

To fit the explanations to you, describe yourself in `backend/data/learner.md`: what you know, what you
have forgotten, what you want to learn. It stays out of git, but is sent to Claude with your questions.

### Optional: Docker sandbox and labs

`./dev.sh` builds two images (`docker/build.sh`) if Docker is running:
- **forge-runner** sandboxes graded code exercises (no network, read-only fs, non-root, CPU/memory caps).
  Without it, the code runner uses a local subprocess — fine for your own code, but not a security boundary.
- **forge-lab** backs the hands-on security labs, which run as docker-compose projects on internal-only
  networks (no internet), with a terminal in your browser.

## What's in it

| Feature | Where |
|---|---|
| Daily plan, streak, track rotation | Today |
| Placement test (test out of what you know) | Placement |
| Lessons with four practice kinds | Lesson |
| — coding exercises (Monaco editor, pytest grading, hint ladder) | AI, cyber, cloud lessons |
| — model builder (write spreadsheet formulas, graded on hidden inputs) | BizDev, cloud lessons |
| — hands-on labs (browser terminal, capture the flag) | Labs |
| — role-plays (Claude plays a buyer/CFO with hidden facts; scored debrief) | Simulator |
| Vietnamese translation of a lesson (made once, then saved) | Lesson (top) |
| Select text to explain, translate or ask about it | Lesson |
| Socratic AI tutor (won't hand over the answer) | Lesson (bottom-right) |
| Explain-it-back, AI-graded with strengths and gaps | Lesson |
| Spaced-repetition flashcards (FSRS) | Review |
| Real-world weekly missions | Missions |
| Mastery, heatmap, weak spots, analytics | Progress |

## Layout

| Path | What |
|---|---|
| `curriculum/skills.yaml` | The skill graph: tracks, skills, prerequisites |
| `curriculum/placement.yaml` | Placement questions |
| `curriculum/<track>/<skill>/` | A lesson: `lesson.md`, `meta.yaml`, plus the practice files |
| `curriculum/scenarios/*.yaml` | Role-play scenarios (persona, hidden facts, rubric) |
| `curriculum/missions.yaml` | Weekly real-world missions |
| `backend/forge/` | FastAPI app (content, runner, labs, scheduler, AI, formulas, progress, main) |
| `backend/data/forge.db` | Your progress (SQLite, not in git). Delete it to start over. |
| `frontend/` | Next.js UI |
| `docker/` | Sandbox and lab images + `build.sh` |

## A practice is one of four kinds

In a lesson's `meta.yaml`, give exactly one of:
- `exercise:` — a Python exercise (`starter.py`, `tests/`, hints). Graded by pytest in the sandbox.
- `model:` — inputs and cells with reference formulas. Graded on the shown inputs **and** hidden cases,
  so a hard-coded number fails. Formulas are evaluated with a safe AST walker (`forge/formulas.py`).
- `lab:` — a `lab/docker-compose.yml` on internal-only networks. The backend generates a fresh flag per
  start and validates the compose file's isolation before running it (`forge/labs.py`).
- `scenario:` — the id of a file in `curriculum/scenarios/`. Claude plays the counterpart; a separate
  grader scores the transcript against the rubric.

## How progress is scored

- **Practice (60%)** — 100 for a pass, minus 15 per hint (floor 40); for role-plays, the debrief score.
- **Recall (40%)** — FSRS card stability vs. a 21-day target.
- With a graded explanation the split becomes 50 / 30 / 20 (practice / recall / explain).
- A skill is *practiced* once its practice passes (this unlocks what depends on it) and *mastered* at 80%,
  which needs the cards to stick.

## Security notes

- LuyenForge has no login; it relies on being reachable only from your machine. The backend enforces this: it
  answers only on localhost (defeats DNS rebinding) and refuses cross-site writes and WebSocket upgrades.
  Don't expose the ports to a network.
- Graded code runs in the Docker sandbox when available, otherwise locally. Only run your own code in
  local mode.
- Labs run offline on internal-only networks and are for your own learning. The attack content targets the
  lab's own throwaway containers; use these techniques only on systems you own or are authorised to test.

## Testing

```bash
cd backend && uv run pytest        # 31 tests: API, security, scheduler, grading, content
cd frontend && npx tsc --noEmit    # type-check
```

## Weekly rhythm

Mon/Sat cyber · Tue/Thu AI · Wed cloud · Fri business development · Sun catch-up. 75 min on weekdays, 150 at
weekends. Change it in `backend/forge/progress.py`.

## Adding content

Add the skill to `curriculum/skills.yaml`, create `curriculum/<track>/<skill-id>/` with `meta.yaml`,
`lesson.md`, `cards.yaml` and the practice files, and reload — content is re-read on every request.
`uv run pytest` checks the whole curriculum loads and is consistent.

## License

[MIT](LICENSE): use, change and share it freely, including commercially, as long as you keep the licence notice.
