# 3.1 Especificación de Requerimientos: AdoPetMyao — Aplicación Web Segura para la Adopción Responsable de Mascotas v07.12.2026

---

## 1. Objetivo
Desarrollar una aplicación web bajo el patrón arquitectónico **Modelo-Vista-Controlador (MVC)** para la gestión responsable y segura de adopciones de perros y gatos. El sistema implementa autenticación con roles diferenciados (*Adoptante*, *Publicador/Refugio* y *Administrador*), control de acceso basado en sesiones persistentes validadas contra base de datos, protección contra CSRF y protección criptográfica de parámetros en URLs mediante firmas **HMAC-SHA256** para prevenir ataques de referencia directa insegura a objetos (**IDOR**).

---

## 2. Reglas de Negocio y Seguridad Transversales (RNT)

### RNT01 - Protección de rutas privadas y control de acceso basado en roles
1. Todas las vistas y controladores privados de la aplicación validan obligatoriamente mediante `validar_sesion` que exista una sesión activa en `web.py` cuyo token JWT sea vigente en Supabase Auth y coincida su huella SHA-256 con un registro en la tabla `sesiones_abiertas`.
2. Cada controlador verifica que el usuario tenga estado `'Activo'` y el **rol autorizado** (*Adoptante*, *Publicador* o *Admin*). Cada usuario únicamente consulta y opera sobre los registros asociados a su cuenta.
3. Si la sesión no existe, expiró, la cuenta cambió de estado o el rol no corresponde, el sistema redirige a `/login` o deniega el acceso con HTTP 404 según el endpoint.

### RNT02 - Generación y validación de URLs firmadas (Anti-IDOR mediante HASH)
1. Ningún identificador numérico de entidades sensibles (`id_mascota`, `id_solicitud`, `id_seguimiento`, `id_usuario`) se expone en claro dentro de las URLs.
2. El sistema genera una firma criptográfica en memoria combinando el identificador y `SECRET_KEY` mediante **HMAC-SHA256**, bajo el formato `"identificador:HASH"`.
3. El controlador receptor verifica la firma mediante `hmac.compare_digest` antes de consultar la base de datos. Si el formato o la firma son inválidos, responde inmediatamente con `"Recurso no encontrado o acceso denegado"` (HTTP 404).

### RNT03 - Protección Anti-CSRF, cabeceras de seguridad y límites de carga
1. Todas las peticiones `POST` (formularios web, formularios `multipart/form-data`, cierre de sesión y consultas AJAX de direcciones) validan el token `csrf` almacenado en sesión mediante `hmac.compare_digest`.
2. La aplicación configura cookies de sesión `HttpOnly`, `SameSite=Lax` y `Secure` configurable mediante `COOKIE_SEGURA`, además de las cabeceras `Cache-Control: no-store`, `Referrer-Policy: same-origin` y `X-Content-Type-Options: nosniff`.
3. Toda petición que supere `22 MB` es rechazada antes de procesarse con HTTP `413 Payload Too Large`.

---

## 3. Requerimientos Técnicos y Tecnológicos (RTT)

### RTT01 - Stack Tecnológico y Arquitectura
**Backend:**
1. **Lenguaje de programación:** Python 3.14 (según `runetime.txt`).
2. **Prácticas de implementación:** Tipado estático (`typing`), manejo de excepciones con registro mediante `logging.getLogger(__name__)` y archivo `aplicacion.log`.
3. **Framework web:** Microframework `web.py` (`web.application`, `web.session.DiskStore`, `web.template.render`).
4. **Librerías principales:** `supabase`, `python-dotenv`, `typing-extensions`, `Pillow` y `certifi`.
5. **Arquitectura:** Patrón Modelo-Vista-Controlador (MVC) organizado en cinco módulos y utilidades compartidas (`mvc/compartido/`):
   - **Compartido:** `archivos.py` (`EvidenciaHogar`), `ubicacion.py` (`BuscarDireccion`), `conexion.py`, `fotos_publicas.py`, `interfaz.py`, `seguridad.py`, `sesion.py`, `validaciones.py`.
   - **Módulo 1:** `registro.py`, `login.py`, `cerrar_sesion.py`, `informacion.py`.
   - **Módulo 2:** `index.py`, `detalle_mascota.py`, `mis_mascotas.py`, `publicar_mascota.py`, `actualizar_mascota.py`, `salud.py`, `tungtungsahur.py`, `estilos.py`.
   - **Módulo 3:** `cuestionario_aptitud.py`, `enviar_solicitud.py`, `lista_solicitudes.py`, `detalle_solicitud.py`, `cancelar_solicitud.py`, `evaluar_solicitud.py`, `programar_cita.py`, `mensajeria_solicitud.py`, `estilos.py`.
   - **Módulo 4:** `subir_seguimiento.py`, `auditar_seguimiento.py`, `notificar_seguimiento.py`, `foto_seguimiento.py`, `chat_seguimiento.py`.
   - **Módulo 5:** `moderar_cuentas.py`.

