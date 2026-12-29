"""The Riddle Quest - Phase 1: core game logic."""
import json, random, re, secrets
from pathlib import Path
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

BASE = Path(__file__).parent
SAVE_FILE = BASE / "data" / "progress.json"
KEY_FILE = BASE / "data" / "secret.key"
LEVELS = json.loads((BASE / "game_data.json").read_text(encoding="utf-8"))
AVATARS = ["wizard", "elf", "fairy", "hero"]
PRAISE = ["Correct!", "Brilliant!", "Well solved!", "Magical!"]
HINT_POINTS = {"Easy": 80, "Normal": 60, "Hard": 40}  # earned after using a hint

app = Flask(__name__)
SAVE_FILE.parent.mkdir(exist_ok=True)
if not KEY_FILE.exists():
    KEY_FILE.write_text(secrets.token_hex(32))
app.config.update(SECRET_KEY=KEY_FILE.read_text(), SESSION_COOKIE_SAMESITE="Lax")


def load_all():
    """Read saved progress; a missing or broken file gives an empty save."""
    try:
        data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        if SAVE_FILE.exists():  # keep a copy of the damaged file
            SAVE_FILE.replace(SAVE_FILE.with_suffix(".bak"))
        return {}


def save_player(player):
    data = load_all()
    data[session["player_id"]] = player
    SAVE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def current_player():
    player = load_all().get(session.get("player_id"))
    if player and player["avatar"] not in AVATARS:  # saves from older phases
        player["avatar"] = AVATARS[0]
    return player


def clean(text):
    """'  The  Elephant! ' becomes 'elephant'."""
    words = re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()
    while len(words) > 1 and words[0] in ("a", "an", "the"):
        words = words[1:]
    return " ".join(words)


def get_rank(score):
    """Give the player a title based on the score."""
    if score >= 4000:
        return "Grand Master"
    elif score >= 2000:
        return "Explorer"
    else:
        return "Apprentice"


def get_achievements(player):
    """Return (name, description, earned) for every badge."""
    done = player["completed"]
    states = [player["levels"][key] for key in done]
    hard = False
    for key, state in player["levels"].items():
        solved = LEVELS[int(key) - 1]["riddles"][:state["index"]]
        hard = hard or any(r["rating"] == "Hard" for r in solved)
    return [
        ("First Step", "Complete Level 1", "1" in done),
        ("Jungle Explorer", "Complete the jungle", "1" in done),
        ("Ocean Master", "Complete the ocean", "2" in done),
        ("Brain Master", "Solve a Hard riddle", hard),
        ("Perfect Thinker", "Finish a level with no wrong answers",
         any(s["mistakes"] == 0 for s in states)),
        ("Hint-Free Hero", "Finish a level with no hints",
         any(not s["hints"] for s in states)),
        ("Space Explorer", "Complete space", "4" in done),
        ("Master of Mysteries", "Complete all six worlds", len(done) == len(LEVELS)),
    ]


def is_unlocked(player, level_id):
    return level_id == 1 or str(level_id - 1) in player["completed"]


def check_level(player, level_id):
    if not 1 <= level_id <= len(LEVELS):
        abort(404)
    if not is_unlocked(player, level_id):
        abort(403)


@app.before_request
def csrf_protect():
    session.permanent = True  # keep the player after the browser closes
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("csrf", ""), session["csrf"]):
            abort(400)


@app.route("/")
def index():
    return render_template("index.html", player=current_player())


@app.route("/start", methods=["GET", "POST"])
def start():
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:20]
        avatar = request.form.get("avatar")
        difficulty = request.form.get("difficulty")
        if name and avatar in AVATARS and difficulty in ("Easy", "Normal", "Hard"):
            session["player_id"] = secrets.token_hex(8)
            save_player({"name": name, "avatar": avatar, "difficulty": difficulty,
                         "score": 0, "completed": {}, "levels": {}})
            return redirect(url_for("game_map"))
        flash("Enter a name, then choose an avatar and difficulty.")
    return render_template("player_setup.html", avatars=AVATARS)


@app.route("/map")
def game_map():
    player = current_player()
    if not player:
        return redirect(url_for("start"))
    unlocked = [is_unlocked(player, i) for i in range(1, len(LEVELS) + 1)]
    return render_template("game_map.html", player=player, levels=LEVELS, unlocked=unlocked)


