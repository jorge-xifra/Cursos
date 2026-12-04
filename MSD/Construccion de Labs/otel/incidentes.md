# Incidentes de la VM de OpenTelemetry (2026)

Tres casos en la VM del Demo, todos con datos propios de Zabbix y del servidor. Juntos podrian formar una clase completa de capacity planning: dos son de límites de memoria de contenedores y el tercero es de falta de retención.

---

## 1. Load alto con CPU ociosa: swap por límites de cgroup (10/09)

### Síntoma
Al levantar el stack, el load average se disparó: "antes no saturaba tanto".

### La investigación, paso a paso
1. **Primera hipótesis, intuitiva y equivocada: "falta CPU".** La VM tenía 4 vCPU.
2. **La medición la refuta:** la CPU nunca pasó del ~70%. Lo alto era el *load average*, es decir, cola de procesos y no consumo. `docker stats` señaló un culpable: `load-generator` al 110% de CPU y al 94% de su límite de memoria. Con apenas 5 usuarios, Locust levanta un **Chromium headless real** dentro del contenedor.
3. **Se agrandó la VM a 8 vCPU / 16 GB, y el cuello se movió en lugar de desaparecer.** La CPU bajó al 42%, pero el iowait saltó de 0,5% a 12% (con picos de 28%) y el load subió a 7,5.
4. **La causa raíz real:** la VM usaba swap a 4-10 MB/s **teniendo 8,8 GB de RAM libre**. Lo desempató PSI: `/proc/pressure/io full=11.57` contra `/proc/pressure/memory full=0.46`. Si faltara RAM, el alto sería el segundo.
   El problema eran los **límites de memoria por contenedor** del Demo, pensados para una laptop. Al tocar su techo, Docker no mata el contenedor: le pasa páginas a swap y se las vuelve a traer. Hay *thrashing* dentro de cada cgroup. OpenSearch estaba al 98% de su límite de 1 GiB, checkout al 93%, kafka al 84%.
   **Agrandar la VM no cambia esos límites**, porque están en los `compose.*.yaml`.

### Arreglo
Un `compose.limits.yaml` propio, con límites más altos (ver la tabla en el [README](README.md)).

### La trampa
Justo después de aplicar el arreglo correcto, **el load empeoró**: pasó de 7,5 a 21,7. Era la recuperación: medio gigabyte de páginas volviendo de swap a RAM al mismo tiempo. Si en ese momento te asustás y revertís, no salís nunca del pozo.

### Resultado (a ~1h15 del arreglo)

| Métrica | Antes | Después |
|---|---|---|
| load 1m / 5m / 15m | 7,5 / 7,8 / 6,1 (subiendo) | 5,9 / 6,9 / 7,8 (bajando) |
| `pressure/io full` | 13,2 | 3,1 |
| `pressure/memory full` | 6,9 | 0,5 |
| swap | 494 MB, con 4-10 MB/s de tráfico | 186 MB y bajando, sin tráfico |
| load-generator | 1,28 GiB (contra el techo) | 844 MiB: con más margen, usa **menos** |

### Lecciones
1. **La intuición falla:** load alto no significa falta de CPU.
2. **Agregar hardware mueve el cuello de botella, no lo elimina.**
3. **iowait alto + RAM libre + swap activo apunta a límites de cgroup, no a falta de memoria.** PSI es la métrica que lo desempata, y no aparece en ningún dashboard por defecto.
4. **La métrica empeora justo cuando aplicás el arreglo correcto.** Saber esperar es parte del oficio.
5. La primera línea de `vmstat` es el promedio desde el arranque, no el momento actual.

---

## 2. Swap que se agota en ciclos: Grafana contra su techo (12/09)

### Síntoma
Zabbix disparó *"High swap space usage"*. Durante todo el día, el swap libre bajaba de ~90% a **0%** en ciclos de 1h30 a 2h y volvía a saltar arriba.

