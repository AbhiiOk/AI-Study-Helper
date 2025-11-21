# ai_engine/question_gen.py
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=API_KEY)

def generate_questions(text, count=5, qtype="theory"):
    """
    qtype: "theory" or "mcq"
    count: number of questions to generate
    Returns text (numbered list). Frontend displays it.
    """
    if not text or not text.strip():
        return "Please enter text to generate questions."

    if qtype not in ("theory", "mcq"):
        qtype = "theory"

    if qtype == "mcq":
        instruct = f"Generate {count} multiple-choice questions (A–D) with 4 options each. Put the correct option in parentheses after each question like (Ans: A). Number them 1., 2., etc."
    else:
        instruct = f"Generate {count} short theory / descriptive questions suitable for practice. Number them 1., 2., etc."

    prompt = f"""
{instruct}

Text:
{text}

Output only the questions as a numbered list. For MCQs include options (A), (B), (C), (D) and the correct answer in parentheses as (Ans: X) after each question.
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error: {e}"
