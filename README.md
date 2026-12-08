# AdoPetMyao

Aplicación web desarrollada en **Python (`web.py`)** y **Supabase** bajo el patrón **Modelo-Vista-Controlador (MVC)** para gestionar la adopción responsable de perros y gatos.

## Módulos del sistema

1. **Autenticación (`mvc/modulo1_autenticacion`):** registro de adoptantes y refugios (con validación de domicilio en Geoapify / OpenStreetMap), inicio y cierre de sesión con `sesiones_abiertas`, y páginas de privacidad y condiciones de uso.
2. **Catálogo y publicaciones (`mvc/modulo2_catalogo`):** búsqueda por nombre o raza y filtros por especie, tamaño y edad máxima; ficha con cuidados y comprobantes de vacunación; gestión de publicaciones del refugio (`Mis mascotas`), alta y edición.
3. **Solicitudes y comunicación (`mvc/modulo3_solicitudes`):** cuestionario de aptitud de 3 pasos con 2 fotografías tomadas con cámara, envío, listado y detalle de solicitudes, cancelación, evaluación por el refugio, programación de citas y chat en tiempo real (pre y post-adopción).
4. **Seguimiento post-adopción (`mvc/modulo4_seguimiento`):** listado de adopciones, recordatorio mensual en barra de navegación, envío de reportes de salud en almacenamiento privado, consulta de historial y detección de retrasos mayores a 30 días.
5. **Administración (`mvc/modulo5_administracion`):** moderación y dictamen de cuentas de usuarios y refugios (`Aprobar`, `Rechazar`, `Suspender` y `Reactivar`).

---

## Requisitos previos

- **Python 3.13+** (ver [requirements.txt](requirements.txt)).
- Cuenta y proyecto en **Supabase** (PostgreSQL, Auth y Storage).
- Clave de API de **Geoapify** para búsqueda de domicilios ([myprojects.geoapify.com](https://myprojects.geoapify.com)).

---

## Instalación y ejecución local

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/1725110681Miguel/app_web_mao.git
   cd app_web_mao
   ```

2. **Crear y activar el entorno virtual:**

   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurar variables de entorno:**
   Crea un archivo `.env` en la raíz tomando como base `.env.example`:
   ```env
   SUPABASE_URL=tu_url_de_supabase
   SUPABASE_KEY=tu_clave_service_role
   SECRET_KEY=clave_secreta_larga_para_hmac
   GEOAPIFY_API_KEY=tu_clave_de_geoapify
   COOKIE_SEGURA=false
   ```
   > `SUPABASE_KEY` debe ser la clave de servidor (`service_role`) y nunca debe exponerse en el cliente ni subirse a Git.

5. **Preparar Supabase (Base de datos y Storage):**
   - En el **SQL Editor** de Supabase, sobre las tablas base del proyecto, ejecuta los scripts de `sql/` en orden:
     1. `sql/modulo3.sql`
     2. `sql/20261203_hogares_vacunas.sql`
     3. `sql/20261204_chat_salud.sql`
     4. `sql/20261207_respuestas_sinceras.sql`
   - En **Supabase Storage**, asegúrate de contar con los cuatro buckets:
     - **Públicos:** `mascotas-publicas`, `vacunas-publicas`
     - **Privados:** `hogares-privados`, `seguimientos-privados`

6. **Iniciar la aplicación:**
   ```bash
   python app.py
   ```
   Por defecto `web.py` inicia en `http://localhost:8080`.
   > Para tomar fotografías desde la cámara en el cuestionario de adopción, abre la aplicación en `localhost` o bajo `HTTPS`.

7. **Ejecutar revisión diaria de seguimientos atrasados (opcional):**
   ```bash
   python -m mvc.modulo4_seguimiento.controllers.notificar_seguimiento
   ```

---

## Despliegue en Render

- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python3 app.py 0.0.0.0:$PORT`
- **Variables de entorno en Render (`Environment`):**
  - `SUPABASE_URL`
  - `SUPABASE_KEY`
  - `SECRET_KEY`
  - `GEOAPIFY_API_KEY`
  - `COOKIE_SEGURA=true`

---

## Estructura del proyecto

```text
app_web_mao/
├── app.py                              # Punto de entrada y registro de rutas
├── .env.example                        # Plantilla de variables de entorno
├── requirements.txt                    # Dependencias de Python
├── mvc/
│   ├── compartido/                     # Seguridad HMAC, sesiones, Storage, mapas y validaciones
│   ├── modulo1_autenticacion/          # Registro, login, cierre de sesión e información legal
│   ├── modulo2_catalogo/               # Catálogo, fichas, publicaciones y edición
│   ├── modulo3_solicitudes/            # Cuestionario, solicitudes, citas y mensajería
│   ├── modulo4_seguimiento/            # Reportes de salud, consultas y avisos >30 días
│   └── modulo5_administracion/         # Moderación de cuentas y refugios
├── sql/                                # Migraciones y funciones RPC de PostgreSQL
├── static/                             # CSS, JavaScript e imágenes estáticas
├── especificacion_requerimientos.md    # Especificación de requerimientos (RF01–RF23)
└── casos_de_uso.puml                   # Diagrama general de casos de uso (PlantUML)
```

---

## Documentación adicional

- Especificación de requerimientos: `especificacion_requerimientos.md`
- Diagrama de casos de uso: `casos_de_uso.puml`