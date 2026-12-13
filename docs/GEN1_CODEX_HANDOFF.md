# Traspaso operativo a Codex y conversación principal

Este documento recoge decisiones de la investigación Gen I del propietario. No es una orden de sobrescribir el proyecto ni de reiniciar fases aprobadas.

## Mensaje para copiar a Codex

Incorpora la investigación de primera generación de Pokémon AI Lab al contexto permanente del repositorio. Lee los archivos `docs/GEN1_RESEARCH.md`, `docs/GEN1_REQUIREMENTS.md`, `docs/GEN1_ENCOUNTERS.md`, `docs/GEN1_GLITCHES.md`, `docs/GEN1_VALIDATION.md` y `docs/GEN1_SOURCES.md`. Fusiona el bloque `AGENTS_GEN1_MERGE.md` en el AGENTS.md raíz sin perder instrucciones existentes. Si algún archivo ya existe, revisa y fusiona antes de reemplazarlo.

Objetivo: construir una IA que aprenda a jugar, conserve el mejor Pokémon provisional hasta encontrar uno perfecto, busque por separado ejemplares perfectos y shiny para cada especie, proteja ambas categorías incluso para legendarios mediante partidas adicionales e intercambios, entrene al máximo y domine el combate táctico. Investiga glitches originales, secretos y posibilidades del juego sin atribuirse como propios resultados externos o experimentos no ejecutados. Distingue exploración ciega, conocimiento documentado, validación instrumentada y laboratorio aislado de glitches. Preserva las ROM originales y partidas canónicas.

Primero inspecciona el repositorio y el estado de trabajo real. Compara los requisitos con lo ya implementado, detecta contradicciones y dependencias, identifica pruebas, y presenta un plan incremental con archivos afectados, criterios de aceptación y evidencia requerida. No reinicies ni descartes fases anteriores. No presupongas que las ROM españolas comparten direcciones y tiempos exactos con las inglesas. No publiques ROM ni guardados. La lista bibliográfica de encuentros y los glitches requieren comprobación local; no los marques como validados.

Tras aprobar el plan según las instrucciones de la sesión, implementa en incrementos pequeños y ejecuta pruebas. Para cada resultado informa de qué está documentado, qué se ha inferido, qué se ha reproducido y qué queda pendiente. No prometas cobertura o capturas que no se hayan demostrado. La política de conservación tiene prioridad sobre optimizaciones destructivas.

## Para la conversación principal de ChatGPT

Adjuntar el archivo consolidado de transferencia o este paquete y solicitar que se incorpore como especificación revisada, usando los documentos citados como fuente y no repitiendo errores de mensajes anteriores. Los requisitos confirmados son obligatorios; las decisiones arquitectónicas de este paquete son propuestas que deben adaptarse al repositorio real.
