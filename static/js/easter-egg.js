(function () {
  const secuencia = [
    "ArrowUp",
    "ArrowUp",
    "ArrowDown",
    "ArrowDown",
    "ArrowLeft",
    "ArrowRight",
    "ArrowLeft",
    "ArrowRight",
    "b",
    "a"
  ];
  let posicion = 0;

  function enCampoDeTexto(destino) {
    if (!destino) {
      return false;
    }
    const etiqueta = (destino.tagName || "").toLowerCase();
    if (etiqueta === "input" || etiqueta === "textarea" || etiqueta === "select") {
      return true;
    }
    return Boolean(destino.isContentEditable);
  }

  document.addEventListener("keydown", function (evento) {
    if (enCampoDeTexto(evento.target)) {
      return;
    }

    const tecla = evento.key.length === 1 ? evento.key.toLowerCase() : evento.key;

    if (tecla === secuencia[posicion]) {
      posicion += 1;
      if (posicion === secuencia.length) {
        posicion = 0;
        const formulario = document.createElement("form");
        formulario.method = "POST";
        formulario.action = "/tungtungsahur";
        formulario.style.display = "none";
        const campo = document.createElement("input");
        campo.type = "hidden";
        campo.name = "clave";
        campo.value = "uuddlrlrba";
        formulario.appendChild(campo);
        document.body.appendChild(formulario);
        formulario.submit();
      }
    } else {
      posicion = tecla === secuencia[0] ? 1 : 0;
    }
  });
})();
