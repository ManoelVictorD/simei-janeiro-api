import pytest

from simei_janeiro_api.core.simei import ErroDeEntrada, classificar


def test_faixas_nos_limites():
    assert classificar(97200)["faixa"] == "dentro"
    assert classificar(97200.01)["faixa"] == "transicao"
    assert classificar(110000)["faixa"] == "transicao"
    assert classificar(110000.01)["faixa"] == "acima"


def test_prazos_de_janeiro_com_dias_restantes():
    from datetime import date

    r = classificar(50000, hoje=date(2027, 1, 1))
    assert r["prazos"][0]["data"] == "2027-01-20"
    assert r["prazos"][0]["dias_restantes"] == 19
    assert r["prazos"][1]["data"] == "2027-01-29"


def test_entrada_invalida_falha_alto():
    with pytest.raises(ErroDeEntrada):
        classificar(-1)
    with pytest.raises(ErroDeEntrada):
        classificar(True)
    with pytest.raises(ErroDeEntrada):
        classificar(1000, situacao="inventada")