**Frontend:**
1. HTML5 semántico y accesible.
2. CSS3 con la paleta oficial: Blanco Humo (`#F8F9FA`), Azul Marino (`#154C79`), Verde Agua (`#268B86`) y Naranja Coral (`#F4A261`).
3. JavaScript vanilla (`static/js/experiencia.js` y `static/js/easter-egg.js`).

---

### RTT02 - Integración con Supabase y Servicios de Mapas
1. **Supabase (`SUPABASE_URL`, `SUPABASE_KEY`):**
   - **Supabase Authentication:** Creación de cuentas (`auth.admin.create_user`), autenticación (`sign_in_with_password`), validación de tokens (`get_user`) y revocación (`auth.admin.sign_out`).
   - **Supabase Database (PostgreSQL):** Consultas parametrizadas y funciones almacenadas RPC (`adopet_enviar_v2`, `maow_enviar`, `maow_cambiar`, `maow_cita`, `adopet_chat_salud`, `adopet_reporte_salud`, `maow_notificar_inactivos_30d`, `maow_moderar_cuenta`).
   - **Supabase Storage:** Almacenamiento en buckets públicos (`mascotas-publicas`, `vacunas-publicas`) y buckets privados (`hogares-privados`, `seguimientos-privados`).
2. **Geoapify y OpenStreetMap (`GEOAPIFY_API_KEY`):**
   - Búsqueda de direcciones desde el servidor vía HTTPS verificada con `certifi`, con consentimiento explícito del usuario, límite de 30 consultas por minuto por proceso, espera mínima de 2 segundos entre búsquedas por sesión y previsualización en mapa embebido y enlace externo de OpenStreetMap.

---

### RTT03 - Estructura de Datos (Esquema de Base de Datos)
La base de datos en Supabase contiene las siguientes entidades principales:

1. **Tabla `usuarios`:**
   - `id_usuario` (bigint, Primary Key).
   - `auth_id` (uuid, vínculo con Supabase Auth).
   - `nombre_completo` (text, obligatorio).
   - `correo` (text, único, obligatorio).
   - `password` (text, cifrado PBKDF2-SHA256).
   - `telefono` (text, obligatorio).
   - `direccion` (text, domicilio verificado con enlace al mapa para refugios).
   - `rol` (text: `'Adoptante'`, `'Publicador'`, `'Admin'`).
   - `estado_cuenta` (text: `'Activo'`, `'Pendiente'`, `'Suspendido'`).
   - `motivo_suspension` (text, motivo registrado al rechazar o suspender).
   - `fecha_registro` (timestamp).

2. **Tabla `mascotas`:**
   - `id_mascota` (bigint, Primary Key).
   - `id_publicador` (bigint, Foreign Key -> `usuarios.id_usuario`).
   - `nombre`, `especie` (`'Perro'`, `'Gato'`), `raza`, `edad` (integer en meses, 0 a 360), `tamano` (`'Chico'`, `'Mediano'`, `'Grande'`).
   - `personalidad`, `salud`, `vacunas`, `ubicacion`, `foto`.
   - `cuidados` (jsonb: `esterilizacion`, `convivencia`, `necesidades`).
   - `fotos_vacunas` (jsonb: arreglo con hasta 3 nombres de comprobantes).
   - `estado_adopcion` (text: `'Disponible'`, `'En Proceso'`, `'Adoptada'`).
   - `fecha_publicacion` (timestamp) y `fecha_adopcion` (timestamptz, asignada mediante trigger `adopet_fecha_adopcion`).

