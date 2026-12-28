
from getpass import getpass

from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.user import User


def create_admin():
    email = input("Administrator email: ").strip().lower()
    full_name = input("Administrator full name: ").strip()

    if not email or not full_name:
        print("Email and full name are required.")
        return

    password = getpass("Administrator password: ")
    confirm_password = getpass("Confirm password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    db = SessionLocal()

    try:
        existing_user = (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

        if existing_user:
            print("A user with this email already exists.")
            return

        admin = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role="ADMIN",
            is_active=True,
        )

        db.add(admin)
        db.commit()

        print("Administrator account created successfully.")

    except IntegrityError:
        db.rollback()
        print("Unable to create administrator: email may already exist.")

    except Exception:
        db.rollback()
        print("Administrator creation failed.")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
