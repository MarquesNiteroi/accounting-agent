from accounting_agent.tools import PLANO_DE_CONTAS, consultar_plano_de_contas, plano_como_texto


def test_plano_tem_as_sete_contas_do_desafio_com_codigos_unicos():
    codigos = [c["codigo"] for c in PLANO_DE_CONTAS]

    assert len(codigos) == 7
    assert len(set(codigos)) == 7


def test_filtro_por_grupo():
    despesas = consultar_plano_de_contas("despesa")

    assert [c["codigo"] for c in despesas] == ["4.1.1", "4.1.2"]
    assert consultar_plano_de_contas() == PLANO_DE_CONTAS


def test_texto_tem_uma_conta_por_linha():
    linhas = plano_como_texto().splitlines()

    assert len(linhas) == 7
    assert "4.1.2 - Despesa com aluguel (Despesa)" in linhas
