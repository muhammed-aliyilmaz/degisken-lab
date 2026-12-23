"""Değişken Lab / Variable Lab: live classroom quiz on biostatistics.

Run:  streamlit run streamlit_app.py
Routes (query params): ?role=host  projector screen
                       ?pin=1234   phone (join)  |  ?role=solo  practise alone
                       ?role=set   practise alone, the same questions for everyone (?set=2 for another set)
Topic: &topic=mixed | w1 ... w7 | vars (topics.TOPICS). host and solo ask for a topic when it is missing;
       ?role=set without a topic is the original variable-types set, so links shared earlier still work.
Optional secret: host_password in .streamlit/secrets.toml
"""
import base64
import html
import io
import random
import socket
import threading
import time
from pathlib import Path
from urllib.parse import quote, urlparse

import streamlit as st

from art import TYPE_COLOR, arrow, confetti, flame, joje, shape, avatar, burst, AVATARS, AVATAR_NAME
from bank import ITEM_BY_ID, TYPES
from engine import INTRO_S, REVEAL_S, Room, class_summary, report_card
from i18n import (LANGS, MODE_NAME, TYPE_NAME, examples_text, group_name, item_name, option_label, t,
                  tf_statement, topic_name, values, why_text)
from topics import COMMITTEES, TOPICS

HERE = Path(__file__).parent
ROOM_TTL = 6 * 3600
# Every rerun of a fragment costs the server about the same CPU whatever it draws (Streamlit overhead),
# and all sessions share one Python process. So phones rerun rarely: the countdown runs in the browser,
# the next question is sent during the "get ready" screen and opened by the browser on time, and a tap
# reruns at once anyway. The single host screen keeps a 1 s rerun.
PHONE_POLL_S = 2.5
HOST_POLL_S = 1
# "Same questions for everyone": a question set is fully determined by its seed (topics.build_topic draws
# every random choice from one seeded generator), so set n gives every device the same questions in the
# same order, table values included. Changing SET_SEED_BASE changes every set.
SET_SEED_BASE = 1000
MAX_SET = 9999
OPT_CLASS = {"nom": "c-nom", "ord": "c-ord", "dis": "c-dis", "con": "c-con",
             "true": "c-ink", "false": "c-paper", "a": "c-paper", "b": "c-paper", "c": "c-paper", "d": "c-paper"}
LIQUID = {"nom": "var(--nom)", "ord": "var(--ord)", "dis": "var(--dis)", "con": "var(--con)",
          "true": "var(--con)", "false": "var(--ink-3)", "a": "var(--ord)", "b": "var(--ord)",
          "c": "var(--ord)", "d": "var(--ord)"}

st.set_page_config(page_title="Değişken Lab", page_icon=str(HERE / "favicon.png"), layout="wide",
                   initial_sidebar_state="collapsed")


# ---------------------------------------------------------------- shared state
@st.cache_resource
def registry():
    return {"rooms": {}, "lock": threading.Lock()}


def new_room(lang, topic, time_scale=1.0):
    reg = registry()
    with reg["lock"]:
        now = time.time()
        for pin in [p for p, r in reg["rooms"].items() if now - r.created > ROOM_TTL]:
            del reg["rooms"][pin]
        pin = str(random.randint(1000, 9999))
        while pin in reg["rooms"]:
            pin = str(random.randint(1000, 9999))
        reg["rooms"][pin] = Room(pin, lang, time_scale=time_scale, topic=topic)
        return reg["rooms"][pin]


def get_room(pin):
    return registry()["rooms"].get(str(pin).strip())


# ---------------------------------------------------------------- style + effects
def _svg_uri(svg):
    return "url(\"data:image/svg+xml," + quote(svg) + "\")"


@st.cache_data
def css(_mtime):
    faces = []
    for fam, stem, w in [("Bricolage Grotesque", "bricolage-grotesque", "200 800"), ("Figtree", "figtree", "300 900")]:
        for part in ("latin", "latin-ext"):
            b64 = base64.b64encode((HERE / "fonts" / f"{stem}-{part}.woff2").read_bytes()).decode()
            faces.append(f'@font-face{{font-family:"{fam}";font-weight:{w};font-display:swap;'
                         f'src:url(data:font/woff2;base64,{b64}) format("woff2")}}')
    # answer-button glyphs as authored SVG (white on colour, ink on saffron)
    glyph = {}
    for ty in TYPES:
        col = "#14213D" if ty == "dis" else "#ffffff"
        glyph[ty] = shape(ty, 24, col).replace('class="shp" ', 'xmlns="http://www.w3.org/2000/svg" ')
    glyph["true"] = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M4 12.5 L9.5 18 L20 6.5" '
                     'fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    glyph["false"] = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M6 6 L18 18 M18 6 L6 18" '
                      'fill="none" stroke="#14213D" stroke-width="3.4" stroke-linecap="round"/></svg>')
    rules = "".join(f'[class*="st-key-opt-{k}-"] button::before{{background-image:{_svg_uri(v)}}}'
                    for k, v in glyph.items())
    rules += "".join(f'[class*="st-key-opt-{k}-"] button::before{{content:"{k.upper()}"}}' for k in "abcd")
    rules += "".join(f'.st-key-av-{a} button::before{{background-image:{_svg_uri(avatar(a, 56).replace("<svg ", "<svg xmlns=\'http://www.w3.org/2000/svg\' ", 1))}}}'
                     for a in AVATARS)
    return "<style>" + "".join(faces) + (HERE / "style.css").read_text() + rules + "</style>"


