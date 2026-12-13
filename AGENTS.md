# Trabajo en PokemonAILab

- Usa la fase activa y su criterio de aceptación en [PROJECT_STATE.md](PROJECT_STATE.md) y [ROADMAP.md](ROADMAP.md). Actualiza el estado con resultados observados y deja explícita cualquier verificación pendiente antes de iniciar la fase siguiente.
- Mantén la lógica de emulación detrás de `pokemonailab.emulators`. El modo humano sólo accede a pantalla y botones. La lectura de memoria interna y los checkpoints corresponden al laboratorio. Todas las acciones de juego pasan por botones virtuales.
- Trabaja con exportaciones locales de Playback. Protege el cartucho, sus partidas y la copia original. Mantén ROM, BIOS, partidas, estados, capturas de juegos, datos de ejecución, credenciales y material protegido fuera del historial público.
- Usa recursos sintéticos generados por las pruebas para la integración pública. Verifica las versiones, compatibilidad y licencias antes de incorporar dependencias y registra las decisiones relevantes en `docs/adr/`.
- Ejecuta `python -m pip check`, `python -m pytest -q` y `python scripts/check_git.py`. Revisa el diff preparado antes de cualquier publicación. Registra pruebas de regresión cuando cambie el comportamiento.
- Usa español de España para la documentación y los mensajes destinados al usuario. Mantén las operaciones locales por defecto. Solicita autorización para consultas asistidas, costes externos o escrituras de cartuchos físicos.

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

## Objetivos comunes de las once ediciones

- Leer [docs/OBJETIVOS_TRANSVERSALES.md](docs/OBJETIVOS_TRANSVERSALES.md) para los requisitos multigeneracionales, iniciales antes de la primera medalla, Pokédex viviente, custodia, entrenamiento, transferencia y glitches. Aplicar sus requisitos según la fase activa, sin cambiar los criterios de aceptación previos.
- Para los benchmarks ciegos, separar el proceso explorador del supervisor y evaluador; impedir acceso del explorador al catálogo, recetas, oráculos y documentación de referencia. Registrar la procedencia del conocimiento y distinguir reproducción guiada de descubrimiento autónomo.
