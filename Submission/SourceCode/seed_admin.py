import os
import getpass

from dotenv import load_dotenv
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal, Base, engine
from models import User
from auth import hash_password
from logging_config import logger


load_dotenv()


def create_admin():

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        name = os.getenv("ADMIN_NAME", "System Administrator")
        email = os.getenv("ADMIN_EMAIL", "admin@support.com").strip().lower()

        password = getpass.getpass("Enter administrator password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("An account with this email already exists.")
            print("No changes were made.")
            return

        admin = User(
            name=name,
            email=email,
            password=hash_password(password),
            role="admin",
            is_active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        logger.info(
            "Administrator account created: user_id=%s",
            admin.id
        )

        print("Administrator created successfully!")
        print(f"Administrator ID: {admin.id}")
        print(f"Administrator email: {admin.email}")

    except SQLAlchemyError:

        db.rollback()

        logger.exception("Administrator database setup failed")

        print("Administrator setup failed.")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()