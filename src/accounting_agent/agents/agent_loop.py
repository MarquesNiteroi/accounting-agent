"""AccountingAgent 0.2: o agent loop da Aula 2.

A cada volta, o modelo só propõe uma ação (raciocinar). O código executa a ação
(agir), guarda o resultado ou o erro como observação (observar) e decide se o
loop continua (estado e condição de término).

Baseado no exercício "Aula02_03_exercicio_AccountingAgent_0_2" do curso, com o
plano de contas do desafio do Ciclo 1 (tools/plano_de_contas.py).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, Field

from accounting_agent.tools.erros import ErroFerramenta
from accounting_agent.tools.plano_de_contas import buscar_contas, conta_existe, extrair_codigo

LIMITE_APROVACAO = 10_000.0  # acima disso, o loop pausa e pede aprovação humana
TRAVA_DE_VOLTAS = 50  # trava de segurança, independente do estado


class Decisao(BaseModel):
    """O que o modelo propõe a cada volta."""

    pensamento: str = Field(description="Raciocínio curto que justifica a ação.")
    acao: Literal["consultar_plano_de_contas", "registrar_lancamento", "finalizar"]
    termo: str | None = Field(
        default=None, description="Para consultar: uma palavra do nome da conta, como 'aluguel' ou 'banco'."
    )
    debito: str | None = Field(
        default=None, description="Para registrar: só o código da conta debitada, como veio da consulta (ex.: 4.1.2)."
    )
    credito: str | None = Field(
        default=None, description="Para registrar: só o código da conta creditada, como veio da consulta (ex.: 1.1.2)."
    )
    valor: float | None = Field(default=None, description="Para registrar: valor em reais, maior que zero.")
    historico: str | None = Field(default=None, description="Para registrar: descrição curta da operação.")
    resposta_final: str | None = Field(default=None, description="Para finalizar: resumo do lançamento feito.")


@dataclass
class Estado:
    """Tudo o que o loop sabe. Fica no código; o modelo só vê uma projeção dele."""

    objetivo: str
    passos: list[tuple[Decisao | None, str]] = field(default_factory=list)
    iteracao: int = 0
    status: str = "em_andamento"  # em_andamento, concluido, interrompido, pausado
    motivo_parada: str | None = None
    erros_seguidos: int = 0
    lancamento: dict[str, Any] | None = None
    custo_estimado: float = 0.0  # desafio extra: custo acumulado das chamadas ao modelo, em US$

    def registrar(self, decisao: Decisao | None, resultado: str, erro: bool = False) -> None:
        """Guarda a volta e atualiza o contador de erros seguidos (TODO 1a)."""
        self.iteracao += 1
        self.passos.append((decisao, resultado))
        self.erros_seguidos = self.erros_seguidos + 1 if erro else 0

    def repetiu_acao(self) -> bool:
        """True se as duas últimas decisões foram iguais, sem contar o pensamento (TODO 1b)."""
        if len(self.passos) < 2:
            return False
        anterior, ultima = self.passos[-2][0], self.passos[-1][0]
        if anterior is None or ultima is None:
            return False
        ignorar = {"pensamento"}
        return anterior.model_dump(exclude=ignorar) == ultima.model_dump(exclude=ignorar)

    def encerrar(self, status: str, motivo: str) -> None:
        self.status = status
        self.motivo_parada = motivo


def verificar_parada(
    estado: Estado,
    max_iteracoes: int = 6,
    max_erros: int = 2,
    max_custo: float | None = None,
) -> str | None:
    """Critérios de encerramento, nesta ordem (TODO 2). Devolve o motivo ou None para continuar."""
    if estado.iteracao >= max_iteracoes:
        return "limite_de_iteracoes"
    if estado.repetiu_acao():
        return "sem_progresso"
    if estado.erros_seguidos >= max_erros:
        return "erros_repetidos"
    if max_custo is not None and estado.custo_estimado >= max_custo:
        return "orcamento_esgotado"  # desafio extra
    return None


# --- Ações (agir) ------------------------------------------------------------


def consultar_plano_de_contas(termo: str) -> str:
    """Busca contas pelo nome e devolve "código - conta" separados por ponto e vírgula."""
    if not (termo or "").strip():
        raise ErroFerramenta("informe 'termo' com uma palavra do nome da conta, como 'aluguel' ou 'banco'")
    achados = buscar_contas(termo)
    if not achados:
        raise ErroFerramenta(f"nenhuma conta encontrada para '{termo}'. Tente outra palavra do nome da conta")
    return "; ".join(f"{c['codigo']} - {c['conta']}" for c in achados)


def registrar_lancamento(estado: Estado, d: Decisao) -> str:
    """Valida e grava o lançamento no estado. É a única ação que escreve."""
    debito, credito = extrair_codigo(d.debito), extrair_codigo(d.credito)
    for conta in (debito, credito):
        if not conta_existe(conta):
            raise ErroFerramenta(
                f"conta inexistente: {conta}. Use o código exatamente como a consulta devolveu (formato 4.1.2)"
            )
    if debito == credito:
        raise ErroFerramenta(
            "débito e crédito precisam ser contas diferentes. Consulte também a conta da outra ponta"
        )
    if not d.valor or d.valor <= 0:
        raise ErroFerramenta("o valor deve ser maior que zero")
    estado.lancamento = {"debito": debito, "credito": credito, "valor": d.valor, "historico": d.historico}
    return "lançamento registrado"


def executar(decisao: Decisao, estado: Estado) -> str:
    """Agir: o código executa o que o modelo propôs."""
    if decisao.acao == "consultar_plano_de_contas":
        return consultar_plano_de_contas(decisao.termo or "")
    if decisao.acao == "registrar_lancamento":
        return registrar_lancamento(estado, decisao)
    if decisao.acao == "finalizar":
        if not estado.lancamento:
            raise ErroFerramenta("finalizar recusado: nenhum lançamento foi registrado")
        estado.encerrar("concluido", "concluido")
        return decisao.resposta_final or "concluído"
    raise ErroFerramenta(f"ação desconhecida: {decisao.acao}")


# --- O loop -------------------------------------------------------------------

Decisor = Callable[[Estado], Decisao]


def _descrever(decisao: Decisao | None) -> str:
    if decisao is None:
        return "saída inválida"
    args = decisao.model_dump(exclude={"pensamento", "acao"}, exclude_none=True)
    return f"{decisao.acao}({', '.join(f'{k}={v!r}' for k, v in args.items())})"


def executar_agente(
    objetivo: str,
    decisor: Decisor,
    max_iteracoes: int = 6,
    max_erros: int = 2,
    max_custo: float | None = None,
    verbose: bool = True,
) -> Estado:
    """Roda o loop perceber, raciocinar, agir e observar até uma condição de parada."""
    estado = Estado(objetivo)
    voltas = 0
    while estado.status == "em_andamento":
        voltas += 1
        if voltas > TRAVA_DE_VOLTAS:
            raise RuntimeError(f"Mais de {TRAVA_DE_VOLTAS} voltas: o estado não está avançando.")

        # 1. Raciocinar: o modelo propõe uma ação
        try:
            decisao = decisor(estado)
        except Exception as e:  # saída fora do formato, falha de rede etc.
            estado.registrar(None, f"ERRO: saída inválida do modelo ({type(e).__name__})", erro=True)
            decisao = None

        if decisao is not None:
            # Pausa para aprovação humana antes de uma escrita de valor alto
            if decisao.acao == "registrar_lancamento" and (decisao.valor or 0) > LIMITE_APROVACAO:
                estado.registrar(decisao, "PAUSA: valor acima do limite, aguardando aprovação humana")
                estado.encerrar("pausado", "aguardando_aprovacao")
            else:
                # 2. Agir e 3. Observar: a falha da ferramenta vira observação (TODO 3)
                try:
                    resultado, erro = executar(decisao, estado), False
                except ErroFerramenta as e:
                    resultado, erro = f"ERRO: {e}", True
                estado.registrar(decisao, resultado, erro)

        if verbose and estado.passos:
            d, r = estado.passos[-1]
            print(f"Volta {estado.iteracao}: {_descrever(d)}")
            if d is not None:
                print(f"  pensamento: {d.pensamento}")
            print(f"  observação: {r}")

        # 4. Encerrar?
        if estado.status == "em_andamento":
            motivo = verificar_parada(estado, max_iteracoes, max_erros, max_custo)
            if motivo:
                estado.encerrar("interrompido", motivo)

    if verbose:
        print(
            f"Status: {estado.status} | motivo: {estado.motivo_parada} | "
            f"lançamento: {estado.lancamento} | custo estimado: US$ {estado.custo_estimado:.6f}"
        )
    return estado


# --- O modelo como decisor ----------------------------------------------------

PROMPT_BASE = """### PAPEL
Você é o AccountingAgent, assistente contábil.
### OBJETIVO
Lançar uma operação por vez, em partidas dobradas (um débito e um crédito).
### AÇÕES
- consultar_plano_de_contas: informe 'termo' para buscar contas pelo nome.
- registrar_lancamento: informe 'debito' e 'credito' (códigos das contas), 'valor' e 'historico'.
- finalizar: informe 'resposta_final'.
### COMO ESCOLHER AS CONTAS
- Dinheiro em espécie é a conta Caixa. Pix, transferência ou depósito é a conta Bancos.
- Débito: a conta que recebe o valor (a despesa feita, o dinheiro que entrou, o direito a receber).
- Crédito: a conta de onde o valor sai (o dinheiro que saiu, a receita ganha, a dívida assumida).
### REGRAS
1. Consulte o plano de contas antes de lançar e use os códigos que ele devolver.
2. Consulte as duas contas: a do débito e a do crédito são contas diferentes.
3. Em 'debito' e 'credito', escreva só o código (por exemplo, 4.1.2), nunca o nome.
4. Dê uma ação por vez e explique o raciocínio em 'pensamento'.
5. Só finalize depois de registrar o lançamento.
6. Responda só no formato pedido.
### EXEMPLOS (outras operações, só para mostrar o formato; pense em cada caso)
Exemplo 1. Objetivo: Paguei R$ 300,00 a um fornecedor por Pix.
- {"pensamento": "Pagar o fornecedor diminui a dívida com ele: preciso dessa conta.", "acao": "consultar_plano_de_contas", "termo": "fornecedor"}
  Observação: 2.1.1 - Fornecedores
