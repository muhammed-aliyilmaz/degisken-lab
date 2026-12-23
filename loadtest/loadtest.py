#!/usr/bin/env python3
"""Realistic classroom load test for Değişken Lab.

Every student is a real Chromium tab with a phone screen. Students arrive one by one over
--join-window seconds, open the QR link (?pin=...), type a nickname key by key, sometimes pick an
avatar, press Join and then play: they read each question for a human think time, tap an answer, tap
again if nothing seems to happen (as people do), and some never answer. The teacher (host tab, laptop
screen) starts the game when everybody is in and presses "Next" a few seconds after each leaderboard.

A small probe inside each tab records, with timestamps, what the student actually sees: the game phase,
when the answer buttons become visible, the countdown number, and whether the answer was confirmed.

Measured:
  - page load and join time
  - start reach: teacher presses Start -> the game reaches each phone
  - question late: how late each phone shows the answer buttons (seconds of answer time lost)
  - tap -> confirmation time, repeated taps, answers lost (tapped but recorded as "no answer")
  - countdown freezes: the number on the phone does not change for more than 2 s
  - CPU of the Streamlit server (when it runs on this machine) and of the test machine itself

Usage (see loadtest/README.md):
  python loadtest/loadtest.py --url http://localhost:8501 --students 30
"""
import argparse
import asyncio
import json
import math
import random
import statistics
import sys
import time
from urllib.parse import urlparse

from playwright.async_api import TimeoutError as PWTimeout
from playwright.async_api import async_playwright

try:
    import psutil
except ImportError:  # CPU numbers are optional
    psutil = None

INTRO_S = 3.5  # engine.INTRO_S: Start/Next -> question opens this many seconds later
NAMES = ["Ayşe", "Mehmet", "Zeynep", "Ali", "Elif", "Can", "Defne", "Emre", "Selin", "Burak", "Ece", "Kerem",
         "Deniz", "Mert", "İrem", "Yusuf", "Naz", "Ömer", "Duru", "Arda"]
DEVICES = ["Pixel 7", "Galaxy S9+", "iPhone 13", "iPhone SE"]

PROBE = r"""
(() => {
  if (window.__lt) return;
  const L = window.__lt = {ev: [], timer: [], vis: -1, phase: null, q: null, conf: null};
  let lastTimer;
  function visibleQi() {
    for (const el of document.querySelectorAll('[class*="st-key-opt-"]')) {
      const m = /st-key-opt-[a-z]+-(\d+)/.exec(el.className);
      const b = m && el.querySelector('button');
      if (!b || !b.offsetParent || getComputedStyle(b).visibility !== 'visible') continue;
      return +m[1];
    }
    return -1;
  }
  function sample() {
    const now = Date.now();
    const s = document.querySelector('.dl-sig');
    const ph = s ? s.dataset.phase : null, q = s ? +s.dataset.q : null;
    if (ph !== L.phase || q !== L.q) { L.phase = ph; L.q = q; L.ev.push([now, 'phase', ph, q]); }
    const v = visibleQi();
    if (v !== L.vis) { L.vis = v; L.ev.push([now, 'vis', v]); }
    const t = document.querySelector('.dl-timer');
    const tt = t && t.offsetParent && getComputedStyle(t).visibility === 'visible' ? t.textContent.trim() : null;
    if (tt !== lastTimer) { lastTimer = tt; L.timer.push([now, tt]); }
    const fb = document.querySelector('.dl-fb'), sent = document.querySelector('.dl-wait.sent');
    const c = fb ? (fb.classList.contains('ok') ? 'ok' : (fb.querySelector('.yours') ? 'wrong' : 'none'))
                 : (sent ? 'sent' : null);
    if (c !== L.conf) { L.conf = c; L.ev.push([now, 'conf', c]); }
  }
  setInterval(sample, 100);
})();
"""


def now_ms():
    return time.time() * 1000


