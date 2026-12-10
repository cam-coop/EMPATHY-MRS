"""Music choice study backend.
Run:  pip install -r requirements.txt  &&  python app.py
Export (researchers only):  /export/participants.csv  /export/answers.csv  /export/events.csv?token=ADMIN_TOKEN
"""
import hashlib, json, os, random, sqlite3, time, uuid

import pandas as pd
from flask import Flask, Response, abort, jsonify, redirect, render_template, request, session

from questionnaire import FIT_ITEM, GOAL_LABEL, POST_ITEMS, PRE_ITEMS, SCALE_ENDS

app = Flask(__name__)

# Secrets use environment variables, with local-only defaults.
app.secret_key = os.environ.get("SECRET_KEY", "dev-change-me")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "change-me")
FORCE_COND = os.environ.get("FORCE_COND")
BASE = os.path.dirname(os.path.abspath(__file__))
DB, LIST_SIZE = os.path.join(BASE, "study.db"), 5
MIN_LISTEN_SEC = 20

# Mood/theme tags count less than genre and instrument tags.
TAG_WEIGHT = {"genre": 1.0, "instrument": 1.0, "mood/theme": 0.5}

# Song pool.
POOL = pd.read_csv(os.path.join(BASE, "song_pool_final.csv"))
if "tags" not in POOL:
    POOL["tags"] = ""
POOL["tags"] = POOL.tags.fillna("")
POOL["url"] = POOL.url.fillna("")
# Track IDs map to links, artist IDs, and tags.
TRACKS = {
    r.track_id: {"id": r.track_id, "audio_url": r.audio_url, "url": r.url, "artist_id": r.artist_id,
                 "tags": set(filter(None, r.tags.split("|")))}
    for r in POOL.drop_duplicates("track_id").itertuples()
}
# Map mood and goal pairs to available tracks.
CELLS = {k: list(dict.fromkeys(g.track_id)) for k, g in POOL.groupby(["mood", "goal_cats"])}
# Map moods to their available goals.
GOALS = {}
for (m, g) in CELLS:
    GOALS.setdefault(m, []).append(g)


MOODS = sorted(GOALS)


def h(t):
    """Return a fixed hash used to order a track."""
    return hashlib.md5(t.encode()).hexdigest()


def initial_list(mood, goal):
    """Build a fixed starting list for a mood and goal."""
    # Prefer different artists, then fill any remaining slots.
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


def tag_w(tag):
    """Return the weight for a tag category."""
    return TAG_WEIGHT.get(tag.split("---")[0], 0.5)


def cosine(a, b):
    """Return weighted cosine similarity between tag sets."""
    if not a or not b:
        return 0.0
    dot = sum(tag_w(t) ** 2 for t in a & b)   # shared tags
    na = sum(tag_w(t) ** 2 for t in a) ** 0.5
    nb = sum(tag_w(t) ** 2 for t in b) ** 0.5
    return dot / (na * nb)


def avg_sim(tags, ids):
    """Average this tag set's similarity to a group of tracks."""
    return sum(cosine(tags, TRACKS[x]["tags"]) for x in ids) / len(ids) if ids else 0.0


def replacement(mood, goal, shown, skipped, liked):
    """Choose a replacement using tags and skipped artists."""
    # Exclude tracks already shown or skipped.
    cands = [t for t in CELLS[(mood, goal)] if t not in shown and t not in skipped]
    shown_artists = {TRACKS[x]["artist_id"] for x in shown}
    skipped_artists = {TRACKS[x]["artist_id"] for x in skipped}
    # Prefer new artists, but allow any candidate if needed.
    cands = [t for t in cands if TRACKS[t]["artist_id"] not in shown_artists] or cands

    def score(t):
        tags = TRACKS[t]["tags"]
        # Favor liked songs and discourage skipped songs.
        s = avg_sim(tags, liked) - avg_sim(tags, skipped)
        if TRACKS[t]["artist_id"] in skipped_artists:
            s -= 0.5
        return s
    # Break ties with the fixed hash order.
    return min(cands, key=lambda t: (-score(t), h(t))) if cands else None


def pub(tid):
    """Return the public fields for one track."""
    t = TRACKS[tid]
    return {"id": tid, "audio_url": t["audio_url"], "url": t["url"]}


# Database.
def db():
    """Open SQLite and return named rows."""
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


# Create the study tables when needed.
with db() as _c:
    _c.executescript("""
    CREATE TABLE IF NOT EXISTS participants(id TEXT PRIMARY KEY, cond TEXT, mood TEXT, goal TEXT,
        created REAL, current_list TEXT, chosen TEXT);
    CREATE TABLE IF NOT EXISTS answers(pid TEXT, phase TEXT, item TEXT, value TEXT, ts REAL);
    CREATE TABLE IF NOT EXISTS events(pid TEXT, ts REAL, type TEXT, track_id TEXT, detail TEXT);
    """)


def log(pid, typ, track=None, detail=None):
    """Record a timestamped participant event."""
    with db() as c:
        c.execute("INSERT INTO events VALUES (?,?,?,?,?)", (pid, time.time(), typ, track, detail))


def me():
    """Return the participant linked to this session."""
    pid = session.get("pid")
    if not pid:
        return None
    with db() as c:
        return c.execute("SELECT * FROM participants WHERE id=?", (pid,)).fetchone()


