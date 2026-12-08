# AdoPetMyao
### Geoapify (actualización del 4 de diciembre)

1. Entrar a https://myprojects.geoapify.com y crear una cuenta.
2. Elegir Create project y nombrarlo AdoPetMyao.
3. Abrir API keys y copiar la clave del proyecto.
4. Agregar en el archivo .env: `GEOAPIFY_API_KEY=tu_clave`.
5. Reiniciar la aplicación. No compartir la clave en el chat ni subirla a Git.

Ya no se necesitan claves de Google. La clave se utiliza desde el servidor.
Los mapas se muestran con OpenStreetMap y las direcciones se consultan con
Geoapify. La guía oficial está en https://www.geoapify.com/get-started-with-maps-api/.
La búsqueda se realiza por botón, con un máximo de 30 consultas por minuto por
proceso. Las coincidencias sin calle, número o suficiente precisión no se
aceptan como domicilio verificado. Esto no acredita que la persona viva allí.

En el catálogo solo está el botón Usar mi ubicación. Las mascotas se ordenan
por distancia en línea recta al refugio, cuando su dirección registrada contiene
coordenadas de OpenStreetMap. Las publicaciones de refugios antiguos sin esas
coordenadas aparecen después con distancia no disponible; deben actualizarse
sus domicilios antes de poder calcular su cercanía. No son distancias por carretera.

Para tomar las fotos del hogar, abre la app en localhost en tu computadora o con HTTPS en el celular y permite la cámara. No hay selector de archivos.

## Correcciones y seguimiento de salud — 4 de diciembre

- La conexión a Geoapify verifica los certificados con certifi. Se comprobó una consulta real con respuesta correcta; no se desactiva la seguridad HTTPS. Reiniciar Python para cargar el cambio.
- Las fotos de mascotas nuevas se comparten en el bucket público mascotas-publicas de Supabase. Las dos fotos existentes en esta computadora ya se copiaron allí. El 7 de diciembre se recuperó la foto pendiente del compañero y se verificaron las cuatro fotos actuales en Supabase.
- Los reportes de salud se comparten en seguimientos-privados. Solo el adoptante correspondiente, el refugio dueño y administración pueden consultar sus fotos mediante la aplicación.
- Ejecutar sql/20261204_chat_salud.sql en Supabase para activar el chat posterior a la adopción, los nuevos reportes y el registro de la fecha real de adopción. No se ejecutó automáticamente. Los datos anteriores no se borran.
- El aviso mensual se muestra dentro de la aplicación al navegar: se calcula desde el último reporte o la fecha de adopción. Para adopciones antiguas sin fecha ni reporte, se solicita un primer reporte. No envía correos, mensajes de celular ni notificaciones cuando la aplicación está cerrada.
- El chat se actualiza cada diez segundos mientras su pestaña está visible. Solo participan el adoptante de la solicitud y el refugio propietario; solicitudes rechazadas o canceladas no permiten conversar.
- Se retiraron los controles de maltrato y suspensión desde los reportes. Administración conserva su módulo de cuentas. Los reportes se ordenan del más reciente al más antiguo.
- Se quitaron las tres tarjetas de resumen y el botón duplicado Nueva Publicación de Mis mascotas. Los accesos del menú siguen disponibles, incluido Publicar mascota y el easter egg.


## Publicar los cambios en Render — 7 de diciembre

1. Subir a GitHub los cambios revisados del proyecto, incluidos los archivos Python nuevos y requirements.txt. No subir .env, sesiones ni datos_privados. Render debe estar conectado a esa misma rama.
2. En Render, abrir el servicio y entrar a Environment. Agregar o comprobar GEOAPIFY_API_KEY, SUPABASE_URL, SUPABASE_KEY y SECRET_KEY con los valores del proyecto. SUPABASE_KEY debe ser la clave de servidor, nunca se coloca en HTML. Conservar SECRET_KEY estable. Agregar COOKIE_SEGURA=true para HTTPS.
3. En Settings, usar Build Command: `pip install -r requirements.txt` y Start Command: `python3 app.py 0.0.0.0:$PORT`.
4. Guardar con Save, rebuild, and deploy después de que los cambios estén en GitHub. Si ya están las variables, usar Manual Deploy > Deploy latest commit.
5. Abrir el enlace HTTPS de Render. Permitir ubicación al tocar Usar mi ubicación; permitir cámara al tomar las fotos del hogar. Si se rechazaron antes, cambiar los permisos del sitio desde el navegador y recargar.

