# Lab OpenTelemetry: construcción del entorno

Una sola VM con Docker (`opentelemetrymsd`) sirvió para dos cosas:

| Parte | Labs | Qué corre |
|---|---|---|
| **A. Collector compartido** | Día 4 ([guía](../../03.%20Labs/Lab3-otel-collector/)) | Un `otelcol-contrib` standalone al que los alumnos envían trazas desde sus propios servicios |
| **B. Telescope** (OpenTelemetry Demo) | Día 5 ([guía](../../03.%20Labs/Lab4-otel-telescope/)) y simulacro de incidentes del Día 8 | La tienda "Astronomy Shop" del [OpenTelemetry Demo](https://opentelemetry.io/docs/demo/), con Jaeger, Prometheus, Grafana y OpenSearch |

**VM:** Debian 13, Docker, **8 vCPU / 16 GB de RAM**. Empezó con 4 vCPU / 9,7 GB y no alcanzó (ver [incidentes](incidentes.md)).

---

## Preparación de la VM

### Docker Engine

```bash
sudo apt install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/debian $(. /etc/os-release && echo $VERSION_CODENAME) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

### Mover Docker **y containerd** a `/srv`, antes de bajar imágenes

Las imágenes del Demo ocupan ~14 GB, y en esta VM `/var` tenía 2,5 GB. Mover el `data-root` de Docker **no alcanza**: containerd, que es quien baja las imágenes, tiene su propio almacenamiento en `/var/lib/containerd`. La primera vez, `/var` se llenó igual, con *"no space left on device"*.

```bash
sudo systemctl stop docker docker.socket containerd
sudo mkdir -p /srv/docker
echo '{"data-root": "/srv/docker"}' | sudo tee /etc/docker/daemon.json
sudo sed -i "s#root = '/var/lib/containerd'#root = '/srv/containerd'#" /etc/containerd/config.toml
grep '^root' /etc/containerd/config.toml      # tiene que decir /srv/containerd
sudo systemctl start containerd docker
df -h /var /srv
```

### Python para los servicios de los alumnos (Día 4)

Un entorno virtual compartido, para que los alumnos no tengan que instalar nada:

```bash
sudo apt install -y python3 python3-venv python3-pip
sudo python3 -m venv /opt/otel-lab/venv
sudo /opt/otel-lab/venv/bin/pip install flask requests \
  opentelemetry-sdk opentelemetry-exporter-otlp-proto-http \
  opentelemetry-instrumentation-flask opentelemetry-instrumentation-requests
/opt/otel-lab/venv/bin/python3 -c "import flask, opentelemetry; print('OK')"
```

### Monitoreo de la propia VM

Instalá `zabbix-agent2` apuntando al servidor Zabbix del curso, con los templates "Linux by Zabbix agent" y "Docker by Zabbix agent 2" (ver el [README de Zabbix](../zabbix/README.md#3-agente-2-y-monitoreo-del-propio-servidor)). Así se detectaron los tres [incidentes](incidentes.md).

---

## A. Collector compartido (Día 4)

**Binario:** `otelcol-contrib` v0.157.0 en `/opt/otel-lab/`, con un symlink en `/usr/local/bin/`.

**Config** ([`config/collector-dia4/config.yaml`](config/collector-dia4/config.yaml)): receiver OTLP (gRPC 4317 + HTTP 4318), processor `batch` y exporter `debug` con `verbosity: detailed`, con un solo pipeline, el de trazas. Los alumnos leen sus trazas directamente del log del collector.

```bash
# El log tiene que quedar FUERA del home del docente (que es 700),
# para que los alumnos puedan leerlo.
sudo mkdir -p /var/otel-lab && sudo chown $USER: /var/otel-lab && chmod 755 /var/otel-lab

# Levantarlo dentro de tmux: si se lanza con & desde la sesión SSH, muere al cerrarla.
tmux new -s collector -d \
  "otelcol-contrib --config ~/otel-lab/config.yaml >> /var/otel-lab/collector.log 2>&1"
chmod 644 /var/otel-lab/collector.log
```

**Verificación:** `pgrep -af otelcol-contrib`, `curl -i http://localhost:4318/v1/traces` (cualquier código HTTP sirve, lo importante es que no diga *Connection refused*) y `tail -f /var/otel-lab/collector.log`.

**Alumnos:** cada uno entra por SSH con un usuario Linux propio y levanta sus servicios en puertos calculados a partir de su número (por ejemplo, `9000 + N×10`). Las credenciales se repartieron aparte y no están en el repo.

**Convivencia con Telescope.** Pueden correr juntos, con dos salvedades:
- Los puertos 4317/4318 **no chocan**: el collector del Demo los publica en puertos efímeros del host (32768 en adelante). Confirmalo con `ss -lntp | grep -E ':4317|:4318'`.
- **Sí chocan algunos puertos de alumnos** con los que publica el Demo: el 8080 (la tienda) y el 9090 (Prometheus). Revisá el esquema de puertos contra `docker compose ps` y salteá los números que coincidan.
- **Capacidad:** con 30-40 alumnos, bajá Telescope durante el Día 4 o, como mínimo, pará el `load-generator`.

---

## B. Telescope (OpenTelemetry Demo, Días 5 y 8)

**Versión usada en 2026:** rama `main` del Demo en el commit **`0a1e179b`** (09/07/2026), es decir, **2.2.0 + 449 commits** (`git describe`: `2.2.0-449-g0a1e179b`). Es posterior a la 2.2.0 y anterior a la 3.0.0 (28/07/2026): ya trae `opamp-server`, pero el load generator sigue siendo Locust.

Ojo con las imágenes: en el `.env`, `IMAGE_VERSION=2.2.0` es engañoso, porque lo que manda es `DEMO_VERSION=latest`. Los contenedores corrieron con las imágenes `ghcr.io/open-telemetry/demo:latest-*` bajadas a mediados de julio. Hoy `latest` apunta a otra versión.

Para reproducir el mismo entorno:

```bash
git clone https://github.com/open-telemetry/opentelemetry-demo.git
cd opentelemetry-demo && git checkout 0a1e179b
```

Las imágenes `latest-*` de esa fecha ya no se pueden bajar con ese nombre. Para una réplica estable conviene fijar una versión publicada (la **2.2.0** o la **3.x**) en `DEMO_VERSION` y revisar los labs contra ella. Para la 3.x, ver la sección [Migración a 3.x](#migración-a-3x).

Componentes que corrían durante la cursada:

| Componente | Versión |
|---|---|
| OTel Collector Contrib (el del Demo) | 0.155.0 |
| Grafana | 13.0.1 |
| Prometheus | 3.9.1 |
| Jaeger | 2.14.1 |
| flagd | 0.14.2 |
| PostgreSQL | 17.8 |

### No uses `make start` ni `make stop`

- `make stop` **borra los volúmenes**, y con ellos la historia de Prometheus y OpenSearch.
- `make start` no carga el archivo de límites propio y fuerza la recreación de todos los contenedores.

Usamos dos scripts propios, [`start.sh`](config/telescope/start.sh) y [`stop.sh`](config/telescope/stop.sh): `docker compose up -d --remove-orphans` y `down --remove-orphans`, **sin `--volumes`**, con los `-f` del Demo más `compose.limits.yaml`. Se copian a la raíz del repo del Demo. Aceptan nombres de servicio, por ejemplo `sudo ./start.sh grafana`.

Para que un servicio relea un archivo de configuración montado, `up -d` no alcanza, porque el contenedor "no cambió". Hace falta un `docker restart <servicio>`.

### `compose.limits.yaml`: límites de memoria para un aula

Los límites de memoria por contenedor del Demo están pensados para una laptop. Con uso real, varios contenedores quedaron pegados al techo y la VM empezó a usar swap aunque tenía RAM libre (ver [incidentes](incidentes.md)). Valores que funcionaron:

Archivo completo: [`config/telescope/compose.limits.yaml`](config/telescope/compose.limits.yaml).

| Servicio | Límite |
|---|---|
| opensearch | 3G |
| load-generator, jaeger | 2G |
| grafana, kafka | 1500M |
| prometheus | 1G |
| ad, fraud-detection | 768M |
| frontend, otel-collector, accounting | 512M |
| flagd-ui | 384M |
| frontend-proxy | 256M |
| checkout, product-catalog | 128M |

Uno que quedó afuera y conviene agregar: `flagd`, de 75M a 150M. Vive pegado a su techo; no rompe nada, pero dispara alertas.

Después de cualquier actualización, compará los nombres de este archivo con `docker compose config --services`. Si un servicio cambia de nombre, su bloque queda huérfano y deja de aplicarse sin avisar.

### Grafana para 30 alumnos

En `src/grafana/grafana.ini`:

```ini
[auth]
disable_login_form = true

[auth.anonymous]
enabled = true
org_role = Viewer

[users]
viewers_can_edit = true
```

**Hacen falta las dos.** Con solo `Viewer` desaparece el botón Edit, se bloquea Explore y no se puede hacer la mitad del lab. Con las dos, los alumnos editan paneles y usan Explore, pero no pueden tocar los datasources. Los dashboards vienen provisionados desde archivo y no se pueden guardar desde la interfaz.

Lo validamos con 50 clientes simulados pidiendo el dashboard y sus queries PromQL cada 3 segundos: Grafana llegó a ~820 MB con límite de 1500M y el sistema se recuperó solo al cortar la carga.

### Variables recomendadas (`.env.override`)

En 2026 quedaron identificadas pero **no se aplicaron**: el `.env.override` de la VM quedó con los valores por defecto. Para la próxima edición:

| Variable | Valor | Por qué |
|---|---|---|
| `MEMORY_MAX_TRACES` | 150000 | Jaeger guarda las trazas **en memoria**. Con el default (25.000) y el tráfico del Demo, la retención real era de **~25 minutos**: un alumno que copia un Trace ID y vuelve media hora después ya no lo encuentra |
| `LOCUST_USERS` | 2 (default 5) | Menos tráfico de fondo: más retención y es más fácil encontrar la traza propia |

### URLs (todas detrás del puerto 8080)

| Ruta | Qué es | ¿Para alumnos? |
|---|---|---|
| `/` | La tienda | Sí |
| `/jaeger/ui/` | Jaeger | Sí |
| `/grafana/` | Grafana (anónimo) | Sí |
| `/feature/` | flagd-ui: feature flags para provocar incidentes | **No**, la usa el docente en el simulacro del Día 8 |
| `/loadgen/` | Locust | **No**: tiene un botón Stop y la instancia es compartida |

### Antes de cada clase

- [ ] Levantar el stack **al menos 5 minutos antes**. Tarda ~90 segundos, y el servicio `ad` (Java) frena a `frontend`, `load-generator` y `frontend-proxy`.
- [ ] Reiniciar el `load-generator`: su memoria crece hasta reiniciarse solo cada ~80 minutos, y en ese momento corta el tráfico y deja un escalón en todos los gráficos.
- [ ] Abrir los dashboards de Grafana unos minutos antes. Los primeros paneles tardan entre 25 y 70 segundos (no está roto, son las variables del dashboard).
- [ ] Revisar el espacio en disco: OpenSearch no tiene retención (ver [incidentes](incidentes.md)).

---

## Lo que hay que saber para dar los labs

**Día 5 (recorrido)**
- **Buscar la traza propia:** Service `checkout`, Operation `oteldemo.CheckoutService/PlaceOrder` y Tag `demo.order.id=<Order ID>`. **Con `frontend` no funciona**, porque ese es el span cliente y no lleva el atributo. Es el error que van a cometer todos.
- El span raíz es `frontend-proxy`. `frontend-web` es instrumentación de un navegador real, el Chromium headless del load-generator, y sus spans traen `demo.synthetic_request = true`. Sirve como gancho para la discusión RUM vs. sintético.
- Si se entra a la página de un producto por URL directa o se recarga con F5, aparece vacía y a "$ 0.00". Hay que navegar desde la home.
- **Logs:** en el Demo Dashboard, elegir el servicio `checkout`, no `frontend`, que no emite logs de aplicación.
- El panel "Average Duration by Span Name" en realidad muestra la **mediana** (`histogram_quantile(0.50, …)`). No hay panel de p95: se obtiene editando ese panel.
- En Explore hay que pasar el editor de PromQL de **Builder a Code** y apretar **Run query**, que no se ejecuta solo.
- **Nombres de métricas:** el APM Dashboard muestra datos solo para `ad` y `frontend`. No es que falten métricas: cada SDK migró a su ritmo a los nombres nuevos de las semantic conventions (`rpc_server_duration_milliseconds` → `rpc_server_call_duration_seconds`). Las **spanmetrics** (`traces_span_metrics_*`), que calcula el Collector a partir de las trazas, cubren a todos los servicios por igual. La cobertura por servicio está en la [documentación del Demo](https://opentelemetry.io/docs/demo/telemetry-features/metric-coverage/).
- **Este Prometheus no hace scrape: recibe push por OTLP** (`up` devuelve vacío). Por eso `rate(…[1m])` a veces no devuelve nada. Usá ventanas de `[5m]`.
- Un sistema sano no tiene tasa de error cero: hay ~6 errores por hora del stream gRPC contra flagd.

**Día 8 (simulacro de incidentes con feature flags)**
- No hay guía para alumnos: el simulacro se conduce desde las slides del [Día 8](../../01.%20Clases/dia-8/), que tienen en las notas del orador el setup, los tiempos y qué mirar en cada caso. Los alumnos investigan sin saber qué flag está activa, y se revela al final.
- Antes de usar cualquier flag, leé [feature-flags.md](feature-flags.md). Varias no hacen lo que dice su nombre, y dos directamente no hacen nada.
- **En Jaeger, buscar por `error=true` devuelve 0 resultados**, porque el status de OTLP es un campo y no un atributo indexado. Lo que sí funciona es Service + Operation y leer el indicador "N Errors", o `Min Duration`.

---

## Migración a 3.x

El Demo 3.0.0 salió el 28/07/2026. Probado en una VM de pruebas, falta validarlo con los labs:
- Reemplaza Locust por **k6**: el load generator baja de 1500 MiB a 512 MiB y desaparece el Chromium. Variables nuevas: `LOAD_GENERATOR_VUS` y `K6_TARGET_URL`.
- Los atributos `app.*` pasan a llamarse `demo.*`. No afecta a los labs actuales.
- Agrega un agente de IA (LangGraph), un servidor MCP y una UI de chatbot, todos instrumentados con OTel. Sirven para la clase de agentes, pero suman servicios: medir antes de usar.

---

## Exportar también a un backend externo (opcional)

Durante la cursada, el Collector del Demo enviaba además todo a **Honeycomb**, para comparar con una herramienta comercial. Se hace en [`otelcol-config-extras.yml`](config/telescope/otelcol-config-extras.yml), que va en `src/otel-collector/` y el Demo carga al final.
No fue usado en la cursada 2026. 

Ojo: el Collector **reemplaza** las listas de exporters en lugar de sumarlas. Si no repetís los exporters originales (`otlp_grpc/jaeger`, `span_metrics`, `otlp_http/prometheus`, `opensearch`, `debug`), Jaeger, Prometheus y OpenSearch se quedan sin datos. La API key va donde dice `<HONEYCOMB_API_KEY>`.

## Archivos

```
config/
├── collector-dia4/config.yaml        el Collector compartido del Día 4
└── telescope/                        se copian en la raíz del repo del Demo
    ├── compose.limits.yaml
    ├── start.sh, stop.sh
    └── otelcol-config-extras.yml     va en src/otel-collector/ (opcional)
```