3. **Tabla `solicitudes`:**
   - `id_solicitud` (bigint, Primary Key).
   - `id_mascota` (bigint, Foreign Key -> `mascotas.id_mascota`).
   - `id_adoptante` (bigint, Foreign Key -> `usuarios.id_usuario`).
   - `tipo_vivienda` (`'Casa propia'`, `'Departamento'`, `'Renta'`), `tiene_patio` (boolean), `familia_de_acuerdo` (boolean), `compromiso_gastos` (boolean), `motivo_adopcion` (text).
   - `evaluacion_hogar` (jsonb: `permiso_vivienda`, `horas_solo`, `plan_cuidados`, `seguridad_hogar`, `otros_animales`, `plan_emergencia`, `ubicacion`, `fotos`, `consentimiento`).
   - `estado_solicitud` (`'Pendiente'`, `'Aprobada'`, `'Rechazada'`, `'Cancelada'`).
   - `motivo_rechazo` (text) y `fecha_solicitud` (timestamp).

4. **Tabla `citas`:**
   - `id_cita` (bigint, Primary Key), `id_solicitud` (Foreign Key -> `solicitudes.id_solicitud`), `fecha_cita` (date), `hora_cita` (time), `lugar` (varchar), `fecha_registro` (timestamp).

5. **Tabla `mensajes`:**
   - `id_mensaje` (bigint, Primary Key), `id_solicitud` (Foreign Key -> `solicitudes.id_solicitud`), `id_remitente` (Foreign Key -> `usuarios.id_usuario`), `contenido` (text), `leido` (boolean), `fecha_envio` (timestamp).

6. **Tabla `notificaciones`:**
   - `id_notificacion` (bigint, Primary Key), `id_usuario` (Foreign Key -> `usuarios.id_usuario`), `id_solicitud` (Foreign Key opcional -> `solicitudes.id_solicitud`), `tipo` (varchar), `mensaje` (text), `leida` (boolean), `fecha_creacion` (timestamp).

7. **Tabla `seguimientos`:**
   - `id_seguimiento` (bigint, Primary Key), `id_mascota` (Foreign Key -> `mascotas.id_mascota`), `id_adoptante` (Foreign Key -> `usuarios.id_usuario`), `foto_evidencia` (text), `comentario` (text), `fecha_reporte` (timestamp), `alerta_maltrato` (boolean), `dictamen_admin` (text), `notas_auditoria` (text).

8. **Tabla `sesiones_abiertas`:**
   - `token` (text, Primary Key): almacena la huella SHA-256 (64 caracteres hexadecimales) del JWT activo.
   - `id_usuario` (bigint, Foreign Key -> `usuarios.id_usuario`).

---

### RTT04 - Gestión de Archivos e Imágenes
1. **Imágenes procesadas con `Pillow` (`mvc/compartido/archivos.py`):**
   - Valida tamaño (1 byte a 5 MB), formato (`JPEG`, `PNG`, `WEBP`) y resolución máxima (20 megapíxeles).
   - Reorienta por EXIF, redimensiona a máximo `2000x2000` píxeles, re-codifica a JPEG (calidad 88) eliminando metadatos y asigna nombre aleatorio (`48` caracteres hexadecimales + `.jpg`).
   - Las fotos de mascotas y vacunas se publican en `mascotas-publicas` y `vacunas-publicas`; las 2 fotos de hogar se almacenan en `hogares-privados` y respaldo local en `datos_privados/hogares/`.
2. **Imágenes de seguimiento (`modulo4_seguimiento/controllers/comun.py`):**
   - Valida extensión (`.jpg`, `.jpeg`, `.png`, `.webp`), tamaño máximo de `5 MB` y firma binaria (*magic bytes*), asigna prefijo con marca de tiempo y las sube al bucket privado `seguimientos-privados` (con limpieza automática si falla el RPC).
3. **Entrega privada:** Las evidencias de hogar (`/evidencia_hogar/<enlace>/<indice>`) y las fotografías de seguimiento (`/foto_seguimiento/<enlace>`) se entregan únicamente a través del servidor tras validar sesión, rol, firma HMAC y pertenencia al caso.

---

### RTT05 - Seguridad de Sesiones y Contraseñas
1. **Firma criptográfica (Anti-IDOR):** Algoritmo HMAC-SHA256 con `SECRET_KEY` para generar y verificar `identificador:HASH`.
2. **Sesiones:** El gestor `web.session` guarda el token JWT, cuyo hash SHA-256 se contrasta contra `sesiones_abiertas` y contra `cliente.auth.get_user(token)` en cada ruta protegida.
3. **Respaldo de contraseña:** Las contraseñas registradas en `usuarios` se almacenan con `pbkdf2_sha256` (390,000 iteraciones y sal aleatoria de 16 bytes) además del registro en Supabase Auth.

---

## 4. Módulo 1: Autenticación, Control de Acceso e Información Legal

