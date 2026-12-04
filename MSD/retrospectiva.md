# Retrospectiva: primera edición (3er bimestre 2026)

> Borrador. Junta los resultados de la encuesta de fin de curso, lo que pasó con los laboratorios y las notas sobre cómo se armó la materia.

## La cursada en números

- **8 clases** de 3 horas, del 10/08 al 19/10, más el examen final escrito del 26/10.
- **~30 alumnos** del último año de la Licenciatura en Ciencias de la Computación. Empezaron ~40, terminaron ~30.
- **5 laboratorios** sobre herramientas reales: monitoreo en Internet (DownDetector, ThousandEyes), Zabbix (2 partes), OpenTelemetry (trazas) y el OpenTelemetry Demo (recorrido y simulacro de incidentes).
- **1 clase con invitados** de la industria: retail, energía y banca. También hubo una visita a la UTI, el área de infraestructura de la facultad.
- Los feriados y los paros dejaron algún tramo de hasta dos semanas sin clase.

## Qué dijeron los alumnos

Encuesta anónima en el campus: **25 respuestas**, alrededor del 83% del curso.

| Indicador | Promedio |
|---|---|
| Recomendaría el curso (1-10) | **9,4**: 16 de 25 pusieron 10, ninguno menos de 7 |
| Evaluación global (1-10) | **8,9** |
| Claridad de las clases (1-5) | 4,8 |
| Espacio para preguntar y participar (1-5) | 4,7 |
| Material y slides (1-5) | 4,6 |
| Guías de laboratorio (1-5) | 4,6 |
| Visita de la industria (1-5) | 4,5 |
| **Funcionamiento técnico de los labs (1-5)** | **3,9**: la nota más baja |

**Duración y formato**
- Duración total (8 clases): justa para 16, más larga para 9, más corta para nadie.
- Teoría vs. práctica: bien para 14, **más laboratorio para 8** y más teoría para 3.
- Dificultad de los labs: adecuada para 24 de 25.

**Lo más valorado:** OpenTelemetry y trazas, IA y agentes, Zabbix y las charlas de la industria. El lab que más aprendizaje dejó fue el del **Astronomy Shop** (10 menciones), seguido por OpenTelemetry (9) y Zabbix (6). Varios dijeron que el último día, el del simulacro de incidentes, fue lo mejor del curso. También se valoró la preparación, los links y referencias, y que los labs usaran herramientas que se usan en la industria.

**Temas para ampliar**, como porcentaje de quienes respondieron sobre cada tema:
- Lab de OpenTelemetry: 69%.
- Lab de Zabbix, parte 2: 47%.
- Teoría de sesiones y trazas: 38%.

**Temas para acortar:**
- Analistas de mercado: 41%.
- Arquitectura de aplicativos (Stack TI): 35%.
- RUM y monitoreo sintético: 33%.

Logs y Chaos Engineering dividen opiniones: algunos los recortarían y otros los ampliarían.

**Temas nuevos pedidos:** Kubernetes y contenedores, herramientas comerciales, lenguajes de consulta (PromQL, LogQL), manejo de grandes volúmenes de métricas, diagnóstico asistido por IA y monitoreo de agentes y LLMs.

## Qué funcionó

- **Labs con herramientas reales sobre infraestructura real**, y no simulaciones. Es lo más valorado.
- **El simulacro de incidentes** del Día 8: los alumnos investigaban sin saber qué flag estaba activa, y se revelaba al final.
- **Las charlas de la industria y la visita a la UTI**, con pedido explícito de mantenerlas y de darles más tiempo.

## Qué no funcionó

- **Poco tiempo para los labs.** Es el reclamo más repetido: muchas veces quedaban entre 15 y 30 minutos, y había que elegir entre escuchar la teoría o hacer el lab. Algunas clases teóricas se estiraron y se comieron ese tiempo.
- **Los labs solo se podían hacer en la facultad.** Al menos 10 comentarios piden poder terminarlos en casa, sobre todo quienes trabajan o viven lejos.
- **Horario:** terminar cerca de las 22 pesa para quienes trabajan. Pasar la clase al viernes a la noche no parece una mejora clara.
- **Slides:** para algunos tenían demasiada información, mientras otros pedían más detalle para estudiar en casa.
- **El prerrequisito de Redes** parece poco necesario: promedio 4,1 sobre 10. Arquitectura de Sistemas Operativos podría alcanzar.

## Para la próxima edición

Hay tres caminos para darles más lugar a los laboratorios, cada uno con su costo:

| Camino | A favor | En contra |
|---|---|---|
| Más tiempo de lab en clase, recortando teoría (analistas, Stack TI, RUM) | No requiere infraestructura y coincide con lo que piden los alumnos | Compite con temas que igual valoran |
| Labs que se puedan terminar en casa (instructivo o acceso remoto) | Es lo más pedido y resuelve el problema de quienes trabajan | Hay que exponer o replicar el entorno, y el soporte se complica |
| Entregable o TP final en lugar del examen | Lo piden varios y aprovecha los labs ya armados | Cambia la evaluación y aumenta el tiempo de corrección |



Del lado de la infraestructura, las lecciones están en [Construccion de Labs](02.%20Construccion%20de%20Labs/): dimensionar antes de la primera práctica, configurar un canal real de alertas y definir la retención de datos.

### Actualizar el stack de los labs

Para cada herramienta: probar la versión nueva en una VM aparte, revisar los labs contra ella y recién después tocar el entorno del curso.

**Zabbix 8.0 LTS** (salió en noviembre de 2026; en 2026 usamos 7.0 LTS)
- [ ] Probar en una VM de prueba.
- [ ] Decidir si se migra el servidor actual o se instala uno nuevo. Instalar desde cero tiene la ventaja de arrancar con la base limpia y el dimensionamiento correcto desde el primer día.
- [ ] Novedades que pueden valer la pena para la materia:
  - **APM con OpenTelemetry:** el proxy recibe trazas por OTLP/gRPC, las guarda en ClickHouse y se pueden ver y usar en triggers. Podría unir los labs de Zabbix y de OTel.
  - **Procesamiento de eventos complejos:** correlaciona eventos, separa causas de síntomas y reduce alertas duplicadas. Encaja con la clase de centralización de alertas y RCA.
  - **Servidor MCP:** permite que agentes de IA consulten Zabbix respetando los permisos del usuario. Encaja con la clase de agentes.
  - ClickHouse como base para el historial (rendimiento y espacio), export e import de dashboards y templates nuevos (Kubernetes, Proxmox VE, MariaDB, uso de APIs de LLMs).

**OpenTelemetry Collector Contrib** (en 2026: v0.157.0 en el Día 4 y v0.155.0 dentro del Demo)
- [ ] Ver la última versión y sus cambios incompatibles: el Collector sale cada pocas semanas y los cambios incompatibles son frecuentes.
- [ ] Si se cambia de versión, probar el `config.yaml` del Día 4 y el `otelcol-config-extras.yml` del Demo.

**OpenTelemetry Demo / Telescope** (en 2026: `main` de julio, entre la 2.2.0 y la 3.0.0)
- [ ] Probar la última 3.x y revisar las guías de los Días 5 y 8. La 3.0.0 quedó marcada como problemática: usar la 3.1.0 o una posterior (la VM de prueba tenía la 3.0.0).
- [ ] Novedades que pueden valer la pena:
  - **Demo de IA agéntica:** un agente LangGraph con herramientas MCP y caché de respuestas del LLM, instrumentado de punta a punta con OpenTelemetry (convenciones `gen_ai.*`). Sirve para la clase de agentes: cómo se ve una traza de un agente.
  - **Load generator:** la 3.0 lo pasó a k6, pero **la 3.1 volvió a Locust** por un problema de licencias de una dependencia. Hay que revisar si el usuario con navegador (Chromium) sigue comiéndose un core y si conviene dejarlo.
  - **Flags nuevas:** `aiSlowResponse` (LLM lento) y `aiRunawayAgent` (agente en loop), `productCatalogLockContention` y `emitRawPii` (datos personales en checkout/payment, apagada por defecto). Además, el flagd-ui trae un **scheduler que activa flags al azar**, útil para el simulacro de incidentes.
  - **Profiling continuo**, el "cuarto pilar".
  - Atributos `app.*` renombrados a `demo.*`: revisar que las búsquedas de los labs sigan funcionando.
  - Revisar `compose.limits.yaml` contra los servicios nuevos, y las 14 feature flags.

## Cómo se armó la materia

- **El punto de partida:** lo que sabía por experiencia profesional contra lo que había que enseñar en una materia universitaria. La intersección es más chica de lo que parece.
- **Uso intensivo de IA** (Claude, en mi caso) para armar las slides y los labs, y también para diagnosticar los incidentes de la infraestructura.
- **Fuentes:** blogs técnicos, reportes de la industria (SRE Report, DORA) y analistas de mercado. Ver [LECTURAS.md](LECTURAS.md).
- **Ayuda de Muchas Personas**, que fueron revisando las versiones preliminares del curso y dando feedback
