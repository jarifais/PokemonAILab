# Plan de integración y validación — Gen I

Propuesta para Codex: adaptar nombres, módulos y pruebas al repositorio real. No se han inspeccionado ramas ni ejecutado el software del proyecto en esta sesión. El contexto previo indica PyBoy, captura 160×144, checkpoints y primeras fases de visión; confirmar antes de trabajar. No alterar los hitos ya aprobados sin motivo.

## Secuencia de trabajo

| Fase propuesta | Entregable | Condición de salida |
|---|---|---|
| A | Auditoría del repositorio y entornos | Identificar arquitectura, instrucciones AGENTS, estado Git, tests y hashes de ROM sin publicarlas. |
| B | Modelo genético puro | Fórmulas, decodificación, predicados, enumeración de candidatos y tests unitarios exhaustivos. |
| C | Observador visual y oráculo separado | Lectura estable del resumen, nivel, especie, PS máximos; comparación de modo ciego con oráculo en fixtures. |
| D | Inventario y conservación | Persistencia, protección, sustitución provisional, ambigüedad y rollback comprobados. |
| E | Catálogo de encuentros y RNG | Por ROM/edición, fuentes, costes, evidencia, experimentos piloto y programación de hunts. |
| F | Entrenamiento y evolución | Nivel/Stat EXP, box trick, optimización de recursos y preservación de cada especie. |
| G | Combate | Agente táctico medido contra baselines y perfiles, sin acceso privilegiado indebido. |
| H | Glitches y transferencias | Sandbox y pruebas reproducibles por técnica, sin comprometer partidas principales. |

No convertir estas letras en fases oficiales ni reiniciar automáticamente lo ya implementado. Integrar incrementalmente.

## Pruebas matemáticas mínimas

- Enumerar 0..65535: round-trip bytes y DV; PS 0..15; exactamente 1 perfecto, 8 shiny y ninguna intersección. Probar AD=76 hex, VE=EC hex → 7,6,14,12 y PS=8.
- Probar 8 patrones shiny y vecinos negativos; PS de shiny solo 0 u 8; FF FF perfecto y no shiny.
- Fórmula entera: S=0, 1, 9, 10, 15, 16, 63001, 63002, 65535; valores q válidos, saturación, monotonía. Comparar contra implementación de referencia y lecturas reales. Rechazar entrada fuera de rango o marcar modo glitch.
- Pikachu al 50, S=0, A=12 → 72; A=15 → 75. Al 50 con S máxima →106; al 100 A=15 S=0 →145 y S máxima →208. PS al 50 perfecto 110/141, al 100 210/273.
- Enumerar cada DV para todas las bases y niveles normales relevantes: reconstrucción exacta desde nivel 50 con S=0, ambigüedad admitida por debajo; los verdaderos DV nunca quedan excluidos por un redondeo incorrecto. Intersección de observaciones de caramelos sin combate. No inferir S exacta a partir de techo visible.
- EXP y Stat EXP separadas; vitaminas, reparto, combate al 100 y PC. Una evolución o intercambio ordinario conserva DV; comprobar cambio de stats base. No interpretar cambios temporales de combate como DV.

## Experimentos por edición

Registrar `run_id`, SHA256 ROM, versión de emulador, hardware emulado, idioma, método, mapa/ranura, coordenadas, entradas con frame, checkpoint hash, estado RNG cuando autorizado, especie, nivel, bytes DV antes/después si accesibles, resultado, duración, errores y versión del agente. Guardar datos crudos de forma local; versionar solo manifiestos y fixtures autorizados.

| Experimento | Diseño | Evidencia esperada |
|---|---|---|
| E01 | Ruta 1: comparar tasa, Add/Sub y ranuras; variar frame y entrada | Tasa teórica 25/256 en referencia, distribución medida e intervalos; comprobar tablas ES. |
| E02 | Comparar encuentros por paso en hierba/cueva/surf y pesca | Histograma DV 65536 bins; distinguir método, tasa, versión y condiciones de lag. |
| E03 | Torre Pokémon con Scope Silph; controles por paso fuera de torre y sin objeto | Segunda tirada observada en instrumentado, genética final coincide con captura; reproducción shiny/perfecto si se obtiene. |
| E04 | Mewtwo/aves/Snorlax e iniciales/regalos/NPC/casino/fósiles | Checkpoint antes de generar, diversificación de entradas, protección de captura, registrar tasa. |
| E05 | Intercambio ordinario Gen I–II de un shiny latente y uno no shiny | DV invariantes; apariencia Gen II coherente; retornar sin movimientos incompatibles. |
| E06 | Entrenamiento de dos ejemplares genéticamente iguales | Diferencias por Stat EXP a mismo nivel; nivel 100 y box trick; techo igual si S llega al máximo. |
| E07 | Glitches de nivel, Mew, MissingNo., Ditto y fósiles | Procedimiento y control específicos; ningún resultado se da por hecho sin repetición. |
| E08 | Combate contra agente codicioso y perfiles variados | Resultados con semillas independientes, métricas por matchup y revisión de decisiones. |

En E04, conservar el estado anterior en una copia experimental; variar momentos y entradas de forma reproducible. Una secuencia idéntica desde checkpoint idéntico suele repetir el resultado: aumentar diversidad, no sumar intentos duplicados como independientes. No afirmar que se puede comprobar DV pre-captura por píxeles si no hay suficiente información.

## Evaluación estadística

Usar `n` intentos efectivos y `k` éxitos por método; reportar tasa observada e intervalo de confianza. Cero éxitos no demuestra imposibilidad: para muestras independientes, límite superior unilateral al 95 % aproximado `3/n` (exacto `1-0.05^(1/n)`). Para una hipótesis de uniforme, la probabilidad de al menos un éxito es `1-(1-p)^n`; calcular con `log1p/expm1` cuando sea útil. Un experimento corto sin perfectos o shinies no invalida el método. Si hay correlación, analizar estados únicos y usar diseño adecuado; no aplicar intervalos IID sin justificarlo. Para demostrar imposibilidad, analizar alcanzabilidad de estados y temporizado con supuestos explícitos, no solo muestreo. Registrar presupuesto de CPU, tiempo, almacenamiento y cobertura por especie.

## Pruebas de custodia y seguridad

- Perfecto y shiny de una misma especie coexisten; ni suma DV ni mejora de nivel puede provocar eliminación de uno.
- Una mejora domina al provisional y lo reemplaza solo tras confirmación y verificación de copia. Mantener el último ejemplar útil o necesario para intercambio/evolución.
- Restaurar checkpoint previo a un legendario no destruye una captura protegida. Partidas paralelas y registro de custodia sobreviven a reinicio.
- Simular fallo al guardar, disco lleno, corrupción, entrada repetida, clasificación incierta, pérdida de emulador y rollback. No confirmar logro hasta persistencia comprobada.
- Probar que el modo ciego no puede acceder a oráculo, código de referencia ni datos prohibidos; las trazas instrumentadas están separadas.
- Cero escrituras externas en ROM o cartucho; cualquier cambio real de guardado experimental procede de juego en entorno aislado. No subir ROM, guardados ni dumps a Git.

## Definition of done

Cada módulo entrega tests automatizados, documentación de decisiones, referencias de versiones, pasos reproducibles, límites y resultados reales. La etiqueta `verified_es` solo se asigna a pruebas completadas sobre la ROM española identificada. Las afirmaciones bibliográficas quedan `documented_external`, las inferencias `derived`, las no demostradas `hypothesis`. No afirmar que se han capturado 151×2 Pokémon ni que se han descubierto glitches cuando solo hay fixtures o documentación.
