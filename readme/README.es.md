<div align="center">
<pre>
████  █   █  ████  ████  ████  █   █
█     █   █  █     █     █  █  █   █
████  █ █ █  ███   ███   ████   █ █ 
   █  ██ ██  █     █     █       █  
████  █   █  ████  ████  █       █  
</pre>
</div>
<h1 align="center">Sweepy: búsqueda y puntuación de ofertas con varios motores</h1>

<p align="center">
  <strong>Busca de forma más inteligente, mejor, más rápida y más potente.</strong><br>
Recopilación de datos de empleos en múltiples plataformas de manera simultánea, puntuación automática de currículos y generación de informes ordenados por calidad.
</p>

<p align="center">
  <a href="https://github.com/pvega62/sweepy/actions"><img src="https://github.com/pvega62/sweepy/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10 o posterior"></a>
  <a href="../LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="Licencia MIT"></a>
  <a href="https://m8ven.ai/mcp/pvega62-sweepy-07ewva?s=readme"><img src="https://m8ven.ai/badge/mcp/pvega62-sweepy-07ewva?v=a2ea0bac35a4ed6e7512771f55ab2271" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="#quick-start"><strong>Inicio rápido</strong></a> ·
  <a href="#features">Funciones</a> ·
  <a href="#job-engines">Motores de ofertas</a> ·
  <a href="#portfolio-support">Compatibilidad con portafolios</a> ·
  <a href="#documentation">Documentación</a> ·
  <a href="https://github.com/pvega62/sweepy/issues/new">Informar de un problema</a>
</p>

<p align="center">
  <a href="../README.md">English</a> · <strong>Español</strong> · <a href="README.fr.md">Français</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ja.md">日本語</a> · <a href="README.ar.md">العربية</a> · <a href="README.zh.md">简体中文</a>
</p>

---

Sweepy es una herramienta gratuita que busca en portales de empleo y evalúa cada oferta en función de tu currículum. Lee los sitios web de las empresas y los mismos portales, elimina las publicaciones duplicadas o caducadas y luego genera un informe ordenado según la calidad de las ofertas. Puedes desactivar la comprobación de duplicados para una única búsqueda sin tener que modificar tu perfil. El asistente de configuración te permite realizar búsquedas, ajustar tus datos personales y gestionar las funciones adicionales de Sweepy, como el motor de búsqueda y otros componentes de la herramienta.

> Para consultar la versión actual y el historial de lanzamientos, consulte **[CHANGELOG.md](../CHANGELOG.md)**.

## <a name="features"></a>Características