@app.route("/level/<int:level_id>")
def level(level_id):
    player = current_player()
    if not player:
        return redirect(url_for("start"))
    check_level(player, level_id)
    info = LEVELS[level_id - 1]
    state = player["levels"].get(str(level_id), {"index": 0, "hints": [], "mistakes": 0})
    done = str(level_id) in player["completed"]
    riddle = None if done else info["riddles"][state["index"]]
    return render_template("level.html", player=player, info=info, level_id=level_id,
                           state=state, riddle=riddle, total=len(info["riddles"]))


@app.route("/use_hint", methods=["POST"])
@app.route("/submit_answer", methods=["POST"])
def play():
    """Handle a hint request or an answer for the current riddle."""
    player = current_player()
    if not player:
        return redirect(url_for("start"))
    level_id = request.form.get("level_id", type=int) or 0
    check_level(player, level_id)
    key = str(level_id)
    back = redirect(url_for("level", level_id=level_id))
    if key in player["completed"]:
        return back
    riddles = LEVELS[level_id - 1]["riddles"]
    state = player["levels"].setdefault(key, {"index": 0, "hints": [], "mistakes": 0})
    index = state["index"]
    # A stale form (double click or back button) must not score again.
    if request.form.get("riddle", type=int) != index:
        return back
    had = {name for name, _, earned in get_achievements(player) if earned}

    if request.path == "/use_hint":
        if index not in state["hints"]:
            state["hints"].append(index)
            save_player(player)
        return back

    answer = clean(request.form.get("answer", "")[:60])
    if not answer:
        flash("Type an answer first.")
        return back
    riddle = riddles[index]
    if answer not in [clean(a) for a in riddle["answers"]]:
        state["mistakes"] += 1
        flash("Not quite. Try again, or use the hint.", "bad")
    else:
        points = HINT_POINTS[player["difficulty"]] if index in state["hints"] else 100
        player["score"] += points
        state["index"] += 1
        flash(f"{random.choice(PRAISE)} +{points}. {riddle['explanation']}", "good")
        if state["index"] == len(riddles):
            perfect = state["mistakes"] == 0
            no_hints = not state["hints"]
            bonus = 200 + (100 if perfect else 0)
            player["score"] += bonus
            player["completed"][key] = 1 + perfect + no_hints  # stars (1-3)
            flash(f"Level complete! Bonus +{bonus}. You earned a magical key.", "good")
    for name, _, earned in get_achievements(player):
        if earned and name not in had:
            flash(f"Achievement unlocked: {name}", "badge")
    save_player(player)
    if key in player["completed"]:
        return redirect(url_for("complete_level", level_id=level_id))
    return back


@app.route("/complete_level/<int:level_id>")
def complete_level(level_id):
    """Show the reward. Points are only ever given inside play()."""
    player = current_player()
    if not player:
        return redirect(url_for("start"))
    if str(level_id) not in player["completed"]:
        abort(403)
    if len(player["completed"]) == len(LEVELS):
        return redirect(url_for("victory"))
    return render_template("complete.html", level_id=level_id, info=LEVELS[level_id - 1],
                           stars=player["completed"][str(level_id)])


@app.route("/dashboard")
@app.route("/victory")
def dashboard():
    player = current_player()
    if not player:
        return redirect(url_for("start"))
    won = len(player["completed"]) == len(LEVELS)
    if request.path == "/victory" and not won:
        abort(403)
    solved = sum(state["index"] for state in player["levels"].values())
    page = "victory.html" if request.path == "/victory" else "dashboard.html"
    return render_template(page, player=player, levels=LEVELS, won=won, solved=solved,
                           total=sum(len(l["riddles"]) for l in LEVELS),
                           badges=get_achievements(player), rank=get_rank(player["score"]))


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        session["animations"] = request.form.get("animations") == "on"
        flash("Settings saved.", "good")
        return redirect(url_for("settings"))
    return render_template("settings.html", player=current_player())


@app.route("/reset_progress", methods=["POST"])
def reset_progress():
    player = current_player()
    if not player:
        return redirect(url_for("start"))
    if request.form.get("confirm") != "yes":
        flash("Tick the box to confirm the reset.", "bad")
        return redirect(url_for("settings"))
    player.update(score=0, completed={}, levels={})
    save_player(player)
    return redirect(url_for("game_map"))


@app.route("/how_to_play")
def how_to_play():
    return render_template("how_to_play.html", hint_points=HINT_POINTS)


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(500)
def show_error(error):
    messages = {400: "That form expired. Go back, refresh and try again.",
                403: "This place is still locked.", 404: "There is no such place."}
    code = getattr(error, "code", 500)
    return render_template("error.html", message=messages.get(code, "Something went wrong.")), code


if __name__ == "__main__":
    app.run(debug=False)
