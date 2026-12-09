# Trabajo en PokemonAILab

- Usa la fase activa y su criterio de aceptación en [PROJECT_STATE.md](PROJECT_STATE.md) y [ROADMAP.md](ROADMAP.md). Actualiza el estado con resultados observados y deja explícita cualquier verificación pendiente antes de iniciar la fase siguiente.
- Mantén la lógica de emulación detrás de `pokemonailab.emulators`. El modo humano sólo accede a pantalla y botones. La lectura de memoria interna y los checkpoints corresponden al laboratorio. Todas las acciones de juego pasan por botones virtuales.
- Trabaja con exportaciones locales de Playback. Protege el cartucho, sus partidas y la copia original. Mantén ROM, BIOS, partidas, estados, capturas de juegos, datos de ejecución, credenciales y material protegido fuera del historial público.
- Usa recursos sintéticos generados por las pruebas para la integración pública. Verifica las versiones, compatibilidad y licencias antes de incorporar dependencias y registra las decisiones relevantes en `docs/adr/`.
- Ejecuta `python -m pip check`, `python -m pytest -q` y `python scripts/check_git.py`. Revisa el diff preparado antes de cualquier publicación. Registra pruebas de regresión cuando cambie el comportamiento.
- Usa español de España para la documentación y los mensajes destinados al usuario. Mantén las operaciones locales por defecto. Solicita autorización para consultas asistidas, costes externos o escrituras de cartuchos físicos.
