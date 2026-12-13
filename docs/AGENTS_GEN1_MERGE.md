# Bloque para fusionar en AGENTS.md — Pokémon AI Lab Gen I

## Contexto permanente de Gen I

Antes de trabajar en Pokémon Rojo, Azul o Amarillo, leer `docs/GEN1_REQUIREMENTS.md` y, según la tarea, `docs/GEN1_RESEARCH.md`, `docs/GEN1_ENCOUNTERS.md`, `docs/GEN1_GLITCHES.md`, `docs/GEN1_VALIDATION.md` y `docs/GEN1_SOURCES.md`. No sustituir instrucciones de repositorio preexistentes sin autorización; si existe conflicto, informar y resolver explícitamente.

- Objetivos de colección independientes: un perfecto (cuatro DV 15) y un shiny compatible con Gen II por especie cuando sea posible; conservar ambos y el mejor provisional hasta lograr el perfecto. Nunca sacrificar shiny/perfectos al evolucionar, reiniciar, liberar o intercambiar sin preservación verificada.
- Separar genética, EXP, Stat EXP y estadísticas visibles. No aplicar mecánicas de otras generaciones. Verificar cálculos y predicados con tests.
- Distinguir restricciones habituales del RNG de imposibilidad demostrada; catalogar por ROM, edición, idioma y método; Torre Pokémon es una excepción documentada. No asumir que todas las combinaciones son equiprobables.
- Desarrollar estrategia de combate, predicción y control, no solo maximización de daño. Separar perfiles de reglas y no usar información privilegiada en evaluaciones de competencia.
- Separar descubrimiento ciego (píxeles y mando), conocimiento documentado, oráculo de solo lectura y laboratorio de glitches. No presentar manipulación externa de memoria/ROM/SAV como captura, hallazgo o entrenamiento natural.
- Mantener ROM originales inmutables, fuera de Git; no publicar ROM, guardados ni datos privados. Glitches y ACE solo en copias aisladas con recuperación; registrar procedencia y efectos secundarios. No escribir en cartucho físico ni promocionar experimentos a partida principal sin autorización.
- Evidencia reproducible: hash ROM, versión emulador, checkpoint, acciones/frames, resultados y pruebas; etiquetar evidencia externa, hipótesis y verificación ES por separado. No afirmar experimentos no ejecutados.
- Inspeccionar arquitectura y estado Git antes de editar. Conservar código/tests existentes, implementar incrementalmente y comunicar cambios, pruebas, fallos y pendientes. No realizar commits/push ni acciones destructivas sin ajustarse a autorización e instrucciones actuales.
