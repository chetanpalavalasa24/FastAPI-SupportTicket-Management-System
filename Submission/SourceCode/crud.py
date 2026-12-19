from sqlalchemy.orm import Session

from models import SupportTicket


def create_ticket(db: Session, ticket_data, user_id: int):

    ticket = SupportTicket(
        **ticket_data.model_dump(),
        user_id=user_id
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return ticket


def get_user_tickets(db: Session, user_id: int):

    return db.query(SupportTicket).filter(
        SupportTicket.user_id == user_id
    ).order_by(
        SupportTicket.created_at.desc(),
        SupportTicket.id.desc()
    ).all()


def get_ticket_by_id(db: Session, ticket_id: int):

    return db.query(SupportTicket).filter(
        SupportTicket.id == ticket_id
    ).first()


def update_ticket(db: Session, ticket, update_data: dict):

    for field, value in update_data.items():
        setattr(ticket, field, value)

    db.commit()
    db.refresh(ticket)

    return ticket


def delete_ticket(db: Session, ticket):

    db.delete(ticket)
    db.commit()

    return True