### RF01 - Registro de adoptante y solicitud de alta de refugio (`registro`)
- **Descripción:** Permite a un usuario nuevo registrarse como *Adoptante* o solicitar el alta como *Publicador/Refugio*.
- **Flujo principal:**
  1. El usuario completa nombre completo, correo, contraseña (8 a 72 caracteres), teléfono (8 a 15 dígitos) y selecciona el rol.
  2. Si elige *Adoptante*, la cuenta se crea en Supabase Auth y en `usuarios` con estado `'Activo'`.
  3. Si elige *Publicador*, debe buscar su domicilio mediante Geoapify (`/buscar_direccion`), seleccionar una coincidencia precisa con calle y número y confirmar el punto en OpenStreetMap; la cuenta se crea con estado `'Pendiente'`.
  4. Al finalizar, redirige a `/login` con el aviso correspondiente.
- **Flujo alternativo:** Si el correo ya existe, el texto es inválido, el CSRF caducó o falta confirmar un domicilio válido para refugio, permanece en `/registro` mostrando los errores.

### RF02 - Inicio de sesión y redirección por rol (`login`)
- **Descripción:** Autentica usuarios registrados y dirige a cada rol hacia su pantalla principal.
- **Flujo principal:**
  1. El usuario ingresa correo y contraseña en `/login` (también mostrado en `/` cuando no hay sesión).
  2. El controlador valida credenciales en Supabase Auth y consulta `rol`, `estado_cuenta` y `motivo_suspension` en `usuarios`.
  3. Si la cuenta está `'Activo'`, regenera el identificador de sesión, guarda la huella del token en `sesiones_abiertas` e inicia sesión en `web.ctx.session`.
  4. Al entrar a `/`, el *Adoptante* ve el catálogo, el *Publicador* es redirigido a `/mis_mascotas` y el *Admin* a `/moderar_cuentas`.
- **Flujo alternativo:** Si las credenciales fallan muestra `"Credenciales incorrectas, verifique sus datos"`; si está `'Pendiente'` indica que está en revisión; si está `'Suspendido'` bloquea el acceso mostrando el motivo registrado.

### RF03 - Cerrar sesión (`cerrar_sesion`)
- **Descripción:** Finaliza de forma segura la sesión del usuario autenticado.
- **Flujo principal:**
  1. Desde la barra de navegación, el usuario envía el formulario `POST /cerrar_sesion` con token CSRF.
  2. El controlador elimina la huella del token de `sesiones_abiertas`, revoca la sesión en Supabase Auth, destruye la sesión local de `web.py` y redirige a `/login`.

### RF04 - Consultar aviso de privacidad y condiciones de uso (`informacion`)
- **Descripción:** Brinda acceso público a la información sobre uso de datos, mapas, cámara y reglas de la plataforma.
- **Flujo principal:**
  1. Cualquier visitante o usuario autenticado accede a `/privacidad` o `/terminos` desde el pie de página de cualquier módulo.
  2. El controlador renderiza la vista informativa correspondiente con enlace de regreso al inicio.

---

## 5. Módulo 2: Catálogo y Publicaciones de Mascotas

### RF05 - Consultar catálogo de mascotas y buscar con filtros (`index`)
- **Descripción:** Presenta al *Adoptante* autenticado las mascotas disponibles con búsqueda y filtros.
- **Flujo principal:**
  1. El controlador consulta en Supabase las mascotas con `estado_adopcion = 'Disponible'` ordenadas de la más reciente a la más antigua.
  2. Permite buscar por nombre o raza (combinando palabras sin distinguir mayúsculas ni acentos) y filtrar por especie (`Perro`/`Gato`), tamaño (`Chico`/`Mediano`/`Grande`) y edad máxima en meses (`0` a `360`).
  3. Firma cada ficha con `id_mascota:HASH` y renderiza las tarjetas con fotografía, datos básicos y enlace a `/mascota/<enlace>`.
- **Flujo alternativo:** Si los filtros superan la longitud o rango permitido responde HTTP 400; si no hay coincidencias muestra el mensaje de catálogo vacío para esos filtros.

