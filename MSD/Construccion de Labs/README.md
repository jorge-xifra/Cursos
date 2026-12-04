# Construcción de Labs

Cómo se armaron los entornos de laboratorio de la materia, qué se rompió durante la cursada y cómo se arregló (Todo con ayuda de mi amigo Claudio ;-) )
Está pensado para quien quiera volver a montarlos, en la facultad o en su casa.

| Carpeta | Entorno | Labs que lo usan |
|---|---|---|
| [`zabbix/`](zabbix/) | Servidor Zabbix 7.0 compartido, con un usuario y un host group por alumno | Días 2 y 3 |
| [`otel/`](otel/) | VM con Docker: un OpenTelemetry Collector compartido y el OpenTelemetry Demo ("Telescope") | Días 4, 5 y 8 |

## Infraestructura usada en 2026

Dos VMs Debian 13 sobre Proxmox, en la red de la facultad:

| VM | Rol | Recursos |
|---|---|---|
| `zabbixmsd` | Zabbix Server 7.0 + MariaDB + Apache | ~4 GB RAM; discos: `/` 6 GB, `/var` 2,5 GB, `/srv` 30 GB |
| `opentelemetrymsd` | Docker: OTel Demo + Collector del Día 4 | 8 vCPU, 16 GB RAM (empezó con 4 vCPU y no alcanzó) |

En las guías, las IPs reales aparecen como `<IP_ZABBIX>` y `<IP_OTEL>`.

## Lo que aprendí (y ayuda leer antes de empezar)

- **Treinta alumnos sobre un servidor compartido es una prueba de carga.** Los dos incidentes graves de Zabbix los causó la propia práctica. 
- **La detección funcionó siempre; lo que faltó fue el canal.** Los triggers de capacidad (internos) se dispararon a tiempo en todos los casos, pero no avisaban. Configurar una notificación real antes de la primera clase.  Igual nada grave. 
- **Las configuraciones por defecto están pensadas para una laptop**, no para un aula: caches de Zabbix, límites de memoria de los contenedores del Demo y retención de datos.
- Cada carpeta tiene un `incidentes.md` con los postmortems: síntomas, causa raíz, arreglo y lección. Eventualmente sirven como casos reales para las clases de Capacity Planning y RCA.

## No está en el repo (a propósito)

Credenciales de alumnos, contraseñas de bases de datos, tokens de API y archivos de VPN. Donde hacen falta, los ejemplos usan `<password>` o `<token>`.
