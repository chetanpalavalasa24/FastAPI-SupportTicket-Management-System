import os
from typing import List

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    status
)

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from starlette.middleware.sessions import SessionMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from database import Base, engine, get_db
from models import User, SupportTicket

from schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    MessageResponse,
    TicketCreate,
    TicketUpdate,
    TicketPatch,
    TicketResponse,
    UserDashboardResponse,
    AdminDashboardResponse,
    AdminTicketPatch,
    AdminTicketResponse
)

from auth import (
    hash_password,
    verify_password,
    get_current_user,
    require_admin,
    require_normal_user
)

from crud import (
    create_ticket,
    get_user_tickets,
    get_ticket_by_id,
    update_ticket,
    delete_ticket
)

from cache import (
    get_cached_tickets,
    set_cached_tickets,
    invalidate_ticket_cache
)

from logging_config import logger


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "SESSION_SECRET_KEY is missing from environment"
    )


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

Base.metadata.create_all(bind=engine)


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Online Support Ticket Management System",
    description="FastAPI Graded Practical Assignment",
    version="1.0.0"
)


# ==========================================
# SESSION MIDDLEWARE
# ==========================================

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    session_cookie="support_session",
    same_site="lax",
    https_only=False
)


# ==========================================
# HOME ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Online Support Ticket Management System API"
    }


# ==========================================
# USER REGISTRATION
# ==========================================

@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):

    try:

        normalized_email = str(user_data.email).lower()

        existing_user = db.query(User).filter(
            User.email == normalized_email
        ).first()

        if existing_user:

            logger.warning(
                "Registration failed: duplicate email"
            )

            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        new_user = User(
            name=user_data.name,
            email=normalized_email,
            password=hash_password(user_data.password),
            role="user",
            is_active=True
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        logger.info(
            "New user registered: user_id=%s",
            new_user.id
        )

        return new_user

    except HTTPException:
        raise

    except IntegrityError:

        db.rollback()

        logger.warning(
            "Registration conflict"
        )

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during registration"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Unexpected registration error"
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred"
        )


# ==========================================
# USER LOGIN
# ==========================================

@app.post(
    "/login",
    response_model=MessageResponse
)
def login_user(
    user_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):

    normalized_email = str(user_data.email).lower()

    try:

        user = db.query(User).filter(
            User.email == normalized_email
        ).first()

    except SQLAlchemyError:

        logger.exception(
            "Database failure during login"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    if not user or not verify_password(
        user_data.password,
        user.password
    ):

        logger.warning(
            "Login failed: invalid credentials"
        )

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:

        logger.warning(
            "Login failed: inactive account"
        )

        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    request.session.clear()

    request.session["user_id"] = user.id
    request.session["role"] = user.role

    logger.info(
        "Login successful: user_id=%s",
        user.id
    )

    return {
        "message": "Login successful"
    }


# ==========================================
# USER LOGOUT
# ==========================================

@app.post(
    "/logout",
    response_model=MessageResponse
)
def logout_user(
    request: Request,
    current_user: User = Depends(get_current_user)
):

    user_id = current_user.id

    request.session.clear()

    logger.info(
        "Logout successful: user_id=%s",
        user_id
    )

    return {
        "message": "Logout successful"
    }


# ==========================================
# USER PROFILE
# ==========================================

@app.get(
    "/profile",
    response_model=UserResponse
)
def get_profile(
    current_user: User = Depends(get_current_user)
):

    logger.info(
        "Profile accessed: user_id=%s",
        current_user.id
    )

    return current_user


# ==========================================
# ADMIN AUTHORIZATION CHECK
# ==========================================

@app.get("/admin/check")
def admin_authorization_check(
    current_user: User = Depends(require_admin)
):

    logger.info(
        "Administrator authorization successful: user_id=%s",
        current_user.id
    )

    return {
        "message": "Administrator access granted",
        "user_id": current_user.id,
        "role": current_user.role
    }


# ==========================================
# NORMAL USER AUTHORIZATION CHECK
# ==========================================

@app.get("/user/check")
def user_authorization_check(
    current_user: User = Depends(require_normal_user)
):

    logger.info(
        "Normal user authorization successful: user_id=%s",
        current_user.id
    )

    return {
        "message": "Normal user access granted",
        "user_id": current_user.id,
        "role": current_user.role
    }


# ==========================================
# TICKET AUTHORIZATION HELPER
# ==========================================

def get_authorized_ticket(
    ticket_id: int,
    current_user: User,
    db: Session
):

    ticket = get_ticket_by_id(db, ticket_id)

    if ticket is None:

        logger.warning(
            "Ticket not found: ticket_id=%s",
            ticket_id
        )

        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    if (
        current_user.role != "admin"
        and ticket.user_id != current_user.id
    ):

        logger.warning(
            "Forbidden ticket access: user_id=%s ticket_id=%s",
            current_user.id,
            ticket_id
        )

        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    return ticket


# ==========================================
# CREATE SUPPORT TICKET
# ==========================================

@app.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=201
)
def create_support_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_normal_user)
):

    try:

        ticket = create_ticket(
            db,
            ticket_data,
            current_user.id
        )

        invalidate_ticket_cache(current_user.id)

        logger.info(
            "Ticket created: ticket_id=%s user_id=%s",
            ticket.id,
            current_user.id
        )

        return ticket

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during ticket creation"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# GET USER TICKETS
# ==========================================

