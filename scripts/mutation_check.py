"""Mutacao manual: limites da faixa nao podem deslizar."""

import sys

sys.path.insert(0, "src")
from simei_janeiro_api.core.simei import classificar

assert classificar(97200)["faixa"] == "dentro"
assert classificar(97201)["faixa"] == "transicao"
assert classificar(110000)["faixa"] == "transicao"
assert classificar(110001)["faixa"] == "acima"
print("mutation-check OK")
