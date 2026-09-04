from pathlib import Path


KNOWLEDGE_DIR = Path("knowledge")


def load_documents() -> list[dict]:
    documents = []

    for file_path in KNOWLEDGE_DIR.rglob("*"):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() != ".txt":
            continue

        content = file_path.read_text(encoding="utf-8")

        if not content.strip():
            continue

        relative_path = file_path.relative_to(KNOWLEDGE_DIR)

        job_role = relative_path.parts[0] if len(relative_path.parts) > 1 else "general"

        documents.append(
            {
                "source": str(relative_path),
                "job_role": job_role,
                "content": content,
            }
        )

    return documents