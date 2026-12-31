from fastapi.testclient import TestClient

from simei_janeiro_api.app import criar_app
from simei_janeiro_api.config import Config


def cliente(**kwargs):
    return TestClient(criar_app(Config(limite_requisicoes_minuto=1000, **kwargs)))


def test_health_e_faixa_post_e_get():
    api = cliente()
    assert api.get("/health").json()["servico"] == "simei-janeiro-api"
    resposta = api.post("/v1/faixa", json={"faturamento_2026": 98000, "situacao": "mei_ativo"})
    assert resposta.status_code == 200
    assert resposta.json()["faixa"] == "transicao"
    assert resposta.json()["frescor"]["valido_ate"] == "2027-03-01"
    assert resposta.headers["x-content-type-options"] == "nosniff"
    via_get = api.get("/v1/faixa", params={"faturamento_2026": "50000"})
    assert via_get.json()["faixa"] == "dentro"


def test_regra_fontes_metodologia_mudancas_e_etag():
    api = cliente()
    regra = api.get("/v1/regra")
    assert regra.json()["regra"]["teto_novo"] == "110000"
    etag = regra.headers["etag"]
    assert api.get("/v1/regra", headers={"if-none-match": etag}).status_code == 304
    fontes = api.get("/v1/fontes").json()["fontes"]
    assert any(f["id"] == "gov-simei" for f in fontes)
    assert api.get("/v1/metodologia").json()["modelo_declarado"]
    assert api.get("/v1/mudancas").json()["mudancas"]


def test_entrada_invalida_e_404():
    api = cliente()
    assert api.post("/v1/faixa", json={"faturamento_2026": -5}).status_code == 422
    assert api.post("/v1/faixa", json={"faturamento_2026": True}).status_code == 422
    assert api.get("/v1/inexistente").status_code == 404
