from database import Base, engine
from models import User, SupportTicket


def initialize_database():

    Base.metadata.create_all(bind=engine)

    print("Database initialized successfully!")
    print("Users table created.")
    print("SupportTickets table created.")


if __name__ == "__main__":
    initialize_database()