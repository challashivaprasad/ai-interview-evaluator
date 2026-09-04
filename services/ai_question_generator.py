import json

from fastapi import HTTPException, status
from groq import Groq

from app.config import settings


client = Groq(api_key=settings.GROQ_API_KEY)


def generate_interview_questions(
    job_role: str,
    context: str,
    number_of_questions: int = 8,
):
    if not context.strip():
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No relevant knowledge found for question generation.",
        )

    prompt = f"""
You are an expert technical interviewer.

Generate exactly {number_of_questions} interview questions for the
following job role.

Job Role:
{job_role}

IMPORTANT:
The questions MUST be generated ONLY from the provided Knowledge Context.

Do NOT use external knowledge.
Do NOT invent concepts that are not present in the Knowledge Context.

Knowledge Context:
{context}

Requirements:

1. Generate exactly 8 questions.
2. Generate 4 MCQ questions.
3. Generate 4 descriptive questions.
4. Generate 2 Easy questions.
5. Generate 3 Medium questions.
6. Generate 3 Hard questions.
7. Questions must cover different topics from the Knowledge Context.
8. Do not generate duplicate or nearly identical questions.
9. Every MCQ must have exactly 4 options.
10. Every MCQ must have exactly one correct answer.
11. The correct answer must be exactly one of the options.
12. Descriptive questions must have options set to null.
13. Descriptive questions must have correct_answer set to null.
14. Every question must have an expected_answer.
15. Expected answers must be based ONLY on the Knowledge Context.
16. Use meaningful technical categories.
17. Questions must be suitable for a technical interview.

Return ONLY valid JSON.

Use exactly this structure:

{{
    "questions": [
        {{
            "question_text": "Question here",
            "category": "Technical category",
            "difficulty": "Easy",
            "question_type": "mcq",
            "options": [
                "Option A",
                "Option B",
                "Option C",
                "Option D"
            ],
            "correct_answer": "Option A",
            "expected_answer": "Expected answer based on the knowledge context."
        }},
        {{
            "question_text": "Question here",
            "category": "Technical category",
            "difficulty": "Medium",
            "question_type": "descriptive",
            "options": null,
            "correct_answer": null,
            "expected_answer": "Expected answer based on the knowledge context."
        }}
    ]
}}
"""

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert technical interview question "
                        "generator. Return only valid JSON."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.3,
            max_completion_tokens=12000,
            reasoning_effort="low",
            include_reasoning=False,
            response_format={"type": "json_object"},
        )

        message = response.choices[0].message
        content = message.content

        print("QUESTION GENERATION RESPONSE RECEIVED")
        print(f"CONTENT EMPTY: {not bool(content)}")

        if not content:
            print(f"FULL MESSAGE: {message}")
            raise ValueError("Empty AI response")

        content = content.strip()

        if content.startswith("```"):
            content = content.replace("```json", "")
            content = content.replace("```", "")
            content = content.strip()

        result = json.loads(content)

    except HTTPException:
        raise

    except Exception as e:
        print(
            f"QUESTION GENERATION ERROR: "
            f"{type(e).__name__}: {e}"
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"AI question generation service failed: "
                f"{type(e).__name__}: {e}"
            ),
        )

    if "questions" not in result:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI response missing questions",
        )

    questions = result["questions"]

    if not isinstance(questions, list):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI questions must be returned as a list.",
        )

    if len(questions) != number_of_questions:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI must generate exactly {number_of_questions} questions.",
        )

    valid_difficulties = {"Easy", "Medium", "Hard"}
    valid_types = {"mcq", "descriptive"}

    mcq_count = 0
    descriptive_count = 0

    difficulty_counts = {
        "Easy": 0,
        "Medium": 0,
        "Hard": 0,
    }

    for question in questions:

        required_fields = [
            "question_text",
            "category",
            "difficulty",
            "question_type",
            "options",
            "correct_answer",
            "expected_answer",
        ]

        for field in required_fields:
            if field not in question:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"AI question missing field: {field}",
                )

        if question["difficulty"] not in valid_difficulties:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Invalid question difficulty generated by AI.",
            )

        if question["question_type"] not in valid_types:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Invalid question type generated by AI.",
            )

        difficulty_counts[question["difficulty"]] += 1

        if question["question_type"] == "mcq":

            mcq_count += 1

            options = question["options"]

            if not isinstance(options, list) or len(options) != 4:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Every MCQ must contain exactly 4 options.",
                )

            if len(set(options)) != 4:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="MCQ options must be unique.",
                )

            if question["correct_answer"] not in options:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="MCQ correct answer must match one of the options.",
                )

        else:

            descriptive_count += 1

            if question["options"] is not None:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Descriptive questions must have options set to null.",
                )

            if question["correct_answer"] is not None:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Descriptive questions must have correct_answer set to null.",
                )

    if mcq_count != 4:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI must generate exactly 4 MCQ questions. Generated: {mcq_count}",
        )

    if descriptive_count != 4:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "AI must generate exactly 4 descriptive questions. "
                f"Generated: {descriptive_count}"
            ),
        )

    if difficulty_counts["Easy"] != 2:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "AI must generate exactly 2 Easy questions. "
                f"Generated: {difficulty_counts['Easy']}"
            ),
        )

    if difficulty_counts["Medium"] != 3:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "AI must generate exactly 3 Medium questions. "
                f"Generated: {difficulty_counts['Medium']}"
            ),
        )

    if difficulty_counts["Hard"] != 3:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "AI must generate exactly 3 Hard questions. "
                f"Generated: {difficulty_counts['Hard']}"
            ),
        )

    return result