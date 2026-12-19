
import os
import json
import re

from dotenv import load_dotenv
from google import genai

load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"


def generate_questions(material_text, question_count=5):

    if not material_text or not material_text.strip():
        raise ValueError("The study material contains no readable text.")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check your .env file."
        )

    question_count = max(1, min(int(question_count), 10))

    # Limit text sent to Gemini
    material_text = material_text[:18000]

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are an educational quiz generator for high-school students.

Read the study material below and create exactly {question_count}
multiple-choice questions.

RULES:
1. Questions must come directly from the supplied material.
2. Use clear, simple English.
3. Each question must have exactly four answer options.
4. Only one option must be correct.
5. Include a short explanation.
6. Include the topic being tested.
7. Avoid duplicate questions.
8. Do not invent facts outside the material.

Return ONLY valid JSON in this exact structure:

{{
  "questions": [
    {{
      "question": "Question text",
      "options": [
        "Option A",
        "Option B",
        "Option C",
        "Option D"
      ],
      "correct_answer": "Option A",
      "explanation": "Short explanation.",
      "topic": "Topic name"
    }}
  ]
}}

STUDY MATERIAL:
{material_text}
"""

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        response_text = response.text

        if not response_text:
            raise ValueError("Gemini returned an empty response.")

        # Remove optional Markdown JSON fences
        response_text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response_text.strip(),
            flags=re.IGNORECASE
        )

        data = json.loads(response_text)
        questions = data.get("questions")

        if not isinstance(questions, list):
            raise ValueError("Gemini returned an invalid question list.")

        if len(questions) != question_count:
            raise ValueError(
                "Gemini did not generate the requested number of questions. "
                "Please try again."
            )

        validated_questions = []

        for item in questions:

            question = item.get("question")
            options = item.get("options")
            correct_answer = item.get("correct_answer")
            explanation = item.get("explanation")
            topic = item.get("topic")

            if not all([
                question,
                isinstance(options, list),
                correct_answer,
                explanation,
                topic
            ]):
                raise ValueError("A generated question is incomplete.")

            if len(options) != 4:
                raise ValueError(
                    "A generated question does not have four options."
                )

            if correct_answer not in options:
                raise ValueError(
                    "The correct answer is not among the options."
                )

            validated_questions.append({
                "question": str(question),
                "options": [str(option) for option in options],
                "correct_answer": str(correct_answer),
                "explanation": str(explanation),
                "topic": str(topic)
            })

        return validated_questions

    except json.JSONDecodeError as error:
        raise ValueError(
            "Gemini returned invalid JSON. Please try again."
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Question generation failed: {error}"
        ) from error