- **Búsqueda en fuentes compatibles.** Los nuevos perfiles se buscan en JobSpy y en los portales de empleo nacionales disponibles para el país de búsqueda. También es posible agregar listas de empleadores específicos o optar por listas seleccionadas para herramientas de gestión de candidatos (ATS), como Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio y Rippling. Las fuentes de datos públicas y otros agregadores opcionales amplían aún más las opciones de búsqueda. El alcance de la búsqueda varía según el país y la fuente utilizada; Sweepy no asegura una cobertura completa del mercado laboral.
- **Se mantiene dentro de la zona especificada.** Se debe indicar una ciudad, un estado, una lista de lugares o un código postal (ZIP) junto con un radio de búsqueda. El sistema Sweepy descartará las ofertas cuya ubicación esté fuera de ese rango y mostrará cuántas ha eliminado. Cada configuración de búsqueda abarca todo el país.
- **Funciona fuera de los Estados Unidos.** Cualquier país incluido en el gazetero GeoNames responde a las consultas correspondientes a los códigos `London, UK`, `Santo Domingo, Dominican Republic`, `Kowloon, Hong Kong` y `Timbuktu, Mali`. El rango de búsqueda se mide en kilómetros; en estos casos, el código postal (ZIP) no tiene significado. Cada consulta se dirige al sitio web de Indeed del país correspondiente. Consulte [Fuera de los Estados Unidos](#outside-the-united-states) para conocer los países atendidos por Indeed, y lea [Consideraciones de configuración regional](https://pvega62.github.io/software/es/docs/sweepy/locale-caveats) para saber qué ajustes deben realizarse en el perfil de un usuario que trabaja en el extranjero.
- **Rellena la lista de títulos para tu campo.** `search.sectors` menciona alguno de los 23 grupos principales de SOC; Sweepy busca los títulos de ese campo y reconoce sus nombres de funciones. El sector 53 envía siete consultas y reconoce 37 funciones; todo el catálogo envía 190 consultas y reconoce 1.005 funciones.
- **Sigue funcionando cuando un portal falla.** Cada motor recibe un tiempo de espera y un cortacircuitos. Un endpoint que falla no puede detener la ejecución ni repetir la misma solicitud cinco veces.
- **Encuentra boards sin que tengas que nombrarlos.** `sweepy --discover-boards` amplía las listas de ATS a partir de fuentes que no requieren edición manual: el hilo de contratación de Hacker News, la propia página de clientes de Ashby, cada empleador que encontró el último barrido y un escaneo de tenants de urlscan.io. Ningún ATS publica un directorio de tenants, así que esto es lo más parecido a uno. Un board que responde 404 o 410 se registra durante siete días y se omite, y un 403, un 429 o un timeout nunca lo retiran.
- **Busca ofertas alojadas en portales mediante una API de búsqueda que tú controlas.** `Sweepy's Toolbox → Set up API search` guarda una clave de Brave, Tavily o SearXNG en el almacén de secretos de tu sistema operativo — nunca en el perfil, nunca en un archivo. Sweepy entonces pide a esos motores ofertas en hosts de portales, marca el ritmo de las consultas según una cadencia que tú eliges y almacena en caché las respuestas durante 24 horas. Sin una clave, la capa no hace nada y no cuesta nada.
- **Te paga en la moneda en la que piensas.** Un barrido canadiense lee CAD de Job Bank y USD de LinkedIn; la tarjeta muestra ambos, y la cifra convertida indica la fecha del tipo de cambio. La conversión nunca cambia la cifra propia de la oferta y nunca descarta una oferta: un precio en otra moneda siempre se conserva.
- **Se agregan más motores según se requiera.** Instale HireHunt, openroles o jobdrop desde el asistente sin salir del terminal. Cada motor que ofrece es gratuito.
- **Evalúa cada oferta laboral en función de tu currículum.** Lee el contenido de tu currículum en formato PDF o Word y determina en qué medida coincide con los requisitos de la oferta.
- **Filtra los enlaces caducados.** Revisa cada URL y elimina las ofertas que ya no están disponibles.
- **Comprueba la existencia de publicaciones duplicadas en varios portales de empleo.** Compara los títulos de los empleos, las empresas y las ubicaciones de manera normalizada, incluso cuando los portales utilizan direcciones URL diferentes. Se pasa el marcador `--no-dedupe` para conservar las listas de cada portal en una sola ejecución del proceso.
- **Omite las ofertas que ya has visto.** Un barrido diario informa sobre puestos de trabajo nuevos, en lugar de la lista del día anterior. Sweepy suprime las ofertas reportadas durante un período de cuatro días. Introduce `--include-seen` para recuperarlas en una única ejecución.
- **Te dirige al currículum adecuado para cada puesto.** Envía cada oferta laboral al archivo de currículum que has preparado específicamente para ese rol y, a continuación, etiqueta la información correspondiente con un icono de color.
- **Haga que su portafolio forme parte de cada decisión.** Señale con “Sweepy” un portafolio en línea o un archivo local en formato PDF, Word, Markdown, texto o HTML. Cada elemento del portafolio se enumera en una tarjeta correspondiente. Cuando solicite más de un tipo de puesto, mantenga un portafolio por cada rama de su currículum (“track” en inglés).
- **Genera un informe útil para su uso.** Crea un archivo PDF con una página por tarjeta, que incluye enlaces clicables, así como archivos CSV y JSON para su propio seguimiento.
- **Convierte el archivo CSV en un sistema de seguimiento de aplicaciones.** El archivo CSV termina con las etiquetas `date_applied`, `status`, `interview_stage`, `offer_amount`, `offer_date`, `follow_up_date`, `contact` y `notes`. Rellén estas etiquetas a través de Excel, Google Sheets o Notion. Sweepy copia tus entradas para futuros procesamientos del mismo perfil. El archivo PDF proporciona una lista ordenada de las ofertas, cada una con un enlace para presentar la solicitud; la hoja de cálculo también almacena información adicional sobre cada oferta y registra tus acciones relacionadas con ellas. Puedes desactivar la visualización de las columnas utilizando la etiqueta `export.tracking: false`.

## <a name="quick-start"></a>Inicio rápido

Se necesita **Python 3.10 o una versión más reciente**. En Python 3.13, algunos paquetes se compilan desde el código fuente; es posible que sea necesario instalar primero las herramientas de compilación de Microsoft C++. Consulte [Cómo instalar Sweepy](https://pvega62.github.io/software/es/docs/sweepy/installation).

```bash
git clone https://github.com/pvega62/sweepy.git
cd sweepy
pip install -e .
sweepy
```

`pip install -e .` instala todas las dependencias esenciales y registra la comando `sweepy` en la carpeta de tus scripts de Python. Vuelve a abrir tu terminal para que esta carpeta sea reconocida por el sistema. Ejecuta `sweepy` para iniciar el asistente de configuración, o añade una opción de comando como `sweepy --run`. También puedes ejecutar el script directamente con `python swee.py`.

### <a name="check-changes-before-pushing"></a>Revisa los cambios antes de enviarlos

Instale las herramientas de prueba una vez.

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

Habilitar el gancho de pre-envío (pre-push hook) para esta transacción de pago.

```bash
git config core.hooksPath .githooks
```

En macOS o Linux, ejecuta también `chmod +x .githooks/pre-push`.

Antes de cada push, el hook:

- Ejecuta Ruff.
- Ejecuta la suite de pruebas completa con cobertura.
- Detiene el push si cualquiera de las dos comprobaciones falla.

El hook usa el primer intérprete que realmente se ejecuta, probando `python`, luego `python3` y después `py -3`. Ese respaldo importa en Windows, donde el alias de Microsoft Store puede ocultar `python` con un stub que sale con el código 9009 antes de que Ruff arranque.

GitHub Actions también comprueba Python 3.10, 3.11 y 3.12 en Ubuntu.

Ese único comando te da los cuatro motores integrados. El asistente ofrece los tres motores opcionales cuando los necesitas, y nunca instalas un segundo archivo de requisitos a mano.

Para incorporar de antemano todos los motores compatibles, añade una opción al mismo comando:

```bash
pip install -e ".[all-engines]"
```

Esto incluye a HireHunt y OpenRoles en la misma solución. `jobdrop` no se incluye porque sus metadatos no pueden ser procesados junto con los de JobSpy; instálelo utilizando `sweepy --install-engines jobdrop --allow-engine-conflicts` si desea acceder a los 33 portales de empleo que ofrece. La sección [Motores de búsqueda de empleos](#job-engines) abarca ambos métodos.

Un radio que se extiende fuera de los Estados Unidos se representa como `data/geo/cities.csv`; el proceso de pago (checkout) incluye esa zona junto con `data/geo/countries.json`. GeoNames enumera ciudades con una población de 15,000 personas o más, lo que abarca la mayoría de los mercados laborales. El archivo que contiene esta información ocupa 3.2 MB en el repositorio. Reconstrúyalo solo cuando se necesite una versión más actualizada.

```bash
python tools/fetch_geo_data.py --all
```

`--all` también se refiere a los archivos ZIP y de información sobre ciudades utilizados en EE. UU.; estos dos tipos de archivos no deben incluirse en el proceso de verificación. En caso de que no existan datos específicos para EE. UU., se recurre a las tablas correspondientes a países y ciudades generales.

Ejecutar `sweepy` abre el launchpad de mosaicos del asistente. Usa las teclas de flecha para moverte entre **Start Sweep**, **Build Profile**, **Load Profile**, **Sweep Settings**, **Sweepy's Toolbox** y **Exit Sweepy**, y luego pulsa Enter. Los subtítulos de los mosaicos indican la acción con palabras sencillas, como en **Run your job search now** u **Open a search you saved**. **Load Profile** te permite elegir un perfil guardado para usarlo en el siguiente barrido. La caja de herramientas contiene edición de perfiles, gestión de motores, registro de depuración, ayuda, registros recientes, conversión de documentos y actualizaciones. **Build Profile** recopila tu nombre, los puestos de trabajo objetivo, la ubicación y la ruta del currículum. El asistente guarda el perfil cuando terminas. Ejecuta `sweepy --setup --profile profiles/your_profile.yaml` para editar un perfil directamente.

Los submenús se abren con **← Atrás**, lo que devuelve al menú desde el que se abrieron. La tecla Esc hace lo mismo; ante una pregunta, Esc vuelve a mostrar la respuesta anterior. Dentro de un submenú, Esc permite ascender un nivel. En el Launchpad, Esc sale del programa. Ctrl+C cierra el programa desde cualquier lugar.

Para descargar el nuevo código cuando se lanza una versión, ejecuta:

```bash
sweepy --update
```

Sweepy verifica tu repositorio Git remoto y realiza un “fast-forward” del proceso de descarga de los cambios (checkout). Reinstala automáticamente el elemento `requirements.txt`, así como cualquier otro motor adicional que hayas instalado previamente. Se niega a modificar un repositorio que contenga cambios no confirmados (uncommitted changes). Para verificar una nueva versión sin realizar ningún cambio, utiliza la opción `sweepy --check-update`.

Luego ejecuta tu primer barrido (sweep).

```bash
sweepy --run
```

`--run` elimina el último perfil que guardaste. Para nombrar un perfil diferente, utiliza `sweepy --profile profiles/your_profile.yaml`.

Desactivar la comprobación de duplicados para una única ejecución sin modificar ninguna configuración del perfil:

```bash
sweepy --run --no-dedupe
sweepy --profile profiles/your_profile.yaml --no-dedupe
```

Por defecto, Sweepy conserva una publicación cuando distintos portales listan el mismo título normalizado, empresa y ubicación. La herramienta `run_sweep` del Model Context Protocol (MCP) acepta `deduplicate=false` para la misma anulación por ejecución.

Sweepy también oculta las ofertas publicadas en barridos anteriores. Revisa esas ofertas nuevamente o comienza desde cero.

```bash
sweepy --run --include-seen      # report earlier postings too
sweepy --run --reset-history     # forget them, then sweep
sweepy --reset-history           # forget the last profile's history and exit
```

Amplía las listas de portales o vuelve a comprobar los que un barrido anterior retiró:

```bash
sweepy --discover-boards                     # names and indexes, no seed file
sweepy --discover-boards --deep              # add the paced Wayback CDX walk
sweepy --discover-boards --platforms lever --limit 40
sweepy --run --recheck-boards                # ignore the seven-day dead registry
```

Un barrido imprime encabezados de etapa y un bloque de cierre de forma predeterminada, y agrupa las fuentes que no devolvieron nada en una sola línea en lugar de una línea por cada una. Pide más o menos:

```bash
sweepy --run --verbose-sources   # one line per source, board, and URL
sweepy --run --quiet             # stage headers and the closing block only
```

Establece `log.console` en un perfil a `verbose` o `quiet` y omite la opción. Elimina una credencial de búsqueda almacenada con `sweepy --forget-search-key`.

Crea o actualiza un perfil sin preguntas cuando automatizas Sweepy:

```bash
sweepy --setup --non-interactive \
  --name "Alex Rivera" \
  --titles "Technical Writer,UX Writer" \
  --location "New York, NY" \
  --resume C:/resumes/alex.pdf \
  --sources jobspy,openroles \
  --openroles-companies figma,stripe,notion \
  --timeout 120 --no-cache
```

Sweepy valida los motores habilitados antes de escribir el archivo. La falta de un campo requerido se detecta rápidamente, junto con la razón del problema. En el asistente interactivo, deje los nombres de las empresas de OpenRoles en blanco para omitir ese motor de búsqueda. Los perfiles no interactivos que habilitan OpenRoles aún requieren el uso de `--openroles-companies`. Las opciones no interactivas correspondientes a OpenRoles incluyen `--sources`, `--jobspy-sites`, `--hirehunt-sources`, `--jobdrop-sites`, `--openroles-companies`, `--timeout`, `--cache-ttl`, `--no-cache`, `--history-days`, `--no-history` y `--job-tracking` / `--no-job-tracking`.

Rellena un archivo de perfil cuando prefieras usar un editor en lugar de las preguntas y las funciones de los herramientas.

```bash
cp profiles/template_custom.yaml profiles/my_search.yaml
# replace the four REQUIRED values, then run the copy
sweepy --profile profiles/my_search.yaml
```

El documento de plantilla describe cada configuración junto con su valor predeterminado. Sweepy imprime tu nombre, tus títulos y tu ubicación antes de que comience el proceso de búsqueda. Hay un error tipográfico en la primera línea del resultado.

Convierte un archivo de currículo o notas a PDF sin abrir el asistente.

```bash
sweepy --convert path/to/resume.docx
```

`--convert` acepta los archivos `.docx`, `.doc`, `.txt`, `.md` y `.pdf`. Guarda el archivo en formato PDF junto al archivo original y imprime la ruta final del archivo PDF.

Un barrido („sweep“) dura de 30 a 90 segundos. Sweepy muestra su progreso mientras se realiza.

1. **Carga tu perfil.**
2. **Descubre vacantes** en todas las plataformas que has activado.
3. 3. **Valida los enlaces** y elimina los que han expirado.
4. 4. **Puntúa cada puesto** frente a tu currículum.
5. **Escribe tu informe.**

## <a name="what-you-get"></a>Lo que obtiene

Cada ejecución guarda archivos con fecha y hora en la carpeta `results/`. Los informes anteriores se mantienen en su lugar. Una ejecución que utiliza MCP agrega el sufijo `mcp` al nombre del archivo, como se muestra en `paralegal_nyc_mcp_2026-10-27-223115.pdf`. La fecha se ajusta según el reloj de la máquina. Establezca `export.timezone` para nombrar los archivos según una zona horaria diferente.

- **Un informe PDF.** Una tarjeta por puesto, ordenadas por puntuación de coincidencia, con salario, beneficios y un enlace para postularte.
- **Un archivo CSV.** Cada campo de la tarjeta, todo el contenido de la oferta laboral y ocho columnas para el seguimiento del proceso de contratación que Sweepy copia en las siguientes operaciones. Ábralo en Excel, Google Sheets o Notion. Establezca el valor de `export.description_chars` en un número positivo si desea archivos más pequeños. El final del contenido omitido incluye una nota que indica el número de caracteres que se han eliminado.
- **Un archivo JSON.** Los mismos datos en un formato que otras herramientas pueden leer.

Abra el [PDF de ejemplo](../docs/sample_report.pdf) o visualice [la página 1 como imagen](../docs/sample_report.png).

## <a name="job-engines"></a>Motores de búsqueda de empleo

Sweepy incluye cuatro motores y puede descargar tres más. El motor `ats` lee directamente los sistemas de seguimiento de candidatos (ATS). Todos los motores funcionan a través del mismo adaptador. Los perfiles se muestran de la misma manera, independientemente del motor que haya encontrado el anuncio de trabajo.

| Motor | Disponibilidad | Qué recopila | Proxies | Agente-Usuario | Descripciones |
|---|---|---|---|---|---|
| `jobspy` | Integrado | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | Sí | Sí | Activar/Desactivar |
| `ats` | Integrado en el sistema | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Recruitee, Personio, Rippling, Built In NYC, Computrabajo | No | No | Siempre |
| `free_api` | Incorporado en el sistema | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | No | No | Siempre |
| `keyed_api` | Función incorporada; clave gratuita | Adzuna, Jooble, USAJobs | No | No | Siempre |
| `hirehunt` | Descargar | LinkedIn, Indeed, Naukri, Internshala, Unstop, y seis portales de empleo (Google Careers, Amazon, Meta, Apple, Netflix, Microsoft) | No | No | Siempre |
| `openroles` | Descargar | Tablas de información sobre invernaderos, palancas, técnicas de optimización o herramientas como Workday; cualquier otra tabla que se desee | No | No | Siempre |
| `jobdrop` | Descargar | 33 portales de empleo, incluyendo Google, Wellfound, Workday, iCIMS, Dice, USAJobs | Sí | Sí | Activar/Desactivar |

Estas filas indican qué información solicita cada “motor” para la recopilación de datos laborales. Las respuestas que se obtienen dependen de la red desde la cual se realiza la búsqueda. LinkedIn muestra los anuncios laborales sin necesidad de contar con una cuenta de usuario. Indeed y Glassdoor incluyen una comprobación realizada por un bot antes de procesar las solicitudes automatizadas; ZipRecruiter responde con “`403`” a todas las búsquedas de empleo. Una búsqueda típica recopila datos de LinkedIn, Google Jobs y los portales de empleo (ATS, por sus siglas en inglés). Los sistemas Sweepy y Antigravity no devuelven ningún resultado si no encuentran información relevante; en cambio, registran cada fuente que no proporciona datos. El archivo PDF muestra los resultados obtenidos, indicando los espacios vacíos entre ellos. Las secciones siguientes explican el costo de cada opción y cómo el camino (“ruta”) “`ats`” cubre esas situaciones.

`jobdrop` indica un conflicto de metadatos con JobSpy: se fija en la opción `curl-cffi<0.8`, mientras que JobSpy requiere la opción `curl_cffi>=0.16.2`. La información fijada es obsoleta. `jobdrop` funciona correctamente con la biblioteca más reciente, que sigue incluyendo todos los perfiles de impersonación que utiliza (`safari17_2_ios`, `chrome120`, `chrome124`).

Una instalación simple con `pip install` de ambos sigue fallando. `--install-engines all` deja fuera `jobdrop`. Añade `--allow-engine-conflicts` para instalarlo de la forma admitida. Sweepy instala `jobdrop` con `--no-deps` y luego resuelve sus otros requisitos, así que `curl_cffi` se queda en la versión de JobSpy y ambos motores funcionan.

```bash
sweepy --install-engines all
sweepy --install-engines openroles
sweepy --install-engines jobdrop --allow-engine-conflicts
```

Después de la instalación, `pip check` sigue mostrando el límite superior obsoleto de `jobdrop`. La advertencia se refiere a los metadatos, no al código en ejecución.

O bien abra el asistente y elija **Sweepy’s Toolbox**, luego **Descargar motores de búsqueda de empleo**. En esa pantalla se enumeran los portales de empleo y el estado de instalación de cada motor. Antes de ejecutar la acción, se solicita su confirmación (`pip`). Si falta algún motor durante la creación de un perfil, el asistente ofrecerá la opción de descargarlo. Sweepy nunca realizará una instalación sin su consentimiento.

### <a name="free-public-feeds"></a>Feeds públicos gratuitos

`free_api` accede a seis puntos de conexión (endpoints) que proporcionan información pública: Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas y Working Nomads. No se requiere ninguna clave de acceso ni cuenta; tampoco se utiliza ningún navegador específico. Se realiza una solicitud por fuente de datos (feed) en cada barrido (sweep). Jobicy utiliza el título de la búsqueda como parámetro de entrada (`tag`). Los otros cinco puntos de conexión publican información reciente de forma fija.

El motor se inicia. Medición realizada el 01-12-2026; se realizó un barrido completo de cada fuente de datos: se leyeron **542 ofertas**, pero ninguna coincidía con ninguno de los catorce títulos de redactor técnico ni de los siete títulos relacionados con almacenes que buscaban estos perfiles. El mismo barrido arrojó **170 coincidencias** para puestos en ingeniería, diseño y marketing, todos con información completa. Active el motor cuando sus títulos se ajusten a estas categorías.

```yaml
sources:
  free_api:
    enabled: true
    providers: [jobicy, remoteok, working_nomads]
```

Dos de los límites provienen de los editores, no de Sweepy. Remotive publica un total de dieciséis empleos y ignora su parámetro `search`; cada búsqueda devuelve los mismos resultados. Arbeitnow muestra los resultados en páginas, utilizando el parámetro `429`, mientras que Sweepy muestra una sola página con 300 empleos.

### <a name="keyed-aggregators"></a>Agregadores de datos clave

`keyed_api` menciona cuatro herramientas que ofrecen una clave gratuita para acceder a información laboral: Adzuna, Jooble, USAJobs y Findwork. Adzuna indexa ofertas de trabajo en diecinueve países, con especificación de rangos salariales. Jooble comparte miles de anuncios de empleadores. USAJobs contiene todas las vacantes federales, que no están disponibles en otras herramientas similares. Findwork indexa puestos de trabajo remoto.

La clave se encuentra en una variable de entorno, nunca en un perfil. Un perfil simplemente da nombre al servicio. El proceso “sweep” lee dicha variable. Se debe configurar una vez para toda la sesión.

```bash
export JOOBLE_API_KEY=your-key          # PowerShell: $env:JOOBLE_API_KEY = "your-key"
sweepy --check-keys
```

| Servicio | Variables de entorno | Clave gratuita |
|---|---|---|
| Adzuna | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com/ |
| Jooble | `JOOBLE_API_KEY` | https://jooble.org/api/about |
| USAJobs | `USAJOBS_API_KEY`, `USAJOBS_EMAIL` | https://developer.usajobs.gov/apirequest/ |
| Findwork | `FINDWORK_API_TOKEN` | https://findwork.dev/developers/ |

USAJobs envía un correo electrónico al usuario, y su punto final de conexión (endpoint) requiere que la dirección solicitada se presente con el marcador `USAJOBS_EMAIL` junto a `USAJOBS_API_KEY`. Si falta o no coincide este par de datos, se responde con el código `401`.

`sweepy --check-keys` imprime una línea por servicio: ya sea `ready (ADZUNA_APP_ID, ADZUNA_APP_KEY)` o la variable que aún se necesita junto con el enlace de registro. Nunca imprime una pareja de clave-valor.

`sweepy --check-keys --live` va un paso más allá: solicita a cada servicio listo que proporcione tres datos reales y muestra los resultados recibidos: `USAJobs: key accepted, 3 rows for 'administrative'`, `USAJobs: key rejected` o `USAJobs: call limit reached (429)`. Un valor que existe en el entorno, pero que no es aceptado por el servicio, se considera un error y se indica durante el proceso como una “brecha de cobertura” (coverage gap).

Den nombre a los servicios en un perfil y coloquen `enabled`:

```yaml
sources:
  keyed_api:
    enabled: true
    providers: [adzuna, usajobs]
```

Un perfil que indica un servicio cuya variable no está configurada se detiene antes de la primera solicitud y muestra el valor de dicha variable, así como la página de registro. Si un dato clave es rechazado por el servicio, o si se alcanza el límite de llamadas diarias, se registra una brecha en la cobertura y el proceso de búsqueda continúa con los demás servicios. El “motor” del sistema comienza sin ninguna clave configurada; en este caso, no envía ninguna solicitud.

### <a name="ats-seed-lists"></a>Listas de semillas para ATS

Nueve herramientas de lectura ofrecen listas de empleadores optativas bajo `data/sources/`: Greenhouse, Ashby, Lever, Workable, SmartRecruiters, Workday, Personio y Rippling. Los nuevos perfiles no incluyen estas listas. Para agregarlas, indique el nombre del portal de empleo directamente o configure `sources.seed_lists.enabled: true`.

Built In NYC utiliza rutas de categorías en lugar de nombres de empleadores. Establezca `sources.builtinnyc.categories` para seleccionar las rutas directamente; una lista vacía se interpreta como `data/sources/builtin_categories.txt` únicamente cuando están activas las listas de inicio.

```yaml
sources:
  seed_lists:
    enabled: true
  greenhouse:
    boards: [] # empty uses the curated list only when seed lists are enabled
```

Los identificadores de los paneles (board IDs) funcionan correctamente incluso cuando las listas de inicio (seed lists) no se utilizan. Un perfil que opta por participar no necesita una clave API para estos lectores.

```text
monzo       # 61 postings, UK, GB
cultureamp  # 7 of 25 postings in Australia, AU
deliveroo   # 197 postings, UK/FR/IE, ALL
```

Una línea termina con el país al que sirve, o con `ALL` cuando el empleador contrata a través de un solo portal en varios países. Un perfil lee las líneas etiquetadas para su propio país más las líneas `ALL`. Un barrido de Sídney no gasta ninguna solicitud en un portal de Berlín. Una línea sin etiqueta se lee como estadounidense para Workday, y se lee como abierta a todos los perfiles para Greenhouse, Ashby, Lever, Workable y SmartRecruiters. Una línea de SmartRecruiters también puede llevar una etiqueta `sect:` que nombra los sectores para los que contrata el empleador, y un perfil que seleccionó sectores lee solo las líneas que los sirven.

Las listas semilla crecen a partir de candidatos recolectados, y cada línea conserva el recuento de ofertas que la validó. `engine_catalog` informa el número de semillas que cada lector mantiene para el país de un perfil.

Ningún ATS publica un directorio de sus inquilinos, así que el slug de un portal tiene que venir de algún sitio. `sweepy --discover-boards` encuentra portales sin preguntar al usuario quién contrata. Recopila nombres de empleadores de tres lugares que no requieren edición manual:

- **La propia página de clientes de Ashby** — Ashby nombra las empresas a las que sirve en el JSON incrustado de la página. Medido el 2026-12-08: 161 nombres, 89 de ellos portales activos.
- **El hilo "Who is hiring" de Hacker News** — cientos de empleadores al mes.
- **El archivo de resultados más reciente** — cada empleador que el último barrido ya encontró anunciando tus puestos.

Un barrido de urlscan.io añade inquilinos que esos nombres nunca mencionan, y `--discover-boards --deep` añade un recorrido pausado del índice de Internet Archive, que nombra inquilinos directamente. Ambos son opcionales porque cada uno cuesta minutos de solicitudes. [Descubrimiento de portales](https://pvega62.github.io/software/es/docs/sweepy/reference/cli-reference) enumera todas las opciones.

Sondea cada ATS y escribe solo los slugs cuyo portal responde con una oferta activa:

```text
sweepy --discover-boards
  * Employer names: 30 from Hacker News, 60 from the Ashby customer page, 20 from the last sweep
  * Probing 110 employers against greenhouse, ashby, lever, workable
  * New boards: ashby +45
```

Ejecútalo siempre que un barrido devuelva pocos resultados. Nunca elimina un portal, y un slug adivinado llega a un archivo semilla solo después de que el endpoint devuelva un recuento de ofertas.

### <a name="workday-boards"></a>Portales de Workday

El motor `ats` lee Workday a través de JSON que carga la página pública de empleo: `POST /wday/cxs/{tenant}/{site}/jobs` enumera veinte ofertas por página, y la ruta de detalle devuelve el cuerpo de la oferta como JSON. Sin clave, sin navegador, sin scraping de páginas. `data/sources/workday_boards.txt` contiene las semillas verificadas, una línea por empleador, cada una escrita solo después de que el portal respondiera con un recuento de ofertas:

```text
nvidia.wd5/NVIDIAExternalCareerSite   # 2000 postings, tech, NVIDIA
```

El indicador `limit` indica que cada tabla (board) cuesta una solicitud por página. El dato `total` proporcionado solo es fiable en la primera página; por eso el desplazamiento entre páginas se detiene cuando la lista está vacía. Establezca `pages` para determinar cuántas solicitudes se intercambian a fin de obtener la cobertura completa de los datos, y `max_details` para especificar cuántos elementos de la lista se muestran en cada página.

```yaml
sources:
  seed_lists:
    enabled: true
  workday:
    boards: [] # empty uses curated boards because seed_lists is enabled
    pages: 3
    max_details: 15
    max_boards: 40   # seed mode reads the biggest boards first, capped here
```

Una lista más larga que `pages` × 20 entradas, que muestra los anuncios más recientes; estos anuncios corresponden a puestos de trabajo que se han abierto esta semana, y no a las funciones que una persona puede desempeñar. Sweepy solicita esta lista para cada título en particular. `searchText` representa la búsqueda realizada por parte del servidor de Workday; cada solicitud accede a cientos de entradas en la lista. Los títulos se comparan en memoria, ya que la búsqueda es de tipo “difuso”. La lista se muestra página por página, según el espacio disponible en la página. Un empleador de pequeño tamaño no genera costos adicionales por solicitar información. `search: false` permite leer los datos únicamente en la pantalla, sin almacenarlos en la memoria. `max_searches` limita el número de títulos que se pueden mostrar por lista.

```yaml
sources:
  workday:
    search: true
    max_searches: 6
```

Si no se especifica `boards`, Sweepy lee el archivo de inicio (“seed file”) únicamente cuando `sources.seed_lists.enabled` es verdadero. Lee primero el portal de empleo más importante y detiene la lista en el ítem `max_boards`.

Cada perfil de empleo indica el país al que se dirige; cuando el empleador contrata a través de varios portales de empleo, se utiliza el marcador `ALL`. Un perfil de Londres incluye tanto anuncios específicos para Reino Unido como aquellos de ámbito mundial. Un perfil de Berlín incluye tanto anuncios para Alemania como los de carácter internacional. Actualmente hay cinco portales de empleo globales activos: Maersk, Salesforce, Cisco, Intel y PPG, todos verificados por publicaciones procedentes de más de un país. Dos portales canadienses, Aviva Canada y BMO, completan la lista. Anteriormente, el marcador `load_workday_boards` indicaba que no había información disponible para perfiles no estadounidenses, lo que significaba que dichas fuentes no contenían datos en otros países.

```text
maersk.wd3/maersk_Careers   # 1208 postings, logistics, Maersk, ALL
aviva.wd1/External   # 132 postings, insurance, Aviva Canada, CA
```

Una gran pantalla muestra dos mil ofertas laborales y las muestra veinte por vez. Al realizar la primera solicitud, el sistema “Sweepy” lee el estado actual de dicha pantalla y filtra los resultados para que solo se muestren las ofertas ubicadas en los estados especificados en el perfil del usuario; es decir, únicamente aquellos empleos a los que puede acceder el usuario, y no los puestos en la sede central de la empresa. La variable `states:` anula esta configuración predeterminada cuando un perfil abarca más de un estado.

```yaml
sources:
  workday:
    states: ["New York", "New Jersey"]
```

Workday no siempre indica la ciudad donde se encuentra el empleo; algunos empleadores simplemente proporcionan el nombre del sitio web, como `NYP/Queens Medical Group`. En estos casos, Sweepy considera que la ubicación es desconocida y deja que la información proporcionada en el perfil (`unknown_location`) decida cuál ciudad corresponde. En lugar de interpretar el nombre del sitio web como el nombre de una ciudad en otro estado y descartar la oferta de trabajo, se utiliza esa información del perfil.

Agrega una tabla con el marcador `python tools/probe_workday.py "Employer Name"` que probe el punto final público (endpoint) y escriba una línea solo cuando dicha tabla responda.

La lista de empleadores es renovable y no se mantiene manualmente. `data/sources/workday_candidates.txt` contiene información sobre 286 empleadores pertenecientes a 18 sectores; de estos, 64 son del sector público (universidades y sistemas de salud pública, que forman parte del gobierno que utiliza Workday), además de 16 bufetes de abogados y 11 agencias de contratación. Las filas de los candidatos pueden incluir el nombre exacto del sitio web de Workday cuando las búsquedas por nombre común no dan resultado. La verificación de cada dato se realiza de forma individual.

```bash
python tools/probe_workday_seeds.py                 # hunt the candidates not yet seeded
python tools/probe_workday_seeds.py --merge         # write the boards that answered
python tools/probe_workday_seeds.py --refresh       # re-count the seeded boards
python tools/probe_workday_seeds.py --refresh --prune --merge   # drop boards that stopped answering
```

Aproximadamente una respuesta correcta de cada diez. Ese es el riesgo de adivinar los datos de los inquilinos; por eso ninguna línea de la información se incluye en el archivo base sin que su cantidad de ofertas esté verificada. `--refresh` lee nuevamente todos los portales de empleo incluidos en el archivo base, ya que la cantidad de ofertas cambia a medida que los empleadores contratan nuevos inquilinos, y los inquilinos que cambian de proveedor de alojamiento dejan de responder a las solicitudes.

### <a name="who-a-posting-is-for"></a>¿Para quién es esta oferta?

`include_remote: true` indica si un puesto de trabajo puede estar ubicado lejos de la oficina, pero no si se encuentra en otro continente. Una publicación que menciona un país distinto al del propio perfil nunca se corresponde con ninguna información relevante, independientemente del lugar de trabajo del usuario; por lo tanto, un perfil de Nueva York deja de recibir los valores `Toronto, Canada (Remote)` y `Remote - EMEA`. El país se determina según el valor establecido en el perfil (`search.country`). como código (`US`, Se puede llegar a `GB` a través de un número (`GB`) o de un nombre (`United Kingdom`). De lo contrario, los nombres de las áreas provienen de los estados; y un estado de EE. UU. significa precisamente eso: un estado de EE. UU. Una publicación que menciona únicamente una ciudad extranjera bien conocida (por ejemplo, `Remote, Hamburg, Berlin, München`) se considera perteneciente al país de esa ciudad, a menos que ese mismo nombre también se refiera a un estado de EE. UU.: en esos casos, `Berlin, CT` y `Toronto, OH` siguen clasificándose como pertenecientes a EE. UU. Un lugar al que el analizador no puede asignar ninguna categoría (es decir, un lugar que no pertenece a ningún país) deja la función de clasificación de los anuncios desactivada; ya que eliminar esos anuncios significaría tener que realizar un trabajo manual para catalogarlos, lo cual sería realmente complicado y costoso.

### <a name="disk-footprint"></a>Huella de disco

Medido en Windows con Python 3.13:

| Instalación | Paquetes en el disco | Notas |
|---|---|---|
| N. Core (`requirements.txt`) | 283 MB | 53 paquetes, incluyendo pandas, pymupdf y el SDK MCP |
| `hirehunt` | +13 MB | Agrega funcionalidades avanzadas y soporte para Markdown-it-py |
| `openroles` | +0,3 MB | Solo la biblioteca estándar de Python |
| `jobdrop` | Tamaño del archivo: 406 MB | Está compuesto principalmente por los siguientes componentes: scipy (134 MB), playwright (113 MB) y selenium (34 MB). |

Una instalación completa de los motores compatibles ocupa aproximadamente **310 MB**. Al agregar `jobdrop`, el tamaño total asciende a unos **716 MB** antes de que se inicie la descarga en el navegador.

Los archivos binarios del navegador se encuentran fuera del entorno de Python y se cargan la primera vez que se utiliza el programa.

- La versión de Chromium desarrollada por Playwright tiene un tamaño de aproximadamente **710 MB** (Chromium más su entorno sin interfaz gráfica).
- Un conjunto completo de herramientas para la creación de contenido web, que incluye Firefox y WebKit, ocupa aproximadamente **1,2 GB** de espacio en el disco.
- Camoufox, que utiliza la ruta `jobdrop` para su funcionamiento oculto, descarga una versión actualizada de Firefox al iniciar por primera vez.

Sweepy ejecuta todos los motores integrados sin necesidad de un navegador. La instalación básica no requiere ningún espacio adicional.

Lista los motores y su estado de instalación en cualquier momento:

```bash
sweepy --list-engines
```

`openroles` lee los portales de empleo que especifiques y requiere los nombres de las empresas. También puede leer datos de Workday así como de otras plataformas nativas, y no necesita ninguna clave para funcionar.

Sweepy incluye un motor (engine) gratuito. Apify ya no está disponible: su única función era leer datos de LinkedIn, algo que JobSpy ya puede hacer sin necesidad de ninguna clave de acceso ni cuenta.

Instalar un “motor” (engine) no implica que esté activado automáticamente. Se debe agregar a un perfil de tres maneras posibles:

1. **Asistente:** Ejecute `sweepy`, elige **Sweepy’s Toolbox**, luego **Gestiona motores de búsqueda de empleo** (Manage job engines), y después **Elige motores y configuraciones** (Choose engines and settings). Los motores instalados aparecerán marcados con la etiqueta `[installed]`. Marca uno de ellos y el asistente te pedirá sus configuraciones.
2. **Edición de perfil:** Cargue el perfil y luego seleccione **Gestionar motores de búsqueda de empleo** en la pantalla de revisión.
3. 3. **Línea de comandos.** Nombra el motor en `--sources` e indica sus configuraciones:

```bash
sweepy --setup --non-interactive --profile profiles/your_profile.yaml \
  --sources jobspy,ats,jobdrop --jobdrop-sites linkedin,indeed,wellfound
```

Cada ruta valida los ajustes del motor antes de escribir el archivo. Un valor faltante (por ejemplo, el nombre de la empresa indicado con `openroles`) provoca un error, en lugar de guardar un perfil defectuoso.

### <a name="choosing-boards"></a>Elección de portales de empleo

El paso de la plataforma del asistente de perfiles enumera todos los portales de empleo (boards) que Sweepy puede buscar, agrupados según el motor que los procesa, además de los portales nacionales correspondientes a la ubicación que acaba de introducir. Los 79 portales en total (incluidos los nacionales del país) aparecen en un mismo lugar, en lugar de solo los 14 originales.

| Grupo | Portales de Empleo | Etiqueta |
|---|---|---|
| `jobspy` (8) | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, Bayt, Naukri, BDJobs | `built in` |
| `ats` (12) | Greenhouse, Ashby, Lever, Workable, Workday, SmartRecruiters, Personio, Recruitee, Rippling, Built-inNYC, Computrabajo, Portales de empleo | `built in` |
| `free_api` (6) | Remotive, RemoteOK, Arbeitnow, Jobicy, Himalayas, Working Nomads | `built in`; y permanecerán desactivados hasta que un perfil especifique sus fuentes de datos (feeds). |
| `keyed_api` (4) | Adzuna, Jooble, USAJobs, Findwork | `built in`; y desactivado hasta que se introduzca la clave correspondiente en el entorno. |
| `hirehunt` (12) | LinkedIn, Indeed, Naukri, Shine, Internshala, Unstop, Google Careers, Amazon, Meta, Apple, Netflix, Microsoft | `needs download` hasta que se instale |
| `openroles` (4) | Greenhouse, Lever, Ashby, Workday | `needs download`; y se necesitan nombres cortos para las empresas. |
| `jobdrop` (33) | Google, Wellfound, Workday, iCIMS, Dice, USAJobs, Handshake, y otros | `needs download`; además, hay conflictos con JobSpy. |

Cada fila muestra el “motor” utilizado y su estado de instalación (`Indeed  [jobspy · built in]` o `Wellfound  [jobdrop · needs download]`). Los portales de empleo nacionales aparecen en su propio grupo (`locale_boards`), según el país correspondiente (por ejemplo, `Reed  [national · GB]` para Londres o `MyCareersFuture  [national · SG]` para Singapur); los nuevos perfiles seleccionan los portales disponibles para el país de búsqueda. Puedes ver la etiqueta correspondiente antes de confirmar tu elección. Si eliges un portal que no está instalado en tu dispositivo, el asistente te mostrará la instrucción necesaria para instalarlo; si ya está instalado, se mostrará `installed`. Al abrir de nuevo un perfil guardado, se verán los portales ya seleccionados. El sistema Sweepy mantiene en el perfil la información del portal no instalado y omite ese portal durante el proceso de instalación hasta que esta se complete.

Dentro de **Sweepy’s Toolbox > Manage Job Engines > Choose Engines and Settings**, al seleccionar `ats` se abre la lista de lectores de sistemas de gestión de candidatos (ATS), las configuraciones para portales nacionales de empleo y la opción de suscribirse a listas de empleadores seleccionados. Los identificadores de estos portales continúan funcionando incluso si se desactiva dicha opción. Al seleccionar `free_api`, se abre la lista de fuentes de información pública.

### <a name="engine-settings"></a>Configuraciones del motor

```yaml
sources:
  enabled: [jobspy, ats, openroles]
  seed_lists:
    enabled: false
  greenhouse:
    discovery: broad
    concurrency: 20
  openroles:
    ats: [greenhouse, lever, ashby, workday]
    companies: [figma, stripe, notion]
  jobspy:
    sites: [linkedin, indeed, google]
    request_delay_seconds: 1
    rate_limit_retries: 1
  jobdrop:
    sites: [linkedin, indeed, google, glassdoor]
    headless: true
    fetch_descriptions: true
    proxies: ["user:pass@host:port"]
cache:
  enabled: true
  ttl_seconds: 3600
history:
  enabled: true
  retention_days: 4
  match: url+role
  path: null
orchestrator:
  timeout_per_source_seconds: 180
  circuit_breaker:
    failure_threshold: 5
    cooldown_seconds: 30
```

Los perfiles antiguos siguen funcionando. Los valores booleanos que se encuentran bajo `sources.jobspy` siguen activando y desactivando los distintos portales de empleo (JobSpy) de forma individual. Cuando un perfil omite la opción `sources.enabled`, Sweepy ejecuta JobSpy y activa los portales nacionales correspondientes al país de búsqueda. Los sistemas de gestión de candidatos (ATS) de los empleadores necesitan identificadores de los portales o la opción explícita `sources.seed_lists.enabled: true` para poder utilizarlos.

- **Por defecto, las descripciones se mantienen.** El sistema evalúa el texto del anuncio en comparación con tu currículum. Desactiva `fetch_descriptions` solo si aceptas coincidencias menos precisas para acelerar el proceso de búsqueda.
- **LinkedIn realiza una segunda consulta entre cada título.** JobSpy envía una solicitud por título, y realizar solicitudes de forma consecutiva sobrepasa el límite establecido por LinkedIn. Un título rechazado no contribuye en modo alguno al proceso de recopilación de datos. El valor por defecto para `sources.jobspy.request_delay_seconds` es 1; un valor de `429` permite un intento de reenvío después de aproximadamente ocho segundos. Establezca `rate_limit_retries: 0` para desactivar los intentos de reenvío, y `rate_limit_backoff_seconds` para modificar el intervalo de espera entre ellos.
- **Greenhouse muestra una lista más amplia de portales de empleo a petición del usuario.** Indique con `sources.greenhouse.boards` los portales que desea consultar. Establezca también con `sources.greenhouse.discovery: broad` que el programa analice la lista completa de 619 portales contenida en `data/sources/greenhouse_slugs_broad.txt`; además, la aplicación Sweepy añadirá cualquier otro portal que ya esté incluido en su perfil. Con `sources.greenhouse.concurrency` se define cuántos portales se leerán a la vez: 20 en modo amplio y 1 en otro caso. El modo amplio genera un gran número de respuestas de tipo “404” por diseño. Sweepy informa el número de errores y los primeros diez resultados de cada búsqueda en una única notificación, en lugar de una notificación por cada portal.
- **Los proxies se activan por motor (engine) de forma opcional.** El asistente los lee de un archivo o los acepta directamente desde el usuario; oculta la contraseña mientras la introduce y nunca muestra su contenido. `hirehunt` no ofrece la opción de proxy, por lo que Sweepy genera una advertencia cuando un perfil configura uno.
- **La caché se activa automáticamente.** Una consulta repetida con los mismos motores y configuraciones devolverá los resultados anteriores durante una hora. Puede limpiarse utilizando `cache.enabled: false` o acortar el período de tiempo con `ttl_seconds`.
- **Los tiempos de espera („timeout“) se detienen en los límites establecidos.** Python no puede detener un hilo que ya esté bloqueado dentro de una llamada a una biblioteca. Sweepy deja de esperar y continúa con su ejecución; cada biblioteca aplica sus propios tiempos de espera (HTTP) de forma independiente.
- **El interruptor automático ignora los motores que fallan.** Tras cinco fallos consecutivos, Sweepy deja de solicitar información de ese motor durante 30 segundos y lo informa en `skipped_sources`.

### <a name="runtime-at-national-scale"></a>Tiempo de ejecución a escala nacional

Los lectores de listas de empleos incurren en un costo de una solicitud por empleador, independientemente de lo que se busque; gracias a esto, ofrecen una visión amplia de las opciones disponibles. Los motores de búsqueda incurren en un costo de una solicitud por cada puesto de trabajo y ubicación, lo que les permite proporcionar información detallada sobre cada uno de ellos.

```yaml
search:
  locations: ["New York, NY", "Newark, NJ", "Elizabeth, NJ"]
  primary_location: "New York, NY"   # optional; defaults to `location`, then the first city
  max_queries: 12
  max_query_pairs: 12                # titles x locations; 0 disables the cap
report:
  max_postings: 300                  # PDF ceiling; 0 = no ceiling
```

- **Una sola área metropolitana va a Indeed, LinkedIn y similares.** `primary_location` la elige, luego `search.location`, luego la primera entrada de `search.locations`, luego el ZIP. El filtro de área sigue cubriendo cada ciudad que nombraste.
- **Un ZIP y un radio anulan una ciudad suelta.** `zip` con `radius_miles` se expande a cada ciudad dentro del círculo, y un `location` junto a él se une a la lista. Un perfil que nombraba `New York, NY` con 25 millas de `11101` antes filtraba solo por la ciudad, lo que descartaba Brooklyn, Queens y Jersey City; ahora conserva 147 de 325 ofertas en lugar de 77.
- **`max_query_pairs` delimita el rango de multiplicación.** El número de ofertas (títulos) por ubicación debe mantenerse dentro del límite establecido. Un perfil que indica una altura de tres metros enviará cuatro ofertas por metro, en lugar de doce por metro.
- **El PDF imprime las tarjetas principales y el CSV conserva cada fila.** `report.max_postings` limita el conjunto del que el PDF toma datos, y `report.max_cards` define cuántas tarjetas imprime. El CSV y JSON llevan cada fila.
- **El caché se limpia automáticamente.** Cada ejecución elimina las filas que superan el límite indicado por `cache.ttl_seconds` y solo mantiene un máximo de 2,000 entradas; por lo tanto, un perfil a nivel nacional no puede hacer que el archivo crezca sin límites.

### <a name="paid-in-the-currency-you-think-in"></a>Pagado en la moneda en la que piensas

La tarjeta muestra la cifra propia de la oferta y, a su lado, la misma cifra en tu moneda:

```yaml
report:
  currency_conversion:
    enabled: true      # default
    target: ""         # blank follows the profile's country; or write "USD", "CAD", "EUR"
```

- **La conversión es solo de presentación.** `min_amount`, `max_amount` y `currency` permanecen exactamente como la oferta los imprimió. La cifra convertida va a `converted_currency`, `converted_min_amount`, `converted_max_amount`, `fx_rate`, `fx_as_of` y `converted_comp`, y la tarjeta la imprime como `≈ 70K - 81K USD @ 2026-12-08`.
- **Nunca descarta una oferta.** `min_salary` sigue comparando solo cifras en la moneda del propio perfil, porque una tasa desactualizada ocultaría empleos reales.
- **Las tasas provienen del feed de referencia del BCE** a través de `api.frankfurter.app`: sin clave, sin cuenta. Las respuestas se almacenan en caché durante un día, y `data/fx/rates.json` es una instantánea confirmada para que una ejecución sin conexión siga generando resultados. Un par sin tasa conserva su cifra original en lugar de mostrar una inventada.

### <a name="searching-board-hosts-with-your-own-api-key"></a>Buscar portales con tu propia clave de API

Algunas ofertas están en un portal que ningún directorio de ATS enumera. Sweepy puede consultar a un motor de búsqueda por ellas:

```yaml
site_search:
  enabled: true        # default; with no stored key the layer does nothing
  provider: brave      # brave, tavily, or searxng
  cadence: weekly      # every_sweep, weekly, or custom
  rotate_days: 7       # used only when cadence is custom
  queries_per_sweep: 0 # 0 means one full pass for the chosen cadence
  cache_hours: 24
```

Ejecuta `Sweepy's Toolbox → Set up API search` para elegir un proveedor, pega la clave en un aviso oculto y deja que Sweepy gaste una consulta en vivo para validarla antes de guardar nada. La clave va al almacén de secretos de tu sistema operativo —DPAPI en Windows, Keychain en macOS, Secret Service en Linux— y no hay respaldo en texto plano. El perfil registra solo el proveedor y la cadencia. `sweepy --forget-search-key` la elimina, y `SWEEPY_BRAVE_KEY`, `SWEEPY_TAVILY_KEY` o `SWEEPY_SEARXNG_URL` en el entorno tienen prioridad sobre el almacén.

Una instancia de SearXNG no necesita clave, así que su URL base es la única credencial y permanece en el perfil como `site_search.base_url`. Sweepy llama al proveedor que el perfil nombre, y un barrido, la herramienta `site_search` de MCP y `engine_catalog` leen la misma respuesta.

El costo es la razón de que exista la cadencia. Brave da $20 de crédito al mes, Tavily 1.000 créditos sin tarjeta, y una instancia de SearXNG que alojas responde gratis. `weekly` rota un portal por barrido, así que un perfil diario paga una fracción de las consultas que cuesta una pasada completa.


### <a name="outside-the-united-states"></a>Fuera de Estados Unidos

Sweepy lee un nombre de lugar de un gacetero incluido de 34.255 ciudades en 244 países, más una tabla de países de 252 entradas con sus subdivisiones, así que un perfil escrito en Londres se comporta como uno escrito en Nueva York:

```yaml
name: "London Sales"
search:
  titles: ["Account Executive", "Sales Manager"]
  location: "London, UK"       # or "London, ENG, GB"
  radius_km: 40                # kilometres; a US profile uses radius_miles
  country: GB                  # optional: derived from the place otherwise
```

- **Un radio funciona sin un ZIP.** `radius_km` alrededor de una ciudad con nombre se expande a todas las ciudades dentro del círculo. `radius_unit` anula el valor predeterminado, que es millas para un perfil de EE. UU. y kilómetros para cualquier otro país. La expansión lee `data/geo/cities.csv`, que ocupa 3.2 MB en el checkout. Ejecuta `python tools/fetch_geo_data.py --all` para actualizarlo.
- **Los nombres ambiguos requieren pruebas, no conjeturas.** Los elementos `Berlin, CT`, `Hamburg, PA` y `Toronto, OH` deben mantenerse en su forma original. Los elementos `Berlin, Germany` y `Toronto, Canada` deben resolverse según la información disponible en otros países. Un nombre que podría pertenecer a dos países y no cuente con ninguna otra información relevante no debe ser incluido en el proceso de búsqueda; en ese caso, el anuncio debe permanecer sin cambios. El espacio en blanco correspondiente al elemento `London, UK` debe utilizarse para indicar que se debe buscar en el sitio web estadounidense. Es posible configurar el redirecionamiento del anuncio mediante el elemento `country: GB`; los cambios realizados se registrarán en el registro.
- **`min_salary` representa la moneda del país del perfil.** Sweepy no incluye tipos de cambio; por lo tanto, una oferta cotizada en otra moneda no se publicará simplemente porque su valor sea inferior al umbral establecido, ya que eso podría ocultar oportunidades reales de empleo.
- **Cada consulta se dirige al sitio web de Indeed del país correspondiente.** `country: GB` solicita información del sitio indeed.co.uk; el sitio estadounidense no se utiliza. Indeed proporciona datos para 71 de los 252 países. Para el resto de los países (incluidas la República Dominicana, Laos, Malí y Rusia), se utilizan fuentes de información públicas como LinkedIn. En estos casos, el informe indica las diferencias existentes en los datos en lugar de mostrar un resultado vacío.
- **El traspaso omite los canales que no existen allí.** Un barrido de Londres enlaza `uk.indeed.com` y descarta ZipRecruiter, GovernmentJobs, Snagajob y Craigslist, porque `www.indeed.com` y `london.craigslist.org` apuntan ambos a Norteamérica. En un país que Indeed no cubre, el bloque de traspaso queda vacío y el informe explica por qué.
- **Una semilla de Workday pertenece a un país, o a todos los países.** Un perfil lee las semillas etiquetadas con su propio país más las globales, y lo indica cuando un país no tiene ninguna en lugar de gastar solicitudes en Ohio. Trece de las 46 semillas verificadas responden fuera de Estados Unidos hoy: Maersk, Salesforce, Cisco, Intel, PPG, Mastercard, ASML, Sony, Blackstone y Bain Capital como portales globales, y Aviva Canada, BMO y CIBC como portales canadienses.
- **Los títulos siguen al idioma.** Un sector lleva títulos locales junto a sus canónicos en inglés: `sales assistant` y `staff nurse` para Reino Unido, `ejecutivo de ventas` y `enfermero` para España y Latinoamérica, además de equivalentes en francés, alemán, portugués e italiano para ventas. Hay nueve locales disponibles: `en-GB`, `en-CA`, `es`, `fr`, `de`, `pt`, `it`, `sv` y `nl`. El país en `location` los selecciona. Un perfil de Londres pide `staff nurse` y un perfil de Santo Domingo pide `ejecutivo de ventas` sin configuración adicional. Un título local cuesta una solicitud, así que tiene su propia asignación: `max_locale_queries` (por defecto 4) limita cuántas se envían, y el resto sigue reconociendo las ofertas. Configura `locale` para anular el país, o escribe `title_aliases` para añadir equivalentes que los sectores pasan por alto. Sweepy también busca esos.
- **Diecisiete sectores hablan inglés británico, y tres hablan canadiense.** Un perfil de almacén de Londres ahora busca `warehouse operative`, `transport manager` y `distribution centre manager`. Un hospital británico busca `healthcare assistant` y `carer`. Una clínica de Toronto busca `registered practical nurse`. El inglés canadiense está en su propio bloque `en-CA` porque comparte la mayoría de los títulos con la lista estadounidense. Un sector sin bloque `en-GB` conserva los canónicos. Un barrido estadounidense envía exactamente las consultas que enviaba antes. El sueco y el neerlandés están en los cuatro sectores que contratan en esos mercados: informática y matemáticas, ventas, apoyo administrativo y de oficina, y transporte.

#### <a name="national-boards"></a>Juntas nacionales

Computrabajo cubre América Latina, ya que ese es el portal que se utiliza en esa región. Algunos otros mercados también publican sitios específicos para cada país; por lo tanto, Sweepy también los maneja. Cada uno de estos sitios está dirigido exactamente a un país concreto, y es el “country gate” el que decide qué portal debe proporcionar la información correspondiente.

```yaml
sources:
  locale_boards:
    enabled: true          # off by default; turning it on reads only your country's board
    sites: ["ba"]          # optional; empty means every board that serves your country
    max_searches: 6        # titles asked of the board per sweep
    max_details: 8         # posting pages read per sweep, across every title
```

| Tablero | País | Acceso | Lo que devuelve |
|---|---|---|---|
| `mcf` MyCareersFuture | Singapur | Abierto, sin clave | El salario es obligatorio por ley. Un rango salarial llega estructurado, con el distrito y la fecha de la oferta |
| `ba` Arbeitsagentur Jobsuche | Alemania | La clave de cliente que envía la propia aplicación web de la agencia | Las vacantes que los empleadores alemanes reportan a la agencia, con el cuerpo de la oferta desde el endpoint de detalle |
| `mjm:ng` MyJobMag | Nigeria | Abierto, sin clave | Veinte tarjetas por página, y cada página de oferta publica un `JobPosting` de schema.org con la ciudad, el estado y la fecha |
| `mjm:ke` MyJobMag | Kenia | Abierto, sin clave | El mismo lector. Las páginas kenianas no publican bloque de schema. La ciudad proviene de la propia línea de información clave de la página |
| `mjm:za` MyJobMag | Sudáfrica | Abierto, sin clave | El mismo lector otra vez, en rands |
| `cj` CareerJunction | Sudáfrica | Abierto, sin clave | Veinticinco tarjetas por página, cada una con el rango en rands, la ciudad y la fecha de publicación |
| `tnj` Tanitjobs | Túnez | Abierto, sin clave | Tarjetas en francés con el empleador y la ciudad |
| `jobtech` Arbetsformedlingen | Suecia | Abierto, sin clave | La API de búsqueda pública de la agencia: ciudad, ocupación, tipo de pago y el cuerpo de la oferta como campos estructurados |
| `reed` Reed | Reino Unido | Abierto, sin clave | Veintisiete tarjetas por página, cada una con el rango salarial, la ciudad y el anunciante |
| `jobbank` Job Bank Canada | Canadá | Abierto, sin clave | El portal federal, veinticinco tarjetas por página con el salario y la ciudad |
| `talentca` Talent.com Canada | Canadá | Abierto, sin clave | Veinte tarjetas por página; el rango salarial aparece en la etiqueta de icono de la propia tarjeta |
| `eluta` Eluta | Canadá | Abierto, sin clave | Veinte tarjetas por página, cada una con el empleador, la ciudad y el rango salarial. El portal muestra una tarifa por hora con `/hr` y una cifra anual sin sufijo, así que el lector interpreta la magnitud como la unidad |
| `alberta` Alberta Job Postings | Alberta | Abierto, sin clave | El portal del gobierno provincial, cincuenta filas por página. Solo Alberta: un perfil de Toronto no lo lee. El portal no muestra empleador porque la provincia es el empleador |
| `bandana` Bandana | Estados Unidos | Abierto, sin clave | Un índice local primero. Su búsqueda necesita un centro de ciudad y un cuadro delimitador, y sus filas no traen título, así que el lector lee hasta doce páginas de oferta por consulta. Una ciudad que no puede ubicar no devuelve nada en lugar de resultados de Estados Unidos de cualquier lugar |
| `elempleo` Elempleo | Colombia | Abierto, sin clave | Veinte tarjetas por página con el empleador y una fecha de publicación relativa |
| `empregos` Empregos.com.br | Brasil | Abierto, sin clave | Veinte tarjetas por página con el empleador en cada una |
| `bayt` Bayt | Emiratos Árabes Unidos | Abierto, sin clave | Treinta tarjetas por página, cada una con la ciudad, el país y el rango salarial |
| `jbm:gh` Jobberman | Ghana | Abierto, sin clave | Veinte tarjetas por página; la fila de insignias trae la ciudad, el tipo de empleo y el salario |
| `jbm:ng` Jobberman | Nigeria | Abierto, sin clave | El mismo lector en el host nigeriano, en nairas |
| `jwk` Jobweb Kenya | Kenia | Abierto, sin clave | Veinticuatro tarjetas por página con la ciudad y la fecha |
| `jobswa` Jobs WA | Australia Occidental | Abierto, sin clave | El portal del gobierno estatal, y solo para WA. Dos solicitudes: la página incluye cinco campos ocultos y los resultados llegan como un Turbo Stream |
| `ethical` Ethical Jobs | Australia | Abierto, sin clave | Treinta tarjetas por página, cada una con la región, el suburbio y el empleador. El portal nacional sin ánimo de lucro, y el único portal legible que cubre Sídney y Melbourne |
| `qldjob` SmartJobs Queensland | Queensland | Abierto, sin clave | El portal del gobierno estatal, consultado mediante `in_position`. Solo puestos del sector público: una oferta de ventas en todo el estado |
| `nzgovt` NZ Government Jobs | Nueva Zelanda | Abierto, sin clave | La tabla del sector público, con el empleador, la ciudad, la fecha de publicación, la fecha de cierre y la banda salarial en NZD cuando la oferta la muestra. `robots.txt` permite la ruta de búsqueda |

África necesitaba su propia línea en esa tabla porque el continente tiene cuatro sitios de Indeed para cincuenta y ocho países. Medido el 2026-12-01, un barrido de Lagos encontró 28 ofertas en Lagos donde el portal del país no había devuelto nada, y un barrido de Nairobi encontró 13 en Nairobi donde el país no tenía ningún portal. Ambos CSV llevaban `MyJobMag` en cada fila.

Veinticuatro portales cubren seis continentes. Veintitrés de ellos respondieron con ofertas el 2026-12-01 y el 2026-12-02; `eluta`, `alberta` y `bandana` respondieron el 2026-12-08:

| Continente | Portales |
|---|---|
| América del Norte | `jobbank`, `talentca`, `eluta`, `alberta`, `bandana` |
| América del Sur | `elempleo`, `empregos`, más los dieciocho países de Computrabajo |
| Europa | `ba`, `jobtech`, `reed` |
| Asia | `mcf`, `bayt` |
| África | `mjm`, `cj`, `tnj`, `jbm:gh`, `jbm:ng`, `jwk` |
| Oceanía | `jobswa`, `ethical`, `qldjob`, `nzgovt` |

Un “board” responde utilizando su propio lenguaje; Sweepy se adapta cuando el índice utilizado por ese “board” es inusual. El “Jobs WA” procesa las solicitudes una palabra a la vez: el 2026-12-01, `sales associate` devolvió cinco resultados, sin guardar ninguno de ellos; en cambio, `sales` devolvió doce resultados y conservó dos. Ahora ese “board” indica que debe procesar el índice `head_word: true`. El sistema “Sweep” le pide al “board” que identifique la palabra que precede cada título y agrupe los resultados duplicados en una sola solicitud. Además, el sistema asigna nombres propios a los diferentes roles (`retail`, `shop`, `store`, `customer service`); por lo tanto, el resultado `Shop Supervisor` se considera perteneciente al área de ventas. Un perfil que establece el valor `sources.locale_boards.queries` anula todos los demás ajustes y envía exactamente lo que ha sido ingresado.

Un portal de empleo también puede indicar cuánto tiempo necesita para procesar una búsqueda. La página de búsqueda de Bayt tiene un tamaño de 237 KB y tarda 22 segundos en cargarse desde esta red; por lo tanto, el tiempo predeterminado de 20 segundos expiró antes de que se mostrara siquiera la primera respuesta. Ahora, Bayt indica que el proceso dura 45 segundos. Un análisis realizado en Dubái encontró 27 ofertas laborales, cuando anteriormente no se encontraba ninguna. MyCareersFuture presenta el mismo problema: cada respuesta tiene un tamaño de entre 135 y 253 KB y tarda entre 8 y 13 segundos en cargarse. El tiempo predeterminado de 20 segundos estuvo a punto de provocar un tiempo de espera excesivo durante la carga de las respuestas; además, dos de estas respuestas causaron que el portal se detuviera completamente durante todo el proceso de búsqueda. MyCareersFuture también indica que el proceso dura 45 segundos. Un portal que utiliza un bot en lugar de una página web para generar las respuestas genera un error específico en lugar de mostrar una lista vacía de resultados.

Una junta que cubre una parte del país declara su estado (`regions`). Otro estado (`jobswa`) declara el estado de otro lugar (`WA`), y un tercer estado (`qldjob`) declara el estado de otro más (`QLD`); por lo tanto, los perfiles de Sídney o Melbourne ignoran estos datos y no reciben ninguna información de ellos. Antes de llegar al destino final, un informe de Sídney contenía información sobre tres lugares de Perth. La junta nacional (`ethical`) no declara ningún estado concreto, pero responde a todos los perfiles australianos.

Australia fue el mercado más difícil de cubrir, y la razón radica en la oferta de empleos, no en problemas técnicos de análisis de datos. La evaluación se realizó el 01-12-2026 utilizando los siguientes recursos: el agente declarado SEEK, la página web de Indeed, la página web de Adzuna, CareerOne, I Work for NSW y Jobs TAS, que devolvieron un código de error 403. Jora, Workforce Australia y Career VIC no permiten el uso de sus rutas de búsqueda en archivos robots.txt. APS Jobs devolvió un código de error 404. Careerjet devolvió un código de respuesta 200, sin ninguna oferta de empleo visible en la página. Los servicios que proporcionaron información válida fueron: Indeed a través de JobSpy, la API oficial de Adzuna con una clave gratuita, Jobs WA para el sector público de Australia Occidental, SmartJobs Queensland para el sector público de Queensland, y Ethical Jobs, la organización sin ánimo de lucro nacional.

Medido después de que ambos lectores llegaran, una búsqueda de `sales associate` / `sales assistant` por ciudad:

| Ciudad | Ofertas de empleo | Dentro de la ciudad | Hace poco |
|---|---|---|---|
| Sídney | Oferta n.º 13 de Ethical Jobs | 9 | 0 |
| Melbourne | 13 de Ethical Jobs | 3 | 0 |
| Brisbane | 13 de Ethical Jobs | 1 | 0 |
| Perth | 13 de Ethical Jobs, 3 de Jobs WA | 2 | 3 |

Ethical Jobs es donde el trabajo de ventas de Australia realmente se asienta en un tablero legible: comercio minorista benéfico. Las filas de Sídney son anuncios de `Shop Assistant` de St Vincent de Paul en Brookvale, Surry Hills, Greystanes, Mosman y North Parramatta, además de `Store Manager` en Caringbah y Glebe, `Inside Sales Representative` en Rydalmere y un puesto de `Customer Service Sales Specialist` en Parramatta. El índice del sitio exige cada palabra de una consulta: `sales associate` respondió con cero fichas mientras que `sales` respondió con treinta. Por lo tanto, el tablero declara `head_word: true`, y su lista de alias es lo que permite que un `Shop Assistant` cuente como trabajo de ventas.

Quedan dos casos claros: las contrataciones en el sector minorista privado siguen teniendo lugar a través de SEEK e Indeed; además, Sweepy solo recopila datos a través de Indeed, o también a través de Adzuna si se activa una clave gratuita. Por otro lado, SmartJobs Queensland pertenece al sector público: todas las ofertas de empleo relacionadas con ventas en ese estado provienen de Ethical Jobs, y no del portal oficial de empleo del gobierno.

El registro denomina a esa plataforma como un “mercado”, incluso cuando el bloque correspondiente aún no está activo (indicado por “`Locale board MyCareersFuture serves SG; set sources.locale_boards.enabled: true to read it.`”). Un país que todavía no cuenta con dicha plataforma lo indica una vez y luego continúa con sus asuntos.

Se midieron sesenta portales de empleo el 01-12-2026; diez por continente. La mayoría quedaron excluidos, ya que una negativa ya constituye una respuesta.

| Tablero | País | ¿Qué respondió? |
|---|---|---|
| SEEK, CareerOne | Australia, Nueva Zelanda | `403`: Se envía a un agente designado. Se trata de una barrera de bots, no de una regla relacionada con los robots. |
| Trabajo para NSW, OCC Mundial, Catho, Pracuj.pl, CV-Library, TopCV, Monster, Snagajob, CareerBuilder. | Australia, México, Brasil, Polonia, Reino Unido, Vietnam, Estados Unidos. | `403` |
| JobStreet, JobsDB | Filipinas, Malasia, Tailandia, Indonesia, Hong Kong | `403` o `404`. SEEK es el propietario de la plataforma. |
| Dice, USAJOBS, HelloWork, GaijinPot | Estados Unidos, Francia, Japón | `robots.txt` no permite el uso de este camino de búsqueda. |
| Totaljobs, IrishJobs, Eluta | Reino Unido, Irlanda, Canadá | Tiempo de espera para la carga de datos o reinicio del protocolo TLS |
| Jobindex | Dinamarca | La lista se muestra en el navegador; el elemento HTML no contiene ninguna oferta de trabajo. |
| Bumeran, Zonajobs, Laborum, Aptitus, Vagas.com.br | México, Argentina, Chile, Perú, Brasil | Una página web que no contiene ninguna oferta de empleo. |
| APS Jobs | Australia | `404`. Su mapa del sitio enumera las páginas del sitio, no los empleos. |
| Careerjet | Australia | `200` Sin ninguna oferta publicada en la página |
| Talent.com (Canadá), Tanqeeb, AllJobs | Canadá, Egipto, Israel | Cinco tarjetas o menos; la lista se filtra en el lado del cliente. |
| hh.ru | Rusia, Kazajistán, Bielorrusia, Uzbekistán | `403 forbidden` en `/vacancies` para cada agente de usuario, incluidos los rastreadores. La decisión de acceso fue tomada por el propio sitio web, no se trató de un error de análisis del contenido. |
| JustJoin.it | Polonia | `/api/offers` devuelve un error 404; la API correspondiente a la entrada JSON ha sido movida. |
| Empleos en la Administración Pública del Reino Unido | Gran Bretaña | `<title>Quick Check Needed</title>` Desafío de bot |
| NEOGOV / GovernmentJobs | Estados Unidos, Canadá | `robots.txt` Prohíbe que los rastreadores no registrados accedan al sitio completo. |
| Wuzzuf, Emploi.ma | Egipto, Marruecos | Cloudflare `<title>Just a moment...</title>` |
| Reclutamiento | Marruecos | Un simple `403 access denied` |
| PNet | Sudáfrica | La conexión se restablece durante el proceso de intercambio de datos TLS (TLS handshake). |
| BrighterMonday | Kenia, Uganda | Una lista en JavaScript sin carga útil incrustada |
| BrighterMonday TZ | Tanzania | El dominio ahora redirige a una agencia de reclutamiento, y no a un portal de empleo. |

ReliefWeb gestiona una única API que permite publicar ofertas de trabajo de ONG y de las Naciones Unidas en todos los países africanos; se trata, por tanto, de la incorporación más amplia de este tipo hasta la fecha. Se retiró del servicio el elemento `v1`; el elemento `v2` rechaza la entrada del elemento no registrado `appname`; finalmente, se procesa el elemento `You are not using an approved appname. Kindly request an appname from ReliefWeb`. El registro es gratuito y está documentado; por lo tanto, se trata de un paso que debe realizarse, y no de un obstáculo que deba superarse.

Adzuna llega a diecinueve países con una única clave gratuita, y el adaptador ahora solicita al índice el país correspondiente al perfil en cuestión, en lugar del de EE. UU. Estos países son: Austria, Australia, Bélgica, Brasil, Canadá, Suiza, Alemania, España, Francia, Reino Unido, India, Italia, México, Países Bajos, Nueva Zelanda, Polonia, Singapur, Sudáfrica y Estados Unidos. Si un país no está en esta lista, el servicio no se activa para ese país y se muestra el mensaje `no site for NG` en su lugar de mostrar la información correspondiente al índice de EE. UU.

### <a name="reported-postings"></a>Ofertas publicadas

Sweepy registra cada oferta de empleo que informa y omite la misma oferta en el siguiente barrido. Sweepy almacena los registros en `~/.sweepy/history.db`, específicamente para cada perfil. Se puede configurar que los registros se almacenen en otro lugar estableciendo `SWEEPY_HISTORY_PATH`. La pantalla **Configuraciones de Barrido** del asistente permite activar o desactivar esta función, así como definir el período de retención de los datos.

```yaml
history:
  enabled: true
  retention_days: 4   # 0 reports every posting on every run
  match: url+role     # url (strict) or url+role (default)
  path: null          # null uses ~/.sweepy/history.db
```

- **La retención de información es un aspecto importante en la actualización de los datos.** Sweepy suprime una oferta de empleo hasta que se cumpla el criterio especificado por `retention_days` y, una vez cumplido, la vuelve a publicar. Una lista de empleos actualizada en tiempo real se muestra como máximo cada cuatro días.
- **Por defecto, el sistema de coincidencia es tolerante.** Sweepy compara las URL canónicas después de eliminar los parámetros de seguimiento y otros fragmentos no relevantes. En caso de duda, recurre a la información del título, la empresa y la ubicación del puesto de trabajo para determinar si se trata del mismo puesto en otro portal de empleo. Para forzar que solo se consideren puestos idénticos si sus URL son canónicas, establezca el valor de `match: url` en “true”.
- **Solo se contabilizan los anuncios activos.** Un anuncio queda registrado en el historial una vez que su URL haya sido validada. Los enlaces caducados nunca dejan de estar visibles.
- **Las llamadas MCP obtienen el mismo valor predeterminado.** `run_sweep` informa `previously_seen_count` y `new_count`. Pasa `include_seen=true` para revisar ofertas anteriores, o llama a `clear_history` para olvidarlas. `create_profile` acepta `history_config`.

### <a name="shift-schedule-and-credential-filters"></a>Filtros de desplazamiento, programación y credenciales

Un título de búsqueda muestra todos los turnos disponibles en el sistema. Cuatro opciones de configuración (representadas por los símbolos `search`) permiten filtrar la lista según lo indicado en el propio anuncio. El sistema “Sweepy” lee tanto el título como el contenido del anuncio y elimina aquellos que no contengan información relevante.

```yaml
search:
  shifts: [first, second]           # allowed shifts; others drop
  schedules: [full-time]            # commitment pattern; never trips the shift filter
  credentials_required: [forklift]  # keep only postings that name one of these
  credentials_excluded: [CDL-A]     # drop postings that name one of these
```

- **Los nombres de turno coinciden con las palabras que usan las ofertas.** `first`, `1st`, `day`, `second`, `2nd`, `afternoon`, `swing`, `evening`, `third`, `3rd`, `night`, `overnight` y `graveyard` se resuelven cada uno a un turno. `rotating` y `on-call` también cuentan, cuando la oferta combina la palabra con un turno (`rotating shifts`, `on-call rotation`).
- **Los turnos y los horarios responden a preguntas diferentes.** `shifts` determina la hora del día; `schedules` determina el tipo de compromiso (`full-time`, `part-time`, `weekend`, `seasonal`). Un “token” se posiciona en su propio eje independientemente de dónde lo escribas, por lo que un anuncio que mencione `full-time` nunca activará ningún filtro relacionado con los turnos.
- **El silencio mantiene la oferta publicada.** Una oferta que no especifica ningún turno permanece en el informe. Sweepy elimina una oferta únicamente cuando indica un turno que no está incluido en su lista.
- **`credentials_required`** se refiere a una opción “cualquiera de las siguientes”. Una oferta (posting) se considera que cumple con esta condición cuando menciona al menos uno de los términos enumerados en su título o texto.
- **Un filtro que vaciaría el barrido se cancela.** Nunca recibes un informe vacío de tu propio filtro. Sweepy registra la protección y conserva todas las ofertas.
- **Los datos de conteo permanecen visibles.** Sweepy registra qué filtro se ha aplicado para cada eliminación, escribe la misma información en el archivo PDF y anota dicha acción en `skipped_sources` junto con `kind: filter`.

Medición realizada el 01-12-2026 en **522 publicaciones activas** provenientes de los seis canales públicos de información laboral: `shifts: [first, second]` eliminó **9** de ellas. Una versión simplificada del mismo filtro eliminó **101** publicaciones, ya que 82 de ellas contenían únicamente la información «`full-time`» y nada más. `credentials_excluded: [CDL]` no eliminó ninguna de las 522 publicaciones, lo cual es lo que debería ocurrir en un canal dedicado a ingeniería a distancia.

### <a name="channels-sweepy-leaves-to-you"></a>Los canales que Sweepy deja a tu disposición…

Indeed, ZipRecruiter, GovernmentJobs, Snagajob y Craigslist rechazan la lectura automatizada. Sweepy no se enfrenta a ellos. Construye la URL de búsqueda a la que llegaría una persona, con tus títulos, ubicación y radio, y luego imprime un bloque **Busca esto tú mismo** después del barrido y lo repite en el PDF como enlaces en los que se puede hacer clic. `run_sweep` devuelve la misma lista bajo `handoff`.

```yaml
report:
  handoff: true        # false omits the block
  handoff_titles: 2    # links per channel, taken from the top of your title list
```

Indeed indica el rango geográfico de búsqueda; Craigslist utiliza un subdominio basado en la ciudad, por lo que Sweepy omite esta opción cuando la ubicación proporcionada es solo un código postal (ZIP).

### <a name="adding-another-engine"></a>Agregar otro motor

1. Crea `engine/adapters/<name>_adapter.py` y subclasa `ScraperAdapter`.
2. Establece `name`, las tres banderas `supports_*`, `default_concurrency` y `library`.
3. Escriba `preflight()` para verificar la configuración y `scrape()` para obtener un DataFrame.
4. Regístrelo en `engine/adapters/__init__.py`.
5. 5. Describíalo en `engine/engines.py` para que el asistente pueda mostrarlo e instalarlo.
6. Añade un bloque de configuración a `engine/sweep_config.py` y un prompt a `_ENGINE_PROMPTS` en `engine/config.py`.
7. Agrega el paquete a `requirements-engines.txt` y a los extras de pyproject.
8. Prueba el adaptador por separado y, a continuación, actívalo únicamente durante una operación de barrido (sweep).

El orquestador se encarga del resto; envía las solicitudes por nombre y aplica los límites de tiempo (timeout). Cualquier respuesta que llegue es normalizada antes de ser procesada.

## <a name="sectors"></a>Sectores

No todos realizan búsquedas por título de puesto. Un responsable de almacén conoce el área de trabajo, pero no sabe cómo se llama el puesto en cuestión; por lo tanto, una búsqueda con la palabra “warehouse manager” omitirá los elementos `distribution center manager`, `fulfillment supervisor` y `receiving manager` necesarios para encontrar la información correcta. En estos casos, es el propio sector quien proporciona la lista de títulos de puestos disponibles.

```bash
sweepy --profile profiles/warehouse_ops.yaml         # ships with sector 53
sweepy --profile profiles/my_search.yaml --sector 53 # add a sector to your own profile
sweepy --profile profiles/my_search.yaml --sector 53,43   # stack two
sweepy --profile profiles/my_search.yaml --sector all     # the whole catalogue
```

O en un perfil:

```yaml
search:
  sectors: ["53"]
  max_queries: 12
```

El catálogo abarca los 23 grupos principales de SOC; cada grupo corresponde a un archivo, denotado por `data/sectors/`. Cada archivo contiene los títulos para realizar búsquedas, alias que amplían los criterios de coincidencia, títulos para excluir, así como las credenciales y los campos utilizados en el proceso.

| Código | Sector | Cobertura |
|---|---|---|
| 11 | Gestión | alto |
| 13 | Operaciones comerciales y financieras | alto |
| 15 | Informática y Matemáticas | avanzado |
| 17 | Arquitectura e Ingeniería | medio |
| 19 | Ciencias de la Vida, Físicas y Sociales | medio |
| 21 | Comunidad y Servicios Sociales | medio |
| 23 | Legal | Bajo |
| 25 | Instrucción Educativa y Bibliotecología | medio |
| 27 | Artes, Diseño, Entretenimiento, Deportes y Medios | alto |
| 29 | Profesionales de la salud y técnicos | alto |
| 31 | Soporte de salud | alto |
| 33 | Servicio de Protección | medio |
| 35 | Relacionado con la preparación y servición de alimentos | alto |
| 37 | Limpieza y mantenimiento de edificios y terrenos | nivel intermedio |
| 39 | Cuidado Personal y Servicios | medio |
| 41 | Ventas y temas relacionados | alto |
| 43 | Soporte Administrativo y de Oficina | alto |
| 45 | Agricultura, Pesca y Silvicultura | bajo |
| 47 | Construcción y Extracción | bajo |
| 49 | Instalación, Mantenimiento y Reparación | nivel intermedio |
| 51 | Producción | medio |
| 53 | Transporte y Mudanzas de Materiales | alto |
| 55 | Específico para el ámbito militar | Bajo |

**Dos listas, un costo.** Un sector incluye una lista corta de puestos de trabajo que se utilizan para realizar búsquedas y otra lista más extensa que únicamente reconoce las ofertas disponibles. El sector 53 envía 7 consultas y reconoce 37 nombres de puestos; el catálogo completo envía 190 consultas y reconoce 1.005 puestos. Solo la lista de consultas tiene un costo por solicitud, por puesto y por ubicación. Por lo tanto, el valor `search.max_queries` establece un límite máximo de 12 consultas por posición por ubicación por defecto.

**Se excluye la posibilidad de mantener el conjunto ampliado “honesto”.** La palabra “gerente”, junto con una larga lista de alias, incluye en realidad todo tipo de personas que pueden ser consideradas gerentes. Por lo tanto, el Sector 53 elimina los valores `product manager`, `project manager`, `account manager`, y siete más. Cuando se apilan sectores, cualquier exclusión (indicada por un número) se elimina si algún de los sectores seleccionados requiere ese título. Por ejemplo, en el caso de “53 excludes `case manager`” y “21 wants it”, el apilamiento de “53 + 21” mantendrá el título correspondiente al sector “21”.

**Las etiquetas de cobertura significan exactamente lo que dicen.** `high` indica que el campo se publica en los portales que Sweepy puede leer. `low` significa que la mayoría de las contrataciones ocurren en áreas donde no existe ninguna publicación pública. Un resultado escaso describe al canal en sí, no al mercado en general. El registro de ejecución imprime la etiqueta y nombra los sectores con poca actividad antes de que comience el proceso de recopilación de datos.

### <a name="build-a-field-profile-in-minutes"></a>Construye un perfil de campo en minutos

La creación de una nueva sección vertical solía llevar alrededor de una hora, y casi nada de ese tiempo se dedicaba realmente a la escritura. La mayor parte del tiempo se empleaba en dos tareas: averiguar qué portales de empleo todavía responden a las solicitudes y leer una página de resultados para asegurarse de que los títulos de los puestos coincidan con los contenidos de los anuncios correspondientes. `tools/make_sector_profile.py` realiza ambas tareas.

```bash
python tools/make_sector_profile.py --sector 29 --name "Healthcare" \
  --location "New York, NY" --zip 10029 --radius 20 \
  --companies "Mount Sinai" "Northwell Health" \
  --workday cigna.wd5/cignacareers \
  --out profiles/healthcare.yaml --verify
```

¿Qué hace, en orden?

1. Se lee el archivo del sector para obtener los títulos de búsqueda, los alias reconocidos, las exclusiones, las credenciales y los turnos de trabajo.
2. Las sondas comparan cada nombre que se encuentra entre los símbolos `--companies` con los puntos finales (endpoints) de los portales de empleo (ATS) públicos de forma simultánea, y solo se conserva la información de aquellos portales que contengan al menos una oferta laboral correspondiente a ese nombre. Una empresa que no cuente con ninguna oferta en tales portales se considera un error y se omite; nunca se registra como una suposición o una posibilidad errónea.
3. Acepta los portales de empleo (boards) que ya hayas verificado (`--workday`) junto con la información correspondiente (`tools/probe_workday.py`), y rechaza cualquier línea que no cumpla con los requisitos especificados (`tenant.wdN/Site`).
4. Se redacta un perfil comentado siguiendo el mismo formato que el indicado por `profiles/warehouse_ops.yaml`: el bloque de búsqueda por sector, los datos de credenciales como los mostrados en `must_have_skills`, así como las plataformas verificadas; además, se asegura que ninguna plataforma esté desactivada para evitar que las herramientas tecnológicas relacionadas generen solicitudes innecesarias.
5. 5. Al seleccionar `--verify`, se lee una página de los foros verificados y se imprimen los anuncios que coinciden con los criterios de búsqueda, así como la distribución de estos anuncios por plataforma y si algún título excluido llegó a formar parte de los resultados finales. Al elegir `1`, se ignora cualquier filtro de exclusión establecido. Si no hay foros verificados, el perfil solo se analiza mediante el herramienta JobSpy, y el propio programa lo indica en lugar de mostrar un valor cero falso.


## <a name="connect-to-antigravity"></a>Conéctate a Antigravity

Sweepy funciona dentro de la aplicación de escritorio Antigravity a través de dos componentes principales: el servidor MCP proporciona las herramientas de búsqueda, y el elemento `/sweepy` añade la función de acceso rápido al chat.

**Pregunte al agente.** Abra Antigravity, inicie una conversación y envíe este mensaje:

> Configúra Sweepy para mí. Registra su servidor MCP local (que está ejecutándose en el puerto `python <PATH_TO_SWEEPY>/server.py`) e instala la función correspondiente desde la fuente `<PATH_TO_SWEEPY>/skills/sweepy`.

Antigravity genera la configuración necesaria y agrega los archivos relacionados con las habilidades (skill files) a su dispositivo.

**Configúralo manualmente.** Sigue estos pasos en el orden indicado.

1. **Agregar el servidor MCP.** Abra **Ajustes** > **Servidores MCP** y añada un servidor con el nombre `sweepy`. Establezca la comando como `python` y los argumentos como `["<PATH_TO_SWEEPY>/server.py"]`.
2. **Instale la habilidad.** Abra la carpeta de habilidades: `%USERPROFILE%\.gemini\config\skills` en Windows, o `~/.gemini/config/skills` en macOS. Copie la carpeta `sweepy` desde `skills/sweepy` en esa carpeta y luego reinicie Antigravity.
3. **Realiza una búsqueda.** Escribe `/sweepy` en el chat. Para hacer la solicitud de forma sencilla, envía este mensaje: “Crea un perfil a partir de mi currículum que se encuentra en `C:/path/to/resume.pdf` para puestos de escritor técnico a distancia, y realiza mi primera búsqueda de empleos.”

Antigravity utiliza los mismos herramientas MCP que cualquier otro servidor. La página sobre la [integración con MCP](https://pvega62.github.io/software/es/docs/sweepy/reference/mcp-integration) explica cómo configurarlas en entornos como Claude Desktop y VS Code, así como en el resto de las herramientas disponibles.

### <a name="guided-setup-over-mcp"></a>Configuración guiada a través de MCP

La entrevista guiada por un asistente está disponible para los agentes. `profile_interview_questions` muestra las diecisiete preguntas en el orden en que se formulan; cada pregunta incluye su ID, el campo del perfil al que se refiere, una indicación de si es obligatoria y el valor predeterminado que ya contiene el perfil guardado. Se deben formular todas las preguntas al usuario y, a continuación, enviar las respuestas a `create_profile_from_interview`, organizadas por ID. La herramienta valida cada respuesta, determina la ubicación del currículum correspondiente y lo guarda en el perfil (YAML). De esta manera, se abre un perfil completo en la interfaz del asistente. Para actualizar un perfil guardado, se utiliza `profile_path`: las respuestas omitidas se mantienen tal y como estaban almacenadas, y las secciones que no se preguntaron durante la entrevista permanecen intactas.

`create_profile` accede al resto de las pantallas del asistente. `boards` selecciona las opciones correspondientes a cada motor (engine) del selector, incluyendo `locale_boards`, `free_api` y `keyed_api`. `custom_platforms` crea los agregadores necesarios para procesar la información. `export_formats` y `output_dir` configuran los parámetros de exportación de los datos. `timezone` asigna nombres a los archivos de informe. `report_config` establece el estilo visual de los resultados y el número de elementos que se mostrarán en la pantalla. `debug` activa la función de registro de cambios en el sistema. `sources_config` mantiene intactas las configuraciones relacionadas con los motores, como las direcciones de proxy, los proveedores de datos utilizados y los presupuestos asignados a Workday.

`engine_catalog` proporciona la información necesaria para que un agente elija los motores correspondientes, pero no realiza ninguna selección en sí mismo. Enumera cada motor junto con su estado de instalación, sus capacidades, los errores detectados durante las pruebas previas al vuelo (preflight errors) y los aviones a los que puede ser acoplado. También enumera todos los consejos locales, junto con los países y estados a los que prestan servicio, así como el número de “semillas” (información utilizada en ciertos sistemas) que cada lector nativo guarda para el país correspondiente al perfil. Un proveedor que utiliza un sistema de identificación especifica los países a los que llega su servicio, así como el valor «`serves_country`» para indicar los mercados específicos del propio perfil. De esta manera, un agente puede ver que Adzuna presta servicio en 19 mercados, mientras que USAJobs solo lo hace en los Estados Unidos. La misma llamada informa sobre lo que el perfil ya está buscando. Se elige «Pass `profile_path`» para que el país y sus subdivisiones se determinen a partir de ese perfil; o se eligen «Pass `location`» y «Pass `country`» antes de que exista ningún perfil en absoluto. `configure_engines` representa la elección del agente; `engines` reemplaza a `sources.enabled`; `boards` recibe la respuesta de quien realiza la selección; y `locale_sites` activa los paneles nacionales correspondientes después de comprobar que cada uno corresponde al país del perfil en cuestión. `dry_run` valida el plan sin necesidad de realizar ninguna modificación o escritura adicional. `create_profile` utiliza los mismos argumentos que `engines` y `locale_sites`. Un agente elabora un perfil basándose en su propio juicio durante una sola llamada.

## <a name="agent-judgment"></a>Juicio del agente

Sweepy evalúa las ofertas según el vocabulario compartido por los usuarios, y ese proceso de puntuación no utiliza ningún modelo ni red de datos. Las mismas entradas siempre dan el mismo resultado, que mide la calidad del lenguaje utilizado en las ofertas, no su adecuación al contexto. El servidor MCP considera la evaluación realizada por el agente como el camino esperado para procesar la información.

`run_sweep` no llama a un modelo; en lugar de ello, devuelve los valores `assessment_mode: "agent"`, `assessment_required: true` y `assessed_count: 0`. El flujo de trabajo continúa con `get_jobs`, que consiste en una evaluación independiente de cada puesto en relación con el currículum del candidato, seguido por `submit_judgments` y `render_report`. Cada juicio debe registrarse en una lista única (`judgments`) para mantener un registro completo de las 24 evaluaciones realizadas en una sola llamada. Las tarjetas que han sido evaluadas se muestran en `NN% MATCH`, mientras que las que aún no lo han sido permanecen en `NN% KEYWORD OVERLAP`.

`get_jobs` devuelve `resume_documents`, que contiene el texto analizado de cada información del currículum. Se debe evaluar ese texto, no el contenido de las secciones `must_have_skills` y `synonyms` del perfil, ya que estas únicamente proporcionan datos para la búsqueda por palabras clave. Se debe leer el documento tal y como lo haría un reclutador: habilidades transferibles, el alcance y la antigüedad de cada experiencia laboral, los herramientas utilizadas, así como los resultados obtenidos con ellas. Luego, se debe puntuar según el sistema de seguimiento de candidatos del portal de empleo. Un término encontrado en las secciones estándar de “Experiencia” o “Habilidades” cuenta como evidencia válida. Sin embargo, un mismo término ubicado dentro de una tabla, encabezado, pie de página, imagen o barra lateral de dos columnas probablemente no llegue al conocimiento del reclutador, por lo que su importancia es menor. El nombre “Sweepy” se refiere a la familia de herramientas ATS; el sistema de evaluación registra lo que un analizador de datos podría perder al no considerar dichos elementos.

`match_pct` se utiliza para evaluar las calificaciones del candidato; por lo tanto, la logística laboral no debe incluirse en esta información. Los horarios de trabajo a tiempo parcial, el estado del contrato y la ubicación pertenecen a `concerns`. Un puesto que el candidato puede desempeñar pierde puntos únicamente cuando sus habilidades o experiencia no coinciden con los requisitos especificados en el anuncio. En este caso, la clasificación refleja la adecuación del candidato al puesto, y no su disponibilidad.

Evalúe ambos aspectos del caso. `alignment` señala los puntos más destacados y la evidencia más contundente que demuestra que el candidato cumple con los requisitos. `concerns` indica los factores que son en contra del candidato; ejemplos incluyen la falta de una cualificación necesaria, una brecha en el tiempo de experiencia laboral, horarios a tiempo parcial, un plazo contractual específico, la necesidad de mudarse o un salario inferior al mínimo establecido. El informe presenta estos datos en una misma línea debajo de la columna de requisitos, mientras que el archivo CSV incorpora una columna adicional denominada `concerns` para registrar las discrepancias. Una búsqueda basada únicamente en palabras clave rellena la columna `concerns` con aquellos elementos que el currículum omite.

`submit_judgments` también acepta el valor `portfolio_highlight`. Se deben enviar los elementos del portafolio correspondientes a esa oferta; las tarjetas que se generan los mostrarán en formato **Resaltado**. Una tarjeta sin ningún elemento resaltado mostrará los elementos que Sweepy ha encontrado.

## <a name="portfolio-support"></a>Soporte para portafolios

Sweepy lee un portafolio una vez por cada proceso de recopilación de datos y lista sus elementos en cada “tarjeta” correspondiente. Recoge los contenidos del portafolio antes de crear el perfil del usuario. Proporcionele una dirección URL en línea o un archivo local con las extensiones `.pdf`, `.docx`, `.md`, `.txt` o `.html`. Cuando se tenga en cuenta más de una familia de puestos de trabajo, se debe proporcionar una entrada por cada currículo relacionado con dicha familia.

```yaml
portfolio:
  # One entry per resume track. An entry without `track` serves every track.
  sources:
    - track: "UX Writer Resume"
      url: "https://example.com/work"
    - track: "Technical Writer Resume"
      path: "C:/portfolios/technical-writing.pdf"
  pieces_per_card: 3
```

Sweepy obtiene un portafolio en línea para leer sus encabezados y enlaces. Cuando una página bloquea la solicitud, la tarjeta conserva el enlace y omite la lista de piezas. La tarjeta del PDF muestra el portafolio y sus piezas. Las exportaciones CSV y JSON añaden `portfolio_url`, `portfolio_pieces` y `portfolio_highlight`.

Para adjuntar un portafolio a un perfil guardado, llama a `set_portfolio` desde el MCP o responde el paso del portafolio en el asistente. Una configuración sin interfaz acepta `--portfolio` y `--portfolio-track`.

`render_report` toma un argumento `playbook` para el cuadro de estrategia de cierre. Escribe texto plano. Sweepy escapa los ampersands y convierte los saltos de línea en saltos de línea. `**bold**` se muestra como texto en negrita, y los corchetes angulares se convierten en texto plano. Sweepy guarda el playbook con la sesión, y una representación posterior lo reutiliza en lugar del generado. Iniciar un nuevo barrido lo borra.

En el modo `agent`, `render_report` se niega a construir un informe mixto. Devuelve un error que enumera los ids de ofertas no evaluadas. El asistente lee esa lista y envía juicios para los ids faltantes. Los perfiles que quieren informes solo de palabras clave establecen `report.assessment: "keyword"`. Una ejecución de línea de comandos también informa la superposición de palabras clave, ya que ningún agente proporciona juicios. Establece `SWEEPY_REQUIRE_JUDGMENTS=1` cuando la puerta debe aplicarse a todos los perfiles y también a `export_report`.

Un barrido en vivo extrae datos de los portales durante un minuto o más. El servidor MCP lo ejecuta en segundo plano. `run_sweep` espera como máximo 45 segundos y luego devuelve `sweep_status: "running"` con un `job_id`. Consulta `get_sweep_status` hasta que informe `completed`. El barrido sigue ejecutándose si el cliente se desconecta. Establece `SWEEPY_MCP_WAIT_SECONDS` para reducir la espera en hosts con tiempos de espera de herramientas más ajustados.

- Los perfiles creados por MCP usan los motores integrados más los motores opcionales instalados que pasan sus comprobaciones de configuración predeterminadas.
- Proporciona `sources_config` para elegir motores explícitamente.
- OpenRoles necesita un slug para cada empresa.

El asistente puede verificar resultados y llenar vacíos con sus herramientas de búsqueda. Debe comprobar las fuentes y ofertas omitidas contra las páginas de carrera de los empleadores. Debe añadir omisiones verificadas y etiquetar los anuncios inaccesibles como no verificados. Debe divulgar cuando no puede confirmar la cobertura completa.

Lee [integración con MCP](https://pvega62.github.io/software/es/docs/sweepy/reference/mcp-integration) para los pasos de configuración.

Cada herramienta MCP publica indicaciones de solo lectura, destructiva, idempotente y de mundo abierto. Los hosts compatibles leen esas indicaciones antes de llamar a la herramienta.

## <a name="before-you-upload-your-resume"></a>Antes de subir tu currículum

Tu diseño decide cuánto texto puede leer Sweepy. Un diseño de dos columnas, una tabla o una página escaneada desordena el texto que lee el motor y reduce tus puntuaciones. Una columna limpia de texto real se extrae de forma más fiable, y los sistemas de seguimiento de candidatos la leen de la misma manera.

Lee [consejos de formato de currículum](https://pvega62.github.io/software/es/docs/sweepy/guides/resume-tips) antes de tu primer barrido.

## <a name="documentation"></a>Documentación

### <a name="getting-started"></a>Primeros pasos

- [Introducción](https://pvega62.github.io/software/es/docs/sweepy/intro)
- [Instalación](https://pvega62.github.io/software/es/docs/sweepy/installation)
- [Configuración](https://pvega62.github.io/software/es/docs/sweepy/setup)
- [Ejecutar tu primer barrido](https://pvega62.github.io/software/es/docs/sweepy/first-sweep)
- [Entender tus resultados](https://pvega62.github.io/software/es/docs/sweepy/understanding-results)
- [Advertencias de configuración regional](https://pvega62.github.io/software/es/docs/sweepy/locale-caveats)

### <a name="resumes-and-match-scores"></a>Currículums y puntuaciones de coincidencia

- [Consejos para dar formato al currículum](https://pvega62.github.io/software/es/docs/sweepy/guides/resume-tips)
- [Puntuación y límites](https://pvega62.github.io/software/es/docs/sweepy/guides/scoring-and-limits)

### <a name="command-and-configuration-reference"></a>Referencia de comandos y configuración

- [Comandos y opciones](https://pvega62.github.io/software/es/docs/sweepy/reference/cli-reference)
- [Referencia de configuración](https://pvega62.github.io/software/es/docs/sweepy/reference/configuration-reference)
- [Fuentes de ofertas y plataformas](https://pvega62.github.io/software/es/docs/sweepy/reference/sources-and-platforms)
- [Sectores](https://pvega62.github.io/software/es/docs/sweepy/reference/sectors)
- [Integración con MCP](https://pvega62.github.io/software/es/docs/sweepy/reference/mcp-integration)
- [Referencia de herramientas MCP](https://pvega62.github.io/software/es/docs/sweepy/reference/mcp-tool-reference)
- [Referencia para desarrolladores](https://pvega62.github.io/software/es/docs/sweepy/reference/developer-reference)

## <a name="legal-and-responsible-use"></a>Uso legal y responsable

Sweepy hace scraping de portales de empleo públicos y de sus API. El scraping puede infringir los términos de servicio de algunas plataformas. Revisa esos términos antes de confiar en la herramienta.

- Úsalo para **buscar empleo de forma personal**. No lo uses para recopilación masiva ni redistribución.
- Respeta los límites de frecuencia. Sweepy envía un User-Agent respetuoso y una breve pausa entre solicitudes. Aumenta la pausa con la variable de entorno `SWEEPY_SOURCE_DELAY`.
- Sweepy no ofrece asesoramiento legal.

El scraping se ejecuta mediante [`python-jobspy`](https://github.com/Bunsly/JobSpy) y, cuando los instalas, [`hirehunt`](https://pypi.org/project/hirehunt/), [`openroles`](https://pypi.org/project/openroles/) y [`jobdrop`](https://pypi.org/project/jobdrop/). Cada proyecto publica sus propias notas de uso. El scraping de Google Jobs, LinkedIn, Indeed y Glassdoor puede infringir los términos de servicio de esas plataformas. Enrutar una solicitud a través de un proxy de pago o un actor gestionado cambia quién la envía, no si la plataforma lo permite.

## <a name="license"></a>Licencia

Sweepy se publica bajo la [MIT License](../LICENSE).
