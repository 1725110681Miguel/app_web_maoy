/* AdoPetMyao · Chat entre adoptante y refugio
   - Envía mensajes sin recargar la página y se actualiza solo.
   - Respuestas rápidas (chips) que llenan el cuadro de texto.
   - Fotos tomadas en este momento con la cámara (no se aceptan fotos guardadas).
   - El refugio puede pedir una foto del día. */
"use strict";
(() => {
    const app = document.querySelector("[data-chat-app]");
    if (!app) return;

    const lista = app.querySelector("[data-chat]");
    const formulario = app.querySelector("[data-chat-form]");
    const texto = formulario.elements.contenido;
    const estado = app.querySelector("[data-chat-estado]");
    const enlace = app.dataset.enlace;
    const esRefugio = app.dataset.rol === "Publicador";
    const admiteFotos = app.dataset.fotos === "si";
    const contacto = app.querySelector(".chat-cabeza strong")?.textContent || "Contacto";
    const ruta = `/mensajeria_solicitud/${enlace}`;
    const token = () => formulario.elements.csrf.value;
    let ultimo = "";

    const avisar = (mensaje, error = false) => {
        estado.textContent = mensaje;
        estado.classList.toggle("error", error);
    };
    const alFinal = () => lista.scrollTo({ top: lista.scrollHeight });
    const cercaDelFinal = () => lista.scrollHeight - lista.scrollTop - lista.clientHeight < 80;

    /* ── Pintar mensajes ── */
    function elemento(m) {
        const li = document.createElement("li");
        const fecha = document.createElement("time");
        fecha.textContent = m.fecha_envio;
        if (m.tipo === "pide_foto") {
            li.className = "sistema";
            li.append("📷 " + m.contenido + " ", fecha);
            return li;
        }
        li.className = m.propio ? "propio" : "recibido";
        const quien = document.createElement("small");
        quien.className = "quien";
        quien.textContent = m.propio ? "Tú" : contacto;
        const burbuja = document.createElement("div");
        burbuja.className = "burbuja";
        if (m.foto) {
            const img = document.createElement("img");
            img.src = `/foto_chat/${enlace}/${m.id}`;
            img.alt = "Foto enviada en el chat";
            img.loading = "lazy";
            img.addEventListener("load", () => { if (cercaDelFinal()) alFinal(); }, { once: true });
            const sello = document.createElement("span");
            sello.className = "foto-sello";
            sello.textContent = "Tomada al momento";
            burbuja.append(img, sello);
        }
        const p = document.createElement("p");
        p.textContent = m.contenido;
        burbuja.append(p);
        const pie = document.createElement("small");
        pie.append(fecha, m.propio ? (m.leido ? " · Leído" : " · Enviado") : "");
        li.append(quien, burbuja, pie);
        return li;
    }

    function pedidoPendiente(mensajes) {
        for (let i = mensajes.length - 1; i >= 0; i--) {
            const m = mensajes[i];
            if (m.tipo === "foto" && (esRefugio ? !m.propio : m.propio)) return false;
            if (m.tipo === "pide_foto") return true;
        }
        return false;
    }

    function pintar(mensajes) {
        const pegado = cercaDelFinal();
        const fragmento = document.createDocumentFragment();
        if (!mensajes.length) {
            const vacio = document.createElement("li");
            vacio.className = "chat-vacio";
            vacio.textContent = "Aún no hay mensajes. Saluda y cuenta cómo va todo 🐾";
            fragmento.append(vacio);
        }
        mensajes.forEach(m => fragmento.append(elemento(m)));
        lista.replaceChildren(fragmento);
        if (pegado) alFinal();
        if (!esRefugio) app.querySelector("[data-chat-pedido]")?.toggleAttribute("hidden", !pedidoPendiente(mensajes));
    }

    async function refrescar() {
        if (document.hidden) return;
        try {
            const respuesta = await fetch(`${ruta}?formato=json`, { credentials: "same-origin", headers: { Accept: "application/json" } });
            if (!respuesta.ok) throw new Error();
            const cuerpo = await respuesta.text();
            if (cuerpo !== ultimo) {
                ultimo = cuerpo;
                pintar(JSON.parse(cuerpo));
            }
        } catch {
            avisar("No se pudo actualizar la conversación. Revisa tu conexión.", true);
        }
    }

    async function publicar(datos) {
        datos.set("csrf", token());
        const respuesta = await fetch(`${ruta}?formato=json`, { method: "POST", body: datos, credentials: "same-origin", headers: { Accept: "application/json" } });
        if (!respuesta.ok) {
            const detalle = (await respuesta.text()).trim();
            throw new Error(detalle && detalle.length < 300 && !detalle.startsWith("<") ? detalle : "No se pudo enviar. Intenta de nuevo.");
        }
        await refrescar();
        alFinal();
    }

    /* ── Escribir y enviar ── */
    const ajustarAltura = () => { texto.style.height = "auto"; texto.style.height = Math.min(texto.scrollHeight, 160) + "px"; };
    texto.addEventListener("input", ajustarAltura);
    texto.addEventListener("keydown", evento => {
        if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
            evento.preventDefault();
            formulario.requestSubmit();
        }
    });
    formulario.addEventListener("submit", async evento => {
        evento.preventDefault();
        const contenido = texto.value.trim();
        if (!contenido) { texto.focus(); return; }
        const boton = formulario.querySelector(".boton-enviar");
        boton.disabled = true;
        try {
            await publicar(new URLSearchParams({ accion: "texto", contenido }));
            texto.value = "";
            ajustarAltura();
            avisar("");
        } catch (error) {
            avisar(error.message, true);
        } finally {
            boton.disabled = false;
            texto.focus();
        }
    });

    for (const chip of app.querySelectorAll("[data-chip]")) {
        chip.addEventListener("click", () => {
            texto.value = chip.dataset.chip;
            ajustarAltura();
            texto.focus();
            texto.setSelectionRange(texto.value.length, texto.value.length);
        });
    }

    /* ── El refugio pide una foto del día ── */
    for (const boton of document.querySelectorAll("[data-pedir-foto]")) {
        boton.addEventListener("click", async () => {
            boton.disabled = true;
            try {
                await publicar(new URLSearchParams({ accion: "pide_foto" }));
                avisar("Listo: le pedimos una foto de hoy al adoptante.");
            } catch (error) {
                avisar(error.message, true);
            } finally {
                boton.disabled = false;
            }
        });
    }

    /* ── Cámara: foto tomada en este momento ── */
    const panel = app.querySelector("[data-camara-panel]");
    const video = panel.querySelector("video");
    const previa = panel.querySelector("[data-camara-previa]");
    const estadoCamara = panel.querySelector("[data-camara-estado]");
    const comentario = panel.querySelector("[data-camara-comentario]");
    const botonCapturar = panel.querySelector("[data-capturar]");
    const botonRepetir = panel.querySelector("[data-repetir]");
    const botonEnviarFoto = panel.querySelector("[data-enviar-foto]");
    let flujo = null;
    let captura = null;

    function detener() {
        flujo?.getTracks().forEach(pista => pista.stop());
        flujo = null;
        video.srcObject = null;
    }
    function cerrarCamara() {
        detener();
        panel.hidden = true;
        if (previa.src) URL.revokeObjectURL(previa.src);
        previa.removeAttribute("src");
        captura = null;
    }
    async function abrirCamara() {
        if (!admiteFotos) { avisar("Las fotos se activarán cuando se aplique la actualización de la base de datos.", true); return; }
        panel.hidden = false;
        previa.hidden = true;
        video.hidden = false;
        botonCapturar.hidden = false;
        botonRepetir.hidden = true;
        botonEnviarFoto.hidden = true;
        captura = null;
        panel.scrollIntoView({ block: "nearest", behavior: "smooth" });
        try {
            if (!navigator.mediaDevices?.getUserMedia) {
                throw new Error("La cámara solo funciona en HTTPS o en http://localhost. Abre la app desde localhost para tomar la foto.");
            }
            detener();
            flujo = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false });
            video.srcObject = flujo;
            estadoCamara.textContent = "Encuadra a tu mascota y toca “Capturar”.";
        } catch (error) {
            estadoCamara.textContent = error.name === "NotAllowedError"
                ? "No se autorizó la cámara. Permite el acceso desde el candado de la barra de direcciones."
                : (error.name === "NotFoundError" ? "No encontramos una cámara en este dispositivo." : error.message);
        }
    }
    botonCapturar.addEventListener("click", () => {
        if (!video.videoWidth) { estadoCamara.textContent = "Espera a que aparezca la imagen de la cámara."; return; }
        const lienzo = document.createElement("canvas");
        const escala = Math.min(1, 1600 / video.videoWidth);
        lienzo.width = Math.round(video.videoWidth * escala);
        lienzo.height = Math.round(video.videoHeight * escala);
        lienzo.getContext("2d").drawImage(video, 0, 0, lienzo.width, lienzo.height);
        lienzo.toBlob(blob => {
            if (!blob) { estadoCamara.textContent = "No se pudo capturar. Intenta de nuevo."; return; }
            captura = blob;
            previa.src = URL.createObjectURL(blob);
            previa.hidden = false;
            video.hidden = true;
            detener();
            botonCapturar.hidden = true;
            botonRepetir.hidden = false;
            botonEnviarFoto.hidden = false;
            estadoCamara.textContent = "¿Se ve bien? Envíala o repítela.";
        }, "image/jpeg", 0.88);
    });
    botonRepetir.addEventListener("click", abrirCamara);
    botonEnviarFoto.addEventListener("click", async () => {
        if (!captura) return;
        botonEnviarFoto.disabled = true;
        estadoCamara.textContent = "Enviando foto…";
        const datos = new FormData();
        datos.set("accion", "foto");
        datos.set("foto_origen", "camara");
        datos.set("contenido", comentario.value.trim());
        datos.set("foto", new File([captura], "foto-del-momento.jpg", { type: "image/jpeg" }));
        try {
            await publicar(datos);
            comentario.value = "";
            cerrarCamara();
            avisar("Foto enviada. ¡Gracias por mantener al refugio al tanto!");
        } catch (error) {
            estadoCamara.textContent = error.message;
        } finally {
            botonEnviarFoto.disabled = false;
        }
    });
    panel.querySelector("[data-cerrar-camara-chat]").addEventListener("click", cerrarCamara);
    for (const boton of document.querySelectorAll("[data-abrir-camara-chat]")) boton.addEventListener("click", abrirCamara);
    addEventListener("pagehide", detener);
    document.addEventListener("visibilitychange", () => { if (document.hidden && flujo) cerrarCamara(); });

    /* ── Arranque ── */
    alFinal();
    refrescar();
    setInterval(refrescar, 6000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) refrescar(); });
})();
