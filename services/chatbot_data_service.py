from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from models.interview import Interview
from models.user import User
from models.final_report import FinalReport


def get_candidate_interview_data(
    db: Session,
    user_id: int,
) -> str:

    # Get the logged-in candidate
    candidate = db.scalar(
        select(User)
        .where(
            User.id == user_id,
            User.role == "candidate",
        )
    )

    if not candidate:
        return "Candidate information is not available."

    interviews = db.scalars(
        select(Interview)
        .where(Interview.user_id == user_id)
        .options(
            selectinload(Interview.job_role),
            selectinload(Interview.final_report),
        )
        .order_by(Interview.id.desc())
    ).all()

    data = {
        "candidate_name": candidate.name,
        "candidate_id": candidate.id,
        "interviews": [],
    }

    if not interviews:
        return str(data)

    for interview in interviews:

        report = interview.final_report

        interview_data = {
            "interview_id": interview.id,
            "job_role": (
                interview.job_role.name
                if interview.job_role
                else "Unknown"
            ),
            "status": interview.status,
            "started_at": (
                interview.started_at.isoformat()
                if interview.started_at
                else None
            ),
            "completed_at": (
                interview.completed_at.isoformat()
                if interview.completed_at
                else None
            ),
        }

        if report:
            interview_data["final_report"] = {
                "overall_score": report.overall_score,
                "technical_score": report.technical_score,
                "communication_score": report.communication_score,
                "strengths": report.strengths,
                "weaknesses": report.weaknesses,
                "recommendation": report.recommendation,
            }
        else:
            interview_data["final_report"] = None

        data["interviews"].append(interview_data)

    return str(data)


def get_admin_application_data(
    db: Session,
) -> str:


    candidates = db.scalars(
        select(User)
        .where(User.role == "candidate")
        .order_by(User.id)
    ).all()

    candidate_list = [
        {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
        }
        for candidate in candidates
    ]


    total_candidates = len(candidates)

    total_interviews = db.scalar(
        select(func.count(Interview.id))
    ) or 0

    completed_interviews = db.scalar(
        select(func.count(Interview.id))
        .where(Interview.status == "completed")
    ) or 0

    in_progress_interviews = db.scalar(
        select(func.count(Interview.id))
        .where(Interview.status == "in_progress")
    ) or 0

    average_score = db.scalar(
        select(func.avg(FinalReport.overall_score))
    )

    if average_score is not None:
        average_score = round(float(average_score), 2)

    return str({
        "candidates": candidate_list,
        "total_candidates": total_candidates,
        "total_interviews": total_interviews,
        "completed_interviews": completed_interviews,
        "in_progress_interviews": in_progress_interviews,
        "average_interview_score": average_score,
    })