### Dos sospechosos, dos causas distintas
- **`grafana` al 98,7% de su límite (512M): era el problema real.** Con dashboards, Explore y varios usuarios anónimos, necesitaba más de 512M y vivía pegado al techo, sin margen para que el garbage collector actuara sin usar swap. **Arreglo:** límite de 1500M.
- **`flagd` al 98% de su límite (75M): era ruido.** Su memoria dibujaba una sierra, con caídas bruscas cada 1h30-2h, que parecía una firma de reinicios. Se descartó con evidencia: `RestartCount` en 0, sin errores en los logs y **cero eventos** del contenedor en 12 horas. Es el patrón normal del garbage collector de Go devolviendo memoria de golpe.

### La trampa metodológica
`docker events --filter container=flagd` filtra por coincidencia de substring y trajo los eventos de **`flagd-ui`**, que tiene un healthcheck cada ~5 segundos. Parecía confirmar actividad, pero era del contenedor equivocado. **Filtrá siempre por ID exacto** (`docker inspect <nombre> --format '{{.Id}}'`) cuando hay nombres que comparten prefijo. Y `docker events --since` sin `--until now` se queda escuchando para siempre.

### Validación antes de clase
Antes de tocar la infraestructura de base (agrandar el swap, cambiar `swappiness`), se corrieron tres pruebas de carga crecientes. La más pesada simuló **50 clientes**, más que los 30 alumnos reales, cada uno pidiendo el dashboard y sus 3 queries PromQL cada 3 segundos. Resultados:
- Grafana llegó a un pico de 817 MB, el 55% de su nuevo límite.
- El swap tocó el 0% en el peor momento, pero **se recuperó solo** al cortar la carga.

Con el arreglo en la capa de aplicación alcanzó.

### Lecciones
- **No toda métrica al límite es un incidente:** misma familia de síntoma, uno real y uno inofensivo.
- **Validá con carga realista antes de cambiar infraestructura.**
- **Con ingesta por push (OTLP), las ventanas de `rate()` tienen que ser bastante más grandes que el intervalo de envío.** `[1m]` devolvía vacío y `[5m]` funcionaba.

---

## 3. `/srv` llenándose: OpenSearch sin retención (20/09)

### Síntoma
`/srv` subía en línea recta: de 53% a 90% en 9 días. El trigger cruzó el 80% y el 90% sin avisar a nadie (otra vez falló el canal, no la detección).

### Causa raíz
El contenedor de OpenSearch tenía **9,2 GB en su capa de escritura**, porque el Demo no le monta un volumen y escribe en la capa efímera del contenedor. 9,2 GB en 9 días es ~1 GB por día, exactamente la pendiente del gráfico. Los logs de los 19 servicios entran y nunca salen: no hay política de retención.

### El piso
Las imágenes (~13,8 GB) más el build cache (2,6 GB) ocupaban **el 55% del disco antes de guardar un solo dato de telemetría**.

### Opciones
- `docker builder prune -af` libera ~2,6 GB sin riesgo, porque la VM no compila nada.
- `docker volume prune -f` borra los volúmenes huérfanos que deja cada `down`/`up` (Prometheus y OpenSearch usan volúmenes anónimos).
- **La solución de fondo es definir la retención de OpenSearch:** un cron que borre índices viejos o una política ISM con rollover. Con 2 días, el disco se estabiliza en ~65%.
- Un `down`/`up` libera el espacio pero pierde la historia, y el disco se vuelve a llenar en ~2 semanas. Es un parche, no una solución.

### Lecciones
- **Un sistema sin retención no tiene capacidad, tiene fecha de vencimiento.**
- Lo que crecía no aparecía en `docker volume ls`, porque vivía en una capa efímera. La retención real era el tiempo de vida del contenedor.
- **Es la tercera vez que aparece la misma lección de "deuda operativa":** Jaeger pierde trazas porque nadie le dio disco, Prometheus pierde historia porque nadie nombró su volumen, y el disco se llena porque nadie definió qué borrar.
