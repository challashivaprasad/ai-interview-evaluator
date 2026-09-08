from fastapi import HTTPException, status


def require_candidate(
    user_role: str,
) -> None:
    """
    Verify that the current user is a candidate.
    """

    if user_role != "candidate":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candidate access required.",
        )


def require_admin(
    user_role: str,
) -> None:
    """
    Verify that the current user is an administrator.
    """

    if user_role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )