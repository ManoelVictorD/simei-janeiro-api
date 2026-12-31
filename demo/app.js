// Demo local: mesma regra da API, sem rede.
const $ = (id) => document.getElementById(id);
function classificar(valor) {
  if (valor <= 97200) return ["dentro", "Dentro do teto, sem transição",
    "Manter o Simei, pagar o DAS de dezembro até 20/01/2027 e acompanhar o teto novo de R$ 110 mil."];
  if (valor <= 110000) return ["transicao", "Faixa de transição até R$ 110 mil",
    "Conferir a regra de transição no Portal do Empreendedor e, se for o caso, formalizar opção ou retorno ao Simei até 29/01/2027."];
  return ["acima", "Acima do teto novo de R$ 110 mil",
    "Procurar contador para desenquadramento e regime seguinte; a opção ao Simei não resolve faturamento acima do teto."];
}
$("form-consulta").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const valor = Number($("faturamento").value);
  const resultado = $("resultado"); resultado.replaceChildren();
  if (!Number.isFinite(valor) || valor < 0) { $("estado").textContent = "Informe um faturamento válido."; return; }
  const [faixa, rotulo, passo] = classificar(valor);
  const h = document.createElement("h3"); h.textContent = rotulo; h.className = `faixa-${faixa}`;
  const p1 = document.createElement("p");
  p1.textContent = `Faturamento de 2026: R$ ${valor.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}. Margem até o teto: R$ ${(110000 - valor).toLocaleString("pt-BR", { minimumFractionDigits: 2 })}.`;
  const p2 = document.createElement("p"); p2.textContent = `Próximo passo: ${passo}`;
  const p3 = document.createElement("p");
  p3.textContent = "Prazos: DAS de dezembro até 20/01/2027; opção ou retorno ao Simei até 29/01/2027.";
  resultado.append(h, p1, p2, p3);
  $("estado").textContent = "Faixa calculada.";
});
