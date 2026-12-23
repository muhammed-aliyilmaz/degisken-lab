"""Game state for one room (shared by the host screen and all phones).

Phases: lobby -> intro -> question -> reveal -> board -> intro ... -> end
intro is a short "get ready" screen; reveal turns into the leaderboard after REVEAL_S seconds,
the host moves on from the leaderboard.
Points: correct answer = 500 + up to 500 for speed (max 1000);
streak bonus +100 per answer in a row after the first, capped at +500.
"""
import random
import threading
import time
from collections import Counter
from dataclasses import dataclass, field

from topics import build_topic, groups_of

MAX_NAME = 16
INTRO_S = 3.5
REVEAL_S = 3


@dataclass
class Player:
    name: str
    avatar: str = ""
    score: int = 0
    prev_score: int = 0
    pos: int = 0       # place in the leaderboard order (0 = top)
    prev_pos: int = 0  # place before the last question (for the move animation)
    streak: int = 0
    best_streak: int = 0
    last_points: int = 0
    delta: int = 0  # rank change in the last question (+ = moved up)
    history: list = field(default_factory=list)


def points_for(correct, elapsed, limit, streak_before, double=False):
    """(total, base, speed, streak) for one answer."""
    if not correct:
        return 0, 0, 0, 0
    m = 2 if double else 1
    base, speed = 500 * m, int(round(500 * max(0.0, 1 - elapsed / limit))) * m
    streak = 100 * min(streak_before, 5) * m
    return base + speed + streak, base, speed, streak


def confusion_of(q, choice):
    """(true_type, chosen_type) when a wrong answer shows a type mix-up, else None."""
    if choice is None or choice == q["answer"]:
        return None
    if q["type"] is None:  # weekly questions are not about a variable type
        return None
    if q["mode"] in ("box", "detective", "trap"):
        return (q["type"], choice)
    if q["mode"] == "tf" and choice == "true":  # accepted a wrong claim
        return (q["type"], q["claim"])
    return None


