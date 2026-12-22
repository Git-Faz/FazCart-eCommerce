from types import SimpleNamespace
from unittest.mock import Mock

from ai.core.settings import Settings
from ai.services import container


def test_build_services_uses_supported_chat_temperature(monkeypatch) -> None:
    chat_model = Mock()
    chat_factory = Mock(return_value=chat_model)
    embeddings_factory = Mock(return_value=Mock())
    monkeypatch.setattr(container, "ChatOpenAI", chat_factory)
    monkeypatch.setattr(container, "OpenAIEmbeddings", embeddings_factory)

    services = container.build_services(
        SimpleNamespace(),
        Settings(openai_api_key="test-key", ai_database_url="postgresql://test"),
    )

    chat_factory.assert_called_once_with(
        model="gpt-6-luna",
        api_key="test-key",
        temperature=1,
        timeout=30.0,
        max_retries=2,
    )
    assert services.chat is not None
    assert services.chat._model is chat_model
