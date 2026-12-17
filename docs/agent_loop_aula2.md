# AccountingAgent 0.2: o agent loop (Aula 2)

Exercício "AccountingAgent 0.2 (Agent Loop)" da Aula 2 do curso Engenharia de Agentes de IA em Produção (I2A2), notebook `Aula02_03_exercicio_AccountingAgent_0_2`.

- **Quando:** 16/12/2026.
- **Código:** [`src/accounting_agent/agents/agent_loop.py`](../src/accounting_agent/agents/agent_loop.py).
- **Como rodar:** `uv run agente --versao 0.2 "Paguei o aluguel de R$ 2.500,00 pelo banco."`
- **Testes:** `uv run python -m pytest`. Os cenários usam um decisor roteirizado e não chamam o LLM.

**Entregável da semana, segundo o notebook:** um agente Python que executa pelo menos duas etapas de raciocínio e ação, com estado, condição de término e tratamento de erro.

## Como o loop funciona

Cada volta tem quatro passos:

1. **Perceber.** `montar_mensagens` projeta o estado em mensagens. O modelo vê o objetivo, as decisões anteriores e as observações, e nada mais.
2. **Raciocinar.** O modelo devolve uma `Decisao`: o pensamento e uma única ação (consultar o plano, registrar o lançamento ou finalizar).
3. **Agir.** Quem executa a ação é o código (`executar`), não o modelo. Antes de gravar um lançamento acima de R$ 10.000,00, o loop pausa e pede aprovação humana.
4. **Observar.** O resultado, ou o erro, entra no estado como observação.

Depois de cada volta, `verificar_parada` decide se o loop continua.

## Os três TODOs

| TODO | O que foi feito |
| --- | --- |
| 1. Estado | `registrar` soma a iteração, guarda o passo e conta os erros seguidos (volta a zero depois de um acerto). `repetiu_acao` compara as duas últimas decisões sem o campo `pensamento`. |
| 2. Término | `verificar_parada` checa, nesta ordem: limite de iterações, sem progresso, erros repetidos. O desafio extra acrescenta o orçamento. |
| 3. Erro | A `ErroFerramenta` vira a observação `ERRO: ...` com `erro=True`, e o loop segue para o modelo tentar corrigir. |

## Cenários do notebook

Os cenários são os seis do notebook. As contas foram trocadas pelas do plano do desafio do Ciclo 1, que é o plano deste projeto (7 contas). A conta de luz virou aluguel, porque o plano não tem conta de energia.

| Cenário | Notebook | Aqui | Motivo de parada |
| --- | --- | --- | --- |
| sucesso | energia 4.1.05, bancos 1.1.01 | aluguel 4.1.2, bancos 1.1.2 | `concluido` |
| finalizar_cedo | finaliza antes de lançar | igual | `concluido` (o código recusa o primeiro finalizar) |
| limite_de_iteracoes | 7 consultas a contas existentes | igual, com contas do plano do desafio | `limite_de_iteracoes` |
| sem_progresso | a mesma consulta repetida | igual | `sem_progresso` |
| erros_repetidos | duas contas inexistentes | igual | `erros_repetidos` |
| aguardando_aprovacao | R$ 25.000,00 | igual | `aguardando_aprovacao` |

Os testes também cobrem cada TODO isoladamente, as recusas das ferramentas e o desafio extra (`tests/test_agent_loop.py`).

## Desafio extra: orçamento

O estado ganhou o campo `custo_estimado`. O decisor com LLM soma o custo de cada chamada a partir dos tokens que o provedor informa e do preço por milhão de tokens configurado no `.env` (`LLM_PRECO_ENTRADA_POR_MILHAO` e `LLM_PRECO_SAIDA_POR_MILHAO`). Com `--max-custo`, o loop para com o motivo `orcamento_esgotado`.

No modelo local o preço é zero, então essa parada só dispara com um provedor pago. O teste usa um decisor que cobra US$ 0,004 por chamada e um orçamento de US$ 0,01: o loop para na terceira volta.

## Rodando com o modelo local