### RF06 - Ver detalle de mascota, cuidados y comprobantes de vacunación (`detalle_mascota`)
- **Descripción:** Muestra la ficha completa de una mascota específica.
- **Flujo principal:**
  1. El controlador recibe `id_mascota:HASH`, verifica la firma HMAC y consulta la mascota y su publicador.
  2. Presenta fotografía principal, datos generales, personalidad, salud, descripción de vacunas, sección *"Un hogar a su medida"* (`esterilizacion`, `convivencia`, `necesidades`) y galería *"Cartilla y vacunas"* (`fotos_vacunas`).
  3. Si la mascota está `'Disponible'`, muestra al *Adoptante* el botón `"Solicitar Adopción"` hacia `/cuestionario_aptitud/<enlace>` (y al visitante sin sesión el enlace a `/login`).
- **Flujo alternativo:** Si la firma es inválida o la mascota no existe responde con HTTP 404.

### RF07 - Consultar publicaciones propias (`mis_mascotas`)
- **Descripción:** Permite al *Publicador* gestionar el listado de sus mascotas registradas.
- **Flujo principal:**
  1. El controlador valida sesión de `Publicador` y consulta en `mascotas` únicamente los registros cuyo `id_publicador` coincide con el usuario en sesión.
  2. Muestra tarjetas con fotografía, nombre, especie, raza, edad, estado de adopción y enlace firmado a `/actualizar_mascota/<enlace>`.

### RF08 - Publicar nueva mascota con cuidados y vacunas (`publicar_mascota`)
- **Descripción:** Permite al *Publicador* registrar una mascota en adopción junto con su información de cuidados y comprobantes de vacunación.
- **Flujo principal:**
  1. El publicador llena nombre, especie, raza, edad en meses (`0` a `360`), tamaño, ubicación, personalidad, salud, vacunas, fotografía principal obligatoria, sección *"Su vida cotidiana"* (`esterilizacion`, `convivencia`, `necesidades`) y hasta 3 fotografías de comprobantes de vacunación.
  2. El controlador valida CSRF, textos, rangos e imágenes, sube las fotos a `mascotas-publicas` y `vacunas-publicas` e inserta la mascota con estado `'Disponible'`.
  3. Redirige a `/mis_mascotas`.
- **Flujo alternativo:** Si falla la validación o el guardado en base de datos, elimina las imágenes subidas en la operación y devuelve el error HTTP 400 correspondiente.

### RF09 - Modificar y actualizar mascota publicada (`actualizar_mascota`)
- **Descripción:** Permite al *Publicador* dueño actualizar los datos, fotografía o comprobantes de su mascota.
- **Flujo principal:**
  1. El controlador verifica `id_mascota:HASH`, comprueba que la mascota pertenezca al publicador en sesión y precarga el formulario con los datos actuales.
  2. Al guardar, valida los campos actualizados, reemplaza la fotografía principal o los comprobantes de vacunación solo si se adjuntaron nuevos archivos (conservando los anteriores en caso contrario) y redirige a `/mis_mascotas`.
- **Flujo alternativo:** Si el enlace es inválido o la mascota pertenece a otro publicador responde con HTTP 404.

### RF10 - Activar contenido interactivo mediante código Konami (`tungtungsahur`)
- **Descripción:** Habilita el *easter egg* de la aplicación desde cualquier pantalla.
- **Flujo principal:**
  1. El script `static/js/easter-egg.js` detecta la secuencia Konami (`↑ ↑ ↓ ↓ ← → ← → B A`) fuera de campos de texto y envía un `POST /tungtungsahur` con la clave esperada.
  2. El controlador valida la clave en tiempo constante (`hmac.compare_digest`) y renderiza la vista especial.
- **Flujo alternativo:** Cualquier petición `GET` o con clave incorrecta responde con HTTP 404.

---

## 6. Módulo 3: Cuestionario, Solicitudes y Comunicación

### RF11 - Contestar cuestionario de aptitud y evaluación del hogar (`cuestionario_aptitud`)
- **Descripción:** Recopila las condiciones reales del hogar del *Adoptante* y dos evidencias fotográficas en vivo antes de confirmar la solicitud.
- **Flujo principal:**
  1. En 3 pasos, el adoptante responde:
     - Paso 1: tipo de vivienda (`Casa propia`, `Departamento`, `Renta`), patio seguro (`Sí`/`No`), acuerdo familiar (`Sí`/`No`), compromiso de gastos (`Sí`/`No`) y motivo opcional. Las respuestas `Sí` y `No` se conservan con sinceridad para revisión del refugio.
     - Paso 2: permiso de vivienda (`Sí`/`No`), horas diarias sin compañía (`0` a `24`), plan de cuidados, seguridad del hogar, convivencia y plan de emergencias.
     - Paso 3: búsqueda y confirmación de domicilio en Geoapify/OpenStreetMap (`/buscar_direccion`), captura en vivo de 2 fotografías con la cámara del dispositivo (`Exterior del hogar` y `Espacio donde vivirá`, guardadas en `hogares-privados`) y consentimiento para compartir evidencias con el refugio.
  2. El controlador guarda el borrador validado en sesión y redirige a `/enviar_solicitud/<enlace>`.
- **Flujo alternativo:** Si faltan fotos de cámara, falta confirmación del domicilio o hay campos inválidos, limpia archivos temporales de ese intento y vuelve a mostrar el formulario conservando las respuestas de texto.

### RF12 - Confirmar y enviar solicitud de adopción (`enviar_solicitud`)
- **Descripción:** Formaliza la solicitud de adopción a partir del cuestionario validado en sesión.
- **Flujo principal:**
  1. El adoptante revisa en `/enviar_solicitud/<enlace>` el resumen completo de sus respuestas, enlace al mapa y conteo de fotografías adjuntas.
  2. Al confirmar, el controlador ejecuta el RPC `adopet_enviar_v2`, que verifica cuenta activa, disponibilidad de la mascota, ausencia de otra solicitud activa del mismo adoptante, inserta la solicitud en estado `'Pendiente'` con `evaluacion_hogar` y genera una notificación para el publicador.
  3. Limpia el borrador de sesión y redirige a `/lista_solicitudes`.
- **Flujo alternativo:** Si no existe borrador válido en sesión redirige al cuestionario; si la mascota dejó de estar disponible o ya existe solicitud activa, devuelve conflicto HTTP 409.

### RF13 - Consultar listado de solicitudes y avisos recientes (`lista_solicitudes`)
- **Descripción:** Permite a *Adoptantes* y *Publicadores* consultar sus solicitudes y notificaciones recientes.
- **Flujo principal:**
  1. El controlador consulta las solicitudes donde el usuario es `id_adoptante` (rol `Adoptante`) o dueño de la mascota (rol `Publicador`), ordenadas de la más reciente a la más antigua.
  2. Muestra tabla con mascota, fecha, estado (`Pendiente`, `Aprobada`, `Rechazada`, `Cancelada`), motivo de rechazo si aplica, acciones disponibles con enlaces firmados `id_solicitud:HASH` y los últimos 10 avisos en `notificaciones`.

### RF14 - Consultar detalle de solicitud y evidencia privada del hogar (`detalle_solicitud` y `evidencia_hogar`)
- **Descripción:** Permite revisar la ficha completa de una solicitud y sus fotografías privadas del hogar.
- **Flujo principal:**
  1. El *Adoptante* o *Publicador* involucrado accede a `/detalle_solicitud/<enlace>`.
  2. El controlador valida la firma HMAC y la pertenencia a la solicitud, mostrando respuestas del cuestionario, evaluación del hogar, enlace a OpenStreetMap y las 2 imágenes cargadas desde `/evidencia_hogar/<enlace>/<indice>` (descargadas de `hogares-privados` previa verificación de sesión y propiedad).

### RF15 - Cancelar solicitud de adopción (`cancelar_solicitud`)
- **Descripción:** Permite al *Adoptante* desistir de una solicitud activa.
- **Flujo principal:**
  1. El adoptante confirma la cancelación en `/cancelar_solicitud/<enlace>` para una solicitud `'Pendiente'` o `'Aprobada'` cuya mascota no esté `'Adoptada'`.
  2. El RPC `maow_cambiar` actualiza el estado a `'Cancelada'`, retorna la mascota a `'Disponible'` si estaba `'En Proceso'` sin otras solicitudes activas y registra una notificación para el publicador.

### RF16 - Evaluar solicitud de adopción (`evaluar_solicitud`)
- **Descripción:** Permite al *Publicador* aprobar o rechazar una solicitud recibida en estado `'Pendiente'`.
- **Flujo principal:**
  1. El publicador abre `/evaluar_solicitud/<enlace>`, donde visualiza todas las respuestas y fotos privadas del hogar; si existen respuestas negativas en acuerdo familiar, gastos o permiso de vivienda, el sistema resalta un aviso de atención.
  2. Elige `"Aprobar"` o `"Rechazar"` (con motivo obligatorio de hasta 1500 caracteres al rechazar).
  3. El RPC `maow_cambiar` actualiza el estado de la solicitud y notifica al adoptante. Aprobar permite coordinar citas sin cerrar automáticamente la adopción.