FX_JS = """<script>
(function(){
 if (window.__dlfx) return; window.__dlfx = 1;
 var AC = window.AudioContext || window.webkitAudioContext, ctx = null, last = {};
 document.addEventListener('pointerdown', function(){
   if (!ctx && AC) ctx = new AC(); if (ctx && ctx.state === 'suspended') ctx.resume(); }, true);
 function tone(f, t0, d, type, g){ if (!ctx || ctx.state !== 'running') return;
   var o = ctx.createOscillator(), v = ctx.createGain(), n = ctx.currentTime + t0;
   o.type = type || 'triangle'; o.frequency.value = f;
   v.gain.setValueAtTime(0.0001, n); v.gain.exponentialRampToValueAtTime(g || 0.18, n + 0.015);
   v.gain.exponentialRampToValueAtTime(0.0001, n + d);
   o.connect(v); v.connect(ctx.destination); o.start(n); o.stop(n + d + 0.05); }
 function seq(fs, step, d, type, g){ fs.forEach(function(f, i){ tone(f, i * step, d, type, g); }); }
 var S = {
   intro: function(){ seq([392, 523, 659, 784], 0.11, 0.28); },
   tick: function(){ tone(988, 0, 0.07, 'square', 0.05); },
   reveal: function(){ seq([523, 659, 784, 1047], 0.08, 0.55); },
   board: function(){ seq([659, 784], 0.1, 0.25); },
   end: function(){ seq([523, 659, 784, 659, 784, 1047, 1319], 0.13, 0.5); },
   ok: function(){ seq([784, 1175], 0.09, 0.35); },
   no: function(){ seq([330, 247], 0.15, 0.4, 'sawtooth', 0.07); }
 };
 // countdowns run here: .dl-clock[data-left] = seconds until the question closes when it was drawn
 var ends = new WeakMap(), shownLast = null;
 function clocks(snd, phase){
   var now = performance.now(), up = false;
   document.querySelectorAll('.dl-clock').forEach(function(el){
     var d = el.dataset, c = ends.get(el);
     if (!c || c.src !== d.left) { c = {src: d.left, end: now + 1000 * +d.left}; ends.set(el, c); }
     var left = Math.max(0, (c.end - now) / 1000), lim = +d.limit, shown = Math.min(lim, Math.ceil(left));
     var t = el.querySelector('.dl-timer'), f = el.querySelector('.dl-fuse'), i = f && f.querySelector('i');
     if (t && t.textContent !== String(shown)) t.textContent = shown;
     if (t) t.classList.toggle('hot', left <= 5);
     if (f) f.classList.toggle('hot', left <= 5);
     if (i) i.style.width = (100 * Math.min(1, left / lim)).toFixed(1) + '%';
     if (phase === 'question' && left <= 0) up = true;
     if (el.offsetParent && left < lim && shown !== shownLast) {
       shownLast = shown; if (snd && shown <= 5 && shown > 0) S.tick(); }
   });
   document.body.classList.toggle('dl-timeup', up);
   // gates: the next question is drawn during the intro and shown by the browser when the intro ends
   document.querySelectorAll('.dl-gate').forEach(function(g){
     var box = g.closest('[class*="st-key-gate-"]'); if (!box) return;
     var c = ends.get(g);
     if (!c || c.src !== g.dataset.left) { c = {src: g.dataset.left, end: now + 1000 * +g.dataset.left}; ends.set(g, c); }
     var open = now >= c.end;
     box.classList.toggle(g.dataset.mode === 'show' ? 'dl-held' : 'dl-gone', g.dataset.mode === 'show' ? !open : open);
   });
 }
 function check(){
   var el = document.querySelector('.dl-sig'); if (!el) return;
   var d = el.dataset, key = d.phase + '|' + d.q + '|' + (d.fb || ''), snd = d.sound === '1';
   clocks(snd, d.phase);
   if (key !== last.key) {
     var first = last.key === undefined; last.key = key;
     if (!first) {
       if (snd && S[d.phase] && !d.fb) S[d.phase]();
       if (d.fb) { if (navigator.vibrate) navigator.vibrate(d.fb === 'ok' ? [45] : [90, 60, 90]);
                   if (snd) (d.fb === 'ok' ? S.ok : S.no)(); }
     }
   }
 }
 new MutationObserver(check).observe(document.body, {subtree: true, childList: true, attributes: true,
   attributeFilter: ['data-phase', 'data-left', 'data-q', 'data-fb', 'data-sound']});
 setInterval(check, 100);
})();
</script>"""


def md(s):
    st.markdown(s, unsafe_allow_html=True)


def esc(s):
    return html.escape(str(s))


def signal(room, sound, fb=""):
    md(f'<div class="dl-sig" data-phase="{room.phase}" data-q="{room.qi}" '
       f'data-sound="{1 if sound else 0}" data-fb="{fb}"></div>')


def gate(left, mode):
    """Marker read by FX_JS: 'show' keeps its container hidden for `left` s, 'hide' removes it after."""
    md(f'<div class="dl-gate" data-left="{left:.2f}" data-mode="{mode}"></div>')


# ---------------------------------------------------------------- language + top bar
UI_LANGS = ("en",)  # English only for now; add "tr" back to show the language switch


def lang():
    if "lang" not in st.session_state or st.session_state.lang not in UI_LANGS:
        q = st.query_params.get("lang")
        st.session_state.lang = q if q in UI_LANGS else UI_LANGS[0]
    return st.session_state.lang


