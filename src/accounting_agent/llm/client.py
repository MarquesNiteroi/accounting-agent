"""Fábrica do LLM usado pelo projeto.

Por padrão usa um modelo de código aberto rodando localmente no Ollama
(Llama 3.2 3B). Para usar o GPT, como nos slides do curso, defina
LLM_PROVIDER=openai no .env, instale o extra `openai` e configure OPENAI_API_KEY.
"""

from langchain_core.language_models.chat_models import BaseChatModel

from accounting_agent.config import Settings, load_settings


def get_llm(
    model: str | None = None,
    temperature: float | None = None,
    settings: Settings | None = None,
    max_tokens: int | None = None,
) -> BaseChatModel:
    """Devolve um chat model do LangChain pronto para `.invoke()`.

    `max_tokens` limita o tamanho da resposta. No agente isso evita que um
    modelo pequeno fique gerando sem parar dentro do formato estruturado.
    """
    settings = settings or load_settings()
    model = model or settings.llm_model
    temperature = settings.llm_temperature if temperature is None else temperature

    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        # reasoning=True separa o "pensamento" de modelos como o DeepSeek-R1
        # (fica em additional_kwargs["reasoning_content"]); para os demais, None.
        reasoning = True if model.startswith("deepseek-r1") else None
        return ChatOllama(
            model=model,
            temperature=temperature,
            base_url=settings.ollama_base_url,
            reasoning=reasoning,
            num_predict=max_tokens,
        )

    if settings.llm_provider == "openai":
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:  # pragma: no cover - depende do extra instalado
            raise RuntimeError("Instale o extra: uv sync --extra openai") from exc
        return ChatOpenAI(model=model, temperature=temperature, max_tokens=max_tokens)

    raise ValueError(f"LLM_PROVIDER desconhecido: {settings.llm_provider!r}")
