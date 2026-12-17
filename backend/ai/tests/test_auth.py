from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import SecretStr
from starlette.requests import Request

from ai.api.auth import require_internal_token


@pytest.mark.asyncio
async def test_internal_routes_reject_wrong_token() -> None:
    settings = SimpleNamespace(internal_api_token=SecretStr("expected"))
    request = Request(
        {
            "type": "http",
            "app": SimpleNamespace(state=SimpleNamespace(settings=settings)),
            "headers": [],
            "query_string": b"",
        }
    )
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="wrong")

    with pytest.raises(HTTPException) as error:
        await require_internal_token(request, credentials)

    assert error.value.status_code == 401