def brand_html(L):
    shapes = "".join(shape(ty, 18) for ty in TYPES)
    return f'<div class="dl-brand"><span class="sh">{shapes}</span>{t(L, "app")}</div>'


def go_home():
    for k in ("host_pin", "pin", "me", "solo", "host_ok"):
        st.session_state.pop(k, None)
    st.query_params.clear()


def top_bar(role):
    L = lang()
    with st.container(key="topbar"):
        top_bar_body(L, role)


def top_bar_body(L, role):
    c1, c2 = st.columns([3, 2], vertical_alignment="center")
    with c1:
        md(brand_html(L))
    with c2, st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
        if role is not None:
            st.session_state.setdefault("sound", role == "host")
            st.toggle(":material/volume_up:", key="sound")
        st.session_state.lang_w = L

        def set_lang():  # noqa: E306
            if st.session_state.lang_w in LANGS:
                st.session_state.lang = st.session_state.lang_w

        if len(UI_LANGS) > 1:
            st.segmented_control(t(L, "lang"), list(UI_LANGS), format_func=lambda k: k.upper(), key="lang_w",
                                 on_change=set_lang, label_visibility="collapsed", width="content")
        if role is not None:
            st.button(t(L, "back").replace("← ", ""), icon=":material/home:", type="tertiary", on_click=go_home,
                      key="home-btn")


# ---------------------------------------------------------------- question rendering
def fmt(v):
    return f"{v:.1f}" if isinstance(v, float) else str(v)


def sheet_html(L, q):
    it = ITEM_BY_ID[q["item"]]
    row = it.get("row_" + L, "Hasta" if L == "tr" else "Patient")
    if q["type"] in ("nom", "ord"):
        vals = values(L, q["item"])
        cells = [str(i + 1) if q.get("coded") else vals[i] for i in q["rows"]]
    else:
        cells = [fmt(v) for v in q["rows"]]
    body = "".join(f"<tr><td>{esc(row)} {i}</td><td>{esc(c)}</td></tr>" for i, c in enumerate(cells, 1))
    cap = ""
    if q.get("coded"):
        vals = values(L, q["item"])
        cap = t(L, "coding") + ": " + ", ".join(f"{i + 1} = {esc(v)}" for i, v in enumerate(vals))
    elif "mean" in q:
        cap = f'{t(L, "mean")} = {q["mean"]:.2f}'
    cap = f'<div class="cap">{cap}</div>' if cap else ""
    return (f'<div class="dl-sheet"><table><tr><th>{esc(row)}</th><th>{esc(it[L])}</th></tr>{body}</table>'
            f'{cap}</div>')


def examples_html(L, q):
    return (f'<p class="ex"><span>{t(L, "examples")}</span>{esc(examples_text(L, q["item"]))}</p>')


def table_html(table):
    head, rows = table
    tr = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows)
    return (f'<div class="dl-sheet multi"><table><tr>{"".join(f"<th>{esc(h)}</th>" for h in head)}</tr>'
            f'{tr}</table></div>')


def question_html(L, q):
    mode = q["mode"]
    ask = t(L, "ask_" + mode)
    stamp = ""  # the trap is not announced before answering
    if "text" in q:  # weekly question
        inner = f'<p class="stmt long">{esc(q["text"])}</p>' + (table_html(q["table"]) if q["table"] else "")
    elif mode == "box":
        inner = f'<h2>{esc(item_name(L, q["item"]))}</h2>{examples_html(L, q)}'
    elif mode in ("detective", "trap"):
        inner = sheet_html(L, q)
    elif mode == "tf":
        inner = f'<p class="stmt">{esc(tf_statement(L, q))}</p>{examples_html(L, q)}'
    else:  # ladder
        vals = values(L, q["item"])
        chips = "".join(f"<span>{esc(vals[i])}</span>" for i in q["chips"])
        inner = f'<h2>{esc(item_name(L, q["item"]))}</h2><div class="dl-chips">{chips}</div>'
    return (f'<div class="dl-sticker dl-card tilt-l"><div class="dl-tape"></div>{stamp}'
            f'<p class="ask">{esc(ask)}</p>{inner}</div>')


def topline_html(L, room, extra=""):
    """Question bar; the browser counts the clock down from data-left (FX_JS), the server only sets it."""
    q = room.q
    left = room.question_left()
    rem = min(q["limit"], left)
    pct = 100 * rem / q["limit"]
    hot = " hot" if rem <= 5 else ""
    return (f'<div class="dl-top dl-clock" data-left="{left:.2f}" data-limit="{q["limit"]}">'
            f'<span class="dl-chip">{t(L, "q_of", i=room.qi + 1, n=room.n)}</span>'
            f'<span class="dl-mode">{MODE_NAME[L][q["mode"]]}</span>'
            f'<div class="dl-fuse{hot}"><i style="width:{pct:.0f}%"></i></div>'
            f'<span class="dl-timer num{hot}">{int(rem + 0.999)}</span>{extra}</div>'
            + (f'<div class="dl-double">{t(L, "double")}</div>' if q.get("double") else ""))


