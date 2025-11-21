# ai_engine/summarize.py
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=API_KEY)

def generate_summary(text):
    """
    Returns a notes-style summary (as plain text with simple markup)
    that will be converted to HTML by the app.
    """
    if not text or not text.strip():
        return "Please enter some text to summarize."

    prompt = f"""
Convert the following content into structured study NOTES. Use the format below:

# Title or Main Heading
## Subheading
- **Short bullet point** describing a concept.
- Use __underline__ to mark very important words.
- Keep each bullet short (one sentence).
- Add a short "Key Terms" section with a few underlined key words.

Do NOT output long paragraphs. Use headings and short bullet points only.

Text to convert:
{text}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error: {e}"
