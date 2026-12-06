"""Token signing, secret-key resolution, and role-based access dependencies."""
import secrets
from pathlib import Path

from fastapi import Depends, HTTPException, Request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import DEV_DEFAULT_SECRET, PROJECT_ROOT

TOKEN_MAX_AGE_SECONDS = 7 * 24 * 3600
SECRET_FILE_NAME = "secret.key"


def resolve_secret(settings) -> str:
    """Return the signing secret.

    Env SECRET_KEY wins. Otherwise a random secret is generated once and
    persisted next to the database — the committed dev default is NEVER used
    for actual signing, so tokens cannot be forged from source.
    """
    secret = settings.secret_key
    if secret and secret != DEV_DEFAULT_SECRET:
        return secret
    db_path = Path(settings.db_path)
    data_dir = db_path.parent if db_path.is_absolute() else (PROJECT_ROOT / db_path).parent
    secret_path = data_dir / SECRET_FILE_NAME
    if secret_path.exists():
        return secret_path.read_text(encoding="utf-8").strip()
    secret = secrets.token_hex(32)
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    secret_path.write_text(secret, encoding="utf-8")
    return secret


def make_serializer(settings) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(resolve_secret(settings), salt="ai-learning-copilot")


def issue_token(serializer: URLSafeTimedSerializer, username: str, role: str) -> str:
    return serializer.dumps({"username": username, "role": role})


def verify_token(serializer: URLSafeTimedSerializer, token: str) -> dict | None:
    try:
        return serializer.loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None


def get_current_user(request: Request) -> dict:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    payload = verify_token(request.app.state.serializer, auth.removeprefix("Bearer ").strip())
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload


def require_role(role: str):
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") != role:
            raise HTTPException(status_code=403, detail=f"Requires {role} role")
        return user

    return dependency