def why_html(L, q, mascot=True):
    title, parts = why_text(L, q)
    if "text" in q:
        # the title is the answer itself; the question is repeated where it is not on the screen already
        key = f'<b class="key">{q["answer"].upper()}</b>' if "labels" in q else ""
        asked = "" if mascot else f'<p class="asked">{esc(q["text"])}</p>'
        jo = f'<div class="why-joje">{joje("party", None, level=0.5, size=96)}</div>' if mascot else ""
        return (f'<div class="dl-sticker dl-why">{jo}{asked}<p class="q">{t(L, "answer_is")}</p>'
                f'<h3>{key}{esc(title)}</h3>' + "".join(f"<p>{esc(p)}</p>" for p in parts) + "</div>")
    ps = "".join(f"<p>{esc(p)}</p>" for p in parts)
    ans = q["answer"]
    icon = shape(ans, 18, "#fff" if ans != "dis" else "#14213D") if ans in TYPES else ""
    pill = f'<span class="dl-pill {OPT_CLASS[ans]}">{icon}{esc(option_label(L, q, ans))}</span>'
    if q["mode"] == "ladder":
        pill = f'<span class="dl-pill c-paper">{esc(option_label(L, q, ans))}</span>'
    jo = f'<div class="why-joje">{joje("party", q["type"], level=0.5, size=96)}</div>' if mascot else ""
    if q["mode"] == "trap":
        jo += f'<div class="dl-stamp why-stamp">{t(L, "trap_badge")}</div>'
    return (f'<div class="dl-sticker dl-why">{jo}<p class="q"><i aria-hidden="true">?</i>{t(L, "why")}</p>'
            f'<h3>{esc(title)}</h3>{ps}<p class="ans">{t(L, "statement" if q["mode"] == "tf" else "answer_is")}: {pill}</p></div>')


def reveal_prompt(L, q):
    if q["mode"] == "tf" or "text" in q:
        return tf_statement(L, q)
    return item_name(L, q["item"])


def tubes_html(L, q, counts):
    mx = max(counts.values(), default=0) or 1
    out = []
    for opt in q["options"]:
        n = counts.get(opt, 0)
        cls = "win" if opt == q["answer"] else "dim"
        if q["mode"] == "ladder" or "labels" in q:
            label = opt.upper()
        elif opt in TYPES:
            label = shape(opt, 18) + esc(option_label(L, q, opt))
        else:
            label = esc(option_label(L, q, opt))
        out.append(f'<div class="dl-tube {cls}"><span class="cnt num">{n}</span><div class="dl-glass">'
                   f'<div class="dl-liquid" style="--h:{90 * n / mx:.0f}%;background:{LIQUID[opt]}"></div></div>'
                   f'<span class="lab">{label}</span></div>')
    return f'<div class="dl-rack">{"".join(out)}</div>'


def tiles_html(L, q):
    lettered = q["mode"] == "ladder" or "labels" in q
    cols = 2 if q["mode"] == "tf" or lettered else 4
    tiles = []
    for o in q["options"]:
        if o in TYPES:
            icon = shape(o, 34, "#14213D" if o == "dis" else "#fff")
        elif lettered:
            icon = f'<b class="key">{o.upper()}</b>'
        else:
            icon = ""
        small = " small" if lettered else ""
        tiles.append(f'<div class="dl-tile{small} {OPT_CLASS[o]}">{icon}<span>{esc(option_label(L, q, o))}</span></div>')
    return f'<div class="dl-tiles" style="--cols:{cols}">{"".join(tiles)}</div>'


def board_html(L, room, me=None, top=5, deltas=True):
    """Rows are drawn in the new order and slide in from the old place (prev_pos); scores count up."""
    rows = []
    for i, p in enumerate(room.ranking()[:top], 1):
        mine = " me" if p.name == me else ""
        streak = f'<span class="stk">{flame(20)}{p.streak}</span>' if p.streak >= 2 else ""
        gain = f'<span class="gain num">+{p.last_points}</span>' if deltas and p.last_points else ""
        dl = arrow(p.delta, 18) if deltas else ""
        move = max(-6, min(6, p.prev_pos - p.pos)) if deltas else 0
        up = " up" if move > 0 else ""
        start = p.prev_score if deltas else p.score
        rows.append(f'<div class="dl-row{mine}{up}" style="--i:{i};--from:{move}">'
                    f'<span class="r num">{room.rank_of(p.name)}</span>{avatar(p.avatar, 46)}'
                    f'<span class="nm">{esc(p.name)}</span>{dl}{streak}{gain}'
                    f'<span class="sc num" style="--a:{start};--b:{p.score}" aria-label="{p.score}"></span></div>')
    return f'<div class="dl-board{" moving" if deltas else ""}">{"".join(rows)}</div>'


def bars_html(L, per):
    out = []
    for g, (c, n) in per.items():
        pct = 100 * c / n if n else 0
        typed = g in TYPES
        out.append(f'<div class="dl-bar{"" if typed else " wide"}">'
                   f'<span class="nm">{shape(g, 16) if typed else ""}{esc(group_name(L, g))}</span>'
                   f'<span class="tr"><i style="width:{pct:.0f}%;background:var(--{g if typed else "ord"})"></i></span>'
                   f'<span class="v num">{c}/{n}</span></div>')
    return "".join(out)


def advice(L, room, per, top):
    """One line under the bars: the type confusion (variable-types game) or the weakest topic."""
    if room.topic == "vars":
        return (t(L, "confused", a=TYPE_NAME[L][top[0][0]], b=TYPE_NAME[L][top[0][1]], n=top[1])
                if top else t(L, "no_confusion"))
    played = {g: v for g, v in per.items() if v[1]}
    g = min(played, key=lambda g: (played[g][0] / played[g][1], -played[g][1]))
    c, n = played[g]
    return t(L, "review", g=group_name(L, g), c=c, n=n) if c < n else t(L, "all_right")