- **Flujo alternativo:** Si se rechaza sin motivo o la solicitud ya no está `'Pendiente'`, rechaza la operación (HTTP 400 o HTTP 409).

### RF17 - Programar cita o visita presencial (`programar_cita`)
- **Descripción:** Permite al *Publicador* coordinar un encuentro presencial vinculado a una solicitud aprobada.
- **Flujo principal:**
  1. Para una solicitud `'Aprobada'` de una mascota no `'Adoptada'`, el publicador ingresa fecha, hora (centro de México) y lugar de encuentro (1 a 250 caracteres).
  2. El RPC `maow_cita` valida que la fecha y hora sean futuras y que no exista cita duplicada en ese horario, inserta en `citas` y notifica al adoptante en `notificaciones`.

### RF18 - Intercambiar mensajes seguros pre y post-adopción (`mensajeria_solicitud` y `chat_seguimiento`)
- **Descripción:** Permite conversar de forma privada entre *Adoptante* y *Publicador* tanto durante el proceso de solicitud como después de la adopción.
- **Flujo principal:**
  1. Desde `/lista_solicitudes`, `/detalle_solicitud` o desde seguimiento (`/chat_seguimiento/<id_mascota:HASH>`), cualquiera de las dos partes accede a `/mensajeria_solicitud/<id_solicitud:HASH>`.
  2. El RPC `adopet_chat_salud` valida participación en solicitudes `'Pendiente'` o `'Aprobada'` (incluidas adopciones cerradas), marca como leídos los mensajes de la contraparte y devuelve el historial ordenado cronológicamente.
  3. La vista refresca los mensajes automáticamente cada 10 segundos mediante `GET ?formato=json` mientras la pestaña está visible y permite enviar mensajes de 1 a 4000 caracteres.

---

## 7. Módulo 4: Seguimiento Post-Adopción y Bienestar Animal

### RF19 - Consultar adopciones propias y recordatorio mensual (`subir_seguimiento` y barra de navegación)
- **Descripción:** Permite al *Adoptante* supervisar el estado de sus reportes mensuales de mascotas adoptadas.
- **Flujo principal:**
  1. Al entrar a `/subir_seguimiento`, el sistema lista las mascotas con solicitud `'Aprobada'` y `estado_adopcion = 'Adoptada'` del usuario, mostrando fecha de adopción, último reporte y días transcurridos.
  2. Marca si la mascota está al corriente o pendiente de reporte mensual, y ofrece botones para conversar con el refugio (`/chat_seguimiento/<enlace>`) o enviar reporte (`/subir_seguimiento/<enlace>`).
  3. Mientras navegue en la plataforma, la barra de navegación muestra un aviso (`aviso-mensual`) con el número de reportes pendientes.

### RF20 - Subir reporte y evidencia fotográfica mensual de salud (`subir_seguimiento`)
- **Descripción:** Permite al *Adoptante* enviar evidencia fotográfica y explicación periódica del estado de su mascota adoptada.
- **Flujo principal:**
  1. Desde `/subir_seguimiento/<id_mascota:HASH>`, el adoptante adjunta una fotografía actual (`.jpg`, `.jpeg`, `.png` o `.webp`, máx. 5 MB) y describe salud, alimentación y cuidados (10 a 2000 caracteres validados con `texto_claro`).
  2. El controlador verifica firma binaria, sube la fotografía al bucket privado `seguimientos-privados` y ejecuta el RPC `adopet_reporte_salud`, que inserta el registro en `seguimientos` y notifica al publicador responsable.
  3. Enviar el reporte reinicia el plazo mensual de seguimiento.
- **Flujo alternativo:** Si falla la validación o el RPC, elimina la fotografía del almacenamiento local y remoto y devuelve error sin registrar el reporte.

### RF21 - Consultar reportes de salud e historial de seguimiento (`auditar_seguimiento` y `foto_seguimiento`)
- **Descripción:** Permite al *Publicador* y al *Administrador* consultar los reportes de salud enviados por los adoptantes.
- **Flujo principal:**
  1. En `/auditar_seguimiento`, el *Publicador* consulta los reportes de sus mascotas y el *Administrador* los de todas las mascotas, ordenados del más reciente al más antiguo.
  2. Pueden filtrar el historial de una mascota en `/auditar_seguimiento/mascota/<id_mascota:HASH>` y abrir el expediente detallado en `/auditar_seguimiento/<id_seguimiento:HASH>`.
  3. La fotografía de evidencia se sirve de manera privada desde `/foto_seguimiento/<id_seguimiento:HASH>`, y el *Publicador* cuenta con acceso directo a `/chat_seguimiento/<id_mascota:HASH>` para conversar sobre su salud.

