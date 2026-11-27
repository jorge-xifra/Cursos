# Backstage: cómo reproducir los laboratorios

> En construcción. Esta carpeta junta lo que no se ve en las slides: cómo se montaron los entornos, qué se rompió y cómo se arregló.

## Entornos usados en 2026

| Lab | Entorno | Notas |
|---|---|---|
| Zabbix (Días 2-3) | 1 servidor Zabbix compartido, cada alumno con su usuario y su host | Con ~35 hosts apuntando al mismo server hubo que ajustar la config cache |
| OTel Collector (Día 4) | `otelcol-contrib` compartido en una VM Debian | Ojo con los choques de puertos si convive con el OTel Demo |
| OTel Demo / "Telescope" (Días 5-6) | OpenTelemetry Demo 2.2.0 con Docker Compose, VM de 8 vCPU / 16 GB | Levantarlo al menos 5 minutos antes de la clase (el servicio `ad`, en Java, tarda en arrancar) |

## Pendiente de subir

- [ ] `compose.limits.yaml` (límites de recursos; sin él Grafana se queda sin recursos)
- [ ] `start.sh` / `stop.sh` (por qué no usar `make start` / `make stop`)
- [ ] `.env.override` (retención de Jaeger: `MEMORY_MAX_TRACES`)
- [ ] Cambios en `grafana.ini` para acceso anónimo como Viewer con edición de paneles y Explore habilitados
- [ ] Setup del servidor Zabbix
- [ ] Guías docentes de los labs
- [ ] Lab del Día 6 (incidente con feature flags de flagd) y la validación de las 14 flags
- [ ] Problemas conocidos y gotchas: retención de trazas, volúmenes anónimos, nombres de métricas según la versión de las semantic conventions
- [ ] Postmortems de los incidentes del propio lab
- [ ] Notas de migración a OTel Demo 3.x