- {"pensamento": "Foi por Pix, então o dinheiro saiu do banco.", "acao": "consultar_plano_de_contas", "termo": "banco"}
  Observação: 1.1.2 - Bancos conta movimento
- {"pensamento": "Débito na dívida que diminui, crédito no banco de onde o dinheiro saiu.", "acao": "registrar_lancamento", "debito": "2.1.1", "credito": "1.1.2", "valor": 300.0, "historico": "Pagamento a fornecedor por Pix"}
  Observação: lançamento registrado
- {"pensamento": "Lançamento registrado, posso encerrar.", "acao": "finalizar", "resposta_final": "Débito 2.1.1 Fornecedores, crédito 1.1.2 Bancos, R$ 300,00."}
Exemplo 2. Objetivo: Recebi R$ 500,00 em dinheiro por um serviço prestado.
- {"pensamento": "Entrou dinheiro em espécie, então a conta é Caixa.", "acao": "consultar_plano_de_contas", "termo": "caixa"}
  Observação: 1.1.1 - Caixa
- {"pensamento": "O valor veio de um serviço prestado: preciso da conta de receita.", "acao": "consultar_plano_de_contas", "termo": "receita"}
  Observação: 3.1.1 - Receita de serviços
- {"pensamento": "Débito no caixa, que recebeu o dinheiro; crédito na receita ganha.", "acao": "registrar_lancamento", "debito": "1.1.1", "credito": "3.1.1", "valor": 500.0, "historico": "Serviço recebido em dinheiro"}
  Observação: lançamento registrado
