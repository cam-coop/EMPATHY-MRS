"""Music choice study backend.

Flow: consent -> pre questionnaire (mood, goal, baseline) -> 5 songs (static or adaptive)
      -> post questionnaire -> done.
Needs song_pool_final.csv next to this file (optional "tags" column, "|" separated).
Run:  pip install -r requirements.txt  &&  python app.py
Export (researchers only):  /export/participants.csv  /export/answers.csv  /export/events.csv?token=ADMIN_TOKEN
"""
import hashlib, json, os, random, sqlite3, time, uuid

import pandas as pd
from flask import Flask, Response, abort, jsonify, redirect, render_template_string, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-change-me")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "change-me")
FORCE_COND = os.environ.get("FORCE_COND")  # "static" or "adaptive", for testing only
DB, LIST_SIZE = "study.db", 5

# ---------- song pool ----------
POOL = pd.read_csv("song_pool_final.csv")
if "tags" not in POOL:
    POOL["tags"] = ""
POOL["tags"] = POOL.tags.fillna("")
POOL["url"] = POOL.url.fillna("")
TRACKS = {
    r.track_id: {"id": r.track_id, "audio_url": r.audio_url, "url": r.url, "artist_id": r.artist_id,
                 "tags": set(filter(None, r.tags.split("|")))}
    for r in POOL.drop_duplicates("track_id").itertuples()
}
CELLS = {k: list(dict.fromkeys(g.track_id)) for k, g in POOL.groupby(["mood", "goal_cats"])}
GOALS = {}
for (m, g) in CELLS:
    GOALS.setdefault(m, []).append(g)
GOAL_LABEL = {"relax": "Relax or unwind", "focus": "Focus or study",
              "pumped": "Get pumped up", "feel": "Feel something emotional"}
MOODS = sorted(GOALS)

PRE_ITEMS = [("tired", "I feel mentally tired right now."),
             ("usual_hard", "Choosing what music to play is usually hard for me.")]
POST_ITEMS = [("difficulty", "Choosing a song from this list was difficult."),
              ("effort", "Choosing a song took a lot of mental effort."),
              ("confidence", "I am confident that I chose the song I wanted."),
              ("enjoy", "I enjoy the song I chose."),
              ("familiar", "I already knew the song I chose.")]


def h(t):
    return hashlib.md5(t.encode()).hexdigest()


def initial_list(mood, goal):
    """Same fixed list for everyone in a mood x goal cell; one track per artist where possible."""
    cands, out, seen = sorted(CELLS[(mood, goal)], key=h), [], set()
    for t in cands:
        if TRACKS[t]["artist_id"] not in seen:
            out.append(t)
            seen.add(TRACKS[t]["artist_id"])
        if len(out) == LIST_SIZE:
            break
    for t in cands:
        if len(out) < LIST_SIZE and t not in out:
            out.append(t)
    return out


def replacement(mood, goal, shown, skipped, liked):
    """Rule-based re-rank: favor tag overlap with liked tracks, penalize overlap/artist of skipped ones."""
    def score(t):
        tags, art = TRACKS[t]["tags"], TRACKS[t]["artist_id"]
        s = 2 * sum(len(tags & TRACKS[x]["tags"]) for x in liked)
        s -= 2 * sum(len(tags & TRACKS[x]["tags"]) for x in skipped)
        s -= 3 * sum(art == TRACKS[x]["artist_id"] for x in skipped)
        s -= 2 * sum(art == TRACKS[x]["artist_id"] for x in shown)
        return s
    cands = [t for t in CELLS[(mood, goal)] if t not in shown and t not in skipped]
    return min(cands, key=lambda t: (-score(t), h(t))) if cands else None


def pub(tid):
    t = TRACKS[tid]
    return {"id": tid, "audio_url": t["audio_url"], "url": t["url"]}


# ---------- database ----------
def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