def report_html(L, room, player):
    per, top = report_card(player, room.groups)
    correct = sum(h["correct"] for h in player.history)
    conf = advice(L, room, per, top)
    label = t(L, "per_type" if room.topic == "vars" else "per_topic")
    return (f'<div class="dl-sticker dl-rep"><h3>{t(L, "report")}</h3>'
            f'<div class="kpis"><div><b class="num">{player.score}</b><span>{t(L, "score")}</span></div>'
            f'<div><b class="num">{correct}/{len(player.history)}</b><span>{t(L, "total_correct")}</span></div>'
            f'<div><b class="num">{player.best_streak}</b><span>{t(L, "best_streak")}</span></div></div>'
            f'<p class="lbl">{label}</p>{bars_html(L, per)}<p class="conf">{esc(conf)}</p></div>')


def intro_html(L, room, big=False):
    q = room.q
    size = 190 if big else 120
    gone = INTRO_S - room.remaining_intro()  # redrawn intros continue the bar where it is
    return (f'<div class="dl-intro{" big" if big else ""}">{joje("think", None, size=size)}'
            f'<div><span class="dl-chip">{t(L, "q_of", i=room.qi + 1, n=room.n)}</span>'
            f'<h1>{MODE_NAME[L][q["mode"]]}</h1><p>{t(L, "get_ready")}</p>'
            + (f'<div class="dl-double">{t(L, "double")}</div>' if q.get("double") else "") +
            f'<div class="dl-count"><i style="animation-duration:{INTRO_S}s;animation-delay:-{gone:.2f}s"></i></div></div></div>')


# ---------------------------------------------------------------- answer buttons (phone / solo)
def answer_buttons(L, room, name):
    q = room.q
    opts = q["options"]

    def send(opt):
        room.submit(name, opt)

    with st.container(key=f"grid-{q['mode']}-{room.qi}"):
        if q["mode"] == "ladder" or "labels" in q:
            for o in opts:
                with st.container(key=f"opt-{o}-{room.qi}"):
                    st.button(option_label(L, q, o), key=f"b-{o}-{room.qi}", on_click=send, args=(o,), width="stretch")
            return
        for row in (opts[:2], opts[2:]):
            if not row:
                continue
            cols = st.columns(2)
            for col, o in zip(cols, row):
                with col, st.container(key=f"opt-{o}-{room.qi}"):
                    st.button(option_label(L, q, o), key=f"b-{o}-{room.qi}", on_click=send, args=(o,), width="stretch")


def last_history(player, qi):
    return next((h for h in reversed(player.history) if h["qi"] == qi), None)


def result_html(L, room, p):
    h = last_history(p, room.qi)
    rank = room.rank_of(p.name)
    rk = room.ranking()
    mates = [o.name for o in rk if o.score == p.score and o.name != p.name]
    if rank == 1:
        pos = t(L, "tied", name=mates[0]) if mates else t(L, "lead")
    else:
        ahead = rk[rank - 2]
        d = ahead.score - p.score
        pos = t(L, "behind", name=ahead.name, d=d) if d else t(L, "tied", name=ahead.name)
    k = (room.qi + len(p.name)) % 4
    if h is None or h["choice"] is None:
        cls, title, mood = "no", t(L, "no_answer"), "sad"
    elif h["correct"]:
        cls, title, mood = "ok", t(L, "correct"), "happy"
    else:
        cls, title, mood = "no", t(L, "wrong"), "sad"
    cheer = t(L, f"cheer_{cls}_{k}")
    badge = ('<svg viewBox="0 0 24 24"><path d="M4 12.5 L9.5 18 L20 6.5"/></svg>' if cls == "ok"
             else '<svg viewBox="0 0 24 24"><path d="M6 6 L18 18 M18 6 L6 18"/></svg>')
    pts = h["points"] if h else 0
    yours = ""
    if h and h["choice"] is not None and not h["correct"]:
        yours = f'<p class="yours">{t(L, "your_answer")}: <b>{esc(option_label(L, room.q, h["choice"]))}</b></p>'
    streak = f'<span class="stk">{flame(22)} {p.streak} {t(L, "in_a_row")}</span>' if p.streak >= 2 else ""
    if h and h["correct"]:
        yours = f'<p class="yours">{t(L, "breakdown", b=h["base"], s=h["speed"], k=h["bonus"])}</p>'
    passed = f'<p class="passed">{t(L, "passed", n=p.delta)}</p>' if p.delta > 0 else ""
    rank_line = (f'{passed}<p class="rank">{t(L, "rank_n", n=rank)}{arrow(p.delta, 20)}</p><p class="pos">{esc(pos)}</p>'
                 if len(rk) > 1 else "")
    fx = burst(56, seed=room.qi) if cls == "ok" else ""
    return (f'<div class="dl-fb {cls}">{fx}<div class="fb-hero"><div class="fb-badge">{badge}</div>'
            f'<h2>{title}</h2><p class="cheer">{esc(cheer)}</p>'
            f'<p class="pts num"><span style="--a:0;--b:{pts}" aria-label="{pts}"></span> <small>{t(L, "points")}</small></p>{streak}</div>'
            f'<div class="fb-rest">{joje(mood, room.q["type"] if cls == "ok" else "nom", size=96)}'
            f'<div>{yours}{rank_line}</div></div></div>')


