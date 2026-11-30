import accounting_agent.config as config

VARS = ["LLM_PROVIDER", "LLM_MODEL", "LLM_MODEL_COMPARACAO", "LLM_TEMPERATURE", "OLLAMA_BASE_URL"]


def test_valores_padrao(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    for var in VARS:
        monkeypatch.delenv(var, raising=False)

    s = config.load_settings()

    assert s.llm_provider == "ollama"
    assert s.llm_model == "llama3.2:3b"
    assert s.llm_model_comparacao == "deepseek-r1:1.5b"
    assert s.llm_temperature == 0.7
    assert s.ollama_base_url == "http://localhost:11434"


def test_variaveis_de_ambiente_sobrescrevem(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    monkeypatch.setenv("LLM_PROVIDER", " OpenAI ")
    monkeypatch.setenv("LLM_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("LLM_TEMPERATURE", "0")

    s = config.load_settings()

    assert s.llm_provider == "openai"
    assert s.llm_model == "gpt-4o-mini"
    assert s.llm_temperature == 0.0
