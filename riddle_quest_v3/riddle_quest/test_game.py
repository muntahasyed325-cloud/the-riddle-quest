"""Plays the whole game automatically. Uses a temporary save file."""
import tempfile
import xml.dom.minidom as xml
from pathlib import Path
import app as game

game.SAVE_FILE = Path(tempfile.mkdtemp()) / "progress.json"
c = game.app.test_client()
c.get("/")
with c.session_transaction() as s:
    token = s["csrf"]

def post(url, **data):
    return c.post(url, data={"csrf": token, **data})

assert c.post("/start", data={}).status_code == 400          # no CSRF token
assert post("/start", name="Tester", avatar=game.AVATARS[0], difficulty="Easy").status_code == 302
assert c.get("/level/2").status_code == 403                  # locked
assert c.get("/level/9").status_code == 404
for n, level in enumerate(game.LEVELS, 1):
    for i, r in enumerate(level["riddles"]):
        assert c.get(f"/level/{n}").status_code == 200
        if n == 1 and i == 0:
            post("/submit_answer", level_id=1, riddle=0, answer="zebra")
            post("/use_hint", level_id=1, riddle=0)
        for _ in range(2):   # second send is a duplicate
            post("/submit_answer", level_id=n, riddle=i, answer=f"  The {r['answers'][0].upper()}! ")
with c.session_transaction() as s:
    pid = s["player_id"]
p = game.load_all()[pid]
assert len(p["completed"]) == 6
assert p["score"] == 30*100 - 20 + 6*200 + 5*100, p["score"]
for url in ["/", "/map", "/dashboard", "/victory", "/settings", "/how_to_play", "/level/1"]:
    assert c.get(url).status_code == 200, url
assert all(earned for _, _, earned in game.get_achievements(p))
assert post("/reset_progress").status_code == 302          # no confirmation
assert game.load_all()[pid]["score"] == p["score"]
post("/reset_progress", confirm="yes")
assert game.load_all()[pid]["score"] == 0
assert c.get("/victory").status_code == 403
assert c.get("/complete_level/1").status_code == 403
for i, r in enumerate(game.LEVELS[0]["riddles"]):
    post("/submit_answer", level_id=1, riddle=i, answer=r["answers"][0])
assert c.get("/complete_level/1").status_code == 200
for level in game.LEVELS:
    svg = f"static/images/{level['theme']}.svg"
    xml.parse(str(game.BASE / svg))                          # picture is valid
    assert c.get("/" + svg).status_code == 200
assert c.get("/static/js/game.js").status_code == 200
assert b"jungle-end" in c.get("/complete_level/1").data
game.SAVE_FILE.write_text("{broken")
assert game.load_all() == {} and game.SAVE_FILE.with_suffix(".bak").exists()
assert game.get_rank(0) == "Apprentice" and game.get_rank(5000) == "Grand Master"
post("/start", name="Again", avatar=game.AVATARS[1], difficulty="Hard")
post("/settings")
assert b"still" in c.get("/").data
print("ALL TESTS PASSED, final score", p["score"])
