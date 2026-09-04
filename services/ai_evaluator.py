import json

from fastapi import HTTPException, status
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
    context: str = "",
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

Knowledge Context:
{context}

Use the Knowledge Context as an additional technical reference.

Evaluate the candidate's answer based on:

1. Technical accuracy
2. Relevance to the question
3. Completeness of the answer
4. Clarity of explanation
5. Communication quality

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

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an objective technical interview evaluator. "
                        "Return only valid JSON."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.2,
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Empty AI response")

        content = content.strip()

        if content.startswith("```"):
            content = (
                content
                .replace("```json", "")
                .replace("```", "")
                .strip()
            )

        result = json.loads(content)

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI evaluation service failed",
        )

    required_fields = [
        "technical_score",
        "relevance_score",
        "completeness_score",
        "clarity_score",
        "communication_score",
        "overall_score",
        "strengths",
        "weaknesses",
        "feedback",
    ]

    for field in required_fields:
        if field not in result:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI evaluation response missing field: {field}",
            )

    score_fields = [
        "technical_score",
        "relevance_score",
        "completeness_score",
        "clarity_score",
        "communication_score",
        "overall_score",
    ]

    for field in score_fields:
        try:
            score = float(result[field])
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Invalid AI evaluation score: {field}",
            )

        if not 0 <= score <= 100:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI evaluation score out of range: {field}",
            )

        result[field] = score

    calculated_overall = (
        result["technical_score"]
        + result["relevance_score"]
        + result["completeness_score"]
        + result["clarity_score"]
        + result["communication_score"]
    ) / 5

    result["overall_score"] = round(calculated_overall, 2)

    return result