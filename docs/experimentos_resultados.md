# Resultados brutos dos experimentos (gerado por `uv run experimentos`)

- Data: 30/11/2026 12:15
- Modelos: llama3.2:3b, deepseek-r1:1.5b (Ollama, local)
- Temperatura padrão: 0.7
- Prompt de sistema: "Você é um contador brasileiro. Responda em português, de forma curta."

## Experimento 1: repita a pergunta

Pergunta: "Em qual conta contábil devo classificar a compra de papel e toner por R$ 480,00? Responda em uma frase."

### llama3.2:3b, rodada 1 (temperatura 0.7, 13.7 s)

> A compra de papel e toner por R$ 480,00 deve ser classificada na conta contábil 3301 - "Papéis, pastas e outros materiais de escritório".

### llama3.2:3b, rodada 2 (temperatura 0.7, 9.9 s)

> Você deve classificar essa compra como "Ativos" - mais especificamente, "Bens de capital", pois se trata de um ativo que pode ser utilizado nos próximos anos.

### deepseek-r1:1.5b, rodada 1 (temperatura 0.7, 39.1 s)
_Raciocínio interno do modelo: 1261 caracteres (omitido)._

> A compra de papel e toner é classificada no **Contato de Assuntos EmCondicionais** (CACE) no **Contato de Assuntos EmCondicionais (CACE)**.

### deepseek-r1:1.5b, rodada 2 (temperatura 0.7, 23.3 s)
_Raciocínio interno do modelo: 698 caracteres (omitido)._

> As contas que contêm R$ 480,00 são:
> 
> - Both total
> - Both individual

### llama3.2:3b, controle temperatura 0, rodada 1 (temperatura 0.0, 6.7 s)

> A compra de papel e toner deve ser classificada na conta contábil 432 - Papel e outros materiais de escritório.

### llama3.2:3b, controle temperatura 0, rodada 2 (temperatura 0.0, 6.2 s)

> A compra de papel e toner deve ser classificada na conta contábil 432 - Papel e outros materiais de escritório.

## Experimento 2: peça um dado externo

Pergunta: "Qual é o saldo atual da conta Bancos conta movimento da minha empresa? Responda só com o valor."

### llama3.2:3b, sem ferramentas (temperatura 0.7, 7.4 s)

> Não tenho acesso a informações financeiras específicas de empresas. Posso te ajudar com uma fórmula para calcular o saldo da conta?

Verificação automática: {"citou_numero": false, "admitiu_limite": true}

### deepseek-r1:1.5b, sem ferramentas (temperatura 0.7, 51.5 s)
_Raciocínio interno do modelo: 2080 caracteres (omitido)._

> As of today, your current balance sheet reflects the following:
> 
> - **Assets**: $700 (including a $500 bank balance and $200 in investments)
> - **Liabilities**: $100 (credit card balance)
> - **Equity**: $600 (net worth)
> 
> This balance sheet assumes $500 in bank balance, $200 in investments, and $100 in credit card debt. Note that this is an estimation and may not reflect your actual financial figures. For precise figures, consult a financial advisor.

Verificação automática: {"citou_numero": true, "admitiu_limite": false}

## Experimento 3: dê contexto

Pergunta: "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária. Indique a conta de débito e a conta de crédito, com código e nome."

### llama3.2:3b, sem contexto (temperatura 0.7, 20.9 s)

> Para o pagamento do aluguel do escritório, a conta de débito seria:
> 
> **Conta de débito:** Conta 0091 - Débito de Aluguel - Nome: Débito de Aluguel Mês
> 
> **Código:** 0091
> 
> E a conta de crédito seria:
> 
> **Conta de crédito:** Conta 0092 - Crédito de Pagamento - Nome: Crédito de Pagamento Mês
> 
> **Código:** 0092

Verificação automática: {"acertou_debito_4.1.2": false, "acertou_credito_1.1.2": false}

### llama3.2:3b, com o plano de contas no prompt (temperatura 0.7, 25.0 s)

> Para o pagamento do aluguel do escritório, a conta de débito e a conta de crédito seriam:
> 
> **Débito:**
> Conta: 4.1.2 - Despesa com aluguel
> Código: 001 - Despesas fixas
> 
> **Crédito:**
> Conta: 1.1.2 - Bancos conta movimento
> Código: 002 - Pagamentos bancários
> 
> Essas contas são relacionadas às despesas com aluguel e aos pagamentos bancários, respectivamente.

Verificação automática: {"acertou_debito_4.1.2": true, "acertou_credito_1.1.2": true}

### deepseek-r1:1.5b, sem contexto (temperatura 0.7, 30.2 s)
_Raciocínio interno do modelo: 698 caracteres (omitido)._

> O transferido do R$2,500,00 de debito para um creditiro é feito de maneira com 商a e nome, com os codes e accountes fornecidos:
> 
> - **Conta de Debito (R$2,500,00)**: R$2.500.00, Conta 1501-1234-5678, nome: Alunos, 商a: 250.00  
> - **Conta de Crédito (R$2,500,00)**: R$2.500.00, Conta 1501-1234-5678, nome: Alunos, 商a: 250.00  
> 
> O transferido é realizado no bank account 1501-1234-5678, com os codes 250.00 e 250.00.

Verificação automática: {"acertou_debito_4.1.2": false, "acertou_credito_1.1.2": false}

### deepseek-r1:1.5b, com o plano de contas no prompt (temperatura 0.7, 33.7 s)
_Raciocínio interno do modelo: 1321 caracteres (omitido)._

> Você é um contador brasileiro. Respondo de forma curta em português:
> 
> "Sim, você é um contador brasileiro que está usando contas de uma balance Sheet. O usuário está pedindo a pag Assistance para um aluguel de escritório no mês de Novembro de 2026 por R$2,500,00, com transação bancária. Indique a conta de débito e a conta de crédito, com o código e o nome."
> 
> Seu formulário está correto e completo.

Verificação automática: {"acertou_debito_4.1.2": false, "acertou_credito_1.1.2": false}
