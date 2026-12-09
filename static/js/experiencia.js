"use strict";
const csrf = () => document.querySelector('[name="csrf"], [data-csrf]')?.value || "";
async function consultarMapa(datos) {
    const respuesta = await fetch('/buscar_direccion', {method:'POST', headers:{'Content-Type':'application/x-www-form-urlencoded'}, body:new URLSearchParams({...datos, csrf:csrf()})});
    if (!respuesta.ok) throw new Error('La sesión del formulario caducó o la consulta no está disponible. Recarga la página.');
    const contenido = await respuesta.json();
    if (contenido.error) throw new Error(contenido.error);
    return contenido.resultados || [];
}
for (const zona of document.querySelectorAll('[data-direccion]')) {
    const texto = zona.querySelector('[data-direccion-texto]');
    const token = zona.querySelector('[data-direccion-token]');
    const confirmar = zona.querySelector('[data-confirmar-direccion]');
    const estado = zona.querySelector('[data-direccion-status]');
    const resultados = zona.querySelector('[data-resultados]');
    const mapa = zona.querySelector('[data-mapa]');
    const enlace = zona.querySelector('[data-mapa-enlace]');
    const sinNumero = zona.querySelector('[data-sin-numero]');
    const referencias = zona.querySelector('[data-referencias]');
    const notaReferencias = zona.querySelector('[data-referencias-nota]');
    const pregunta = zona.querySelector('[data-pregunta-ubicacion]');
    const preguntaTexto = zona.querySelector('[data-pregunta-texto]');
    const botonGps = zona.querySelector('[data-ubicacion-actual]');
    let version = 0;
    function mostrarMapa(fila) {
        enlace.href = fila.mapa_url;enlace.hidden = false;
        if(fila.embed_url) {mapa.src=fila.embed_url;mapa.hidden=false;}
        else {mapa.hidden=true;mapa.removeAttribute('src');}
    }
    function actualizarReferencias() {
        const obligatorio = sinNumero.checked;
        referencias.required = obligatorio && !zona.hidden;
        referencias.minLength = obligatorio ? 10 : 0;
        notaReferencias.textContent = obligatorio ? '(obligatorio: cómo encontrar tu casa sin número)' : '(opcional)';
    }
    function limpiar() {
        version++;
        token.value = ''; confirmar.checked = false; mapa.hidden = true; pregunta.hidden = true;
        mapa.removeAttribute('src'); enlace.hidden = true;enlace.removeAttribute('href');resultados.replaceChildren();
        estado.textContent = 'Busca tu dirección o usa tu ubicación actual, como al compartirla por mensaje.';
    }
    texto.addEventListener('input', limpiar);
    // Al marcar o desmarcar S/N se vuelve a evaluar la coincidencia elegida.
    sinNumero.addEventListener('change', () => {actualizarReferencias(); resultados.querySelector('[aria-pressed="true"]')?.click();});
    actualizarReferencias();
    zona.querySelector('[data-buscar-direccion]').addEventListener('click', async (evento) => {
        limpiar();
        if (!zona.querySelector('[data-consentimiento]').checked) {estado.textContent = 'Autoriza la consulta con el proveedor antes de buscar.';return;}
        const actual = version;
        const boton = evento.currentTarget;boton.disabled = true;estado.textContent = 'Buscando coincidencias…';
        try {
            const filas = await consultarMapa({texto:texto.value, consentimiento:'si'});
            if (actual !== version) return;
            estado.textContent = filas.length ? 'Elige la coincidencia con tu calle y número.' : 'No encontramos esa dirección. Revisa calle, número y ciudad, o usa tu ubicación actual.';
            for (const fila of filas) {
                const opcion = document.createElement('button');opcion.type = 'button';opcion.textContent = fila.direccion;
                opcion.addEventListener('click', () => {
                    token.value = fila.token;confirmar.checked = false;
                    if (fila.calle && fila.numero && fila.precisa) estado.textContent = 'Revisa el punto y confirma el domicilio.';
                    else if (sinNumero.checked && fila.nivel_calle) estado.textContent = 'Casa sin número: revisa que el punto esté en tu calle, confirma y escribe las referencias.';
                    else if (fila.nivel_calle && !fila.numero) estado.textContent = 'Este resultado no tiene número. Si tu casa no tiene, marca “Mi casa no tiene número (S/N)”, o usa tu ubicación actual.';
                    else estado.textContent = 'Este resultado es aproximado. Busca una dirección más precisa o usa tu ubicación actual.';
                    mostrarMapa(fila);
                    for (const b of resultados.children) b.setAttribute('aria-pressed', String(b === opcion));
                });
                resultados.append(opcion);
            }
        } catch (error) { if(actual === version) estado.textContent = error.message; }
        finally {boton.disabled = false;}
    });
    botonGps.addEventListener('click', () => {
        limpiar();
        if (!zona.querySelector('[data-consentimiento]').checked) {estado.textContent = 'Autoriza la consulta con el proveedor antes de usar tu ubicación.';return;}
        if (!window.isSecureContext || !navigator.geolocation) {estado.textContent = 'Tu ubicación solo puede leerse en HTTPS o en http://localhost.';return;}
        const actual = version;
        botonGps.disabled = true;estado.textContent = 'Obteniendo tu ubicación… acepta el permiso del navegador.';
        navigator.geolocation.getCurrentPosition(async posicion => {
            try {
                const {latitude, longitude, accuracy} = posicion.coords;
                const filas = await consultarMapa({lat:latitude, lon:longitude, precision:Math.round(accuracy || 0), consentimiento:'si'});
                if (actual !== version) return;
                const fila = filas[0];
                if (!fila) throw new Error('No pudimos identificar una dirección en ese punto. Intenta de nuevo o escríbela.');
                texto.value = fila.direccion;token.value = fila.token;
                mostrarMapa(fila);
                const margen = fila.precision_m ? ` (precisión aproximada: ${fila.precision_m} m)` : '';
                preguntaTexto.textContent = fila.direccion + margen;
                pregunta.hidden = false;
                estado.textContent = fila.precision_m > 150 ? 'La señal es poco precisa. Revisa bien el punto en el mapa; si no es tu casa, busca la dirección.' : 'Revisa el punto en el mapa.';
                pregunta.querySelector('[data-ubicacion-si]').focus();
            } catch(error) {if (actual === version) estado.textContent = error.message;}
            finally {botonGps.disabled = false;}
        }, error => {
            estado.textContent = error.code === 1 ? 'No se autorizó la ubicación. Permite el acceso o escribe tu dirección.' : 'No se pudo obtener tu ubicación. Intenta de nuevo o escribe tu dirección.';
            botonGps.disabled = false;
        }, {enableHighAccuracy:true, timeout:15000, maximumAge:0});
    });
    pregunta.querySelector('[data-ubicacion-si]').addEventListener('click', () => {
        confirmar.checked = true;pregunta.hidden = true;
        estado.textContent = '¡Listo! Ubicación confirmada. Agrega referencias para que el refugio encuentre tu casa fácilmente.';
        referencias.focus();
    });
    pregunta.querySelector('[data-ubicacion-no]').addEventListener('click', () => {
        limpiar();texto.value = '';texto.focus();
        estado.textContent = 'Escribe tu dirección y pulsa “Buscar dirección”.';
    });
    if (zona.hasAttribute('data-solo-refugio')) {
        function cambiarRol() {
            const mostrar = document.querySelector('[name="rol"]:checked')?.value === 'Publicador';
            zona.hidden = !mostrar;
            for(const campo of zona.querySelectorAll('input,button,textarea')) campo.disabled = !mostrar;
            texto.required = mostrar;confirmar.required = mostrar;actualizarReferencias();
            if (!mostrar) limpiar();
        }
        document.querySelectorAll('[name="rol"]').forEach(campo => campo.addEventListener('change', cambiarRol));cambiarRol();
    } else {texto.required = true; confirmar.required = true;}
}
for (const boton of document.querySelectorAll('[data-localizar]')) {
    boton.addEventListener('click', () => {
        const estado = document.querySelector('[data-geo-status]');
        if (!window.isSecureContext || !navigator.geolocation) {estado.textContent = 'Para usar ubicación abre la app con HTTPS o localhost. Activa los permisos de ubicación para ordenar por cercanía.';return;}
        if (!window.confirm('Se consultará tu ubicación con Geoapify para obtener tu ciudad. ¿Continuar?')) return;
        boton.disabled = true;estado.textContent = 'Solicitando ubicación…';
        navigator.geolocation.getCurrentPosition(async posicion => {
            try {
                const filas = await consultarMapa({lat:posicion.coords.latitude,lon:posicion.coords.longitude,consentimiento:'si'});
                const ciudad = filas[0]?.ciudad;
                if (!ciudad) throw new Error('No pudimos identificar tu ciudad. Intenta nuevamente.');
                document.querySelector('[name="ubicacion"]').value = ciudad;
                document.querySelector('[name="lat"]').value = posicion.coords.latitude;
                document.querySelector('[name="lon"]').value = posicion.coords.longitude;
                estado.textContent = `Ciudad detectada: ${ciudad}. Pulsa Filtrar para aplicar.`;
            } catch(error) {estado.textContent = error.message;}
            finally {boton.disabled = false;}
        }, () => {estado.textContent = 'No se pudo obtener la ubicación. Revisa los permisos e intenta de nuevo.';boton.disabled = false;}, {enableHighAccuracy:false,timeout:12000,maximumAge:60000});
    });
}
for (const zona of document.querySelectorAll('[data-captura]')) {
    let flujo = null, vista = null;
    const input = zona.querySelector('[data-foto]'), origen = zona.querySelector('[data-origen]'), video = zona.querySelector('video');
    const capturar = zona.querySelector('[data-tomar-foto]'), cerrar = zona.querySelector('[data-cerrar-camara]'), estado = zona.querySelector('[data-camara-status]');
    function detener() {flujo?.getTracks().forEach(pista => pista.stop());flujo = null; video.srcObject = null;video.hidden = true;capturar.hidden = true;cerrar.hidden = true;}
    function mostrar() {
        if(vista) URL.revokeObjectURL(vista);
        const imagen = zona.querySelector('[data-foto-previa]');
        if(input.files[0]) {vista = URL.createObjectURL(input.files[0]);imagen.src = vista;imagen.hidden = false;}
        else {imagen.hidden = true;imagen.removeAttribute('src');}
    }
    input.addEventListener('change', () => {origen.value='archivo';detener();mostrar();});
    zona.querySelector('[data-abrir-camara]').addEventListener('click', async () => {
        detener();
        try {
            if(!navigator.mediaDevices?.getUserMedia) throw new Error('La cámara solo funciona en HTTPS o en http://localhost. Abre la aplicación desde localhost para tomar la foto.');
            flujo = await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
            video.srcObject = flujo;video.hidden = false;capturar.hidden = false;cerrar.hidden = false;
            estado.textContent = zona.closest('[data-requiere-captura]') ? 'Encuadra a tu mascota y toca “Capturar foto”.' : 'Encuadra el espacio sin mostrar personas ni documentos.';
        } catch(error) {estado.textContent = error.name === 'NotAllowedError' ? 'No se autorizó la cámara. Autoriza el acceso a la cámara para continuar.' : error.message;}
    });
    capturar.addEventListener('click', () => {
        if(!video.videoWidth) {estado.textContent='Espera a que aparezca la imagen de la cámara.';return;}
        const lienzo = document.createElement('canvas');
        const escala = Math.min(1,1600/video.videoWidth);lienzo.width = video.videoWidth*escala;lienzo.height = video.videoHeight*escala;
        lienzo.getContext('2d').drawImage(video,0,0,lienzo.width,lienzo.height);
        lienzo.toBlob(blob => {
            if(!blob) {estado.textContent='No se pudo capturar. Intenta de nuevo.';return;}
            const transferencia = new DataTransfer();transferencia.items.add(new File([blob],'hogar.jpg',{type:'image/jpeg'}));
            input.files = transferencia.files;origen.value='camara';mostrar();detener();estado.textContent='Foto capturada. Puedes repetirla antes de enviar.';
            input.dispatchEvent(new Event('input',{bubbles:true}));
        },'image/jpeg',.88);
    });
    cerrar.addEventListener('click', detener);window.addEventListener('pagehide', detener);
    document.addEventListener('visibilitychange', () => {if(document.hidden) detener();});
}
for(const entrada of document.querySelectorAll('[data-preview]')) {
    let urls = [];
    entrada.addEventListener('change', () => {
        const salida = entrada.closest('form').querySelector('[data-preview-output]');salida.replaceChildren();urls.forEach(URL.revokeObjectURL);urls=[];
        entrada.setCustomValidity(entrada.files.length > 3 ? 'Selecciona como máximo tres fotografías.' : '');
        for(const archivo of [...entrada.files].slice(0,3)) {const img=document.createElement('img');const url=URL.createObjectURL(archivo);urls.push(url);img.src=url;img.alt='Vista previa del comprobante';salida.append(img);}
    });
}
const cuestionario = document.querySelector('[data-cuestionario]');
if(cuestionario) {
    const pasos = [...cuestionario.querySelectorAll('[data-paso]')];
    let pasoActual = 0;
    const controles = document.createElement('div');controles.className='acciones';
    const anterior = document.createElement('button');anterior.type='button';anterior.className='secundario';anterior.textContent='← Anterior';
    const siguiente = document.createElement('button');siguiente.type='button';siguiente.textContent='Continuar →';
    controles.append(anterior,siguiente);cuestionario.append(controles);
    const enviar = cuestionario.querySelector('[data-enviar-cuestionario]');
    function mostrarPaso(indice) {
        pasoActual=indice;pasos.forEach((paso,i)=>paso.hidden=i!==indice);
        anterior.hidden=indice===0;siguiente.hidden=indice===pasos.length-1;enviar.hidden=indice!==pasos.length-1;
    }
    anterior.addEventListener('click',()=>mostrarPaso(pasoActual-1));
    siguiente.addEventListener('click',()=>{
        const invalido=[...pasos[pasoActual].querySelectorAll('input,select,textarea')].find(c=>!c.checkValidity());
        if(invalido){invalido.reportValidity();return;}
        mostrarPaso(pasoActual+1);
        pasos[pasoActual].querySelector('input,select,textarea')?.focus();
    });
    cuestionario.noValidate=true;
    cuestionario.addEventListener('submit',evento=>{
        const falta = [...cuestionario.querySelectorAll('[data-foto]')].find(c=>!c.files.length);
        if(falta){evento.preventDefault();mostrarPaso(2);falta.closest('[data-captura]').querySelector('[data-camara-status]').textContent='Toma esta fotografía antes de enviar.';falta.closest('[data-captura]').querySelector('[data-abrir-camara]').focus();return;}
        const invalido=[...cuestionario.querySelectorAll('input,select,textarea')].find(c=>!c.checkValidity());
        if(invalido){evento.preventDefault();const indice=pasos.indexOf(invalido.closest('[data-paso]'));if(indice>=0)mostrarPaso(indice);invalido.reportValidity();}
    });
    mostrarPaso(0);
    function progreso() {
        const campos = [...cuestionario.querySelectorAll('[required]')].filter(c => !c.disabled);
        const completos = campos.filter(c => c.checkValidity()).length;
        cuestionario.querySelector('[data-progreso]').value = Math.round(completos/campos.length*100);
        cuestionario.querySelector('[data-progreso-texto]').textContent = `${completos} de ${campos.length} campos obligatorios completos`;
    }
    cuestionario.addEventListener('input',progreso);cuestionario.addEventListener('change',progreso);progreso();
}
for (const enlace of document.querySelectorAll('.navegacion a')) {
    if(enlace.getAttribute('href') === window.location.pathname) enlace.setAttribute('aria-current','page');
}
for(const imagen of document.querySelectorAll('.tarjeta img, .detalle-foto')) {
    const alternativa = () => {if(!imagen.dataset.alternativa){imagen.dataset.alternativa='si';imagen.src='/static/imagenes/companeros.svg';imagen.alt='Ilustración de mascota; fotografía no disponible';}};
    imagen.addEventListener('error',alternativa);
    if(imagen.complete && imagen.naturalWidth===0)alternativa();
}

// El chat (mensajes, fotos al momento y actualización automática) vive en chat.js.

// Formularios que exigen una foto tomada en este momento (reporte mensual).
for (const forma of document.querySelectorAll('form[data-requiere-captura]')) {
    forma.addEventListener('submit', evento => {
        const falta = [...forma.querySelectorAll('[data-captura]')].find(zona => zona.querySelector('[data-origen]').value !== 'camara' || !zona.querySelector('[data-foto]').files.length);
        if (!falta) return;
        evento.preventDefault();
        falta.querySelector('[data-camara-status]').textContent = 'Primero toma la foto con la cámara.';
        falta.querySelector('[data-abrir-camara]').focus();
    });
}