### RF22 - Detectar y notificar falta de seguimiento mayor a 30 días (`notificar_seguimiento`)
- **Descripción:** Supervisa adopciones que superaron 30 días naturales sin nuevo reporte y genera advertencias dentro de la aplicación.
- **Flujo principal:**
  1. En `GET /notificar_seguimiento`, el *Administrador* consulta la tabla de adopciones con más de 30 días sin reporte (mascota, adoptante, correo, última actividad y días transcurridos) ordenada por mayor retraso.
  2. Mediante `POST /notificar_seguimiento` (disparo manual) o mediante la ejecución diaria por consola (`python -m mvc.modulo4_seguimiento.controllers.notificar_seguimiento`), el RPC `maow_notificar_inactivos_30d` genera notificaciones dentro de la aplicación en `notificaciones` para los adoptantes atrasados.

---

## 8. Módulo 5: Administración y Moderación del Sistema

### RF23 - Consultar, moderar y dictaminar cuentas de usuarios y refugios (`moderar_cuentas`)
- **Descripción:** Permite al *Administrador* revisar cuentas de usuarios y refugios, aprobar o rechazar altas pendientes y suspender o reactivar cuentas activas.
- **Flujo principal:**
  1. En `GET /moderar_cuentas`, el administrador lista las cuentas filtrables por estado (`Todos`, `Pendiente`, `Activo`, `Suspendido`) con enlaces firmados `id_usuario:HASH`.
  2. En `GET /moderar_cuentas/<id_usuario:HASH>`, revisa el expediente completo (nombre, correo, teléfono, domicilio verificado, rol, estado actual, fecha de registro y motivo previo si existe).
  3. En `POST /moderar_cuentas/<id_usuario:HASH>`, ejecuta una acción según el estado:
     - Cuenta `'Pendiente'`: `"Aprobar"` (pasa a `'Activo'`) o `"Rechazar"` (motivo obligatorio, pasa a `'Suspendido'`).
     - Cuenta `'Activo'`: `"Suspender"` (motivo obligatorio, pasa a `'Suspendido'`).
     - Cuenta `'Suspendido'`: `"Reactivar"` (pasa a `'Activo'`).
  4. El RPC `maow_moderar_cuenta` aplica el cambio, elimina las sesiones en `sesiones_abiertas` cuando la cuenta queda suspendida o rechazada y registra una notificación en `notificaciones` para la cuenta moderada.
- **Flujo alternativo:** Si falta el motivo obligatorio en rechazo/suspensión, el enlace es inválido o se intenta moderar la propia cuenta o cualquier cuenta con rol `'Admin'`, el sistema rechaza la operación.

---

## 9. Asignación de Responsabilidades y Módulos por Integrante

| Integrante | Módulo Asignado | Requerimientos a Cargo | Alcance Principal |
| :--- | :--- | :--- | :--- |
| **Alexander** | **Módulo 1:** Autenticación, Control de Acceso e Información Legal | `RF01`, `RF02`, `RF03`, `RF04` | Registro de adoptantes y refugios con domicilio en mapa, inicio/cierre de sesión, huellas en `sesiones_abiertas`, cookies seguras y vistas de privacidad/términos. |
| **Oscar** | **Módulo 2:** Catálogo y Publicaciones de Mascotas | `RF05`, `RF06`, `RF07`, `RF08`, `RF09`, `RF10` | Catálogo con búsqueda y filtros, ficha de mascota con cuidados y vacunas, listado propio de refugio, alta/edición con Supabase Storage y *easter egg*. |
| **Miguel** | **Módulo 3:** Cuestionario, Solicitudes y Comunicación | `RF11`, `RF12`, `RF13`, `RF14`, `RF15`, `RF16`, `RF17`, `RF18` | Cuestionario de 3 pasos con mapa y 2 fotos de cámara, envío/consulta/detalle/cancelación/evaluación de solicitudes, citas presenciales y chat pre/post-adopción. |
| **Yair** | **Módulo 4:** Seguimiento Post-Adopción<br>**Módulo 5:** Administración y Moderación | `RF19`, `RF20`, `RF21`, `RF22`, `RF23` | Mis adopciones y recordatorio mensual, carga de reportes en almacenamiento privado, consulta de expedientes de salud, detección de retrasos (>30 días) y moderación de cuentas. |
