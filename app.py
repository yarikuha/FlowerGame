import json
import os
import re
import sqlite3
import time

from flask import Flask, jsonify, request, send_from_directory

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("WORKS_DB", os.path.join(BASE, "works.db"))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # 單次請求最大 16 KB

ID_RE = re.compile(r"^[a-z_]{2,20}$")
_last_post = {}  # ip -> 上次上傳時間，簡單防洗版


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS works (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 player TEXT NOT NULL,
                 title TEXT NOT NULL,
                 items TEXT NOT NULL,
                 pack TEXT NOT NULL,
                 created INTEGER NOT NULL
               )"""
        )


def clean_text(value, limit):
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\x00-\x1f\x7f]", "", value).strip()[:limit]


def validate(data):
    if not isinstance(data, dict):
        return None, "格式錯誤"
    player = clean_text(data.get("player"), 12)
    if not player:
        return None, "缺少玩家名稱"
    title = clean_text(data.get("title"), 16)
    items = data.get("items")
    if not isinstance(items, list) or not 2 <= len(items) <= 9:
        return None, "花的數量不正確"
    clean_items = []
    for it in items:
        if not isinstance(it, dict):
            return None, "花的資料不正確"
        fid, x, y = it.get("id"), it.get("x"), it.get("y")
        if not (isinstance(fid, str) and ID_RE.match(fid)):
            return None, "花的種類不正確"
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 540 for v in (x, y)):
            return None, "花的位置不正確"
        clean_items.append({"id": fid, "x": round(x), "y": round(y)})
    pack = data.get("pack")
    if not (isinstance(pack, dict) and pack.get("t") in ("vase", "paper") and pack.get("s") in (0, 1)):
        return None, "包裝不正確"
    return {"player": player, "title": title, "items": clean_items,
            "pack": {"t": pack["t"], "s": pack["s"]}}, None


@app.route("/")
def index():
    for folder in (os.path.join(BASE, "static"), BASE):
        if os.path.exists(os.path.join(folder, "index.html")):
            return send_from_directory(folder, "index.html")
    return "找不到 index.html，請放在 static 資料夾裡。", 404


@app.get("/api/works")
def list_works():
    try:
        limit = max(1, min(100, int(request.args.get("limit", 60))))
    except ValueError:
        limit = 60
    with get_db() as db:
        rows = db.execute("SELECT * FROM works ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    works = [{"id": r["id"], "player": r["player"], "title": r["title"],
              "items": json.loads(r["items"]), "pack": json.loads(r["pack"]),
              "created": r["created"]} for r in rows]
    resp = jsonify({"works": works})
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.post("/api/works")
def add_work():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[0].strip()
    now = time.time()
    if now - _last_post.get(ip, 0) < 3:
        return jsonify({"error": "上傳太頻繁，請稍後再試"}), 429
    work, err = validate(request.get_json(silent=True))
    if err:
        return jsonify({"error": err}), 400
    _last_post[ip] = now
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO works (player, title, items, pack, created) VALUES (?,?,?,?,?)",
            (work["player"], work["title"], json.dumps(work["items"]),
             json.dumps(work["pack"]), int(now * 1000)),
        )
    return jsonify({"id": cur.lastrowid}), 201


init_db()

if __name__ == "__main__":
    app.run(debug=False, port=5000)