Las fotos de mascotas y vacunas se guardan en Supabase (mascotas-publicas y vacunas-publicas). Las fotos del hogar se guardan en hogares-privados y solo se entregan después de comprobar el usuario y la solicitud. Los reportes usan seguimientos-privados. Los cuatro buckets están preparados en el proyecto Supabase local configurado; si Render usa OTRO proyecto Supabase, habrá que preparar sus buckets y migraciones allí también. No cambiar a públicos los buckets privados.

El disco normal de Render se borra en reinicios y publicaciones. Las nuevas fotos ya se guardan fuera de ese disco. Las sesiones actuales sí son locales: después de una publicación puede ser necesario iniciar sesión otra vez. Esta configuración presupone una sola instancia.

Prueba final en Render: publicar una mascota de prueba con foto y vacuna, verla desde otro dispositivo, enviar una solicitud con fotos de cámara y revisar esas fotos desde el refugio. Volver a publicar el servicio y comprobar que siguen visibles. Revisar también que otra cuenta no pueda abrir evidencias de hogares ajenos. El catálogo necesita que los refugios tengan coordenadas registradas para ordenar por cercanía.

La consulta real de Geoapify y las cuatro fotos se verificaron desde esta computadora; aún falta comprobar la URL pública de Render. Configurar .env local no configura automáticamente Render.

Referencias: https://render.com/docs/configure-environment-variables y https://render.com/docs/disks

## Cuestionarios y versión publicada — 7 de diciembre

El sitio https://app-web-maoy.onrender.com todavía mostraba textos de Google Maps en /registro y static/js/experiencia.js durante la revisión. Esta carpeta usa Geoapify. Verificar en Render que el repositorio sea 1725110681Miguel/app_web_maoy, la rama main y que se haya publicado el commit que incluye los cambios locales. Cambiar variables no actualiza archivos que no se hayan subido a GitHub. En Environment usar GEOAPIFY_API_KEY; las variables antiguas GOOGLE_MAPS_API_KEY o GOOGLE_MAPS_EMBED_KEY ya no se utilizan y pueden eliminarse. No copiar una clave de Google bajo el nombre de Geoapify.

Antes de publicar el nuevo cuestionario, ejecutar sql/20261207_respuestas_sinceras.sql en el SQL Editor de Supabase. Este archivo actualiza las funciones existentes de envío: acepta y conserva Sí y No, mantiene la solicitud Pendiente y notifica al refugio. Requiere las migraciones anteriores. No modifica solicitudes históricas ni rechaza automáticamente. No se ejecutó desde este chat.

Luego subir los cambios a GitHub y usar Manual Deploy > Deploy latest commit en Render. Confirmar que el registro diga Geoapify / OpenStreetMap. Probar una solicitud con No en familia y gastos, comprobar la confirmación y abrirla con el refugio para rechazarla indicando el motivo. El consentimiento para compartir fotos sigue siendo obligatorio; el permiso de vivienda admite No para revisión del refugio.

Se validan edades de 0 a 360 meses y horas de 0 a 24, opciones válidas, longitud de respuestas y textos sin contenido básico. No se rechazan las respuestas por expresar una situación negativa real. Estas reglas no certifican la veracidad ni comprenden automáticamente todas las incoherencias: la evaluación corresponde al refugio.

## Catálogo simplificado
Se retiró el botón Usar mi ubicación, las coordenadas y el orden por distancia del catálogo. Se conservan especie, tamaño y edad. La búsqueda de domicilio para registrar refugios continúa disponible; localizar una dirección no sustituye la revisión del administrador.

El catálogo permite buscar por nombre o raza, combinando palabras sin distinguir mayúsculas ni acentos. Conserva la búsqueda y los filtros; la ciudad solo se muestra como información, sin GPS.
