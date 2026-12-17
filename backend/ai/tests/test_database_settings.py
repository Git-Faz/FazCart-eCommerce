import pytest
from psycopg.conninfo import conninfo_to_dict

from ai.core.database import connect_database
from ai.core.settings import Settings


@pytest.mark.asyncio
async def test_unescaped_at_in_password_is_reported_as_invalid_url() -> None:
    url = "postgresql://fazcart_ai:example@13013@localhost:5433/fazcart_ai"
    host = conninfo_to_dict(url).get("host")

    assert host == "13013@localhost"
    with pytest.raises(ValueError, match="URL-encode reserved characters"):
        await connect_database(url, timeout=1)


def test_url_encoded_at_in_password_keeps_database_host_valid() -> None:
    options = conninfo_to_dict(
        "postgresql://fazcart_ai:example%4013013@localhost:5433/fazcart_ai"
    )

    assert options["host"] == "localhost"
    assert options["port"] == "5433"


def test_similarity_cutoff_is_configurable_and_bounded(monkeypatch) -> None:
    monkeypatch.setenv("AI_SEMANTIC_SIMILARITY_CUTOFF", "0.42")

    assert Settings().ai_semantic_similarity_cutoff == 0.42

    monkeypatch.setenv("AI_SEMANTIC_SIMILARITY_CUTOFF", "1.1")
    with pytest.raises(ValueError):
        Settings()
