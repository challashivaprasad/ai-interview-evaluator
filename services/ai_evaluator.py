import json

from groq import Groq

from app.config import settings


client = Groq(
    api_key=settings.GROQ_API_KEY
)


def evaluate_answer(
    question: str,
    expected_answer: str,
    candidate_answer: str,
    category: str,
    difficulty: str,
):

    prompt = f"""
You are an expert technical interview evaluator.

Evaluate the candidate's answer objectively.

Question:
{question}

Category:
{category}

Difficulty:
{difficulty}

Expected Answer:
{expected_answer}

Candidate Answer:
{candidate_answer}

Give scores from 0 to 100 for:

1. technical_score
2. relevance_score
3. completeness_score
4. clarity_score
5. communication_score

Calculate overall_score as the average of the five scores.

Also provide:

- strengths
- weaknesses
- feedback

Return ONLY valid JSON.

Use exactly this format:

{{
    "technical_score": 0,
    "relevance_score": 0,
    "completeness_score": 0,
    "clarity_score": 0,
    "communication_score": 0,
    "overall_score": 0,
    "strengths": "string",
    "weaknesses": "string",
    "feedback": "string"
}}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": "You are an objective interview evaluator.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    content = response.choices[0].message.content

    return json.loads(content)