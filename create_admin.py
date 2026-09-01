from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.security import hash_password
from models.user import User


def create_admin():
    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip()
    password = getpass("Enter admin password: ")

    if not name or not email or not password:
        print("All fields are required.")
        return

    db = SessionLocal()

    try:
        existing_user = db.scalar(
            select(User).where(
                User.email == email
            )
        )

        if existing_user:
            print("A user with this email already exists.")
            return

        admin = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("Admin created successfully.")
        print(f"Name: {admin.name}")
        print(f"Email: {admin.email}")
        print("Role: admin")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()