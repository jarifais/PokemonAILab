# Pokémon AI Lab — transferencia de investigación Gen I

**Fecha de revisión:** 13 de diciembre de 2026. **Ámbito:** cartuchos originales españoles de Pokémon Rojo, Azul y Amarillo. Paquete documental; no contiene ROM, guardados, parches ni código ejecutable del juego.

## Incorporación al repositorio

1. Copiar `docs/GEN1_*.md` a la carpeta `docs/` del repositorio `jarifais/PokemonAILab`. Revisar previamente si alguno existe; fusionar en vez de sobrescribir.
2. Incorporar el bloque de `AGENTS_GEN1_MERGE.md` al `AGENTS.md` de la raíz, conservando las instrucciones previas. Si no existe, crear `AGENTS.md` con ese bloque y las instrucciones generales que correspondan. No renombrar a ciegas si ya existe.
3. Abrir la sesión de Codex en el repositorio y utilizar `docs/GEN1_CODEX_HANDOFF.md` como mensaje inicial. Pedir primero un diagnóstico de la arquitectura y un plan de integración; no dar por hecho que las fases previas siguen en el mismo estado.
4. Revisar `git diff`, ejecutar las pruebas existentes cuando haya cambios de código y versionar los documentos. Nunca incorporar ROM o guardados al Git público.

## Índice

| Documento | Finalidad |
|---|---|
| `GEN1_RESEARCH.md` | Mecánicas verificadas, fórmulas, RNG, eventos y correcciones |
| `GEN1_REQUIREMENTS.md` | Requisitos vinculantes y política de colección, combate y aprendizaje |
| `GEN1_ENCOUNTERS.md` | Catálogo de especies, métodos y cobertura de las 151 |
| `GEN1_GLITCHES.md` | Catálogo de investigación y restricciones de seguridad |
| `GEN1_VALIDATION.md` | Plan de desarrollo, experimentos y criterios de aceptación |
| `GEN1_SOURCES.md` | Fuentes, trazabilidad y límites de la verificación |
| `GEN1_CODEX_HANDOFF.md` | Mensaje operativo para Codex y traspaso a la conversación principal |
| `AGENTS_GEN1_MERGE.md` | Bloque propuesto de instrucciones permanentes |

## Estado y límites

La documentación diferencia requisitos del propietario, evidencia bibliográfica/código de referencia e hipótesis. Durante la investigación original no se ejecutaron experimentos con las ROM españolas ni se inspeccionó el repositorio. La incorporación documental posterior sí comprobó el estado de GitHub y publicó el paquete en la rama documental; no validó las ROM ni modificó código. Las referencias a `pret/pokered` corresponden al desensamblado de ediciones de referencia, no certifican automáticamente el comportamiento de cada ROM española. El paquete contiene un catálogo candidato, no una certificación de alcanzabilidad de todas las especies en cada edición.

## Complemento transversal

La especificación [OBJETIVOS_TRANSVERSALES.md](OBJETIVOS_TRANSVERSALES.md) recoge requisitos comunes a las once ediciones y amplía el protocolo de descubrimiento ciego con el benchmark Experience Underflow. Este paquete se incorporó a la rama documental mediante el PR #2; sus resultados experimentales siguen pendientes.