with db() as _c:
    _c.executescript("""
    CREATE TABLE IF NOT EXISTS participants(id TEXT PRIMARY KEY, cond TEXT, mood TEXT, goal TEXT,
        created REAL, current_list TEXT, chosen TEXT);
    CREATE TABLE IF NOT EXISTS answers(pid TEXT, phase TEXT, item TEXT, value TEXT, ts REAL);
    CREATE TABLE IF NOT EXISTS events(pid TEXT, ts REAL, type TEXT, track_id TEXT, detail TEXT);
    """)


def log(pid, typ, track=None, detail=None):
    with db() as c:
        c.execute("INSERT INTO events VALUES (?,?,?,?,?)", (pid, time.time(), typ, track, detail))


def me():
    pid = session.get("pid")
    if not pid:
        return None
    with db() as c:
        return c.execute("SELECT * FROM participants WHERE id=?", (pid,)).fetchone()


# ---------- pages ----------
BASE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Music choice study</title>
<style>
:root{--bg:#fafafa;--fg:#1d1d1f;--mut:#6b6b70;--line:#d4d4da;--acc:#2f5d8a;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--fg:#f0f0f2;--mut:#9a9aa2;--line:#34343a;--acc:#7fb0e0;--card:#1f1f23}}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.55 system-ui,sans-serif}
main{max-width:640px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:1.55rem;line-height:1.25;margin:0 0 12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:14px 0}
.card.out{opacity:.45}.card.liked{border-color:var(--acc);box-shadow:inset 3px 0 0 var(--acc)}
button{font:inherit;padding:9px 16px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
button.primary{background:var(--acc);border-color:var(--acc);color:#fff}
button:disabled{opacity:.4;cursor:default}
:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
audio{width:100%;margin:8px 0}.row{display:flex;gap:8px;flex-wrap:wrap}
.likert{display:flex;gap:6px;margin:6px 0 2px}
.likert label{flex:1;text-align:center;border:1px solid var(--line);border-radius:8px;padding:8px 0;cursor:pointer;position:relative}
.likert input{position:absolute;opacity:0;inset:0;cursor:pointer}
.likert label:has(input:checked){background:var(--acc);border-color:var(--acc);color:#fff}
.likert label:has(input:focus-visible){outline:3px solid var(--acc);outline-offset:2px}
.ends{display:flex;justify-content:space-between;color:var(--mut);font-size:.85rem}
.q{margin:22px 0}.opt{display:block;margin:6px 0}.mut{color:var(--mut);font-size:.9rem}
</style></head><body><main>{{ body|safe }}</main></body></html>"""


def page(body):
    return render_template_string(BASE, body=body)


def likert(items):
    out = []
    for key, text in items:
        radios = "".join(f'<label><input type="radio" name="{key}" value="{v}" required>{v}</label>'
                         for v in range(1, 8))
        out.append(f'<div class="q"><div>{text}</div><div class="likert">{radios}</div>'
                   '<div class="ends"><span>Strongly disagree</span><span>Strongly agree</span></div></div>')
    return "".join(out)


@app.get("/")
def consent():
    return page("""<h1>Music choice study</h1>
<p>You will pick a song from a short list of 5. Before and after, you will answer a few quick questions
about how easy the choice felt. It takes about 10 minutes.</p>
<p class="mut">Taking part is voluntary and you can stop at any time without penalty. We record your mood and goal
choices, your answers, and how you use the page (plays, skips, timing). We do not collect your name or other
personal details. Data are anonymized and used only for this study. Contact: <b>[add researcher contact]</b></p>
<form method="post" action="/start">
<label class="opt"><input type="checkbox" required> I have read this and agree to take part.</label>
<p><button class="primary">Start</button></p></form>""")


@app.post("/start")
def start():
    with db() as c:
        n = {r["cond"]: r["n"] for r in c.execute("SELECT cond, COUNT(*) n FROM participants GROUP BY cond")}
        a, b = n.get("static", 0), n.get("adaptive", 0)
        cond = FORCE_COND or ("static" if a < b else "adaptive" if b < a else random.choice(["static", "adaptive"]))
        pid = uuid.uuid4().hex[:12]
        c.execute("INSERT INTO participants(id,cond,created) VALUES (?,?,?)", (pid, cond, time.time()))
    session["pid"] = pid
    log(pid, "consent")
    return redirect("/pre")


@app.route("/pre", methods=["GET", "POST"])
def pre():
    p = me()
    if not p:
        return redirect("/")
    if request.method == "POST":
        mood, goal = request.form.get("mood"), request.form.get("goal")
        if (mood, goal) not in CELLS:
            abort(400)
        ts = time.time()
        with db() as c:
            for k in ["mood", "goal"] + [i for i, _ in PRE_ITEMS]:
                c.execute("INSERT INTO answers VALUES (?,?,?,?,?)", (p["id"], "pre", k, request.form.get(k), ts))
            lst = initial_list(mood, goal)
            c.execute("UPDATE participants SET mood=?, goal=?, current_list=? WHERE id=?",
                      (mood, goal, json.dumps(lst), p["id"]))
        return redirect("/songs")
    moods = "".join(f'<label class="opt"><input type="radio" name="mood" value="{m}" required> {m.capitalize()}</label>'
                    for m in MOODS)
    body = f"""<h1>Before you start</h1><form method="post">
<div class="q"><b>How are you feeling right now?</b>{moods}</div>
<div class="q" id="goalbox" hidden><b>What do you want from the music?</b><div id="goals"></div></div>
{likert(PRE_ITEMS)}<button class="primary">Continue</button></form>
<script>
const GOALS = {json.dumps(GOALS)}, LABEL = {json.dumps(GOAL_LABEL)};
document.querySelectorAll('input[name=mood]').forEach(r => r.addEventListener('change', () => {{
  const box = document.getElementById('goals'); box.innerHTML = '';
  GOALS[r.value].forEach(g => {{
    const l = document.createElement('label'); l.className = 'opt';
    l.innerHTML = '<input type="radio" name="goal" value="' + g + '" required> ' + LABEL[g]; box.appendChild(l);
  }});
  document.getElementById('goalbox').hidden = false;
}}));
</script>"""
    return page(body)


SONGS_JS = """
const cond = __COND__; let list = __LIST__;
const out = new Set(), liked = new Set(); const box = document.getElementById('songs');
function post(url, data) {
  return fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'},
                     body: JSON.stringify(data), keepalive: true}).then(r => r.json());
}
function ev(type, id, detail) { post('/api/event', {type: type, track_id: id, detail: detail || ''}); }
function render() {
  box.innerHTML = '';
  list.forEach(function (t, i) {
    const d = document.createElement('div');
    d.className = 'card' + (out.has(t.id) ? ' out' : '') + (liked.has(t.id) ? ' liked' : '');
    d.innerHTML = '<b>Song ' + (i + 1) + '</b><audio controls preload="none"></audio>' +
      '<div class="row"><button data-a="like">I like this</button><button data-a="skip">Not for me</button>' +
      '<button class="primary" data-a="pick">Pick this song</button></div>' +
      '<p class="mut">Audio not loading? <a href="' + t.url + '" target="_blank" rel="noopener" data-a="alt">Open it here</a></p>';
    const au = d.querySelector('audio'); au.src = t.audio_url;
    ['play', 'pause', 'ended'].forEach(function (e) {
      au.addEventListener(e, function () {
        if (e === 'play') document.querySelectorAll('audio').forEach(function (o) { if (o !== au) o.pause(); });
        ev(e, t.id, au.currentTime.toFixed(1));
      });
    });
    au.addEventListener('error', function () { ev('audio_error', t.id); });
    d.querySelector('[data-a=alt]').addEventListener('click', function () { ev('jamendo_click', t.id); });
    d.querySelector('[data-a=like]').addEventListener('click', function () {
      liked.add(t.id); out.delete(t.id); ev('like', t.id); render();
    });
    d.querySelector('[data-a=skip]').addEventListener('click', function () {
      post('/api/skip', {track_id: t.id}).then(function (r) {
        if (r.new) { list[i] = r.new; } else { out.add(t.id); liked.delete(t.id); }
        render();
      });
    });
    const pick = d.querySelector('[data-a=pick]'); pick.disabled = out.has(t.id);
    pick.addEventListener('click', function () {
      post('/api/choose', {track_id: t.id}).then(function () { location.href = '/post'; });
    });
    box.appendChild(d);
  });
}
render();
"""


@app.get("/songs")
def songs():
    p = me()
    if not p or not p["current_list"]:
        return redirect("/pre" if p else "/")
    log(p["id"], "list_shown", detail=p["current_list"])
    lst = [pub(t) for t in json.loads(p["current_list"])]
    js = SONGS_JS.replace("__COND__", json.dumps(p["cond"])).replace("__LIST__", json.dumps(lst))
    return page(f"""<h1>Pick a song</h1>
<p>Listen to as many as you like, then pick the one you would play. Use "Not for me" on songs you don't want.</p>
<div id="songs"></div><script>{js}</script>""")


def _ctx():
    p = me()
    if not p:
        abort(401)
    return p


@app.post("/api/event")
def api_event():
    p, d = _ctx(), request.get_json(force=True)
    if d.get("type") not in {"play", "pause", "ended", "like", "audio_error", "jamendo_click"}:
        abort(400)
    log(p["id"], d["type"], d.get("track_id"), str(d.get("detail", ""))[:50])
    return jsonify(ok=True)


@app.post("/api/skip")
def api_skip():
    p, d = _ctx(), request.get_json(force=True)
    lst, tid = json.loads(p["current_list"]), d.get("track_id")
    if tid not in lst:
        abort(400)
    log(p["id"], "skip", tid)
    if p["cond"] != "adaptive":
        return jsonify(new=None)
    with db() as c:
        ev = c.execute("SELECT type, track_id FROM events WHERE pid=? AND type IN ('skip','like')",
                       (p["id"],)).fetchall()
    skipped = {e["track_id"] for e in ev if e["type"] == "skip"}
    liked = {e["track_id"] for e in ev if e["type"] == "like"} - skipped
    new = replacement(p["mood"], p["goal"], set(lst), skipped, liked)
    if new is None:
        return jsonify(new=None)
    lst[lst.index(tid)] = new
    with db() as c:
        c.execute("UPDATE participants SET current_list=? WHERE id=?", (json.dumps(lst), p["id"]))
    log(p["id"], "list_updated", new, tid)
    return jsonify(new=pub(new))


@app.post("/api/choose")
def api_choose():
    p, d = _ctx(), request.get_json(force=True)
    if d.get("track_id") not in json.loads(p["current_list"]):
        abort(400)
    with db() as c:
        c.execute("UPDATE participants SET chosen=? WHERE id=?", (d["track_id"], p["id"]))
    log(p["id"], "choose", d["track_id"])
    return jsonify(ok=True)


@app.route("/post", methods=["GET", "POST"])
def post_q():
    p = me()
    if not p or not p["chosen"]:
        return redirect("/")
    if request.method == "POST":
        ts = time.time()
        with db() as c:
            for k, _ in POST_ITEMS:
                c.execute("INSERT INTO answers VALUES (?,?,?,?,?)", (p["id"], "post", k, request.form.get(k), ts))
        log(p["id"], "finished")
        return redirect("/done")
    return page(f'<h1>About your choice</h1><form method="post">{likert(POST_ITEMS)}'
                '<button class="primary">Finish</button></form>')


@app.get("/done")
def done():
    return page("<h1>Thank you</h1><p>Your responses have been recorded. You can close this page.</p>")


@app.get("/export/<name>.csv")
def export(name):
    if request.args.get("token") != ADMIN_TOKEN or name not in {"participants", "answers", "events"}:
        abort(403)
    with db() as c:
        df = pd.read_sql(f"SELECT * FROM {name}", c)
    return Response(df.to_csv(index=False), mimetype="text/csv")


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
