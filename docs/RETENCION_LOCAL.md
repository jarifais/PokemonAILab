# Retención local y sincronización

Decisión de Antonio, 25 de diciembre de 2026: no acumular instaladores, versiones antiguas o archivos generados sin utilidad. [Rama de desarrollo de la fase 2](https://github.com/jarifais/PokemonAILab/tree/codex-supervisor/pokemonailab), todavía no aceptada como fase cerrada.

- GitHub es la referencia del código, las pruebas y la documentación apta para el repositorio. Antes de retirar una copia local, verificar rama y commit, cambios sin subir y archivos únicos. No confundir historial Git con directorios de ejecución o paquetes instalables.
- Conservar la versión en uso y una vía de vuelta comprobada. Para cada artefacto importante, registrar versión, origen y hash. No replicar cada prueba o cada compilación por defecto.
- No borrar o subir ROM, partidas, checkpoints de emulación, capturas originales, corpus de aceptación o informes con datos privados. No eliminar la única evidencia de una fase abierta. Se pueden limpiar cachés de Python o pytest y los ZIP idénticos, si no son parte del diagnóstico.
- Primero duplicados byte a byte; después artefactos regenerables y versiones sustituidas. Registrar qué se retiró, dónde está lo conservado y espacio recuperado. Si el valor es dudoso o queda una copia única, revisar antes de borrar. Separar espacio de C y D. No tocar otras carpetas ni vaciar toda la papelera para este proyecto.
- Esta política no ejecuta borrado automático. Aplicarla al cerrar cada versión y cuando una revisión detecte acumulación.