# ---------------------------------------------------------------- host screen
def lan_join_url(pin):
    try:
        u = urlparse(st.context.url)
        host, port = u.hostname, u.port
        if host in ("localhost", "127.0.0.1", None):
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            host = s.getsockname()[0]
            s.close()
        base = f"{u.scheme}://{host}" + (f":{port}" if port else "")
    except Exception:
        base = "http://localhost:8501"
    return f"{base}/?pin={pin}"


@st.cache_data
def qr_png(url):
    import qrcode
    qr = qrcode.QRCode(border=2, box_size=10)
    qr.add_data(url)
    img = qr.make_image(fill_color="#14213D", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def host_password():
    try:
        return st.secrets.get("host_password")
    except Exception:
        return None


# ---------------------------------------------------------------- topic choice
def topic_param(default=None):
    """Topic from ?topic=...; default when missing, None (= ask) when it is not a topic."""
    topic = st.query_params.get("topic", default)
    return topic if topic in TOPICS else None


def ask_topic():
    st.query_params["topic"] = "pick"


def topic_page():
    """One button per topic; the choice goes into the address, so a topic can be bookmarked or shared."""
    L = lang()

    def button(topic, icon, kind="secondary"):
        with st.container(key=f"topic-{topic}"):
            st.button(topic_name(L, topic), key=f"tb-{topic}", icon=icon, type=kind, width="stretch",
                      on_click=lambda: st.query_params.update(topic=topic))

    with st.container(key="topics"):
        md(f'<h2 class="dl-h">{t(L, "pick_topic")}</h2><p class="lead">{t(L, "pick_lead")}</p>')
        button("mixed", ":material/shuffle:", "primary")
        for col, (committee, weeks) in zip(st.columns(len(COMMITTEES), gap="medium"), COMMITTEES):
            with col:
                md(f'<p class="lbl">{t(L, "committee", n=committee)}</p>')
                for w in weeks:
                    button(w, None)
        md(f'<p class="lbl">{t(L, "short_game")}</p>')
        button("vars", ":material/category:")


def host_page():
    L = lang()
    pw = host_password()
    if pw and not st.session_state.get("host_ok"):
        val = st.text_input(t(L, "host_pw"), type="password")
        if val:
            if val == pw:
                st.session_state.host_ok = True
                st.rerun()
            st.error(t(L, "wrong_pw"))
        return
    topic = topic_param()
    if topic is None:
        topic_page()
        return
    room = get_room(st.session_state.get("host_pin", ""))
    if room is None or room.topic != topic:
        try:
            scale = min(4.0, max(1.0, float(st.query_params.get("tscale", 1))))
        except ValueError:
            scale = 1.0
        room = new_room(L, topic, scale)
        st.session_state.host_pin = room.pin
    st.html(FX_JS, unsafe_allow_javascript=True)
    host_stage(room)


@st.fragment(run_every=HOST_POLL_S)
def host_stage(room):
    L = lang()
    room.tick()
    signal(room, st.session_state.get("sound", True))
    with st.container(key="host"):
        host_body(L, room)


def host_body(L, room):
    if room.phase == "lobby":
        url = lan_join_url(room.pin)
        c1, c2 = st.columns([5, 3], vertical_alignment="center")
        with c1:
            md(f'<h2 class="dl-topic">{esc(topic_name(L, room.topic))}</h2>'
               f'<div class="dl-lobby">{joje("idle", "con", size=150)}<div>'
               f'<p class="lbl">{t(L, "pin")}</p><div class="dl-pin num">{room.pin}</div>'
               f'<p class="hint">{t(L, "lobby_hint")}<br><b>{esc(url)}</b></p></div></div>')
        with c2:
            st.image(qr_png(url), width=280)
        names = "".join(f"<span>{avatar(p.avatar, 40)}{esc(n)}</span>" for n, p in room.players.items())
        md(f'<div class="dl-players"><h3><b class="num">{len(room.players)}</b> {t(L, "players")}</h3>'
           f'<div class="dl-names">{names or "<em>" + esc(t(L, "waiting_players")) + "</em>"}</div></div>')
        st.button(t(L, "start").replace(" ▶", ""), icon=":material/play_arrow:", type="primary",
                  on_click=room.start, disabled=not room.players, key="host-start")
    elif room.phase == "intro":
        md(intro_html(L, room, big=True))
    elif room.phase == "question":
        q = room.q
        extra = (f'<span class="dl-ans num"><b>{len(room.current_answers())}</b>/{len(room.players)}'
                 f'<small>{t(L, "answered")}</small></span>')
        md(topline_html(L, room, extra))
        md(question_html(L, q))
        md(tiles_html(L, q))
        st.button(t(L, "end_q"), icon=":material/timer_off:", on_click=room.reveal, type="tertiary", key="host-end")
    elif room.phase == "reveal":
        q = room.q
        md(f'<div class="dl-top"><span class="dl-chip">{t(L, "q_of", i=room.qi + 1, n=room.n)}</span>'
           f'<span class="dl-mode">{MODE_NAME[L][q["mode"]]}</span></div>')
        c1, c2 = st.columns([1, 1], gap="large", vertical_alignment="center")
        with c1:
            counts = room.counts()
            n_ok, n_all = counts.get(q["answer"], 0), len(room.players)
            share = f'<p class="dl-share">{t(L, "class_right", p=round(100 * n_ok / n_all) if n_all else 0)}</p>'
            md(f'<div class="dl-reveal-q{" long" if "text" in q else ""}">{esc(reveal_prompt(L, q))}</div>' + tubes_html(L, q, counts) + share)
        with c2:
            md(why_html(L, q))
            md(f'<div class="dl-soon"><i style="animation-duration:{REVEAL_S}s"></i></div>')
    elif room.phase == "board":
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        with c1:
            md(f'<h2 class="dl-h">{t(L, "board")}</h2>' + board_html(L, room))
        with c2:
            md(f'<div class="dl-wait">{joje("party", room.q["type"], size=170, cls="bob")}'
               f'<p class="lbl">{t(L, "q_of", i=room.qi + 1, n=room.n)}</p></div>')
        last = room.qi + 1 >= room.n
        st.button((t(L, "podium") if last else t(L, "go_on")).replace(" ▶", ""), icon=":material/arrow_forward:",
                  type="primary", on_click=room.next, key="host-next")
    else:  # end
        rk = room.ranking()[:3]
        order = [(1, "var(--ord)", 230, 1.6), (0, "var(--nom)", 300, 3.2), (2, "var(--con)", 170, 0.4)]
        pods = "".join(
            f'<div class="podcol p{i + 1}" style="--d:{d}s"><div class="pav">{avatar(rk[i].avatar, 96 if i == 0 else 80, "party")}'
            f'<span class="nm">{esc(rk[i].name)}</span><small class="num">{rk[i].score}</small></div>'
            f'<div class="pod" style="--h:{h}px;background:{col}"><b>{i + 1}</b></div></div>'
            for i, col, h, d in order if i < len(rk))
        md(f'{confetti(70, delay=3.9)}<h2 class="dl-h center">{t(L, "final")}</h2>'
           f'<div class="dl-podium">{pods}</div>')
        per, hardest, by_q = class_summary(room)
        c1, c2 = st.columns(2, gap="large") if hardest is not None else (st.container(key="sum-solo"), None)
        with c1:
            md(f'<div class="dl-sticker dl-rep"><h3>{t(L, "class_summary")}</h3>{bars_html(L, per)}</div>')
        if c2 is not None:
            with c2:
                hq = room.questions[hardest]
                c, n = by_q[hardest]
                md(f'<p class="lbl">{t(L, "hardest")} ({c}/{n})</p>' + why_html(L, hq, mascot=False))
        if st.button(t(L, "new_game"), icon=":material/replay:", type="primary", key="host-new"):
            st.session_state.pop("host_pin", None)
            ask_topic()
            st.rerun(scope="app")


# ---------------------------------------------------------------- phone screen
@st.fragment(run_every=PHONE_POLL_S)
def phone_stage(room, name, solo=False):
    L = lang()
    room.tick()
    p = room.players.get(name)
    if p is None:
        st.session_state.pop("me", None)
        st.rerun(scope="app")
    fb = ""
    if room.phase in ("reveal", "board"):
        h = last_history(p, room.qi)
        fb = "ok" if h and h["correct"] else "no"
    signal(room, st.session_state.get("sound", False), fb)
    streak = f'<span class="stk">{flame(18)}{p.streak}</span>' if p.streak >= 2 else ""
    md(f'<div class="dl-me">{avatar(p.avatar, 34)}<span class="dl-chip">{esc(name)}</span>{streak}'
       f'<span class="num sc"><small>{t(L, "score")}</small> {p.score}</span></div>')
    if room.phase == "lobby":
        md(f'<div class="dl-wait">{joje("idle", "con", size=130)}<h2>{t(L, "you_in")}</h2>'
           f'<p><b>{esc(topic_name(L, room.topic))}</b></p><p>{t(L, "lobby_wait")}</p></div>')
    elif room.phase in ("intro", "question"):
        # The question is already drawn during the intro and the browser opens it when the intro ends,
        # so the phone does not wait for its next rerun to show it.
        wait = room.remaining_intro()
        with st.container(key=f"gate-intro-{room.qi}"):
            gate(wait, "hide")
            if room.phase == "intro":
                md(intro_html(L, room))
        with st.container(key=f"gate-q-{room.qi}"):
            gate(wait, "show")
            q = room.q
            md(topline_html(L, room))
            md(question_html(L, q))
            mine = room.current_answers().get(name)
            if mine:
                md(f'<div class="dl-wait sent">{joje("think", mine[0] if mine[0] in TYPES else None, size=90)}'
                   f'<div><h2>{t(L, "sent")}</h2><p>{esc(option_label(L, q, mine[0]))} · {t(L, "wait_others")}</p></div></div>')
            else:
                answer_buttons(L, room, name)
    elif room.phase in ("reveal", "board"):
        q = room.q
        md(result_html(L, room, p))
        md(why_html(L, q, mascot=False))
        if solo:
            last = room.qi + 1 >= room.n
            st.button((t(L, "finish") if last else t(L, "next")).replace(" ▶", ""), icon=":material/arrow_forward:",
                      type="primary", on_click=room.next, width="stretch", key="solo-next")
    else:  # end
        rk = room.rank_of(name)
        if not solo:
            medal = f'<div class="medal m{rk}"><b class="num">{rk}</b></div>' if rk <= 3 else ""
            md(f'<div class="dl-final-me{" top" if rk <= 3 else ""}">{confetti(40, delay=0.6) if rk <= 3 else ""}'
               f'{avatar(p.avatar, 120, "party" if rk <= 3 else "happy")}{medal}'
               f'<h2>{t(L, "rank_n", n=rk)}</h2><p>{t(L, "podium_me") if rk <= 3 else t(L, "well_played")}</p></div>')
        md(report_html(L, room, p))
        if not solo:
            md(board_html(L, room, me=name, top=10, deltas=False))
        if solo and st.button(t(L, "play_again"), icon=":material/replay:", type="primary", key="solo-again"):
            st.session_state.pop("solo", None)
            st.rerun(scope="app")
        if solo and st.button(t(L, "other_topic"), icon=":material/list:", type="tertiary", key="solo-topic"):
            st.session_state.pop("solo", None)
            ask_topic()
            st.rerun(scope="app")


def phone_page():
    room = get_room(st.session_state.get("pin", ""))
    name = st.session_state.get("me")
    if room is None or name is None:
        st.session_state.pop("me", None)
        home_page(pin_default=st.query_params.get("pin", ""))
    else:
        st.html(FX_JS, unsafe_allow_javascript=True)
        phone_stage(room, name)


def set_code():
    """Question set from ?set=n (1..MAX_SET), 1 when missing or invalid."""
    try:
        n = int(st.query_params.get("set", 1))
    except ValueError:
        return 1
    return n if 1 <= n <= MAX_SET else 1


def solo_page(fixed_set=None):
    """Practise alone: random questions, or with fixed_set the same questions as everybody else."""
    topic = topic_param("vars" if fixed_set else None)
    if topic is None:
        topic_page()
        return
    kind = (topic, fixed_set)
    if "solo" not in st.session_state or st.session_state.get("solo_kind") != kind:
        seed = SET_SEED_BASE + fixed_set if fixed_set else None
        room = Room("solo", lang(), seed=seed, topic=topic)
        room.join("Ben" if lang() == "tr" else "Me", st.session_state.get("avatar", AVATARS[0]))
        room.start()
        st.session_state.solo, st.session_state.solo_kind = room, kind
    room = st.session_state.solo
    L = lang()
    chip = f'<span class="dl-chip">{t(L, "set_n", n=fixed_set)}</span>' if fixed_set else ""
    md(f'<div class="dl-set">{chip}<b>{esc(topic_name(L, topic))}</b></div>')
    st.html(FX_JS, unsafe_allow_javascript=True)
    phone_stage(room, next(iter(room.players)), solo=True)


# ---------------------------------------------------------------- home (join first: students are the main users)
def home_page(pin_default=""):
    L = lang()
    with st.container(key="home"):
        c1, c2 = st.columns([6, 5], gap="large", vertical_alignment="center")
        with c1:
            md(f'<div class="dl-hero">{joje("happy", "ord", size=170, cls="bob")}'
               f'<h1>{t(L, "home_title")}</h1><p>{t(L, "joje_hi")}</p>'
               f'<div class="legend">{"".join(f"<span>{shape(ty, 18)}{TYPE_NAME[L][ty]}</span>" for ty in TYPES)}</div>'
               f'</div>')
        with c2, st.container(key="joinbox"):
            md(f'<p class="lead">{t(L, "home_lead")}</p>')
            pin = st.text_input(t(L, "pin"), value=pin_default, max_chars=4)
            nick = st.text_input(t(L, "nick"), max_chars=16)
            st.session_state.setdefault("avatar", random.choice(AVATARS))
            md(f'<p class="lbl av-lbl">{t(L, "pick_avatar")}</p>')
            with st.container(horizontal=True, key="avpick", gap="small"):
                for i, a in enumerate(AVATARS):
                    with st.container(key=f"av-{a}", width="content"):
                        st.button(AVATAR_NAME[a], key=f"avb-{a}", type="primary" if st.session_state.avatar == a else "secondary",
                                  on_click=lambda a=a: st.session_state.update(avatar=a))
            if st.button(t(L, "join"), type="primary", width="stretch", icon=":material/login:", key="join-btn"):
                room = get_room(pin)
                if room is None:
                    st.error(t(L, "err_pin"))
                else:
                    name, err = room.join(nick, st.session_state.avatar)
                    if err:
                        st.error(t(L, err))
                    else:
                        st.session_state.pin, st.session_state.me = room.pin, name
                        st.query_params.clear()
                        st.query_params["role"] = "play"
                        st.rerun()
            with st.container(horizontal=True, key="alt"):
                if st.button(t(L, "practise"), icon=":material/school:", type="tertiary", key="go-solo"):
                    st.query_params["role"] = "solo"
                    st.rerun()
                # every choice below continues with the topic page
                if st.button(t(L, "practise_set"), icon=":material/format_list_numbered:", type="tertiary",
                             key="go-set"):
                    st.query_params["role"] = "set"
                    ask_topic()
                    st.rerun()
                if st.button(t(L, "teacher"), icon=":material/cast_for_education:", type="tertiary", key="go-host"):
                    st.query_params["role"] = "host"
                    st.rerun()


# ---------------------------------------------------------------- router
md(css((HERE / "style.css").stat().st_mtime))
role = st.query_params.get("role")
if role == "play" and not st.session_state.get("me"):
    role = None
top_bar(role)
if role == "host":
    host_page()
elif role == "play":
    phone_page()
elif role == "solo":
    solo_page()
elif role == "set":
    solo_page(fixed_set=set_code())
else:
    home_page(pin_default=st.query_params.get("pin", ""))
