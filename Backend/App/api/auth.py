# ====================================================================
# NEXUS CORE - Router de Autenticacao (App/api/auth.py)
# ====================================================================
# Responsabilidade: expor POST /auth/register e POST /auth/login.
# Regra: routers apenas orquestram (validam via schemas, chamam services,
#         acessam o banco via Depends(get_db)). Sem regra de negocio aqui.
# ====================================================================
from datetime import datetime, timedelta, timezone
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
import json
from urllib.parse import urlencode
from urllib.request import Request as UrlRequest, urlopen
from urllib.error import HTTPError, URLError
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from App.core.database import get_db
from App.models.user import User
from App.models.session import AuthSession
from App.models.recovery_code import UserRecoveryCode
from App.models.password_history import PasswordHistory
from App.models.advanced import AuditEvent
from App.models.profile_history import ProfileHistory
from App.schemas.user import (
    AccountDelete,
    EmailConfirmation,
    EmailMfaDisable,
    PasswordChange,
    PasswordResetConfirm,
    PasswordResetRequest,
    RecoveryCodesRequest,
    RefreshTokenRequest,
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
from App.services import mfa_service
from App.services import password_service
import App.core.config as app_config

router = APIRouter(prefix="/auth", tags=["Auth"])
bearer_scheme = HTTPBearer(auto_error=False)
EMAIL_MFA_CODE_TTL = timedelta(minutes=10)
EMAIL_MFA_RESEND_INTERVAL = timedelta(seconds=60)
EMAIL_MFA_MAX_ATTEMPTS = 5


def _clear_email_mfa_code(user: User) -> None:
    user.email_mfa_code_hash = None
    user.email_mfa_code_expires_at = None
    user.email_mfa_code_sent_at = None
    user.email_mfa_code_attempts = 0


def _set_password(
    user: User,
    new_password: str,
    db: Session,
) -> None:
    policy_error = password_service.validate_password_policy(new_password)
    if policy_error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=policy_error)

    history = (
        db.query(PasswordHistory)
        .filter(PasswordHistory.user_id == user.id)
        .order_by(PasswordHistory.created_at.desc())
        .limit(5)
        .all()
    )
    if any(auth_service.verify_password(new_password, item.password_hash) for item in history):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A nova senha não pode repetir uma das últimas 5 senhas.",
        )

    password_hash = auth_service.hash_password(new_password)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    user.password = password_hash
    user.password_changed_at = now
    user.password_expires_at = now + timedelta(days=90)
    user.failed_login_attempts = 0
    user.locked_until = None
    db.add(PasswordHistory(user_id=user.id, password_hash=password_hash))


def _verify_email_mfa_code(user: User, code: str, db: Session, now: datetime) -> bool:
    if (
        not user.email_mfa_code_hash
        or not user.email_mfa_code_expires_at
        or user.email_mfa_code_expires_at <= now
    ):
        _clear_email_mfa_code(user)
        db.commit()
        return False
    if user.email_mfa_code_attempts >= EMAIL_MFA_MAX_ATTEMPTS:
        return False
    if mfa_service.verify_email_code(user.id, code, user.email_mfa_code_hash):
        return True

    user.email_mfa_code_attempts += 1
    db.commit()
    return False


def _consume_recovery_code(user: User, code: str, db: Session, now: datetime) -> bool:
    code_hash = mfa_service.hash_recovery_code(user.id, code)
    recovery_code = (
        db.query(UserRecoveryCode)
        .filter(
            UserRecoveryCode.user_id == user.id,
            UserRecoveryCode.code_hash == code_hash,
            UserRecoveryCode.used_at.is_(None),
        )
        .with_for_update()
        .first()
    )
    if not recovery_code:
        return False
    recovery_code.used_at = now
    return True


