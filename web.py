#!/usr/bin/env python3
"""Family Relic Web UI — http://localhost:5050"""
import os, json, glob
from flask import Flask, render_template, request, redirect, url_for, jsonify
from family_relic import enhance_story, save_piece, strip_thinking
import threading

app = Flask(__name__)
VAULT = os.path.join(os.path.dirname(__file__), "vault")


@app.route("/")
def index():
    index_path = os.path.join(VAULT, "index.json")
    pieces = json.load(open(index_path)).get("pieces", []) if os.path.exists(index_path) else []
    pieces_sorted = sorted(pieces, key=lambda x: x.get("date",""), reverse=True)
    return render_template("index.html", pieces=pieces_sorted, count=len(pieces_sorted))


@app.route("/submit", methods=["POST"])
def submit():
    name = request.form.get("name", "").strip()
    text = request.form.get("text", "").strip()
    if not name or not text:
        return redirect(url_for("index"))
    def process():
        enhanced = enhance_story(text, name)
        if enhanced:
            save_piece(name, enhanced, text)
    threading.Thread(target=process).start()
    return render_template("processing.html", name=name)


@app.route("/piece/<uid>")
def piece(uid):
    index_path = os.path.join(VAULT, "index.json")
    if not os.path.exists(index_path):
        return "Vault empty", 404
    idx = json.load(open(index_path))
    entry = next((p for p in idx["pieces"] if p["uid"] == uid), None)
    if not entry:
        return "Not found", 404
    filepath = os.path.join(VAULT, entry["file"])
    content = open(filepath).read() if os.path.exists(filepath) else ""
    # Strip front matter
    parts = content.split("---", 2)
    body = parts[2].strip() if len(parts) >= 3 else content
    return render_template("piece.html", entry=entry, body=body)


@app.route("/api/vault")
def api_vault():
    index_path = os.path.join(VAULT, "index.json")
    data = json.load(open(index_path)) if os.path.exists(index_path) else {"pieces": []}
    return jsonify(data)


if __name__ == "__main__":
    app.run(port=5050, debug=False)
