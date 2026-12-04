# ====================================================================
# NEXUS CORE - Router de Autenticacao (App/api/auth.py)
# ====================================================================
# Responsabilidade: expor POST /auth/register e POST /auth/login.
# Regra: routers apenas orquestram (validam via schemas, chamam services,
#         acessam o banco via Depends(get_db)). Sem regra de negocio aqui.
# ====================================================================
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from App.core.database import get_db
from App.models.user import User
from App.models.session import AuthSession
from App.schemas.user import (
    AccountDelete,
    EmailConfirmation,
    PasswordChange,
    PasswordResetConfirm,
    PasswordResetRequest,
    Token,
    TotpEnable,
    UserLogin,
    UserOut,
    UserProfileUpdate,
    UserRegister,
)
from App.services import auth_service
from App.services import totp_service
from App.services import email_service
import App.core.config as app_config

router = APIRouter(prefix="/auth", tags=["Auth"])
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais invalidas ou expiradas.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not credentials:
        raise credentials_error

    payload = auth_service.decode_access_token(credentials.credentials)
    subject = payload.get("sub") if isinstance(payload, dict) else None
    if not isinstance(subject, str) or not subject.isascii() or not subject.isdigit():
        raise credentials_error

    user = db.query(User).filter(User.id == int(subject)).first()
    if not user:
        raise credentials_error
    session_id = payload.get("jti")
    if not isinstance(session_id, str):
        raise credentials_error
    auth_session = db.query(AuthSession).filter(
        AuthSession.session_id == session_id,
        AuthSession.user_id == user.id,
    ).first()
    if (
        not auth_session
        or auth_session.revoked
        or auth_session.expires_at <= datetime.now(timezone.utc).replace(tzinfo=None)
    ):
        raise credentials_error
    return user


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cria uma nova conta de usuario",
)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> User:
    """
    Cadastro de usuario.
    - Valida payload via UserRegister (Pydantic).
    - Verifica e-mail unico (409 se duplicado).
    - Salva com hash bcrypt (nunca senha em texto puro).
    """
    exists = (
        db.query(User)
        .filter(User.email == payload.email)
        .first()
    )
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail ja cadastrado.",
        )

    user = User(
        name=payload.name,
        email=payload.email,
        password=auth_service.hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail ja cadastrado.",
        ) from exc
    db.refresh(user)
    confirmation_token = auth_service.create_action_token(user.id, "email-confirm")
    confirmation_url = f"{app_config.EMAIL_CONFIRM_URL}?email_confirmation={confirmation_token}"
    email_service.send_email(
        user.email,
        "Confirme seu e-mail no Nexus Core",
        f"Use o link abaixo para confirmar seu e-mail:\n\n{confirmation_url}",
    )
    return user


