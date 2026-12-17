"""O agent loop com o LLM de verdade. É pulado se o Ollama não estiver rodando.

Um modelo de 3B não acerta sempre, então o teste não exige o lançamento certo:
exige que o loop termine por um motivo conhecido, sem exceção, e que um
lançamento, se existir, só use contas do plano.
"""

import urllib.request

import pytest

from accounting_agent.agents.agent_loop import criar_decisor_llm, executar_agente
from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm
from accounting_agent.tools import conta_existe

MOTIVOS = {"concluido", "limite_de_iteracoes", "sem_progresso", "erros_repetidos", "aguardando_aprovacao"}


def _ollama_no_ar(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/version", timeout=2):
            return True
    except OSError:
        return False


@pytest.mark.integracao
def test_agente_termina_de_forma_controlada_com_o_llm():
    settings = load_settings()
    if settings.llm_provider != "ollama" or not _ollama_no_ar(settings.ollama_base_url):
        pytest.skip("Ollama não está rodando")

    decisor = criar_decisor_llm(get_llm(temperature=0, settings=settings, max_tokens=400))
    estado = executar_agente("Paguei o aluguel de R$ 2.500,00 pelo banco.", decisor, verbose=False)

    assert estado.motivo_parada in MOTIVOS
    if estado.lancamento:
        assert conta_existe(estado.lancamento["debito"])
        assert conta_existe(estado.lancamento["credito"])
