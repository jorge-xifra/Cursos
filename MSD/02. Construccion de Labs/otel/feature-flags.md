# Feature flags del Demo: qué hace realmente cada una

El OpenTelemetry Demo trae 14 feature flags (en flagd, desde `/feature/`) para provocar incidentes. Para el simulacro de incidentes las probamos **una por una** sobre el entorno real, el 13/09/2026, midiendo en Grafana y Jaeger. Varias no se comportan como sugiere su nombre.

## Línea de base (sistema sano)

- Throughput: `frontend-proxy` ~23 req/s, `frontend` ~19, `product-catalog` ~7, `cart` ~2,6.
- Errores: ~0,002 req/s en payment, ad, recommendation y fraud-detection. Es el stream gRPC contra flagd, que se reconecta. **Un sistema sano no tiene tasa de error cero.**
- `ad`: p95 ~2 ms, CPU de la JVM 0,02%.

## Resumen

| Flag | Qué pasa realmente | Cómo se ve | ¿Sirve? |
|---|---|---|---|
| **cartFailure** 100% | La orden **se confirma** y falla el `EmptyCart` posterior. El usuario solo nota que el carrito no se vacía | cart y checkout pasan a ser los servicios con más errores. El mensaje habla de Redis, no de la flag. **El span trae `feature_flag.key=cartFailure`**: la flag se delata sola | ✅ Para mostrar la mecánica |
| **paymentUnreachable** | La llamada nunca sale de checkout: es un error de **DNS** (*"produced zero addresses"*), no un timeout | **En `payment` no aparece nada.** Los más errores los tienen frontend > checkout > frontend-proxy | ✅ El que más errores tiene no es el que está roto |
| **adHighCpu** | CPU de la JVM de `ad`: 0,02% → 45% | p95 sube apenas 3 ms, sin errores. **Ningún dashboard lo muestra**: solo Explore con `jvm_cpu_recent_utilization_ratio` | ✅ La observabilidad termina donde termina la instrumentación |
| **adManualGc** | El garbage collector a 160 por minuto | **p50 de `ad` en 2 s, p95 en 8,8 s.** La CPU *baja*. No es equivalente a adHighCpu | ⚠️ No más de 5 minutos |
| **intlShippingSlowdown** 10s | El envío tarda **exactamente 10 s**, solo si el país no es EE.UU. Sin errores | **p50 3 ms, p95 7 ms (¡sano!), p99 11,5 s.** Con los dashboards que hay es invisible. Se encuentra en Jaeger con **Min Duration=5s** | ✅✅ **La mejor**: el p95 miente. Pedí una compra a mano con un país ≠ EE.UU. (el load generator compra siempre en Mountain View) |
| **productCatalogFailure** | HTTP 500 **solo para un producto** (`OLJCESPC7Z`) | Error rate de product-catalog: 4,5%, así que **un umbral del 5% no dispara**. Es el **único** incidente que da un HTTP 500 | ✅ Gancho a SLI/SLO |
| **imageSlowLoad** 10s | Las imágenes no cargan (Envoy aplica el delay vía header) | **Cero señal en el backend**: la ruta de imágenes estáticas no genera spans | ✅ RUM vs. backend |
| **paymentFailure** 25% | Falla el cobro de forma intermitente | Acá **payment sí aparece**, al revés que paymentUnreachable. 3 de cada 4 trazas están sanas: abrir una sola traza engaña | ✅ |
| **recommendationCacheFailure** | Fuga de memoria (RSS de 74 a 140 MB) | El contenedor entra en **crash loop** a los ~4 minutos (3 instancias en 9 minutos). El escenario oficial pide ~10 minutos de rampa: hay que subir su límite de memoria | ⚠️ Prenderlo antes de la clase |
| **kafkaQueueProblems** | Problema en la cola de back-office | **Tarda ~7 minutos.** Errores en `accounting` y fraud-detection lento. Las métricas de lag de Kafka **quedan en 0**. La ruta del usuario sigue intacta | ⚠️ Lento de arrancar |
| **emailMemoryLeak** | Fuga en el servicio `email` (Ruby) | p95 de 7 a 680 ms. El SDK de Ruby **no exporta métricas de runtime**: la fuga es inobservable como memoria | ⚠️ Ejemplo de cobertura |
| **adFailure** | **No hace nada** (probado dos veces) | — | ❌ |
| **failedReadinessProbe** | **No hace nada** con Docker Compose: un readiness probe solo importa en Kubernetes | — | ❌ |
| **loadGeneratorFloodHomepage** | No se probó a propósito: puede tumbar la VM | — | ❌ |

## Casos usados en el simulacro (Día 8, 19/10/2026)

En este orden: **productCatalogFailure**, **cartFailure 100%**, **kafkaQueueProblems**, **adHighCpu** y **paymentFailure 25%**. Las notas del orador de las slides del [Día 8](../../01.%20Clases/dia-8/) tienen el guion de cada caso. Con poco tráfico, paymentFailure al 25% midió ~35%.

Candidatos para la próxima edición: **intlShippingSlowdown** (el p95 miente), **paymentUnreachable** (el que más errores tiene no es el culpable) e **imageSlowLoad** (RUM vs. backend).

## La vista Advanced (`/feature/advanced`)

Muestra y **edita** el JSON completo de flagd. Hacé una copia antes de tocarlo: el botón Save escribe el archivo real. Algunas cosas solo se ven ahí:
- **El toggle de `productCatalogFailure` no cambia la variante por defecto: reescribe la regla de targeting** para un `product_id`. Por eso falla un solo producto. El incidente es configurable: se puede apuntar a otro producto o invertir la regla para que falle todo menos uno.
- `paymentFailure "90%"` vale en realidad **0.95**, mientras que `cartFailure "90%"` vale 0.9. Es un bug de etiqueta del proyecto: no te creas el nombre.
- Las unidades son inconsistentes: `imageSlowLoad "10sec"` = 10000 (milisegundos) y `intlShippingSlowdown "10sec"` = 10 (segundos).
- `kafkaQueueProblems` y `loadGeneratorFloodHomepage` no son booleanas: `"on": 100` es una intensidad.

## Mecánica en Jaeger

- **Buscar por `error=true` devuelve 0 resultados**, igual que `otel.status_code=ERROR`, porque el status de OTLP es un campo y no un atributo indexado. Usá Service + Operation y mirá el indicador "N Errors".
- `Min Duration` sí funciona, y es la única forma de encontrar intlShippingSlowdown.

Documentación oficial de las flags: <https://opentelemetry.io/docs/demo/feature-flags/>. Incluye un escenario guiado con `recommendationCacheFailure`.
