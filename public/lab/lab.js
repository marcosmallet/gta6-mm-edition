"use strict";

// A injeção é explícita. A mesma função recebe um provedor por argumento.
function escolher(provedor) {
  return {
    branca: provedor("white"),
    azul: provedor("navy"),
  };
}

function original() {
  return "plain";
}

function teste(peca) {
  return peca === "white" ? "test" : original(peca);
}

// Erro proposital para demonstrar a proteção da segunda peça.
function incorreto() {
  return "test";
}

function conferir(provedor) {
  const par = escolher(provedor);
  if (par.azul !== "plain" || !["plain", "test"].includes(par.branca)) {
    return { par: escolher(original), recusada: true };
  }
  return { par, recusada: false };
}

(function iniciar() {
  const byId = (id) => document.getElementById(id);
  const historico = byId("events");
  const modelos = {
    white: {
      plain: drawShirt("white", "plain"),
      test: drawShirt("white", "test"),
    },
    navy: { plain: drawShirt("navy", "plain") },
  };
  let numero = 0;
  let atual;
  let leitura = null;

  function evento(mensagem, cor) {
    const linha = document.createElement("li");
    linha.className = cor;
    const indice = document.createElement("span");
    indice.textContent = String(++numero).padStart(2, "0");
    linha.append(indice, mensagem);
    historico.prepend(linha);
    if (historico.children.length > 4) historico.lastChild.remove();
    byId("count").textContent = numero > 4 ? "Últimos 4" : "";
  }

  function desenhar(id, desenho) {
    const elemento = byId(id);
    if (elemento.dataset.design === desenho) return;
    // A arte vetorial só recebe os dois identificadores e desenhos locais.
    elemento.innerHTML = modelos[id][desenho];
    elemento.dataset.design = desenho;
  }

  function comparar(liberada = false) {
    const nota = byId("snapshot-note");
    byId("hold").disabled = leitura !== null;
    byId("release").disabled = leitura === null;
    byId("snapshot-pair").hidden = leitura === null;
    if (leitura === null) {
      if (liberada) {
        nota.dataset.state = "released";
        nota.textContent =
          "Leitura liberada. A página deixou de guardar a cópia. Você pode guardar uma nova leitura.";
      }
      return;
    }
    const igual =
      atual.branca === leitura.branca && atual.azul === leitura.azul;
    nota.dataset.state = igual ? "same" : "different";
    if (igual) {
      nota.textContent =
        "Leitura guardada. As duas peças coincidem com a prévia. Mude a estampa para ver a diferença.";
    } else {
      nota.textContent =
        leitura.branca === "test"
          ? "A cópia mantém a estampa na branca. Na prévia atual, a branca está lisa. A azul não mudou."
          : "A cópia mantém a branca lisa. Na prévia atual, a branca tem estampa. A azul não mudou.";
    }
  }

  function guardar() {
    if (leitura !== null) return;
    leitura = Object.freeze({ ...atual });
    for (const [cor, desenho] of [
      ["white", leitura.branca],
      ["navy", leitura.azul],
    ]) {
      const miniatura = byId("snapshot-" + cor);
      // Cada miniatura recebe gradientes próprios, distintos dos da prévia.
      miniatura.innerHTML = drawShirt(cor, desenho);
      miniatura.dataset.design = desenho;
    }
    comparar();
    evento("Leitura guardada.", "selected");
  }

  function liberar() {
    if (leitura === null) return;
    leitura = null;
    for (const cor of ["white", "navy"]) {
      const miniatura = byId("snapshot-" + cor);
      miniatura.replaceChildren();
      delete miniatura.dataset.design;
    }
    comparar(true);
    evento("Leitura liberada.", "");
  }

  function atualizar(provedor) {
    // Confere as duas escolhas antes de desenhar qualquer peça.
    const { par, recusada } = conferir(provedor);
    atual = par;
    comparar();
    const ativa = par.branca === "test";
    desenhar("white", par.branca);
    desenhar("navy", par.azul);
    byId("white").setAttribute(
      "aria-label",
      ativa
        ? "Camiseta branca com estampa M&M TEST 001"
        : "Camiseta branca sem estampa",
    );
    byId("white-label").textContent = ativa ? "M&M TEST 001" : "Sem estampa";
    byId("mode").textContent = ativa ? "Teste ativo" : "Originais";
    byId("mode").className = ativa ? "active" : "";
    byId("apply").disabled = ativa;
    byId("restore").disabled = !ativa;
    byId("fault").disabled = false;
    byId("argument").textContent = ativa ? "teste" : "original";
    byId("status").className = recusada ? "warning" : ativa ? "success" : "";
    if (recusada) {
      byId("status").textContent =
        "Troca recusada. A função tentou estampar também a azul. As duas peças voltaram ao original.";
      byId("explain").textContent =
        "A verificação detectou uma mudança na azul e voltou à função original antes de atualizar a prévia.";
      evento("Falha simulada. Original restaurado.", "rejected");
    } else if (ativa) {
      byId("status").textContent =
        "Estampa aplicada à branca. A azul-marinho continua sem estampa.";
      byId("explain").textContent =
        "A função “teste” fornece a arte para a branca e mantém a escolha original para a azul.";
      evento("Teste aplicado à branca.", "selected");
    } else {
      byId("status").textContent = numero
        ? "As duas peças estão no estado original."
        : "Use Aplicar estampa para ver M&M TEST 001 na camiseta branca.";
      byId("explain").textContent =
        "A função “escolher” recebe “original” como argumento. As duas peças ficam sem estampa.";
      evento(
        numero ? "Original restaurado." : "Peças originais carregadas.",
        "",
      );
    }
  }

  byId("apply").addEventListener("click", () => atualizar(teste));
  byId("restore").addEventListener("click", () => atualizar(original));
  byId("fault").addEventListener("click", () => atualizar(incorreto));
  byId("hold").addEventListener("click", guardar);
  byId("release").addEventListener("click", liberar);
  atualizar(original);
})();
