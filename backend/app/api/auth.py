from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import verify_password, create_access_token, get_current_user, require_roles
from app.database.session import get_db
from app.models.all_models import User, AuditLog

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token({"sub": user.email, "role": user.role})
    db.add(AuditLog(user_email=user.email, action="USER_LOGIN", resource="Auth"))
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
    }


@router.get("/demo-accounts")
def demo_accounts():
    return {
        "accounts": [
            {"email": "admin@titan-ai.local", "role": "Administrator", "password": "titan123", "label": "Tony Stark (Admin)"},
            {"email": "engineer@titan-ai.local", "role": "Maintenance Engineer", "password": "titan123", "label": "Victor Von Doom (Engineer)"},
            {"email": "manager@titan-ai.local", "role": "Plant Manager", "password": "titan123", "label": "Pepper Potts (Plant Manager)"},
            {"email": "viewer@titan-ai.local", "role": "Viewer", "password": "titan123", "label": "Bruce Banner (Viewer)"},
        ]
    }


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator", "Plant Manager")),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "user_email": l.user_email,
            "action": l.action,
            "resource": l.resource,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
