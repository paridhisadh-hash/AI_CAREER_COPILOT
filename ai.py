from google import genai
from google.genai import types
from dotenv import load_dotenv
import json
import os

load_dotenv(override=True)


def get_client():
    """Return a Gemini client configured from GEMINI_API_KEY."""
    load_dotenv(override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing in .env")
    return genai.Client(api_key=api_key)


def _fallback_response(error_message):
    """Return a consistent empty response structure with an error message."""
    return {
        "skills": [],
        "missing_skills": [],
        "roadmap": [],
        "interview_questions": [],
        "error": error_message,
    }


def analyze_resume(resume_text, user_goal):
    """Analyze a resume against a target role using the Gemini API."""
    prompt = f"""
You are a senior software engineer and hiring manager.
Evaluate the resume based on the user's goal.
User goal: "{user_goal}"

STRICT RULES:
- Extract only relevant skills for this goal
- Remove irrelevant tools (e.g., Excel for backend roles)
- Identify real gaps
- Generate roadmap only for missing skills/fields
- Make output DIFFERENT based on goal

Return only JSON with this exact structure:
{{
  "skills": [],
  "missing_skills": [],
  "roadmap": [],
  "interview_questions": []
}}

RESUME:
{resume_text}
"""

    try:
        client = get_client()
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction="You are a strict hiring manager.",
                temperature=0.3,
                response_mime_type="application/json",
            ),
        )
        content = (response.text or "").strip()

        start = content.find("{")
        end = content.rfind("}") + 1
        if start == -1 or end <= start:
            raise ValueError("Model response did not contain valid JSON.")

        parsed = json.loads(content[start:end])
        if not isinstance(parsed, dict):
            raise ValueError("Model response JSON must be an object.")

        return {
            "skills": parsed.get("skills", []),
            "missing_skills": parsed.get("missing_skills", []),
            "roadmap": parsed.get("roadmap", []),
            "interview_questions": parsed.get("interview_questions", []),
        }

    except Exception as e:
        return _fallback_response(str(e))
