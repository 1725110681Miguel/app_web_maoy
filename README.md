# AdoPetMyao

Aplicación web para la adopción responsable de perros y gatos.

## Actualización de diseño, domicilios y evidencia — 3 de diciembre de 2026

La portada incluye inicio de sesión e ilustración propia. Los cinco módulos usan
`static/css/estilos.css` y una navegación compartida por rol. El refugio entra a
Mis mascotas; el adoptante entra al catálogo con filtros persistentes en la URL.
No se pide domicilio al crear una cuenta de adoptante: se solicita al iniciar
una adopción, mediante un cuestionario de tres pasos con el plan de cuidados y dos fotografías privadas del hogar.

### Activación de la base de datos

Aplicar `sql/20261203_hogares_vacunas.sql` en el SQL Editor del proyecto Supabase
correcto, después de la instalación original de `sql/modulo3.sql`. Esta migración
no se ha ejecutado desde esta revisión. Agrega `mascotas.cuidados`,
`mascotas.fotos_vacunas`, `solicitudes.evaluacion_hogar` y el RPC
`adopet_enviar_v2`, que guarda la solicitud y la evidencia en una misma transacción
utilizando las validaciones y bloqueos del RPC anterior. No borra registros.

Mientras no se aplique, las nuevas publicaciones y solicitudes con evidencia no
podrán guardarse. El sistema informa el fallo; no simula un envío exitoso.
Los registros anteriores siguen siendo legibles aunque no tengan evidencia.

### Google Maps

El equipo eligió utilizar su cuenta existente de Google Maps Platform. En `.env`
agregar estas variables, sin subir las claves a Git:

```dotenv
GOOGLE_MAPS_API_KEY=clave_del_servidor_para_geocoding
GOOGLE_MAPS_EMBED_KEY=clave_del_navegador_para_maps_embed
```

Habilitar Geocoding API para la clave del servidor y restringirla a esa API y a
las IP de salida del servidor cuando corresponda. Habilitar Maps Embed API para
la segunda clave y restringirla a los orígenes del sitio. La segunda clave es
pública por diseño y debe ser distinta de la clave privada del servidor. Ajustar
cuotas y facturación en la cuenta de Google del equipo. Reiniciar la aplicación
tras cambiar `.env`.

La clave Embed es opcional: sin ella aparece un enlace para revisar el punto en
Google Maps; con ella también se muestra el mapa dentro del formulario.
La geocodificación sí necesita `GOOGLE_MAPS_API_KEY`. No se configuraron claves ni
se contrataron servicios automáticamente. La búsqueda es por botón, con límite
de 30 consultas por minuto por proceso y dos segundos entre consultas de sesión.
Para varios procesos, complementar con las cuotas de Google y un límite en el proxy.

El servidor comprueba que la selección provenga de una consulta de esa sesión,
que no tenga más de una hora, que el texto no se haya modificado, que exista
calle y número y que no sea una coincidencia parcial o solo aproximada. Esto es
una coincidencia cartográfica, no una prueba de residencia ni un dictamen de
bienestar animal. Los domicilios sin número o no identificados no se verifican
automáticamente. El refugio debe revisar el caso con la persona.

Se conserva la dirección escrita por la persona, el identificador del lugar y
la fecha de consulta; no se almacena indefinidamente la respuesta completa de
Google ni sus coordenadas en la solicitud. Las opciones temporales se mantienen
en la sesión. La página de privacidad y las condiciones de uso están disponibles
en `/privacidad` y `/terminos`; completar el contacto del responsable antes de
publicar fuera del entorno académico.

Documentación de integración:
- https://developers.google.com/maps/documentation/geocoding/requests-geocoding
- https://developers.google.com/maps/documentation/embed/embedding-map
- https://developers.google.com/maps/documentation/geocoding/policies

### Fotografías y uso en dispositivos

Instalar las dependencias con `python3 -m pip install -r requirements.txt`.
Pillow comprueba el contenido, limita cada foto a 5 MB y 20 megapíxeles, la
recodifica a JPEG y retira metadatos. Las fotos del hogar se guardan en
`datos_privados/hogares`, fuera de `static`, con acceso solo al adoptante de la
solicitud y al refugio propietario. Los comprobantes de vacunas (hasta tres)
se guardan en `static/fotos/vacunas` y aparecen en la ficha de la mascota.
Al editar, nuevas fotos de vacunas reemplazan a las anteriores; no adjuntar
archivos conserva los comprobantes existentes.

Respaldar y persistir esos directorios junto con la base de datos. No están en
Git. En un alojamiento con disco efímero se necesita un volumen persistente o
adaptar el almacenamiento a un servicio privado antes de desplegar. Las
solicitudes cerradas conservan evidencia; no existe todavía una política de
borrado automático de fotos ni de borradores abandonados.

Para cámara y ubicación, usar `http://localhost:8080` en la computadora o un
sitio HTTPS desde el celular. `0.0.0.0` sirve como dirección de escucha, pero no
es la URL recomendada para estas funciones. La cámara usa permiso explícito,
se detiene después de capturar y ofrece adjuntar archivos cuando no está
disponible. Su origen se muestra como declarado: no se afirma que una captura
sea imposible de falsificar. La ubicación del catálogo detecta la ciudad y
requiere pulsar Filtrar; no calcula distancias entre refugios.

### Verificación

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest mvc.modulo4_seguimiento.test_modulo4 mvc.modulo5_administracion.test_modulo5 -v
node --check static/js/experiencia.js
```

Se verificaron 28 pruebas nuevas y 16 de seguimiento/administración. Estas
últimas se actualizaron para apuntar al CSS compartido después de la eliminación
de sus archivos anteriores. También se revisaron ocho pantallas en navegador a
1440 y 390 píxeles, filtros, cambio de rol del registro, selección e invalidación
de dirección, cámara simulada y geolocalización simulada. Los servicios externos
se sustituyeron por respuestas controladas; esto no prueba la cuenta real de
Google ni la migración en Supabase.

Después de configurar y aplicar SQL, comprobar con cuentas de prueba:
1. Crear adoptante sin dirección y refugio con dirección seleccionada en Maps.
2. Publicar mascota con cartilla y comprobar su ficha; editar conservando y
   reemplazando las fotografías.
3. Seleccionar filtros, detectar ciudad, filtrar y comprobar que se conservan.
4. Completar cuestionario, dirección y ambas fotos; confirmar el envío.
5. Revisar la evidencia desde el refugio, aprobar/rechazar y verificar avisos,
   mensajería y cita con los flujos existentes.
6. Intentar abrir una foto privada desde una tercera cuenta y sin sesión: debe
   denegarse. Comprobar también firma manipulada, imagen inválida y permiso de
   cámara/ubicación denegado.
