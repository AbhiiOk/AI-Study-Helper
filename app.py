# app.py
from flask import Flask, render_template, request, jsonify, redirect, url_for
from ai_engine.summarize import generate_summary
from ai_engine.question_gen import generate_questions
from database import get_db_connection
import html
import re
import os
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

# ---------- helper: limited markdown -> html converter ----------
def simple_markdown_to_html(text):
    if not text:
        return ""

    # escape to avoid accidental HTML injection
    text = html.escape(text)

    # handle bold and underline (after escaping)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'__(.+?)__', r'<u>\1</u>', text)

    lines = text.splitlines()
    out_lines = []
    in_list = False

    for line in lines:
        l = line.strip()
        if l.startswith("# "):
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(f"<h2>{l[2:].strip()}</h2>")
        elif l.startswith("## "):
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(f"<h3>{l[3:].strip()}</h3>")
        elif l.startswith("- "):
            if not in_list:
                out_lines.append("<ul>")
                in_list = True
            out_lines.append(f"<li>{l[2:].strip()}</li>")
        elif l == "":
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append("<p></p>")
        else:
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(f"<p>{l}</p>")

    if in_list:
        out_lines.append("</ul>")

    return "\n".join(out_lines)


# ---------- routes ----------
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    user_text = request.form.get("user_text", "").strip()
    if not user_text:
        return jsonify({"error": "Please enter some text."}), 400

    # generate summary and 5 theory questions by default
    summary_raw = generate_summary(user_text)
    summary_html = simple_markdown_to_html(summary_raw)
    questions_text = generate_questions(user_text, count=5, qtype="theory")

    return jsonify({
        "summary_html": summary_html,
        "questions_text": questions_text,
        "count": 5,
        "user_text": user_text
    })


@app.route("/more_questions", methods=["POST"])
def more_questions():
    user_text = request.form.get("user_text", "").strip()
    qtype = request.form.get("qtype", "theory")
    try:
        current_count = int(request.form.get("current_count", "0"))
    except:
        current_count = 0

    if not user_text:
        return jsonify({"error": "Please enter some text."}), 400

    new_count = current_count + 5
    questions_text = generate_questions(user_text, count=new_count, qtype=qtype)

    return jsonify({
        "questions_text": questions_text,
        "new_count": new_count
    })


# ---------- Save / History / Delete ----------
@app.route("/save", methods=["POST"])
def save_response():
    # expects form fields: title (optional), summary_html, questions_text
    title = request.form.get("title", "").strip() or None
    summary_html = request.form.get("summary_html", "").strip()
    questions_text = request.form.get("questions_text", "").strip()

    if not summary_html or not questions_text:
        return jsonify({"error": "No summary or questions to save."}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        sql = "INSERT INTO saved_responses (title, summary_html, questions_text) VALUES (%s, %s, %s)"
        cursor.execute(sql, (title, summary_html, questions_text))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"DB error: {e}"}), 500
    finally:
        cursor.close()
        conn.close()

    return jsonify({"success": True})


@app.route("/history", methods=["GET"])
def history():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, summary_html, questions_text, created_at FROM saved_responses ORDER BY created_at DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    # rows is list of tuples: (id, title, summary_html, questions_text, created_at)
    return render_template("history.html", rows=rows)


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM saved_responses WHERE id=%s", (item_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        cursor.close()
        conn.close()
        return jsonify({"error": str(e)}), 500

    cursor.close()
    conn.close()
    return redirect(url_for("history"))


if __name__ == "__main__":
    app.run(debug=True)
