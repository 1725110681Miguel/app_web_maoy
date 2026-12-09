/* Se carga en <head> antes de pintar: activa las animaciones sin parpadeos. */
(function () {
    "use strict";
    var raiz = document.documentElement;
    raiz.classList.add("js");
    try {
        if (sessionStorage.getItem("adopet-entrada") === "1") {
            sessionStorage.removeItem("adopet-entrada");
            raiz.classList.add("entrada-portal");
        }
    } catch (e) { /* almacenamiento no disponible */ }
    // La entrada tras iniciar sesión ya tiene su propia animación: se omite la transición de vista.
    window.addEventListener("pagereveal", function (evento) {
        if (raiz.classList.contains("entrada-portal") && evento.viewTransition) evento.viewTransition.skipTransition();
    });
})();