class Room:
    def __init__(self, pin, lang="tr", n_per_type=3, seed=None, time_scale=1.0, topic="vars"):
        self.pin = pin
        self.lang = lang
        self.topic = topic
        self.created = time.time()
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.questions = build_topic(topic, self.seed, n_per_type)
        self.groups = groups_of(topic, self.questions)
        for q in self.questions:  # time_scale > 1 only for automated tests
            q["limit"] = round(q["limit"] * time_scale)
        self.phase = "lobby"
        self.qi = -1
        self.q_start = 0.0
        self.q_end = 0.0
        self.phase_t = time.time()
        self.players = {}
        self.answers = {}  # qi -> {name: (option, elapsed)}
        self.lock = threading.RLock()

    # ---------- reading ----------
    @property
    def q(self):
        return self.questions[self.qi] if 0 <= self.qi < len(self.questions) else None

    @property
    def n(self):
        return len(self.questions)

    def remaining(self):
        if self.phase != "question":
            return 0
        return max(0.0, self.q["limit"] - (time.time() - self.q_start))

    def question_left(self):
        """Seconds until the current question closes, the intro included (0 outside intro/question).
        The phones count down from this in the browser, so they need no rerun to show the clock."""
        if self.phase == "intro":
            return self.remaining_intro() + self.q["limit"]
        return self.remaining()

    def current_answers(self):
        return self.answers.get(self.qi, {})

    def counts(self):
        return Counter(opt for opt, _ in self.current_answers().values())

    def ranking(self):
        return sorted(self.players.values(), key=lambda p: (-p.score, p.name.lower()))

    def rank_of(self, name):
        """Shared rank for ties (1, 1, 3)."""
        me = self.players.get(name)
        if me is None:
            return None
        return 1 + sum(p.score > me.score for p in self.players.values())

    # ---------- actions ----------
    def join(self, name, avatar=""):
        name = " ".join(name.split())[:MAX_NAME]
        with self.lock:
            if not name:
                return None, "err_empty"
            if self.phase == "end":
                return None, "err_started"
            if name.lower() in (n.lower() for n in self.players):
                return None, "err_nick"
            self.players[name] = Player(name, avatar=avatar, pos=len(self.players), prev_pos=len(self.players))
            return name, None

    def start_question(self, idx):
        with self.lock:
            self.qi = idx
            self.answers.setdefault(idx, {})
            self._set("intro")

    def _set(self, phase, at=None):
        self.phase = phase
        self.phase_t = time.time() if at is None else at
        if phase == "question":
            self.q_start = self.phase_t

    def since(self):
        return time.time() - self.phase_t

    def remaining_intro(self):
        return max(0.0, INTRO_S - self.since()) if self.phase == "intro" else 0

    def start(self):
        with self.lock:
            if self.phase == "lobby":
                self.start_question(0)

    def submit(self, name, option):
        with self.lock:
            self.tick()  # the question may have opened (or closed) since the last rerun
            if self.phase != "question" or name not in self.players:
                return False
            ans = self.answers[self.qi]
            if name in ans or option not in self.q["options"]:
                return False
            ans[name] = (option, time.time() - self.q_start)
            return True

    def tick(self):
        """Move phases on: intro ends, time is up or everybody answered, auto advance.

        Phases follow the clock, not the moment somebody happens to call tick(): the question opens
        exactly INTRO_S after the intro began, so a late rerun does not shift the timing or speed points.
        """
        with self.lock:
            if self.phase == "intro" and self.since() >= INTRO_S:
                self._set("question", self.phase_t + INTRO_S)
            elif self.phase == "reveal" and self.since() >= REVEAL_S:
                self.show_board()
            if self.phase == "question" and (
                self.remaining() <= 0 or (self.players and len(self.current_answers()) >= len(self.players))
            ):
                self.reveal()

    def reveal(self):
        with self.lock:
            if self.phase != "question":
                return
            q = self.q
            ans = self.current_answers()
            before = {p.name: self.rank_of(p.name) for p in self.players.values()}
            for i, p in enumerate(self.ranking()):
                p.prev_pos, p.prev_score = i, p.score
            for p in self.players.values():
                choice, elapsed = ans.get(p.name, (None, None))
                correct = choice == q["answer"]
                pts, b, sp, sk = points_for(correct, elapsed or 0, q["limit"], p.streak, q.get("double", False))
                p.streak = p.streak + 1 if correct else 0
                p.best_streak = max(p.best_streak, p.streak)
                p.score += pts
                p.last_points = pts
                p.history.append(dict(qi=self.qi, choice=choice, correct=correct, points=pts, base=b, speed=sp, bonus=sk,
                                      group=q["group"], mode=q["mode"], confusion=confusion_of(q, choice)))
            for p in self.players.values():
                p.delta = before[p.name] - self.rank_of(p.name)
            for i, p in enumerate(self.ranking()):
                p.pos = i
            self._set("reveal")
            self.q_end = time.time()

    def show_board(self):
        with self.lock:
            if self.phase == "reveal":
                self._set("board")

    def next(self):
        with self.lock:
            if self.phase not in ("reveal", "board"):
                return
            if self.qi + 1 < self.n:
                self.start_question(self.qi + 1)
            else:
                self._set("end")


def report_card(player, groups):
    """Correct counts per group (variable type, subtopic or week) and the most frequent type confusion."""
    per = {g: [0, 0] for g in groups}
    conf = Counter()
    for h in player.history:
        per[h["group"]][1] += 1
        per[h["group"]][0] += h["correct"]
        if h["confusion"]:
            conf[h["confusion"]] += 1
    top = conf.most_common(1)[0] if conf else None
    return per, top


def class_summary(room):
    """Accuracy per group and the hardest question for the host's end screen."""
    per = {g: [0, 0] for g in room.groups}
    by_q = {}
    for p in room.players.values():
        for h in p.history:
            per[h["group"]][1] += 1
            per[h["group"]][0] += h["correct"]
            c, n = by_q.get(h["qi"], (0, 0))
            by_q[h["qi"]] = (c + h["correct"], n + 1)
    hardest = min(by_q, key=lambda k: by_q[k][0] / by_q[k][1]) if by_q else None
    if hardest is not None and by_q[hardest][0] == by_q[hardest][1]:
        hardest = None  # everybody got everything right
    return per, hardest, by_q
