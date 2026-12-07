# Monitoreo de Sistemas Distribuidos

Material completo de la materia **Monitoreo de Sistemas Distribuidos**, dictada por primera vez en el 2º cuatrimestre de 2026 en el Departamento de Computación de la Facultad de Ciencias Exactas y Naturales (UBA).

La idea de publicarlo es que cualquiera pueda **reutilizarlo, adaptarlo y mejorarlo**: otros docentes, alumnos que quieran repasar, o equipos que necesiten una introducción ordenada al monitoreo y la observabilidad.

## In English

Complete material for **Distributed Systems Monitoring** (*Monitoreo de Sistemas Distribuidos*), a final-year undergraduate course in Computer Science at the University of Buenos Aires (FCEyN-UBA), first taught in 2026. **All content is in Spanish.**

The course covers why distributed systems fail and how those failures are detected, diagnosed and prevented: from classic monitoring (metrics, thresholds, SNMP, logs) to observability, OpenTelemetry, SRE (SLIs, SLOs, error budgets), capacity planning, chaos engineering, and AIOps and AI agents.

What you'll find here:
- **Slides** for 8 three-hour classes (PDF and editable PPTX).
- **Hands-on labs** with open-source tools: Zabbix, the OpenTelemetry Collector, and the OpenTelemetry Demo (Astronomy Shop) with Jaeger, Prometheus, Grafana and OpenSearch, including an incident simulation driven by feature flags.
- **How the lab environments were built**, with configs, scripts and real postmortems of what broke during the course.
- The **final exam** with reference answers, and a **retrospective** with the results of the student survey.

Content is licensed under CC BY-SA 4.0, and code under MIT. Feedback and contributions are welcome.

## Para quién es

- **Alumnos:** último año de la Licenciatura en Ciencias de la Computación. Se asume que ya cursaron Teoría de las Comunicaciones (plan viejo) o Redes de Comunicaciones y Cómputo Distribuidos (plan nuevo).
- **Formato original:** 8 clases presenciales de 3 hs (teoría + laboratorio), y un examen final escrito.
- **Stack:** open source (Zabbix, Prometheus, Grafana, OpenTelemetry, Jaeger, OpenSearch), con referencias a herramientas comerciales y al landscape de la CNCF.

## Programa

- **Objetivo:** entender por qué fallan los sistemas distribuidos y cómo se detectan, diagnostican y previenen esas fallas, desde el monitoreo clásico hasta la observabilidad, SRE y AIOps.
- **Cursada:** un bimestre, 8 clases semanales de 3 hs (2 hs de teoría + 1 h de laboratorio), presencial.
- **Evaluación:** examen final escrito e individual: 20 preguntas de múltiple choice + 6 preguntas abiertas.
- **Programa y aula completa:** [Campus Exactas](https://campus.exactas.uba.ar/course/view.php?id=952). En la pantalla de ingreso, tocá **"Entrar como persona invitada"**.

## Contenido

```
MSD/
├── 01. Clases/                slides de cada día (PDF + PPTX editable)
├── 02. Construccion de Labs/  cómo se armaron los entornos de Zabbix y OpenTelemetry, y qué se rompió
├── 03. Labs/                  guías de laboratorio para alumnos (PDF + Word editable)
├── 04. Examen/                examen final tomado (dos temas) y respuestas de referencia
├── LECTURAS.md                lecturas y reportes recomendados, por día
└── retrospectiva.md           qué funcionó, qué no y qué cambiar, con los resultados de la encuesta
```

### Clases

| Día | Fecha | Temas | Lab | Video |
|---|---|---|---|---|
| [1](01.%20Clases/dia-1/) | 10/08 | Introducción, categorías de monitoreo, ¿por qué fallan las cosas?, métricas | [Monitoreo en Internet](03.%20Labs/Lab1-dia1-internet/) | [▶ Clase 1](https://youtu.be/mGyJ9DAtW-E) |
| [2](01.%20Clases/dia-2/) | 24/08 | SNMP, Stack TI (parte 1), logs | [Zabbix, parte 1](03.%20Labs/Lab2-zabbix/) | — |
| [3](01.%20Clases/dia-3/) | 31/08 | Perspectiva del usuario, métricas de negocio, centralización de alertas (MoM) | [Zabbix, parte 2](03.%20Labs/Lab2-zabbix/) | — |
| [4](01.%20Clases/dia-4/) | 07/09 | Sesiones y trazas, OpenTelemetry, MoM (parte 2) | [OpenTelemetry: trazas](03.%20Labs/Lab3-otel-collector/) | — |
| [5](01.%20Clases/dia-5/) | 14/09 | SRE, algoritmos (baseline, anomalías, forecasting), capacity planning, observabilidad | [OTel Demo: recorrido](03.%20Labs/Lab4-otel-telescope/) | — |
| [6](01.%20Clases/dia-6/) | 28/09 | Chaos Engineering, empresas, AIOps | — | — |
| [7](01.%20Clases/dia-7/) | 05/10 | Visitas de empresas: responsables de monitoreo y operaciones de retail, energía y banca | — | — |
| [8](01.%20Clases/dia-8/) | 19/10 | Landscape de herramientas, analistas de mercado, agentes y monitoreo | — | — |
| [Examen](04.%20Examen/2026-2C/) | 26/10 | 20 preguntas de múltiple choice + 6 preguntas abiertas, dos temas equivalentes | — | — |

## Cómo usarlo

- **Para dictar la materia:** las slides siguen el orden en que se dieron las clases. Los labs de Zabbix y OpenTelemetry necesitan un servidor compartido; en [`02. Construccion de Labs/`](02.%20Construccion%20de%20Labs/) está cómo armarlos.
- **Para estudiar por tu cuenta:** el lab del Día 1 no necesita infraestructura. El de OTel Demo lo podés levantar en tu máquina con Docker (ver la [documentación oficial](https://opentelemetry.io/docs/demo/)).
- Las guías de lab traen las IPs del entorno de la facultad. Reemplazalas por las de tu entorno.

## Contribuir

Correcciones, mejoras o labs nuevos son bienvenidos: abrí un *issue* o mandá un *pull request*. Si lo usás en otra institución, contame. Me interesa saber cómo te fue.

## Licencia

- **Contenido** (slides, guías de laboratorio, examen y textos): [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es). Podés usarlo, adaptarlo y redistribuirlo, también con fines comerciales, siempre que cites la fuente y compartas lo que derives bajo la misma licencia. Texto completo en [LICENSE](../LICENSE).
- **Código** (configs, scripts y ejemplos): [MIT](../LICENSE-CODE).
- **Material de terceros:** los reportes y papers incluidos en las carpetas de las clases conservan la licencia de sus autores. No están cubiertos por las licencias de arriba.

## Autor

Jorge Xifra, Departamento de Computación, FCEyN-UBA.