@router.post(
    "/login",
    response_model=Token,
    summary="Autentica um usuario e retorna JWT",
)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> Token:
    """
    Login.
    - Credenciais invalidas retornam 401 (mensagem generica por seguranca:
      nao revelar se o e-mail existe ou se a senha esta errada).
    - Sucesso retorna JWT + dados seguros do usuario.
    """
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not auth_service.verify_password(payload.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha invalidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if user.totp_enabled:
        if not payload.totp_code or not user.totp_secret or not totp_service.verify_code(user.totp_secret, payload.totp_code):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Codigo de dois fatores invalido.",
            )

    import uuid
    auth_session = AuthSession(
        user_id=user.id,
        session_id=uuid.uuid4().hex,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None)
        + timedelta(minutes=auth_service.config.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    db.add(auth_session)
    db.commit()
    db.refresh(auth_session)
    token = auth_service.create_access_token(subject=user.id, session_id=auth_session.session_id)
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.get(
    "/me",
    response_model=UserOut,
    summary="Retorna o usuario autenticado",
)
def current_user(user: User = Depends(get_current_user)) -> User:
    return user


@router.patch("/me", response_model=UserOut, summary="Atualiza o perfil persistente")
def update_profile(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> User:
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user


@router.post("/password/change", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChange,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    if not auth_service.verify_password(payload.current_password, user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha atual invalida.")
    user.password = auth_service.hash_password(payload.new_password)
    db.query(AuthSession).filter(AuthSession.user_id == user.id).update({"revoked": 1})
    db.commit()


@router.post("/password/reset/request", status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)) -> dict:
    user = db.query(User).filter(User.email == payload.email).first()
    if user:
        token = auth_service.create_action_token(user.id, "password-reset")
        reset_url = f"{app_config.PASSWORD_RESET_URL}?password_reset={token}"
        email_service.send_email(
            user.email,
            "Recuperacao de senha - Nexus Core",
            f"Use o link abaixo para redefinir sua senha:\n\n{reset_url}",
        )
    # Resposta deliberadamente igual para nao revelar se o e-mail existe.
    return {"message": "Se o e-mail estiver cadastrado, enviaremos instrucoes de recuperacao."}


@router.post("/password/reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)) -> None:
    token_payload = auth_service.decode_access_token(payload.token)
    if not token_payload or token_payload.get("purpose") != "password-reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de recuperacao invalido ou expirado.")
    subject = token_payload.get("sub")
    user = db.query(User).filter(User.id == int(subject)).first() if isinstance(subject, str) and subject.isdigit() else None
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de recuperacao invalido ou expirado.")
    user.password = auth_service.hash_password(payload.new_password)
    db.query(AuthSession).filter(AuthSession.user_id == user.id).update({"revoked": 1})
    db.commit()


@router.post("/email/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_email(payload: EmailConfirmation, db: Session = Depends(get_db)) -> None:
    token_payload = auth_service.decode_access_token(payload.token)
    if not token_payload or token_payload.get("purpose") != "email-confirm":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de confirmacao invalido ou expirado.")
    subject = token_payload.get("sub")
    user = db.query(User).filter(User.id == int(subject)).first() if isinstance(subject, str) and subject.isdigit() else None
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de confirmacao invalido ou expirado.")
    user.email_verified = True
    db.commit()


@router.post("/email/confirmation/request", status_code=status.HTTP_202_ACCEPTED)
def request_email_confirmation(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    token = auth_service.create_action_token(user.id, "email-confirm")
    confirmation_url = f"{app_config.EMAIL_CONFIRM_URL}?email_confirmation={token}"
    email_service.send_email(
        user.email,
        "Confirme seu e-mail no Nexus Core",
        f"Use o link abaixo para confirmar seu e-mail:\n\n{confirmation_url}",
    )
    return {"message": "Se o e-mail estiver pendente, enviaremos um novo link de confirmacao."}


@router.get("/sessions")
def list_sessions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    sessions = db.query(AuthSession).filter(
        AuthSession.user_id == user.id,
        AuthSession.revoked == 0,
    ).order_by(AuthSession.created_at.desc()).all()
    return [
        {
            "id": session.session_id,
            "created_at": session.created_at,
            "expires_at": session.expires_at,
        }
        for session in sessions
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(
    session_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    session = db.query(AuthSession).filter(
        AuthSession.user_id == user.id,
        AuthSession.session_id == session_id,
    ).first()
    if session:
        session.revoked = 1
        db.commit()


@router.post("/sessions/revoke-all", status_code=status.HTTP_204_NO_CONTENT)
def revoke_all_sessions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    db.query(AuthSession).filter(AuthSession.user_id == user.id).update({"revoked": 1})
    db.commit()


@router.post("/2fa/setup")
def setup_totp(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    secret = totp_service.create_secret()
    user.totp_secret = secret
    db.commit()
    issuer = "Nexus-Core"
    otpauth = f"otpauth://totp/{issuer}:{user.email}?secret={secret}&issuer={issuer}"
    return {"secret": secret, "otpauth_url": otpauth}


@router.post("/2fa/enable", status_code=status.HTTP_204_NO_CONTENT)
def enable_totp(
    payload: TotpEnable,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    if not user.totp_secret or not totp_service.verify_code(user.totp_secret, payload.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Codigo TOTP invalido.")
    user.totp_enabled = True
    db.commit()


@router.post("/2fa/disable", status_code=status.HTTP_204_NO_CONTENT)
def disable_totp(
    payload: TotpEnable,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    if not user.totp_secret or not totp_service.verify_code(user.totp_secret, payload.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Codigo TOTP invalido.")
    user.totp_enabled = False
    user.totp_secret = None
    db.commit()


@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    payload: AccountDelete,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    if not auth_service.verify_password(payload.password, user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha invalida.")
    from App.models.task import Task
    from App.models.goal import Goal
    from App.models.note import Note
    from App.models.project import Project
    db.query(Task).filter(Task.user_id == user.id).delete(synchronize_session=False)
    db.query(Goal).filter(Goal.user_id == user.id).delete(synchronize_session=False)
    db.query(Note).filter(Note.user_id == user.id).delete(synchronize_session=False)
    db.query(Project).filter(Project.user_id == user.id).delete(synchronize_session=False)
    db.query(AuthSession).filter(AuthSession.user_id == user.id).delete(synchronize_session=False)
    db.delete(user)
    db.commit()