# Pages.
@app.get("/")
def consent():
    """Show the consent page."""
    return render_template("consent.html")


@app.post("/start")
def start():
    """Create a participant and assign a condition."""
    with db() as c:
        # Balance the conditions.
        n = {r["cond"]: r["n"] for r in c.execute("SELECT cond, COUNT(*) n FROM participants GROUP BY cond")}
        a, b = n.get("static", 0), n.get("adaptive", 0)
        # FORCE_COND overrides the usual balancing.
        cond = FORCE_COND or ("static" if a < b else "adaptive" if b < a else random.choice(["static", "adaptive"]))
        pid = uuid.uuid4().hex[:12]
        c.execute("INSERT INTO participants(id,cond,created) VALUES (?,?,?)", (pid, cond, time.time()))
    session["pid"] = pid
    log(pid, "consent")
    return redirect("/pre")


@app.route("/pre", methods=["GET", "POST"])
def pre():
    """Collect mood, goal, and baseline answers."""
    p = me()
    if not p:
        return redirect("/")
    if request.method == "POST":
        mood, goal = request.form.get("mood"), request.form.get("goal")
        if (mood, goal) not in CELLS:
            abort(400)
        ts = time.time()
        with db() as c:
            # Save the choices and baseline answers.
            for k in ["mood", "goal"] + [i for i, _ in PRE_ITEMS]:
                c.execute("INSERT INTO answers VALUES (?,?,?,?,?)", (p["id"], "pre", k, request.form.get(k), ts))
            lst = initial_list(mood, goal)
            c.execute("UPDATE participants SET mood=?, goal=?, current_list=? WHERE id=?",
                      (mood, goal, json.dumps(lst), p["id"]))
        return redirect("/songs")
    return render_template("pre.html", moods=MOODS, items=PRE_ITEMS, ends=SCALE_ENDS,
                           pre_data={"goals": GOALS, "labels": GOAL_LABEL})


@app.get("/songs")
def songs():
    """Show the song list."""
    p = me()
    if not p or not p["current_list"]:
        return redirect("/pre" if p else "/")
    log(p["id"], "list_shown", detail=p["current_list"])
    # Send the client its condition and song list.
    data = {"cond": p["cond"], "min": MIN_LISTEN_SEC, "item": FIT_ITEM,
            "list": [pub(t) for t in json.loads(p["current_list"])]}
    return render_template("songs.html", data=data)


@app.route("/post", methods=["GET", "POST"])
def post_q():
    """Collect post-questionnaire answers."""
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
    return render_template("post.html", items=POST_ITEMS, ends=SCALE_ENDS)


@app.get("/done")
def done():
    """Show the thank-you page."""
    return render_template("done.html")


# API used by the songs page.
def _ctx():
    """Return the current participant or abort."""
    p = me()
    if not p:
        abort(401)
    return p


@app.post("/api/event")
def api_event():
    """Log an event sent by the songs page."""
    p, d = _ctx(), request.get_json(force=True)
    # Accept only study event types.
    allowed = {"play", "pause", "ended", "like", "unlike", "unskip", "rate_fit", "final_shown", "audio_error", "jamendo_click"}
    if d.get("type") not in allowed:
        abort(400)
    log(p["id"], d["type"], d.get("track_id"), str(d.get("detail", ""))[:50])
    return jsonify(ok=True)


@app.post("/api/skip")
def api_skip():
    """Handle a skipped song."""
    p, d = _ctx(), request.get_json(force=True)
    lst, tid = json.loads(p["current_list"]), d.get("track_id")
    if tid not in lst:
        abort(400)
    log(p["id"], "skip", tid)
    if p["cond"] != "adaptive":
        return jsonify(new=None)
    # Rebuild liked and skipped tracks from the event log.
    with db() as c:
        rows = c.execute("SELECT type, track_id FROM events WHERE pid=? AND type IN ('skip','like','unlike','unskip') "
                         "ORDER BY rowid", (p["id"],)).fetchall()
    skipped, liked = set(), set()
    for e in rows:
        t = e["track_id"]
        if e["type"] == "like":
            liked.add(t)
        elif e["type"] == "unlike":
            liked.discard(t)
        elif e["type"] == "skip":
            skipped.add(t)
            liked.discard(t)
        elif e["type"] == "unskip":
            skipped.discard(t)
    # Replace the skipped track and save the list.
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
    """Save the final song choice."""
    p, d = _ctx(), request.get_json(force=True)
    if d.get("track_id") not in json.loads(p["current_list"]):
        abort(400)
    with db() as c:
        c.execute("UPDATE participants SET chosen=? WHERE id=?", (d["track_id"], p["id"]))
    log(p["id"], "choose", d["track_id"])
    return jsonify(ok=True)


# CSV export.
@app.get("/export/<name>.csv")
def export(name):
    """Download one allowed table as CSV."""
    if request.args.get("token") != ADMIN_TOKEN or name not in {"participants", "answers", "events"}:
        abort(403)
    with db() as c:
        df = pd.read_sql(f"SELECT * FROM {name}", c)
    return Response(df.to_csv(index=False), mimetype="text/csv")


if __name__ == "__main__":
    # Listen on the network for the study.
    app.run(debug=False, host="0.0.0.0", port=5000)