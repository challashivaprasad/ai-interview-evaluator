import json

from groq import Groq

from app.config import settings


client = Groq(
    api_key=settings.GROQ_API_KEY
)


def generate_interview_questions(
    job_role: str,
    number_of_questions: int = 5,
    difficulty: str = "Medium",
):

    prompt = f"""
You are an expert technical interviewer.

Generate {number_of_questions} interview questions
for the following job role:

Job Role: {job_role}

Difficulty: {difficulty}

For every question provide:

1. question_text
2. category
3. difficulty
4. expected_answer

Return ONLY valid JSON.

The JSON must have this format:

{{
    "questions": [
        {{
            "question_text": "Question here",
            "category": "Technical",
            "difficulty": "Medium",
            "expected_answer": "Expected answer here"
        }}
    ]
}}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": "You generate structured technical interview questions.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.3,
    )

    content = response.choices[0].message.content

    return json.loads(content)