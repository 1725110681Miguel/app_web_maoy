/* AdoPetMyao · animaciones e interacciones visuales (sin dependencias). */
"use strict";
(() => {
    const raiz = document.documentElement;
    const sinMovimiento = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const punteroFino = matchMedia("(hover: hover) and (pointer: fine)").matches;

    /* ── Barra superior con sombra + botón "volver arriba" con anillo de progreso ── */
    const cabecera = document.querySelector("header");
    if (cabecera) {
        const subir = document.createElement("button");
        subir.type = "button";
        subir.className = "subir";
        subir.setAttribute("aria-label", "Volver arriba");
        subir.innerHTML = '<svg viewBox="0 0 56 56" aria-hidden="true"><circle class="anillo-fondo" cx="28" cy="28" r="25"/><circle class="anillo" cx="28" cy="28" r="25" stroke-dasharray="157.1" stroke-dashoffset="157.1"/><g class="cara"><path d="M19 27l1.5-9 6 5h3l6-5 1.5 9z"/><circle cx="28" cy="30" r="8.5"/></g><g fill="#2b8a57"><circle cx="25" cy="29.5" r="1.2"/><circle cx="31" cy="29.5" r="1.2"/><path d="M27 32.5h2l-1 1.2z"/></g></svg>';
        subir.addEventListener("click", () => scrollTo({ top: 0, behavior: sinMovimiento ? "auto" : "smooth" }));
        document.body.append(subir);
        const anillo = subir.querySelector(".anillo");
        let pendiente = false;
        const actualizar = () => {
            pendiente = false;
            const max = document.documentElement.scrollHeight - innerHeight;
            const avance = max > 0 ? Math.min(1, scrollY / max) : 0;
            cabecera.classList.toggle("con-sombra", scrollY > 8);
            subir.classList.toggle("visible", scrollY > 320);
            anillo.style.strokeDashoffset = String(157.1 * (1 - avance));
        };
        addEventListener("scroll", () => { if (!pendiente) { pendiente = true; requestAnimationFrame(actualizar); } }, { passive: true });
        actualizar();
    }

    /* ── Revelado progresivo al hacer scroll ── */
    const entradaPortal = raiz.classList.contains("entrada-portal");
    document.querySelectorAll(".grid-mascotas .tarjeta").forEach((t, i) => t.style.setProperty("--i", Math.min(i, 12)));
    if (!sinMovimiento && "IntersectionObserver" in window) {
        const selector = ".tarjeta, .resumen-panel a, tbody tr, .mensajes li, .detalle-contenedor, .resumen-aviso, .aviso-admin, .vacio";
        const objetivos = [...document.querySelectorAll(selector)]
            .filter(el => !(entradaPortal && el.closest(".grid-mascotas")) && !el.closest("[data-chat]"));
        const observador = new IntersectionObserver(entradas => {
            let orden = 0;
            for (const entrada of entradas) {
                if (!entrada.isIntersecting) continue;
                entrada.target.style.setProperty("--retraso", `${Math.min(orden++ * 70, 420)}ms`);
                entrada.target.classList.add("visible");
                observador.unobserve(entrada.target);
            }
        }, { rootMargin: "0px 0px -6% 0px", threshold: .08 });
        objetivos.forEach(el => { el.classList.add("revelar"); observador.observe(el); });
    }

    /* ── Onda al pulsar botones ── */
    if (!sinMovimiento) {
        document.addEventListener("pointerdown", evento => {
            const boton = evento.target.closest("button, .btn, .boton");
            if (!boton || boton.disabled || boton.classList.contains("ver-password")) return;
            const caja = boton.getBoundingClientRect();
            const onda = document.createElement("span");
            onda.className = Math.random() < .5 ? "onda" : "onda gato";
            onda.style.left = `${evento.clientX - caja.left - 13}px`;
            onda.style.top = `${evento.clientY - caja.top - 13}px`;
            boton.append(onda);
            onda.addEventListener("animationend", () => onda.remove(), { once: true });
        });
    }

    /* ── Inclinación 3D suave de tarjetas ── */
    if (!sinMovimiento && punteroFino) {
        for (const tarjeta of document.querySelectorAll(".tarjeta")) {
            tarjeta.addEventListener("pointermove", evento => {
                const caja = tarjeta.getBoundingClientRect();
                const x = (evento.clientX - caja.left) / caja.width - .5;
                const y = (evento.clientY - caja.top) / caja.height - .5;
                tarjeta.style.setProperty("--ry", `${(x * 6).toFixed(2)}deg`);
                tarjeta.style.setProperty("--rx", `${(-y * 6).toFixed(2)}deg`);
            });
            tarjeta.addEventListener("pointerleave", () => { tarjeta.style.removeProperty("--rx"); tarjeta.style.removeProperty("--ry"); });
        }
    }

    /* ── Imágenes: carga diferida para todo lo que no está en pantalla ── */
    for (const img of document.querySelectorAll("main img:not([loading])")) {
        img.decoding = "async";
        if (img.getBoundingClientRect().top > innerHeight * 1.2) img.loading = "lazy";
    }

    /* ── Medidor de fuerza de contraseña (registro) ── */
    const nueva = document.querySelector("[data-fuerza-password]");
    if (nueva) {
        const barra = document.querySelector("[data-medidor] i");
        const texto = document.querySelector("[data-fuerza-texto]");
        const niveles = [["#e05252", "Muy débil"], ["#e58a3a", "Débil"], ["#e3b631", "Aceptable"], ["#3aa676", "Fuerte"], ["#1f8a63", "Muy fuerte"]];
        nueva.addEventListener("input", () => {
            const v = nueva.value;
            let puntos = 0;
            if (v.length >= 8) puntos++;
            if (v.length >= 12) puntos++;
            if (/[a-zA-ZñÑ]/.test(v) && /\d/.test(v)) puntos++;
            if (/[A-ZÑ]/.test(v) && /[a-zñ]/.test(v)) puntos++;
            if (/[^\w\s]/.test(v)) puntos++;
            const nivel = niveles[Math.max(0, Math.min(4, puntos - 1))];
            barra.style.width = v ? `${Math.max(12, puntos * 20)}%` : "0";
            barra.style.background = nivel[0];
            texto.textContent = v ? `Seguridad: ${nivel[1]}. Usa 8+ caracteres con letras y números.` : "Mínimo 8 caracteres, con letras y números.";
            const valida = v.length >= 8 && /[a-zA-ZñÑ]/.test(v) && /\d/.test(v);
            nueva.setCustomValidity(v && !valida ? "La contraseña debe tener al menos 8 caracteres e incluir letras y números." : "");
        });
    }

    /* ── Inicio de sesión: mostrar contraseña, frases y apertura en dos mitades ── */
    const escena = document.querySelector("[data-escena]");
    if (!escena) return;
    const formulario = escena.querySelector("[data-login]");
    const tarjeta = escena.querySelector("[data-tarjeta]");

    const ver = escena.querySelector("[data-ver-password]");
    const clave = escena.querySelector("[data-password]");
    ver?.addEventListener("click", () => {
        const mostrar = clave.type === "password";
        clave.type = mostrar ? "text" : "password";
        ver.setAttribute("aria-pressed", String(mostrar));
        ver.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
        clave.focus();
    });

    const frases = [...escena.querySelectorAll("[data-frases] p")];
    const puntos = [...escena.querySelectorAll(".indicadores i")];
    if (frases.length > 1 && !sinMovimiento) {
        let actual = 0;
        setInterval(() => {
            frases[actual].classList.remove("activa"); puntos[actual]?.classList.remove("activa");
            actual = (actual + 1) % frases.length;
            frases[actual].classList.add("activa"); puntos[actual]?.classList.add("activa");
        }, 4200);
    }

    // Paralaje suave: el sol y las colinas se mueven un poco con el cursor.
    const arte = escena.querySelector(".panel-arte");
    const sol = escena.querySelector(".sol");
    const colinas = escena.querySelector(".colinas");
    if (arte && sol && colinas && punteroFino && !sinMovimiento) {
        arte.addEventListener("pointermove", evento => {
            const caja = arte.getBoundingClientRect();
            const x = (evento.clientX - caja.left) / caja.width - .5;
            const y = (evento.clientY - caja.top) / caja.height - .5;
            sol.style.translate = `${x * -22}px ${y * -14}px`;
            colinas.style.translate = `${x * 10}px 0`;
        });
    }

    const abrir = () => {
        try { sessionStorage.setItem("adopet-entrada", "1"); } catch (e) { /* sin almacenamiento */ }
        escena.classList.add("abriendo");
        setTimeout(() => location.replace("/"), sinMovimiento ? 0 : 1100);
    };
    // Evita la transición genérica de vista en esta navegación (ya hay animación propia).
    addEventListener("pageswap", evento => { if (escena.classList.contains("abriendo")) evento.viewTransition?.skipTransition(); });

    if (!formulario || !window.fetch) return;
    formulario.addEventListener("submit", async evento => {
        if (!formulario.checkValidity()) return;
        evento.preventDefault();
        const boton = formulario.querySelector("[data-enviar]");
        const avisos = escena.querySelector("[data-avisos]");
        boton.disabled = true;
        boton.classList.add("cargando");
        try {
            const respuesta = await fetch(formulario.action, {
                method: "POST",
                body: new URLSearchParams(new FormData(formulario)),
                credentials: "same-origin",
                redirect: "manual",
                headers: { "Accept": "text/html" },
            });
            // El servidor responde con una redirección (303) solo cuando el acceso es correcto.
            if (respuesta.type === "opaqueredirect" || (respuesta.status >= 300 && respuesta.status < 400)) {
                abrir();
                return;
            }
            const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
            const nuevosAvisos = pagina.querySelector("[data-avisos]");
            const nuevoToken = pagina.querySelector('[data-login] [name="csrf"]');
            avisos.innerHTML = nuevosAvisos ? nuevosAvisos.innerHTML : '<p class="alerta error" role="alert">No se pudo iniciar sesión en este momento. Intenta más tarde.</p>';
            if (nuevoToken) formulario.elements.csrf.value = nuevoToken.value;
            tarjeta.classList.remove("agitar");
            void tarjeta.offsetWidth;
            tarjeta.classList.add("agitar");
            formulario.elements.password.value = "";
            formulario.elements.password.focus();
        } catch (error) {
            avisos.innerHTML = '<p class="alerta error" role="alert">Revisa tu conexión e inténtalo de nuevo.</p>';
        } finally {
            if (!escena.classList.contains("abriendo")) {
                boton.disabled = false;
                boton.classList.remove("cargando");
            }
        }
    });
})();