@app.get(
    "/tickets",
    response_model=List[TicketResponse]
)
def list_support_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cached_data = get_cached_tickets(current_user.id)

    if cached_data is not None:

        logger.info(
            "Tickets retrieved from cache: user_id=%s",
            current_user.id
        )

        return cached_data

    try:

        tickets = get_user_tickets(
            db,
            current_user.id
        )

        serialized_tickets = [
            TicketResponse.model_validate(ticket).model_dump(
                mode="json"
            )
            for ticket in tickets
        ]

        set_cached_tickets(
            current_user.id,
            serialized_tickets
        )

        logger.info(
            "Tickets retrieved from database: user_id=%s",
            current_user.id
        )

        return serialized_tickets

    except SQLAlchemyError:

        logger.exception(
            "Database failure during ticket retrieval"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# GET TICKET BY ID
# ==========================================

@app.get(
    "/tickets/{ticket_id}",
    response_model=TicketResponse
)
def get_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:

        ticket = get_authorized_ticket(
            ticket_id,
            current_user,
            db
        )

        logger.info(
            "Ticket retrieved: ticket_id=%s user_id=%s",
            ticket_id,
            current_user.id
        )

        return ticket

    except HTTPException:
        raise

    except SQLAlchemyError:

        logger.exception(
            "Database failure during ticket retrieval"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# UPDATE TICKET USING PUT
# ==========================================

@app.put(
    "/tickets/{ticket_id}",
    response_model=TicketResponse
)
def put_support_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:

        ticket = get_authorized_ticket(
            ticket_id,
            current_user,
            db
        )

        updated_ticket = update_ticket(
            db,
            ticket,
            ticket_data.model_dump()
        )

        invalidate_ticket_cache(ticket.user_id)

        logger.info(
            "Ticket updated using PUT: ticket_id=%s",
            ticket_id
        )

        return updated_ticket

    except HTTPException:
        raise

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during PUT update"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# UPDATE TICKET USING PATCH
# ==========================================

@app.patch(
    "/tickets/{ticket_id}",
    response_model=TicketResponse
)
def patch_support_ticket(
    ticket_id: int,
    ticket_data: TicketPatch,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:

        ticket = get_authorized_ticket(
            ticket_id,
            current_user,
            db
        )

        update_data = ticket_data.model_dump(
            exclude_unset=True
        )

        if not update_data:

            raise HTTPException(
                status_code=422,
                detail="At least one field must be provided"
            )

        if any(value is None for value in update_data.values()):

            raise HTTPException(
                status_code=422,
                detail="Ticket fields cannot be null"
            )

        updated_ticket = update_ticket(
            db,
            ticket,
            update_data
        )

        invalidate_ticket_cache(ticket.user_id)

        logger.info(
            "Ticket updated using PATCH: ticket_id=%s",
            ticket_id
        )

        return updated_ticket

    except HTTPException:
        raise

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during PATCH update"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# DELETE SUPPORT TICKET
# ==========================================

@app.delete(
    "/tickets/{ticket_id}",
    response_model=MessageResponse
)
def delete_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:

        ticket = get_authorized_ticket(
            ticket_id,
            current_user,
            db
        )

        owner_id = ticket.user_id

        delete_ticket(
            db,
            ticket
        )

        invalidate_ticket_cache(owner_id)

        logger.info(
            "Ticket deleted: ticket_id=%s",
            ticket_id
        )

        return {
            "message": "Ticket deleted successfully"
        }

    except HTTPException:
        raise

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during ticket deletion"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# USER DASHBOARD
# ==========================================

@app.get(
    "/dashboard",
    response_model=UserDashboardResponse
)
def user_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_normal_user)
):

    try:

        user_id = current_user.id

        total_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.user_id == user_id
        ).scalar()

        open_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.user_id == user_id,
            SupportTicket.status == "Open"
        ).scalar()

        in_progress_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.user_id == user_id,
            SupportTicket.status == "In Progress"
        ).scalar()

        resolved_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.user_id == user_id,
            SupportTicket.status == "Resolved"
        ).scalar()

        recent_tickets = db.query(
            SupportTicket
        ).filter(
            SupportTicket.user_id == user_id
        ).order_by(
            SupportTicket.created_at.desc(),
            SupportTicket.id.desc()
        ).limit(5).all()

        logger.info(
            "User dashboard accessed: user_id=%s",
            user_id
        )

        return {
            "welcome_message": f"Welcome, {current_user.name}!",
            "user_id": user_id,
            "user_name": current_user.name,
            "total_tickets": total_tickets or 0,
            "open_tickets": open_tickets or 0,
            "in_progress_tickets": in_progress_tickets or 0,
            "resolved_tickets": resolved_tickets or 0,
            "recent_tickets": recent_tickets
        }

    except SQLAlchemyError:

        logger.exception(
            "Database failure during dashboard retrieval"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.get(
    "/admin/dashboard",
    response_model=AdminDashboardResponse
)
def admin_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    try:

        total_users = db.query(
            func.count(User.id)
        ).scalar()

        total_tickets = db.query(
            func.count(SupportTicket.id)
        ).scalar()

        open_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.status == "Open"
        ).scalar()

        in_progress_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.status == "In Progress"
        ).scalar()

        resolved_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.status == "Resolved"
        ).scalar()

        closed_tickets = db.query(
            func.count(SupportTicket.id)
        ).filter(
            SupportTicket.status == "Closed"
        ).scalar()

        logger.info(
            "Administrator dashboard accessed: admin_id=%s",
            current_user.id
        )

        return {
            "total_users": total_users or 0,
            "total_tickets": total_tickets or 0,
            "open_tickets": open_tickets or 0,
            "in_progress_tickets": in_progress_tickets or 0,
            "resolved_tickets": resolved_tickets or 0,
            "closed_tickets": closed_tickets or 0
        }

    except SQLAlchemyError:

        logger.exception(
            "Database failure during admin dashboard retrieval"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# ADMIN VIEW ALL USERS
# ==========================================

@app.get(
    "/admin/users",
    response_model=List[UserResponse]
)
def admin_get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    try:

        users = db.query(User).order_by(
            User.id
        ).all()

        logger.info(
            "Administrator retrieved users: admin_id=%s",
            current_user.id
        )

        return users

    except SQLAlchemyError:

        logger.exception(
            "Database failure during admin user retrieval"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# ADMIN VIEW ALL TICKETS
# ==========================================

@app.get(
    "/admin/tickets",
    response_model=List[AdminTicketResponse]
)
def admin_get_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    try:

        tickets = db.query(SupportTicket).order_by(
            SupportTicket.created_at.desc(),
            SupportTicket.id.desc()
        ).all()

        logger.info(
            "Administrator retrieved all tickets: admin_id=%s",
            current_user.id
        )

        return tickets

    except SQLAlchemyError:

        logger.exception(
            "Database failure during admin ticket retrieval"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# ADMIN UPDATE TICKET
# ==========================================

@app.patch(
    "/admin/tickets/{ticket_id}",
    response_model=TicketResponse
)
def admin_patch_ticket(
    ticket_id: int,
    ticket_data: AdminTicketPatch,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    try:

        ticket = get_ticket_by_id(
            db,
            ticket_id
        )

        if ticket is None:

            logger.warning(
                "Administrator requested missing ticket: ticket_id=%s",
                ticket_id
            )

            raise HTTPException(
                status_code=404,
                detail="Ticket not found"
            )

        update_data = ticket_data.model_dump(
            exclude_unset=True
        )

        if not update_data:

            raise HTTPException(
                status_code=422,
                detail="At least one field must be provided"
            )

        if any(value is None for value in update_data.values()):

            raise HTTPException(
                status_code=422,
                detail="Ticket fields cannot be null"
            )

        updated_ticket = update_ticket(
            db,
            ticket,
            update_data
        )

        invalidate_ticket_cache(ticket.user_id)

        logger.info(
            "Administrator updated ticket: admin_id=%s ticket_id=%s",
            current_user.id,
            ticket_id
        )

        return updated_ticket

    except HTTPException:
        raise

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during administrator ticket update"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# ADMIN DELETE TICKET
# ==========================================

@app.delete(
    "/admin/tickets/{ticket_id}",
    response_model=MessageResponse
)
def admin_delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    try:

        ticket = get_ticket_by_id(
            db,
            ticket_id
        )

        if ticket is None:

            logger.warning(
                "Administrator requested missing ticket for deletion: ticket_id=%s",
                ticket_id
            )

            raise HTTPException(
                status_code=404,
                detail="Ticket not found"
            )

        owner_id = ticket.user_id

        delete_ticket(
            db,
            ticket
        )

        invalidate_ticket_cache(owner_id)

        logger.info(
            "Administrator deleted ticket: admin_id=%s ticket_id=%s",
            current_user.id,
            ticket_id
        )

        return {
            "message": "Ticket deleted successfully"
        }

    except HTTPException:
        raise

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database failure during administrator ticket deletion"
        )

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


# ==========================================
# REQUEST VALIDATION ERROR HANDLER
# ==========================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):

    logger.warning(
        "Request validation failed: method=%s path=%s",
        request.method,
        request.url.path
    )

    errors = []

    for error in exc.errors():

        errors.append({
            "loc": list(error.get("loc", [])),
            "msg": str(error.get("msg", "Invalid input")),
            "type": str(error.get("type", "value_error"))
        })

    return JSONResponse(
        status_code=422,
        content={
            "detail": errors
        }
    )


# ==========================================
# HTTP EXCEPTION HANDLER
# ==========================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
):

    if exc.status_code >= 500:

        logger.error(
            "HTTP server error: method=%s path=%s status=%s",
            request.method,
            request.url.path,
            exc.status_code
        )

    elif exc.status_code >= 400:

        logger.warning(
            "HTTP client error: method=%s path=%s status=%s",
            request.method,
            request.url.path,
            exc.status_code
        )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail
        },
        headers=exc.headers
    )


# ==========================================
# UNEXPECTED EXCEPTION HANDLER
# ==========================================

@app.exception_handler(Exception)
async def unexpected_exception_handler(
    request: Request,
    exc: Exception
):

    logger.error(
        "Unexpected application exception: method=%s path=%s",
        request.method,
        request.url.path,
        exc_info=(
            type(exc),
            exc,
            exc.__traceback__
        )
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred"
        }
    )