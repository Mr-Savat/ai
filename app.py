from flask import Flask, request, jsonify, send_from_directory
import csv
import os
import difflib
from groq import Groq
from dotenv import load_dotenv  # <-- import dotenv

# === Load environment variables ===
load_dotenv()  # will read .env file automatically
groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("❌ GROQ_API_KEY not found. Please set it in .env file.")

app = Flask(__name__)

# === Load FAQ CSV ===
faq_list = []
with open("faq.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        faq_list.append({"q": row["question"], "a": row["answer"]})

# === Groq API Setup ===
groq_client = Groq(api_key=groq_api_key)

def search_faq(user_question):
    questions = [f["q"] for f in faq_list]
    matches = difflib.get_close_matches(user_question, questions, n=1, cutoff=0.6)
    if matches:
        for f in faq_list:
            if f["q"] == matches[0]:
                return f["a"], "FAQ"
    return None, None

def ask_groq(user_question):
    completion = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",  # Groq free model
        messages=[
            {"role": "system", "content": "You are Norton University Assistant."},
            {"role": "user", "content": user_question}
        ]
    )
    return completion.choices[0].message.content

# === API Route ===
@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    question = data.get("question", "")

    # Step 1: Check FAQ
    answer, source = search_faq(question)

    # Step 2: If not found, fallback to Groq
    if not answer:
        answer = ask_groq(question)
        source = "Groq"

    return jsonify({"answer": answer, "source": source})

# === Serve frontend ===
@app.route("/")
def serve_index():
    return send_from_directory("static", "index.html")

@app.route("/<path:path>")
def serve_static(path):
    return send_from_directory("static", path)

if __name__ == "__main__":
    app.run(debug=True)
