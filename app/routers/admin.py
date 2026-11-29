
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.users import User, UserRole

router = APIRouter(prefix="/admin", tags=["admin"])

templates = Jinja2Templates(directory="app/templates")


def get_admin(request, db):
    user_id = request.session.get("user_id")

    if not user_id:
        return None

    current_user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not current_user or not current_user.is_active:
        return None

    if current_user.role != UserRole.ADMIN:
        return None

    return current_user


@router.get("/users")
def admin_users(request: Request, db: Session = Depends(get_db)):
    current_user = get_admin(request, db)

    if not current_user:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="admin_users.html",
        context={
            "current_user": current_user,
            "user": None,
            "message": None
        }
    )


@router.post("/users")
def find_user(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db)
):
    current_user = get_admin(request, db)

    if not current_user:
        return RedirectResponse("/login", status_code=303)

    user = db.query(User).filter(
        User.email == email.strip().lower()
    ).first()

    return templates.TemplateResponse(
        request=request,
        name="admin_users.html",
        context={
            "current_user": current_user,
            "user": user,
            "message": None if user else "Користувача не знайдено"
        }
    )


@router.post("/users/change-role")
def change_role(
    request: Request,
    email: str = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db)
):
    current_user = get_admin(request, db)

    if not current_user:
        return RedirectResponse("/login", status_code=303)

    if role not in [
        UserRole.CLIENT,
        UserRole.MASTER,
        UserRole.ADMIN
    ]:
        return RedirectResponse("/admin/users", status_code=303)

    target_user = db.query(User).filter(
        User.email == email
    ).first()

    if not target_user:
        message = "Користувача не знайдено"
    elif target_user.id == current_user.id and role != UserRole.ADMIN:
        message = "Не можна змінити власну роль адміністратора"
    else:
        target_user.role = role
        db.commit()
        message = "Роль успішно змінено!"

    return templates.TemplateResponse(
        request=request,
        name="admin_users.html",
        context={
            "current_user": current_user,
            "user": target_user,
            "message": message
        }
    )