def _send_email_mfa_code(user: User, db: Session, now: datetime, purpose: str) -> dict:
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirme seu e-mail antes de ativar a autenticação por e-mail.",
        )
    if user.email_mfa_code_sent_at:
        wait_until = user.email_mfa_code_sent_at + EMAIL_MFA_RESEND_INTERVAL
        if wait_until > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Aguarde antes de solicitar outro código.",
            )
    if not email_service.configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="O envio de e-mail não está configurado.",
        )

    code = mfa_service.create_email_code()
    sent = email_service.send_email(
        user.email,
        "Código de autenticação - Nexus Core",
        f"Seu código para {purpose} é: {code}\n\nEle expira em 10 minutos. "
        "Se você não solicitou este código, ignore esta mensagem.",
    )
    if not sent:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível enviar o código. Tente novamente mais tarde.",
        )

    user.email_mfa_code_hash = mfa_service.hash_email_code(user.id, code)
    user.email_mfa_code_expires_at = now + EMAIL_MFA_CODE_TTL
    user.email_mfa_code_sent_at = now
    user.email_mfa_code_attempts = 0
    db.commit()
    return {"mfa_required": "email", "message": "Enviamos um código para seu e-mail."}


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
    policy_error = password_service.validate_password_policy(payload.password)
    if policy_error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=policy_error)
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

    password_hash = auth_service.hash_password(payload.password)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    user = User(
        name=payload.name,
        email=payload.email,
        password=password_hash,
        password_changed_at=now,
        password_expires_at=now + timedelta(days=90),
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
    db.add(PasswordHistory(user_id=user.id, password_hash=password_hash))
    db.commit()
    confirmation_token = auth_service.create_action_token(user.id, "email-confirm")
    confirmation_url = f"{app_config.EMAIL_CONFIRM_URL}?email_confirmation={confirmation_token}"
    email_service.send_email(
        user.email,
        "Confirme seu e-mail no Nexus Core",
        f"Use o link abaixo para confirmar seu e-mail:\n\n{confirmation_url}",
    )
    return user


@router.post("/login", summary="Autentica um usuario e retorna JWT ou desafio MFA")
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> Token | dict:
    """
    Login.
    - Credenciais invalidas retornam 401 (mensagem generica por seguranca:
      nao revelar se o e-mail existe ou se a senha esta errada).
    - Sucesso retorna JWT + dados seguros do usuario.
    """
    user = db.query(User).filter(User.email == payload.email).with_for_update().first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if user and user.locked_until and user.locked_until > now:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Conta temporariamente bloqueada por tentativas excessivas.",
        )
    if not user or not auth_service.verify_password(payload.password, user.password):
        if user:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            if user.failed_login_attempts >= 5:
                user.locked_until = now + timedelta(minutes=15)
                user.failed_login_attempts = 0
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha invalidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user.failed_login_attempts = 0
    user.locked_until = None
    if user.totp_enabled or user.email_mfa_enabled:
        if payload.totp_code:
            if (
                not user.totp_enabled
                or not user.totp_secret
                or not totp_service.verify_code(user.totp_secret, payload.totp_code)
            ):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Código de dois fatores inválido.",
                )
        elif payload.email_code:
            totp_code_valid = (
                user.totp_enabled
                and user.totp_secret
                and totp_service.verify_code(user.totp_secret, payload.email_code)
            )
            email_code_valid = not totp_code_valid and user.email_mfa_enabled and _verify_email_mfa_code(
                user, payload.email_code, db, now
            )
            if not email_code_valid and not totp_code_valid:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Código de dois fatores inválido ou expirado.",
                )
            if email_code_valid:
                _clear_email_mfa_code(user)
        elif payload.recovery_code:
            if not _consume_recovery_code(user, payload.recovery_code, db, now):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Código de recuperação inválido ou já utilizado.",
                )
        elif user.email_mfa_enabled:
            response.status_code = status.HTTP_202_ACCEPTED
            return _send_email_mfa_code(user, db, now, "o login")
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Codigo de dois fatores invalido.",
            )

    if payload.email_code:
        _clear_email_mfa_code(user)
    if user.password_expires_at and user.password_expires_at <= now:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A senha expirou. Redefina-a antes de continuar.",
        )
    client_ip = request.client.host if request.client else None
    suspicious = bool(
        user.last_login_ip
        and client_ip
        and user.last_login_ip != client_ip
    )
    refresh_expires_at = now + timedelta(days=auth_service.config.REFRESH_TOKEN_EXPIRE_DAYS)
    auth_session = AuthSession(
        user_id=user.id,
        session_id=uuid.uuid4().hex,
        user_agent=request.headers.get("user-agent", "")[:512] or None,
        ip_address=client_ip,
        expires_at=refresh_expires_at,
        refresh_expires_at=refresh_expires_at,
    )
    user.last_login_at = now
    user.last_login_ip = client_ip
    refresh_token = auth_service.create_refresh_token(user.id, auth_session.session_id)
    auth_session.refresh_token_hash = auth_service.hash_refresh_token(refresh_token)
    db.add(auth_session)
    if payload.recovery_code:
        db.flush()
    db.commit()
    db.refresh(auth_session)
    if suspicious:
        email_service.send_email(
            user.email,
            "Novo login detectado no Nexus Core",
            "Detectamos um login a partir de um endereço diferente do usado anteriormente. "
            "Se não foi você, altere sua senha e revogue suas sessões na tela de Segurança.",
        )
    token = auth_service.create_access_token(subject=user.id, session_id=auth_session.session_id)
    return Token(access_token=token, refresh_token=refresh_token, user=UserOut.model_validate(user))