O notebook roda o agente com o `gpt-6-luna`. Aqui ele roda com o `llama3.2:3b` pelo Ollama, no notebook (só CPU, temperatura 0), sem custo e sem chave de API. Cada volta levou de 10 a 20 s.

Rodei quatro rodadas, mudando o prompt e as ferramentas entre elas. O certo seria débito na conta que recebe o valor e crédito na conta de onde ele sai:

| Operação | Lançamento certo |
| --- | --- |
| Paguei o aluguel de R$ 2.500,00 pelo banco | D 4.1.2 Aluguel, C 1.1.2 Bancos |
| Comprei material de escritório por R$ 350,00 e paguei em dinheiro | D 4.1.1 Material, C 1.1.1 Caixa |
| Recebi R$ 1.200,00 por serviços prestados (no banco, ou por Pix) | D 1.1.2 Bancos, C 3.1.1 Receita de serviços |

| Rodada | O que mudou | Aluguel | Material | Serviço |
| --- | --- | --- | --- | --- |
| 1 | Prompt do notebook | parou: `sem_progresso` (passou "4.1.2 - Despesa com aluguel" como código) | parou: `limite_de_iteracoes` (inventou 101, 4101, 4111) | parou: `sem_progresso` (consultou sem termo) |
| 2 | Descrição nos campos, código aceito com o nome junto, erros que dizem como corrigir | parou: `erros_repetidos` (inventou 4.1.3) | travou gerando sem parar | não rodou |
| 3 | Limite de 400 tokens por resposta e um exemplo no prompt | **certo** | concluiu **errado** (C Bancos) | concluiu **errado** (D Clientes, C Bancos) |
| 4 | Regras de Caixa e Bancos e dois exemplos diferentes | **certo** | parou: `sem_progresso` (buscou "despesas") | concluiu **errado** (D Caixa, embora o pensamento dissesse que Pix é Bancos) |

A quarta rodada tinha mais duas operações (serviço a prazo e um aluguel de R$ 15.000,00, que deve pausar para aprovação). O sistema interrompeu a execução por falta de memória antes delas. Depois dela, a busca passou a aceitar plural ("despesas" acha as duas contas de despesa); falta rodar de novo para confirmar.

Exemplo de execução completa (rodada 4, aluguel):

```
Volta 1: consultar_plano_de_contas(termo='aluguel')
  observação: 4.1.2 - Despesa com aluguel
Volta 2: consultar_plano_de_contas(termo='banco')
  pensamento: Foi por transferência, então o dinheiro saiu do banco.
  observação: 1.1.2 - Bancos conta movimento
Volta 3: registrar_lancamento(debito='4.1.2', credito='1.1.2', valor=2500.0, historico='Pagamento de aluguel pelo banco')
  observação: lançamento registrado
Volta 4: finalizar(resposta_final='Débito 4.1.2 Despesa com aluguel, crédito 1.1.2 Bancos, R$ 2.500,00.')
Status: concluido | motivo: concluido | lançamento: {'debito': '4.1.2', 'credito': '1.1.2', 'valor': 2500.0, ...}
```

**O que vi:**

- O loop fez o que promete. Em todas as execuções ele parou por um motivo conhecido, nunca quebrou e nunca gravou uma conta que não existe no plano. As travas (sem progresso, erros repetidos, limite de iterações) seguraram o modelo quando ele se perdeu.
- Controle não é acerto. Com exemplos no prompt, o modelo de 3B passou a concluir mais vezes, mas copiando o padrão dos exemplos: gravou lançamentos com contas válidas e sentido errado. Para um agente contábil, isso é pior do que parar, porque um erro silencioso passa adiante.
- Sem exemplos ele não concluiu nada, mas também não errou em silêncio. Ou seja, o exemplo no prompt troca segurança por taxa de conclusão.
- Erros de formato (código com o nome junto, plural na busca) se resolvem melhor na ferramenta do que no prompt: o código aceita a forma óbvia em vez de esperar que o modelo acerte.
- Para acertar o sentido dos lançamentos, falta um modelo maior ou um passo de verificação antes de gravar (o loop de verificação da Aula 2). Isso fica para as próximas versões.
