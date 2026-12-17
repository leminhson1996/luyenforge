"""Spaced repetition scheduling with FSRS (v4.5 formulas, default parameters).

Each card has a *stability* S (days until recall probability drops to 90%) and
a *difficulty* D (1 easy … 10 hard). A review updates both from the grade and
from how much the memory had decayed at review time. The next interval is the
number of days after which recall is predicted to fall to TARGET_RETENTION.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta

AGAIN, HARD, GOOD, EASY = 0, 1, 2, 3
MATURE_DAYS = 21  # a card whose stability reaches this counts as retained
TARGET_RETENTION = 0.9
MAX_INTERVAL = 365

# FSRS-4.5 default parameters
W = [0.4872, 1.4003, 3.7145, 13.8206, 5.1618, 1.2298, 0.8975, 0.031, 1.6474,
     0.1367, 1.0461, 2.1072, 0.0793, 0.3246, 1.587, 0.2272, 2.8755]
DECAY = -0.5
FACTOR = 19 / 81  # makes retrievability exactly 0.9 when elapsed == stability


@dataclass
class CardState:
    stability: float = 0.0
    difficulty: float = 0.0
    reps: int = 0
    lapses: int = 0
    due: date | None = None
    last_review: date | None = None

    @property
    def interval_days(self) -> float:
        return self.stability


def retrievability(elapsed_days: float, stability: float) -> float:
    if stability <= 0:
        return 0.0
    return (1 + FACTOR * max(0.0, elapsed_days) / stability) ** DECAY


def next_interval(stability: float, retention: float = TARGET_RETENTION) -> int:
    days = stability / FACTOR * (retention ** (1 / DECAY) - 1)
    return int(min(MAX_INTERVAL, max(1, round(days))))


def _clamp_difficulty(d: float) -> float:
    return min(10.0, max(1.0, d))


def _initial_difficulty(g: int) -> float:
    return _clamp_difficulty(W[4] - (g - 3) * W[5])


def schedule(state: CardState, grade: int, today: date) -> CardState:
    if grade not in (AGAIN, HARD, GOOD, EASY):
        raise ValueError("grade must be 0 (again), 1 (hard), 2 (good) or 3 (easy)")
    g = grade + 1  # FSRS grades are 1..4

    if state.reps == 0 and state.stability <= 0:
        # first ever review
        stability = W[g - 1]
        difficulty = _initial_difficulty(g)
        lapses = state.lapses + (1 if grade == AGAIN else 0)
    else:
        s, d = max(state.stability, 0.1), state.difficulty or _initial_difficulty(3)
        elapsed = (today - state.last_review).days if state.last_review else round(s)
        r = retrievability(elapsed, s)
        # difficulty drifts with the grade and reverts slowly towards the default
        difficulty = _clamp_difficulty(W[7] * _initial_difficulty(3) + (1 - W[7]) * (d - W[6] * (g - 3)))
        lapses = state.lapses
        if grade == AGAIN:
            lapses += 1
            stability = min(s, W[11] * d ** -W[12] * ((s + 1) ** W[13] - 1) * math.exp(W[14] * (1 - r)))
        elif elapsed == 0:
            # reviewed again the same day (after a lapse): no spacing, so no growth
            stability = s
        else:
            growth = (
                math.exp(W[8]) * (11 - d) * s ** -W[9] * (math.exp(W[10] * (1 - r)) - 1)
                * (W[15] if grade == HARD else 1.0) * (W[16] if grade == EASY else 1.0)
            )
            stability = s * (1 + growth)

    stability = round(max(0.1, stability), 3)
    if grade == AGAIN:
        # forgotten: show it again in this session
        return CardState(stability, round(difficulty, 3), 0, lapses, today, today)
    return CardState(
        stability, round(difficulty, 3), state.reps + 1, lapses,
        today + timedelta(days=next_interval(stability)), today,
    )
