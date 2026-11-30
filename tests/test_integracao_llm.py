"""Chamada real ao LLM. É pulada se o Ollama não estiver rodando."""

import urllib.request

import pytest

from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm


def _ollama_no_ar(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/version", timeout=2):
            return True
    except OSError:
        return False


@pytest.mark.integracao
def test_llm_responde_de_verdade():
    settings = load_settings()
    if settings.llm_provider != "ollama" or not _ollama_no_ar(settings.ollama_base_url):
        pytest.skip("Ollama não está rodando")

    resposta = get_llm(temperature=0).invoke("Responda apenas com a palavra: ok")

    assert "ok" in str(resposta.content).lower()