@router.post("/refresh", response_model=Token, summary="Rotaciona os tokens da sessao")
def refresh_tokens(payload: RefreshTokenRequest, db: Session = Depends(get_db)) -> Token:
    token_payload = auth_service.decode_access_token(payload.refresh_token)
    subject = token_payload.get("sub") if isinstance(token_payload, dict) else None
    session_id = token_payload.get("sid") if isinstance(token_payload, dict) else None
    if (
        not token_payload
        or token_payload.get("purpose") != "refresh"
        or not isinstance(subject, str)
        or not subject.isascii()
        or not subject.isdigit()
        or not isinstance(session_id, str)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalido ou expirado.")

    auth_session = (
        db.query(AuthSession)
        .filter(AuthSession.session_id == session_id, AuthSession.user_id == int(subject))
        .with_for_update()
        .first()
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if (
        not auth_session
        or auth_session.revoked
        or not auth_session.refresh_expires_at
        or auth_session.refresh_expires_at <= now
        or auth_session.expires_at <= now
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalido ou expirado.")

    presented_hash = auth_service.hash_refresh_token(payload.refresh_token)
    if (
        not auth_session.refresh_token_hash
        or not secrets.compare_digest(auth_session.refresh_token_hash, presented_hash)
    ):
        auth_session.revoked = 1
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token reutilizado; sessao revogada.")

    user = db.query(User).filter(User.id == auth_session.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token invalido ou expirado.")

    refresh_expires_at = now + timedelta(days=auth_service.config.REFRESH_TOKEN_EXPIRE_DAYS)
    next_refresh_token = auth_service.create_refresh_token(user.id, auth_session.session_id)
    auth_session.refresh_token_hash = auth_service.hash_refresh_token(next_refresh_token)
    auth_session.refresh_expires_at = refresh_expires_at
    auth_session.expires_at = refresh_expires_at
    db.commit()

    access_token = auth_service.create_access_token(subject=user.id, session_id=auth_session.session_id)
    return Token(
        access_token=access_token,
        refresh_token=next_refresh_token,
        user=UserOut.model_validate(user),
    )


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
        old_value = getattr(user, key)
        if old_value != value:
            db.add(ProfileHistory(
                user_id=user.id,
                field_name=key,
                old_value=str(old_value) if old_value is not None else None,
                new_value=str(value) if value is not None else None,
            ))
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
    _set_password(user, payload.new_password, db)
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
    _set_password(user, payload.new_password, db)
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
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    token_payload = auth_service.decode_access_token(credentials.credentials) if credentials else None
    current_session_id = token_payload.get("jti") if isinstance(token_payload, dict) else None
    sessions = db.query(AuthSession).filter(
        AuthSession.user_id == user.id,
        AuthSession.revoked == 0,
    ).order_by(AuthSession.created_at.desc()).all()
    return [
        {
            "id": session.session_id,
            "created_at": session.created_at,
            "expires_at": session.expires_at,
            "user_agent": session.user_agent,
            "is_current": session.session_id == current_session_id,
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
    if not user.email_mfa_enabled:
        db.query(UserRecoveryCode).filter(UserRecoveryCode.user_id == user.id).delete(
            synchronize_session=False
        )
    db.commit()


@router.post("/2fa/email/enable/request", status_code=status.HTTP_202_ACCEPTED)
def request_email_mfa_code(
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    if user.email_mfa_enabled:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A autenticação por e-mail já está ativa.")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    response.status_code = status.HTTP_202_ACCEPTED
    return _send_email_mfa_code(user, db, now, "a ativação da autenticação em dois fatores")


@router.post("/2fa/email/enable/confirm", status_code=status.HTTP_204_NO_CONTENT)
def enable_email_mfa(
    payload: TotpEnable,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if user.email_mfa_enabled or not _verify_email_mfa_code(user, payload.code, db, now):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Código de autenticação inválido ou expirado.")
    user.email_mfa_enabled = True
    _clear_email_mfa_code(user)
    db.commit()


@router.post("/2fa/email/disable", status_code=status.HTTP_204_NO_CONTENT)
def disable_email_mfa(
    payload: EmailMfaDisable,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    if not user.email_mfa_enabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A autenticação por e-mail não está ativa.")
    if not auth_service.verify_password(payload.current_password, user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha atual inválida.")
    if user.totp_enabled and (
        not payload.totp_code
        or not user.totp_secret
        or not totp_service.verify_code(user.totp_secret, payload.totp_code)
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Código TOTP inválido.")
    user.email_mfa_enabled = False
    _clear_email_mfa_code(user)
    if not user.totp_enabled:
        db.query(UserRecoveryCode).filter(UserRecoveryCode.user_id == user.id).delete(
            synchronize_session=False
        )
    db.commit()


@router.post("/2fa/recovery-codes")
def generate_recovery_codes(
    payload: RecoveryCodesRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    if not user.totp_enabled and not user.email_mfa_enabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ative um método de dois fatores primeiro.")
    if not auth_service.verify_password(payload.current_password, user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha atual inválida.")

    db.query(UserRecoveryCode).filter(UserRecoveryCode.user_id == user.id).delete(
        synchronize_session=False
    )
    codes = [mfa_service.create_recovery_code() for _ in range(10)]
    db.add_all(
        UserRecoveryCode(user_id=user.id, code_hash=mfa_service.hash_recovery_code(user.id, code))
        for code in codes
    )
    db.commit()
    return {"codes": codes}


def _get_or_create_social_user(
    db: Session,
    email: str,
    name: str,
) -> User:
    user = db.query(User).filter(User.email == email.lower()).first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if user:
        user.email_verified = True
        db.commit()
        return user

    password_hash = auth_service.hash_password(secrets.token_urlsafe(32))
    user = User(
        name=name[:100] or email.split("@")[0],
        email=email.lower(),
        password=password_hash,
        email_verified=True,
        password_changed_at=now,
        password_expires_at=now + timedelta(days=90),
    )
    db.add(user)
    db.flush()
    db.add(PasswordHistory(user_id=user.id, password_hash=password_hash))
    db.commit()
    db.refresh(user)
    return user


def _social_login_redirect(user: User, request: Request, db: Session) -> RedirectResponse:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    refresh_expires_at = now + timedelta(days=auth_service.config.REFRESH_TOKEN_EXPIRE_DAYS)
    auth_session = AuthSession(
        user_id=user.id,
        session_id=uuid.uuid4().hex,
        user_agent=request.headers.get("user-agent", "")[:512] or None,
        ip_address=request.client.host if request.client else None,
        expires_at=refresh_expires_at,
        refresh_expires_at=refresh_expires_at,
    )
    refresh_token = auth_service.create_refresh_token(user.id, auth_session.session_id)
    auth_session.refresh_token_hash = auth_service.hash_refresh_token(refresh_token)
    db.add(auth_session)
    db.commit()
    db.refresh(auth_session)
    access_token = auth_service.create_access_token(subject=user.id, session_id=auth_session.session_id)
    base_url = app_config.FRONTEND_BASE_URL or "http://localhost:5500"
    query = urlencode({
        "oauth_access_token": access_token,
        "oauth_refresh_token": refresh_token,
    })
    return RedirectResponse(f"{base_url.rstrip('/')}/index.html?oauth_success=1&{query}", status_code=302)


@router.get("/auth/social/google/authorize")
def google_authorize() -> dict:
    if not app_config.GOOGLE_CLIENT_ID or not app_config.GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Google OAuth não configurado.")
    state = auth_service.create_action_token("0", "google-social", expires_minutes=10)
    query = urlencode({
        "client_id": app_config.GOOGLE_CLIENT_ID,
        "redirect_uri": app_config.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    })
    return {"authorize_url": f"https://accounts.google.com/o/oauth2/v2/auth?{query}"}


@router.get("/auth/social/google/callback")
def google_social_callback(code: str, state: str, request: Request, db: Session = Depends(get_db)) -> RedirectResponse:
    payload = auth_service.decode_access_token(state)
    if not payload or payload.get("purpose") != "google-social":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Estado OAuth inválido ou expirado.")
    if not app_config.GOOGLE_CLIENT_ID or not app_config.GOOGLE_CLIENT_SECRET or not app_config.GOOGLE_REDIRECT_URI:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Google OAuth não configurado.")
    form = urlencode({
        "code": code,
        "client_id": app_config.GOOGLE_CLIENT_ID,
        "client_secret": app_config.GOOGLE_CLIENT_SECRET,
        "redirect_uri": app_config.GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
    }).encode("utf-8")
    try:
        token_request = UrlRequest(
            "https://oauth2.googleapis.com/token",
            data=form,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(token_request, timeout=15) as response:
            token_data = json.loads(response.read().decode("utf-8"))
        user_request = UrlRequest(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        )
        with urlopen(user_request, timeout=15) as response:
            profile = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Falha ao autenticar com o Google.") from exc
    email = profile.get("email")
    if not email or not profile.get("email_verified"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O Google não confirmou o e-mail.")
    user = _get_or_create_social_user(db, email, profile.get("name") or email.split("@")[0])
    return _social_login_redirect(user, request, db)


@router.get("/auth/social/github/authorize")
def github_social_authorize() -> dict:
    if not app_config.GITHUB_CLIENT_ID or not app_config.GITHUB_REDIRECT_URI:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="GitHub OAuth não configurado.")
    state = auth_service.create_action_token("0", "github-social", expires_minutes=10)
    query = urlencode({
        "client_id": app_config.GITHUB_CLIENT_ID,
        "redirect_uri": app_config.GITHUB_REDIRECT_URI,
        "scope": "read:user user:email",
        "state": state,
    })
    return {"authorize_url": f"https://github.com/login/oauth/authorize?{query}"}


@router.get("/auth/social/github/callback")
def github_social_callback(code: str, state: str, request: Request, db: Session = Depends(get_db)) -> RedirectResponse:
    payload = auth_service.decode_access_token(state)
    if not payload or payload.get("purpose") != "github-social":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Estado OAuth inválido ou expirado.")
    if not app_config.GITHUB_CLIENT_ID or not app_config.GITHUB_CLIENT_SECRET or not app_config.GITHUB_REDIRECT_URI:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="GitHub OAuth não configurado.")
    form = urlencode({
        "client_id": app_config.GITHUB_CLIENT_ID,
        "client_secret": app_config.GITHUB_CLIENT_SECRET,
        "code": code,
        "redirect_uri": app_config.GITHUB_REDIRECT_URI,
    }).encode("utf-8")
    try:
        token_request = UrlRequest(
            "https://github.com/login/oauth/access_token",
            data=form,
            method="POST",
            headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Nexus-Core"},
        )
        with urlopen(token_request, timeout=15) as response:
            token_data = json.loads(response.read().decode("utf-8"))
        access_token = token_data["access_token"]
        profile_request = UrlRequest(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json", "User-Agent": "Nexus-Core"},
        )
        with urlopen(profile_request, timeout=15) as response:
            profile = json.loads(response.read().decode("utf-8"))
        email_request = UrlRequest(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json", "User-Agent": "Nexus-Core"},
        )
        with urlopen(email_request, timeout=15) as response:
            emails = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Falha ao autenticar com o GitHub.") from exc
    primary_email = next((item["email"] for item in emails if item.get("primary") and item.get("verified")), None)
    email = primary_email or profile.get("email")
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O GitHub não informou um e-mail confirmado.")
    user = _get_or_create_social_user(db, email, profile.get("name") or profile.get("login") or email.split("@")[0])
    return _social_login_redirect(user, request, db)


def _require_admin(user: User) -> None:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso administrativo requerido.")


@router.get("/admin/users")
def admin_list_users(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    _require_admin(user)
    users = db.query(User).order_by(User.created_at.desc()).limit(500).all()
    active_sessions = {}
    for item in users:
        count = db.query(AuthSession).filter(
            AuthSession.user_id == item.id,
            AuthSession.revoked == 0,
        ).count()
        active_sessions[item.id] = count
    return [
        {
            "id": item.id,
            "name": item.name,
            "email": item.email,
            "email_verified": item.email_verified,
            "totp_enabled": item.totp_enabled,
            "email_mfa_enabled": item.email_mfa_enabled,
            "is_admin": item.is_admin,
            "locked": bool(item.locked_until and item.locked_until > datetime.now(timezone.utc).replace(tzinfo=None)),
            "active_sessions": active_sessions[item.id],
            "created_at": item.created_at,
            "last_login_at": item.last_login_at,
            "last_login_ip": item.last_login_ip,
        }
        for item in users
    ]


@router.post("/admin/users/{user_id}/revoke-sessions", status_code=status.HTTP_204_NO_CONTENT)
def admin_revoke_user_sessions(
    user_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    _require_admin(user)
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado.")
    db.query(AuthSession).filter(AuthSession.user_id == target.id).update({"revoked": 1})
    db.commit()


@router.post("/admin/users/{user_id}/unlock", status_code=status.HTTP_204_NO_CONTENT)
def admin_unlock_user(
    user_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    _require_admin(user)
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado.")
    target.failed_login_attempts = 0
    target.locked_until = None
    db.commit()


@router.get("/admin/audit")
def admin_list_audit(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    _require_admin(user)
    rows = db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(1000).all()
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "action": row.action,
            "resource": row.resource,
            "ip_address": row.ip_address,
            "details": row.details,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.post("/account/delete/request", status_code=status.HTTP_202_ACCEPTED)
def request_account_deletion(
    payload: AccountDelete,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    if not auth_service.verify_password(payload.password, user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Senha inválida.")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    user.deleted_at = now
    db.query(AuthSession).filter(AuthSession.user_id == user.id).update({"revoked": 1})
    token = auth_service.create_action_token(user.id, "account-recovery", expires_minutes=60 * 24 * 30)
    db.commit()
    email_service.send_email(
        user.email,
        "Exclusão gradual da conta - Nexus Core",
        f"Sua conta foi marcada para exclusão. Para cancelar, use este token: {token}",
    )
    return {"message": "A conta foi marcada para exclusão. Há 30 dias para cancelar.", "recovery_token": token}


@router.post("/account/delete/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel_account_deletion(
    payload: EmailConfirmation,
    db: Session = Depends(get_db),
) -> None:
    token_payload = auth_service.decode_access_token(payload.token)
    if not token_payload or token_payload.get("purpose") != "account-recovery":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de recuperação inválido ou expirado.")
    subject = token_payload.get("sub")
    user = db.query(User).filter(User.id == int(subject)).first() if isinstance(subject, str) and subject.isdigit() else None
    if not user or not user.deleted_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Não há exclusão pendente.")
    if user.deleted_at + timedelta(days=30) <= datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O período de recuperação terminou.")
    user.deleted_at = None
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
    db.query(UserRecoveryCode).filter(UserRecoveryCode.user_id == user.id).delete(
        synchronize_session=False
    )
    db.delete(user)
    db.commit()