- {"pensamento": "Lançamento registrado, posso encerrar.", "acao": "finalizar", "resposta_final": "Débito 1.1.1 Caixa, crédito 3.1.1 Receita de serviços, R$ 500,00."}"""


def montar_mensagens(estado: Estado) -> list[tuple[str, str]]:
    """O contexto é uma projeção do estado: o código decide o que o modelo vê."""
    msgs = [("system", PROMPT_BASE), ("human", f"Objetivo: {estado.objetivo}")]
    for decisao, resultado in estado.passos:
        if decisao is not None:
            msgs.append(("ai", decisao.model_dump_json(exclude_none=True)))
        msgs.append(("human", f"Observação: {resultado}"))
    return msgs


def criar_decisor_llm(
    llm: Any,
    preco_entrada_por_milhao: float = 0.0,
    preco_saida_por_milhao: float = 0.0,
) -> Decisor:
    """Transforma um chat model do LangChain em decisor, somando o custo de cada chamada no estado."""
    estruturado = llm.with_structured_output(Decisao, include_raw=True)

    def decidir(estado: Estado) -> Decisao:
        saida = estruturado.invoke(montar_mensagens(estado))
        uso = getattr(saida.get("raw"), "usage_metadata", None) or {}
        estado.custo_estimado += (
            uso.get("input_tokens", 0) * preco_entrada_por_milhao
            + uso.get("output_tokens", 0) * preco_saida_por_milhao
        ) / 1_000_000
        if saida.get("parsed") is None:
            raise ValueError(f"saída fora do formato: {saida.get('parsing_error')}")
        return saida["parsed"]

    return decidir
