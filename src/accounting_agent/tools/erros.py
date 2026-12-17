"""Erros previsíveis das ferramentas do agente."""


class ErroFerramenta(Exception):
    """Falha previsível de uma ferramenta: conta inexistente, valor inválido etc.

    O agent loop não deixa essa exceção derrubar o programa. Ela vira uma
    observação ("ERRO: ...") que o modelo lê na volta seguinte e pode corrigir.
    """


class ErroTransitorio(Exception):
    """Falha temporária (rede, timeout). Vale tentar de novo, com espera crescente."""
