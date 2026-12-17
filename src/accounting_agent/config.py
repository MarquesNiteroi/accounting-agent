"""Configurações do agente, lidas de variáveis de ambiente (arquivo .env).

Nenhum segredo fica no código: copie `.env.example` para `.env` e ajuste lá.
"""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    llm_model: str
    llm_model_comparacao: str
    llm_temperature: float
    ollama_base_url: str
    # Preço do modelo em US$ por milhão de tokens, para o custo estimado do agente.
    # Zero para o modelo local (Ollama); preencha com a tabela do provedor se usar um pago.
    llm_preco_entrada_por_milhao: float = 0.0
    llm_preco_saida_por_milhao: float = 0.0


def load_settings() -> Settings:
    """Lê o .env (se existir) e devolve as configurações com valores padrão seguros."""
    load_dotenv()
    return Settings(
        llm_provider=os.getenv("LLM_PROVIDER", "ollama").strip().lower(),
        llm_model=os.getenv("LLM_MODEL", "llama3.2:3b").strip(),
        llm_model_comparacao=os.getenv("LLM_MODEL_COMPARACAO", "deepseek-r1:1.5b").strip(),
        llm_temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip(),
        llm_preco_entrada_por_milhao=float(os.getenv("LLM_PRECO_ENTRADA_POR_MILHAO", "0")),
        llm_preco_saida_por_milhao=float(os.getenv("LLM_PRECO_SAIDA_POR_MILHAO", "0")),
    )
