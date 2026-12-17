import secrets

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials


async def require_internal_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> None:
    token = request.app.state.settings.internal_api_token
    supplied = credentials.credentials if credentials else None
    if token is None or not token.get_secret_value().strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Internal API authentication is not configured",
        )
    expected = token.get_secret_value()
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"},
        )
