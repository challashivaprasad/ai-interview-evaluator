from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import get_current_admin, get_current_user

from models.job_role import JobRole
from models.user import User

from schemas.job_role import (
    JobRoleCreate,
    JobRoleResponse,
)


router = APIRouter(
    prefix="/job-roles",
    tags=["Job Roles"],
)



@router.post(
    "",
    response_model=JobRoleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job_role(
    request: JobRoleCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):

    existing_job_role = db.scalar(
        select(JobRole).where(
            JobRole.name == request.name
        )
    )

    if existing_job_role:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Job role already exists",
        )

    job_role = JobRole(
        name=request.name,
        description=request.description,
    )

    db.add(job_role)
    db.commit()
    db.refresh(job_role)

    return job_role



@router.get(
    "",
    response_model=list[JobRoleResponse],
)
def get_job_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    job_roles = db.scalars(
        select(JobRole)
        .order_by(JobRole.id)
    ).all()

    return job_roles


@router.get(
    "/{job_role_id}",
    response_model=JobRoleResponse,
)
def get_job_role(
    job_role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    job_role = db.get(
        JobRole,
        job_role_id,
    )

    if job_role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job role not found",
        )

    return job_role


@router.put(
    "/{job_role_id}",
    response_model=JobRoleResponse,
)
def update_job_role(
    job_role_id: int,
    request: JobRoleCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):

    job_role = db.get(
        JobRole,
        job_role_id,
    )

    if job_role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job role not found",
        )

    existing_job_role = db.scalar(
        select(JobRole).where(
            JobRole.name == request.name,
            JobRole.id != job_role_id,
        )
    )

    if existing_job_role:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another job role with this name already exists",
        )

    job_role.name = request.name
    job_role.description = request.description

    db.commit()
    db.refresh(job_role)

    return job_role


@router.delete(
    "/{job_role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_job_role(
    job_role_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):

    job_role = db.get(
        JobRole,
        job_role_id,
    )

    if job_role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job role not found",
        )

    db.delete(job_role)
    db.commit()

    return None