/* ── Celebración: adopción aprobada (fuegos artificiales + mensaje, una vez por adopción) ── */
(() => {
    const avisos = [...document.querySelectorAll("template[data-celebrar]")];
    if (!avisos.length) return;
    const CLAVE = "adopet-celebradas";
    let vistas = [];
    try { vistas = JSON.parse(localStorage.getItem(CLAVE) || "[]"); } catch { vistas = []; }
    const nueva = avisos.find(aviso => !vistas.includes(aviso.dataset.id));
    if (!nueva) return;
    const guardar = () => {
        vistas.push(nueva.dataset.id);
        try { localStorage.setItem(CLAVE, JSON.stringify(vistas.slice(-50))); } catch { /* modo privado */ }
    };
    const { mascota, foto, chat } = nueva.dataset;
    const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;

    const capa = document.createElement("div");
    capa.className = "celebracion";
    capa.setAttribute("role", "dialog");
    capa.setAttribute("aria-modal", "true");
    capa.setAttribute("aria-labelledby", "celebracion-titulo");
    const lienzo = document.createElement("canvas");
    lienzo.setAttribute("aria-hidden", "true");
    const tarjeta = document.createElement("div");
    tarjeta.className = "celebracion-tarjeta";
    if (foto) {
        const img = document.createElement("img");
        img.src = foto; img.alt = ""; img.width = 120; img.height = 120;
        tarjeta.append(img);
    }
    const rotulo = document.createElement("p");
    rotulo.className = "eyebrow";
    rotulo.textContent = "¡ADOPCIÓN APROBADA!";
    const titulo = document.createElement("h2");
    titulo.id = "celebracion-titulo";
    titulo.textContent = `¡Felicidades! ${mascota} ya es parte de tu familia 🎉`;
    const texto = document.createElement("p");
    texto.textContent = "El refugio aprobó tu solicitud. Conversa con ellos para coordinar la entrega y recuerda enviar una foto cada mes para su seguimiento.";
    const acciones = document.createElement("div");
    acciones.className = "acciones";
    const irChat = document.createElement("a");
    irChat.className = "btn btn-primario";
    irChat.href = chat;
    irChat.textContent = "Conversar con el refugio";
    const misMascotas = document.createElement("a");
    misMascotas.className = "btn btn-contorno";
    misMascotas.href = "/subir_seguimiento";
    misMascotas.textContent = "Ver mis mascotas";
    const cerrar = document.createElement("button");
    cerrar.type = "button";
    cerrar.className = "celebracion-cerrar";
    cerrar.setAttribute("aria-label", "Cerrar");
    cerrar.textContent = "×";
    acciones.append(irChat, misMascotas);
    tarjeta.append(cerrar, rotulo, titulo, texto, acciones);
    capa.append(lienzo, tarjeta);
    document.body.append(capa);
    guardar();
    requestAnimationFrame(() => capa.classList.add("visible"));
    irChat.focus({ preventScroll: true });

    let animando = !quieto;
    const terminar = () => {
        animando = false;
        capa.classList.remove("visible");
        setTimeout(() => capa.remove(), 400);
    };
    cerrar.addEventListener("click", terminar);
    capa.addEventListener("click", evento => { if (evento.target === capa || evento.target === lienzo) terminar(); });
    const conEscape = evento => { if (evento.key === "Escape") { removeEventListener("keydown", conEscape); terminar(); } };
    addEventListener("keydown", conEscape);
    if (quieto) return;

    // Fuegos artificiales en canvas: cohetes que suben y estallan en chispas.
    const ctx = lienzo.getContext("2d");
    const colores = ["#5cc98a", "#a7f3c4", "#ffffff", "#ffd54a", "#34d399", "#ffe58f"];
    let ancho = 0, alto = 0;
    const ajustar = () => {
        const ratio = Math.min(devicePixelRatio || 1, 2);
        ancho = innerWidth; alto = innerHeight;
        lienzo.width = ancho * ratio; lienzo.height = alto * ratio;
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    };
    ajustar();
    addEventListener("resize", ajustar);
    const cohetes = [], chispas = [];
    const azar = (a, b) => a + Math.random() * (b - a);
    function lanzar() {
        cohetes.push({ x: azar(ancho * .15, ancho * .85), y: alto, vy: azar(-13, -9.5), objetivo: azar(alto * .12, alto * .45), color: colores[Math.floor(Math.random() * colores.length)] });
    }
    function estallar(c) {
        const cantidad = 70;
        for (let i = 0; i < cantidad; i++) {
            const angulo = (Math.PI * 2 * i) / cantidad, fuerza = azar(1.5, 5.5);
            chispas.push({ x: c.x, y: c.y, vx: Math.cos(angulo) * fuerza, vy: Math.sin(angulo) * fuerza, vida: 1, color: Math.random() < .25 ? "#ffffff" : c.color });
        }
    }
    let inicio = performance.now(), ultimoLanzamiento = 0;
    function cuadro(ahora) {
        if (!animando && !chispas.length) { ctx.clearRect(0, 0, ancho, alto); return; }
        ctx.globalCompositeOperation = "destination-out";
        ctx.fillStyle = "rgba(0,0,0,.22)";
        ctx.fillRect(0, 0, ancho, alto);
        ctx.globalCompositeOperation = "lighter";
        if (animando && ahora - inicio < 5200 && ahora - ultimoLanzamiento > 380) { lanzar(); if (Math.random() < .5) lanzar(); ultimoLanzamiento = ahora; }
        for (let i = cohetes.length - 1; i >= 0; i--) {
            const c = cohetes[i];
            c.y += c.vy; c.vy *= .985;
            ctx.fillStyle = c.color;
            ctx.beginPath(); ctx.arc(c.x, c.y, 2.4, 0, Math.PI * 2); ctx.fill();
            if (c.y <= c.objetivo || c.vy > -2) { estallar(c); cohetes.splice(i, 1); }
        }
        for (let i = chispas.length - 1; i >= 0; i--) {
            const s = chispas[i];
            s.x += s.vx; s.y += s.vy; s.vy += .06; s.vx *= .985; s.vy *= .985; s.vida -= .014;
            if (s.vida <= 0) { chispas.splice(i, 1); continue; }
            ctx.globalAlpha = s.vida;
            ctx.fillStyle = s.color;
            ctx.beginPath(); ctx.arc(s.x, s.y, 2, 0, Math.PI * 2); ctx.fill();
        }
        ctx.globalAlpha = 1;
        if (ahora - inicio > 5200 && !cohetes.length) animando = false;
        requestAnimationFrame(cuadro);
    }
    requestAnimationFrame(cuadro);
})();