def pct(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def fmt_s(ms):
    return "  -  " if ms is None else f"{ms / 1000:5.2f} s"


class Shared:
    def __init__(self, n):
        self.joined = 0
        self.finished = 0
        self.stage = "join"
        self.start_click = None
        self.q_click = {}  # qi -> time the teacher pressed Start/Next for this question
        self.done = asyncio.Event()
        self.students = [dict(i=i, q={}, errors=[]) for i in range(n)]
        self.host = dict(taps={}, latency={})
        self.pages = {}  # i or "host" -> page


async def wait_js(page, expr, timeout_s):
    await page.wait_for_function(expr, timeout=timeout_s * 1000, polling=100)


async def tap_until(page, locator, done_expr, give_up_ms, retry_s=1.5):
    """Tap, and tap again every retry_s while done_expr is false (a person does the same)."""
    taps, first = 0, None
    while now_ms() < give_up_ms:
        try:
            await locator.click(timeout=max(200, min(retry_s * 1000, give_up_ms - now_ms())))
            taps += 1
            first = first or now_ms()
        except PWTimeout:
            pass
        try:
            await wait_js(page, done_expr, retry_s)
            return taps, first
        except PWTimeout:
            continue
    return taps, first


async def student(i, browser, args, base, pin, sh, rng):
    rec = sh.students[i]
    await asyncio.sleep(rng.uniform(0, args.join_window))
    dev = dict(PW.devices[DEVICES[i % len(DEVICES)]])
    dev.pop("default_browser_type", None)
    ctx = await browser.new_context(**dev, locale="tr-TR")
    await ctx.add_init_script(PROBE)
    page = await ctx.new_page()
    sh.pages[i] = page
    try:
        t0 = now_ms()
        await page.goto(f"{base}/?pin={pin}", timeout=90_000)
        nick = page.get_by_label("Nickname")
        await nick.wait_for(timeout=90_000)
        rec["load"] = now_ms() - t0
        await asyncio.sleep(rng.uniform(1, 3))  # reads the screen
        await nick.click()
        name = f"{rng.choice(NAMES)} {i + 1:02d}"
        await page.keyboard.type(name, delay=rng.uniform(70, 180))
        if rng.random() < 0.5:  # picks an avatar (a full app rerun)
            avs = page.locator('[class*="st-key-av-"] button')
            await avs.nth(rng.randrange(await avs.count())).click(timeout=30_000)
            await asyncio.sleep(rng.uniform(0.5, 2))
        t0 = now_ms()
        taps, _ = await tap_until(page, page.get_by_role("button", name="Join"),
                                  "!!document.querySelector('.dl-me')", now_ms() + 90_000, retry_s=5)
        if not await page.locator(".dl-me").count():
            raise RuntimeError("could not join")
        rec["join"], rec["join_taps"] = now_ms() - t0, taps
        sh.joined += 1
        speed = rng.uniform(0.6, 1.4)  # some students are faster than others
        for qi in range(args.questions):
            await wait_js(page, f"window.__lt.vis === {qi} || (window.__lt.q > {qi})", 600)
            if await page.evaluate("window.__lt.q") > qi:
                rec["q"][qi] = dict(missed=True)
                continue
            t_vis = now_ms()
            txt = await page.locator(".dl-timer").first.text_content()
            limit = int(txt) if txt and txt.strip().isdigit() else 15
            q = rec["q"][qi] = dict(limit=limit)
            seen_over = (f"(window.__lt.phase === 'reveal' || window.__lt.phase === 'board' || "
                         f"window.__lt.q > {qi})")
            if rng.random() >= args.no_answer:
                think = min(limit - 1.0, max(1.5, rng.lognormvariate(math.log(0.3 * limit * speed), 0.45)))
                await asyncio.sleep(max(0, think - (now_ms() - t_vis) / 1000))
                opts = await page.evaluate(f"""[...document.querySelectorAll('[class*="st-key-opt-"]')]
                    .map(e => (/st-key-opt-([a-z]+)-{qi}(\\s|$)/.exec(e.className) || [])[1]).filter(Boolean)""")
                if opts:
                    o = rng.choice(opts)
                    done = "['sent', 'ok', 'wrong'].includes(window.__lt.conf) || " + seen_over
                    taps, first = await tap_until(page, page.locator(f".st-key-opt-{o}-{qi} button"), done,
                                                  t_vis + limit * 1000)
                    q.update(taps=taps, t_tap=first)
                    if first:
                        q["t_conf"] = now_ms()
            await wait_js(page, seen_over, limit + 120)
            await asyncio.sleep(0.3)
            q["result"] = await page.evaluate("window.__lt.conf")
    except Exception as e:  # noqa: BLE001
        rec["errors"].append(f"{type(e).__name__}: {str(e).splitlines()[0][:160]}")
    sh.finished += 1
    await sh.done.wait()


async def host(browser, args, base, sh, start_students):
    ctx = await browser.new_context(viewport={"width": 1600, "height": 900})
    await ctx.add_init_script(PROBE)
    page = await ctx.new_page()
    sh.pages["host"] = page
    await page.goto(f"{base}/?role=host&topic={args.topic}", timeout=90_000)
    await page.locator(".dl-pin").wait_for(timeout=90_000)
    pin = (await page.locator(".dl-pin").text_content()).strip()
    print(f"Room PIN {pin}: {args.students} students arrive over {args.join_window:.0f} s ...", flush=True)
    start_students(pin)
    deadline = time.time() + args.join_window + 180
    while sh.joined < args.students and time.time() < deadline:
        await asyncio.sleep(0.5)
    print(f"{sh.joined}/{args.students} joined. Lobby idle for {args.lobby_idle:.0f} s, then Start.", flush=True)
    sh.stage = "lobby"
    await asyncio.sleep(args.lobby_idle)
    sh.stage = "game"
    for qi in range(args.questions):
        btn = ".st-key-host-start button" if qi == 0 else ".st-key-host-next button"
        if qi:
            await wait_js(page, f"window.__lt.phase === 'board' && window.__lt.q === {qi - 1}", 600)
            await asyncio.sleep(args.teacher_delay)
        t0 = now_ms()
        taps, first = await tap_until(page, page.locator(btn),
                                      f"window.__lt.q === {qi} && window.__lt.phase !== 'board'", t0 + 120_000, 3)
        sh.q_click[qi] = first
        sh.host["taps"][qi] = taps
        sh.host["latency"][qi] = now_ms() - first if first else None
        if qi == 0:
            sh.start_click = first
        print(f"  question {qi + 1}/{args.questions}: teacher tapped {taps}x, host screen reacted in "
              f"{fmt_s(sh.host['latency'][qi]).strip()}", flush=True)
    await wait_js(page, f"window.__lt.phase === 'board' && window.__lt.q === {args.questions - 1}", 600)
    sh.stage = "done"


def find_server_pid(url):
    if psutil is None:
        return None
    u = urlparse(url)
    if u.hostname not in ("localhost", "127.0.0.1", "0.0.0.0"):
        return None
    port = u.port or 80
    try:
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr.port == port and c.pid:
                return c.pid
    except (psutil.AccessDenied, PermissionError):
        pass
    for p in psutil.process_iter(["pid", "cmdline"]):
        if any("streamlit" in (a or "") for a in (p.info["cmdline"] or [])):
            return p.info["pid"]
    return None


async def cpu_sampler(pid, sh, out):
    if psutil is None:
        return
    proc = psutil.Process(pid) if pid else None
    if proc:
        proc.cpu_percent(None)
    psutil.cpu_percent(None)
    while sh.stage != "done":
        await asyncio.sleep(1)
        out.append(dict(stage=sh.stage, server=proc.cpu_percent(None) if proc else None,
                        rss=proc.memory_info().rss / 2**20 if proc else None, machine=psutil.cpu_percent(None)))


def analyse(sh, args, cpu):
    st = sh.students
    ok = [s for s in st if not s["errors"]]
    R = dict(students=args.students, joined=sh.joined, errors=[(s["i"], e) for s in st for e in s["errors"]])
    R["load"] = [s.get("load") for s in st]
    R["join"] = [s.get("join") for s in st]
    start_reach, late, conf, stalls, max_gap = [], [], [], 0, []
    taps_extra = lost = answered = missed = 0
    for s in st:
        ev = sh.pages_data.get(s["i"], {"ev": [], "timer": []})
        if sh.start_click:
            t = next((e[0] for e in ev["ev"] if e[1] == "phase" and e[3] == 0 and e[2] in ("intro", "question")), None)
            start_reach.append(t - sh.start_click if t else None)
        for qi, q in s["q"].items():
            if q.get("missed"):
                missed += 1
                continue
            t_vis = next((e[0] for e in ev["ev"] if e[1] == "vis" and e[2] == qi), None)
            if t_vis and sh.q_click.get(qi):
                late.append(t_vis - (sh.q_click[qi] + INTRO_S * 1000))
            if q.get("t_tap"):
                answered += 1
                taps_extra += max(0, q["taps"] - 1)
                t_c = next((e[0] for e in ev["ev"] if e[0] >= q["t_tap"] and e[1] == "conf"
                            and e[2] in ("sent", "ok", "wrong")), None)
                conf.append(t_c - q["t_tap"] if t_c else None)
                if q.get("result") == "none":
                    lost += 1
            if t_vis:  # countdown freezes while the question is open on this phone
                t_end = min(t_vis + (q["limit"] - 1) * 1000,
                            next((e[0] for e in ev["ev"] if e[0] > t_vis and e[1] == "phase"
                                  and e[2] in ("reveal", "board")), float("inf")))
                pts = [t for t, _ in ev["timer"] if t_vis < t < t_end]
                gaps = [b - a for a, b in zip([t_vis] + pts, pts + [t_end])]
                if gaps:
                    max_gap.append(max(gaps))
                    stalls += sum(g > 2000 for g in gaps)
    R.update(start_reach=start_reach, late=late, conf=conf, stalls=stalls, max_gap=max_gap,
             answered=answered, taps_extra=taps_extra, lost=lost, missed=missed, ok=len(ok),
             host=sh.host, cpu=cpu)
    return R


def report(R, args, pid):
    def row(name, xs, limit=None):
        p50, p95, mx = pct(xs, 50), pct(xs, 95), pct(xs, 100)
        bad = sum(x is None for x in xs)
        verdict = "" if limit is None else ("OK" if (p95 is not None and p95 <= limit and not bad) else "PROBLEM")
        extra = f"  ({bad} never)" if bad else ""
        print(f"  {name:<34}{fmt_s(p50)}  {fmt_s(p95)}  {fmt_s(mx)}  {verdict}{extra}")

    print("\n" + "=" * 78)
    print(f"RESULT: {R['students']} students, {args.questions} questions, {R['joined']} joined, "
          f"{len(R['errors'])} errors")
    print("=" * 78)
    print(f"  {'':<34}{'median':>7}  {'p95':>7}  {'worst':>7}")
    row("Page load (phone)", R["load"])
    row("Join (tap -> lobby)", R["join"], 3000)
    row("Start reaches phone", R["start_reach"], 3000)
    row("Question shown late", R["late"], 1500)
    row("Tap -> answer confirmed", R["conf"], 1500)
    row("Longest countdown pause", R["max_gap"], 2000)
    print(f"\n  Answers tapped: {R['answered']}   extra taps (nothing happened): {R['taps_extra']}   "
          f"answers LOST: {R['lost']}   questions missed entirely: {R['missed']}")
    print(f"  Countdown pauses > 2 s: {R['stalls']}")
    hl = [v for v in R["host"]["latency"].values() if v]
    print(f"  Teacher Start/Next -> host screen: worst {fmt_s(max(hl) if hl else None).strip()}, "
          f"extra taps {sum(max(0, t - 1) for t in R['host']['taps'].values())}")
    cpu = R["cpu"]
    if cpu:
        for stage in ("lobby", "game"):
            xs = [c["server"] for c in cpu if c["stage"] == stage and c["server"] is not None]
            ms = [c["machine"] for c in cpu if c["stage"] == stage]
            if xs:
                print(f"  Server CPU {stage:<5}: avg {statistics.mean(xs):4.0f}%  p95 {pct(xs, 95):4.0f}% "
                      f"(100% = one full core)   whole machine avg {statistics.mean(ms):3.0f}%")
            elif ms:
                print(f"  Whole machine CPU {stage}: avg {statistics.mean(ms):3.0f}%")
        rss = [c["rss"] for c in cpu if c["rss"]]
        if rss:
            print(f"  Server memory: max {max(rss):.0f} MB")
        mach = [c["machine"] for c in cpu if c["stage"] == "game"]
        if mach and pid and statistics.mean(mach) > 85:
            print("\n  WARNING: this machine was over 85% busy. The browsers compete with the server, so the numbers"
                  "\n  are worse than a real class. Run the students on another computer (see README).")
    for i, e in R["errors"][:10]:
        print(f"  student {i + 1}: {e}")
    fails = []
    for key, lim in (("join", 3000), ("start_reach", 3000), ("late", 1500), ("conf", 1500), ("max_gap", 2000)):
        xs = R[key]
        if any(x is None for x in xs) or (pct(xs, 95) or 0) > lim:
            fails.append(key)
    if R["lost"] or R["errors"] or R["joined"] < R["students"]:
        fails.append("lost/errors")
    print("\nVERDICT:", "PASS, this class size works" if not fails else "FAIL (" + ", ".join(fails) + ")")
    return not fails


async def main():
    global PW
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://localhost:8501", help="app address as students open it")
    ap.add_argument("--students", type=int, default=30)
    ap.add_argument("--questions", type=int, default=4, help="questions to play (the full game is 14)")
    ap.add_argument("--topic", default="mixed", help="mixed, w1 ... w7 or vars (app/topics.py)")
    ap.add_argument("--join-window", type=float, default=45, help="students arrive over this many seconds")
    ap.add_argument("--lobby-idle", type=float, default=15, help="everybody waits in the lobby this long")
    ap.add_argument("--teacher-delay", type=float, default=5, help="seconds on the leaderboard before Next")
    ap.add_argument("--no-answer", type=float, default=0.1, help="share of questions a student lets time out")
    ap.add_argument("--server-pid", type=int, help="Streamlit process id (found automatically on localhost)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--headed", action="store_true", help="show the browsers")
    ap.add_argument("--out", default="loadtest-result.json")
    args = ap.parse_args()
    base = args.url.rstrip("/")
    rng = random.Random(args.seed)
    sh = Shared(args.students)
    pid = args.server_pid or find_server_pid(base)
    print(f"Server process: {pid or 'not on this machine (CPU not measured)'}")
    cpu = []
    async with async_playwright() as p:
        PW = p
        browser = await p.chromium.launch(headless=not args.headed)
        tasks = []

        def start_students(pin):
            for i in range(args.students):
                tasks.append(asyncio.create_task(
                    student(i, browser, args, base, pin, sh, random.Random(rng.random()))))

        sampler = asyncio.create_task(cpu_sampler(pid, sh, cpu))
        try:
            await host(browser, args, base, sh, start_students)
        except Exception as e:  # noqa: BLE001
            print(f"HOST FAILED: {type(e).__name__}: {str(e).splitlines()[0]}")
            sh.stage = "done"
        t_end = time.time() + 30  # let the phones catch up with the last leaderboard
        while sh.finished < len(tasks) and time.time() < t_end:
            await asyncio.sleep(0.5)
        sh.pages_data = {}
        for k, pg in sh.pages.items():
            try:
                sh.pages_data[k] = await pg.evaluate("({ev: window.__lt.ev, timer: window.__lt.timer})")
            except Exception:  # noqa: BLE001
                pass
        sh.done.set()
        await asyncio.gather(*tasks, return_exceptions=True)
        await sampler
        await browser.close()
    R = analyse(sh, args, cpu)
    ok = report(R, args, pid)
    with open(args.out, "w") as f:
        json.dump(dict(args=vars(args), result=R, students=sh.students), f, indent=1, default=str)
    print(f"Details: {args.out}")
    sys.exit(0 if ok else 1)


PW = None
if __name__ == "__main__":
    asyncio.run(main())
