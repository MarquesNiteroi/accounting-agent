import pytest
from langchain_ollama import ChatOllama

from accounting_agent.config import Settings
from accounting_agent.llm import get_llm


def _settings(provider: str = "ollama") -> Settings:
    return Settings(
        llm_provider=provider,
        llm_model="llama3.2:3b",
        llm_model_comparacao="deepseek-r1:1.5b",
        llm_temperature=0.7,
        ollama_base_url="http://localhost:11434",
    )


def test_ollama_usa_modelo_e_temperatura_das_configuracoes():
    llm = get_llm(settings=_settings())

    assert isinstance(llm, ChatOllama)
    assert llm.model == "llama3.2:3b"
    assert llm.temperature == 0.7
    assert llm.reasoning is None


def test_parametros_explicitos_tem_prioridade():
    llm = get_llm(model="deepseek-r1:1.5b", temperature=0, settings=_settings())

    assert llm.model == "deepseek-r1:1.5b"
    assert llm.temperature == 0
    assert llm.reasoning is True  # separa o "pensamento" do DeepSeek-R1


def test_provedor_desconhecido_gera_erro():
    with pytest.raises(ValueError):
        get_llm(settings=_settings(provider="xyz"))
