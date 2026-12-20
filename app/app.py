"""NoteKeeper: a small Flask web application that stores notes in PostgreSQL.

Endpoints
  /                 list notes and a form to add one
  POST /notes       create a note
  POST /notes/<id>/delete
  /health           liveness (process is up)
  /ready            readiness (database reachable)
  /memory-load      allocate memory for a while (used to demonstrate the memory based HPA)
"""
import os
import socket
import threading
import time

import psycopg2
from flask import Flask, redirect, render_template_string, request, jsonify

app = Flask(__name__)
POD = socket.gethostname()
_held = []                     # memory blocks kept alive by /memory-load
_lock = threading.Lock()


def db():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "postgres"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "notesdb"),
        user=os.environ.get("DB_USER", "notes"),
        password=os.environ.get("DB_PASSWORD", ""),
        connect_timeout=3,
    )


def init_db():
    """Create the table once. Several replicas start at the same time, so the
    DDL runs under a PostgreSQL advisory lock; otherwise two concurrent
    CREATE TABLE IF NOT EXISTS statements can fail with a duplicate key error."""
    for attempt in range(30):
        try:
            with db() as conn, conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(4242)")
                cur.execute("""CREATE TABLE IF NOT EXISTS notes (
                                 id SERIAL PRIMARY KEY,
                                 title VARCHAR(120) NOT NULL,
                                 body TEXT NOT NULL,
                                 created_at TIMESTAMP NOT NULL DEFAULT NOW())""")
            return
        except psycopg2.Error:
            time.sleep(2)


PAGE = """<!doctype html><html><head><title>NoteKeeper</title>
<style>
 body{font-family:Segoe UI,Arial,sans-serif;background:#f3f5f9;margin:0}
 header{background:#0b2a5b;color:#fff;padding:14px 32px;font-size:20px;font-weight:600}
 main{max-width:760px;margin:24px auto;padding:0 16px}
 .card{background:#fff;border-radius:8px;padding:16px 20px;margin-bottom:14px;box-shadow:0 1px 3px rgba(0,0,0,.12)}
 input,textarea{width:100%;padding:8px;margin:6px 0 10px;border:1px solid #c9d0dc;border-radius:4px;box-sizing:border-box;font:inherit}
 button{background:#1f5fbf;color:#fff;border:0;padding:8px 18px;border-radius:4px;cursor:pointer}
 .del{background:#b3261e;padding:4px 10px;font-size:12px;float:right}
 small{color:#6b7280} footer{text-align:center;color:#6b7280;font-size:12px;margin:24px}
</style></head><body>
<header>NoteKeeper</header><main>
<div class="card"><form method="post" action="/notes">
 <label>Title</label><input name="title" id="title" required maxlength="120">
 <label>Note</label><textarea name="body" id="body" rows="3" required></textarea>
 <button id="save">Save note</button></form></div>
<h3>{{ notes|length }} note(s) stored in PostgreSQL</h3>
{% for n in notes %}<div class="card note">
 <form method="post" action="/notes/{{ n[0] }}/delete"><button class="del">Delete</button></form>
 <b>{{ n[1] }}</b><p>{{ n[2] }}</p><small>#{{ n[0] }} &middot; {{ n[3].strftime('%d %b %Y %I:%M %p') }}</small></div>
{% endfor %}
</main><footer>served by pod {{ pod }}</footer></body></html>"""


@app.route("/")
def index():
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, title, body, created_at FROM notes ORDER BY id DESC")
        notes = cur.fetchall()
    return render_template_string(PAGE, notes=notes, pod=POD)


@app.route("/notes", methods=["POST"])
def add_note():
    title = request.form.get("title", "").strip()[:120]
    body = request.form.get("body", "").strip()
    if title and body:
        with db() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO notes (title, body) VALUES (%s, %s)", (title, body))
    return redirect("/")


@app.route("/notes/<int:note_id>/delete", methods=["POST"])
def delete_note(note_id):
    with db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    return redirect("/")


@app.route("/health")
def health():
    return jsonify(status="ok", pod=POD)


@app.route("/ready")
def ready():
    try:
        with db() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(status="ready", pod=POD)
    except psycopg2.Error:
        return jsonify(status="database unavailable", pod=POD), 503


@app.route("/memory-load")
def memory_load():
    """Allocate `mb` MiB and keep it for `seconds`, then release it."""
    mb = max(1, min(int(request.args.get("mb", 50)), 200))
    seconds = max(1, min(int(request.args.get("seconds", 120)), 600))
    block = bytearray(mb * 1024 * 1024)
    for i in range(0, len(block), 4096):      # touch every page so it is really resident
        block[i] = 1
    with _lock:
        _held.append(block)

    def release():
        time.sleep(seconds)
        with _lock:
            _held.remove(block)
    threading.Thread(target=release, daemon=True).start()
    return jsonify(pod=POD, allocated_mb=mb, held_for_seconds=seconds,
                   blocks_held=len(_held))


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
