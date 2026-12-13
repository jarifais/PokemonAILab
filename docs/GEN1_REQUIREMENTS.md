# Requisitos funcionales — Pokémon AI Lab Gen I

Estado: requisitos del propietario recogidos en conversación y propuestas técnicas señaladas como tales. No implementados por este documento.

## Objetivos confirmados

| ID | Requisito obligatorio |
|---|---|
| G1-01 | Buscar un ejemplar de cada especie con los cuatro DV a 15, incluido PS derivado 15. |
| G1-02 | Buscar un ejemplar distinto de cada especie con genética shiny compatible con Gen II. |
| G1-03 | Conservar simultáneamente ambas categorías, incluidos Mewtwo, aves legendarias y Mew cuando exista vía válida; nunca sacrificar una por otra. |
| G1-04 | Mientras no exista el perfecto, conservar el mejor ejemplar provisional disponible de cada especie; sustituirlo únicamente por una mejora demostrada, sin eliminar shiny/perfectos ni recursos necesarios para progresar. |
| G1-05 | Evaluar genética con independencia de nivel y entrenamiento. Si la observación no basta, conservar provisionalmente o verificar en rama reversible antes de decidir. |
| G1-06 | Llevar ejemplares objetivo al máximo nivel y desarrollar las cinco estadísticas mediante entrenamiento; investigar niveles superiores a 100 en laboratorio separado. |
| G1-07 | Aprender combate competitivo, anticipar, engañar tácticamente, forzar decisiones desfavorables, controlar estados, desgastar y ganar con equipos inferiores. No limitarse a maximizar daño o resistencia. |
| G1-08 | Investigar glitches y secretos originales reproducibles, sin modificar ROM ni guardados externamente para presentar resultados como descubrimientos naturales. |
| G1-09 | Mantener conocimiento persistente, reutilizable y verificable por edición, y transferir aprendizaje entre generaciones sin mezclar mecánicas. |
| G1-10 | Gestionar partidas independientes e intercambios cuando una especie o una recompensa sea única. Preservar todos los logros confirmados antes de reiniciar. |

## Política de colección

Dos objetivos finales independientes por especie: `perfect` y `shiny_gen2`. Los Pokémon de utilidad para MO, progresión, intercambio, crianza posterior, estrategia o diagnóstico son provisionales o de soporte; nunca se contabilizan como objetivo final por ese mero hecho. La colección objetivo de 151 especies equivale a 302 posiciones lógicas distintas si se demuestra alcanzabilidad de ambas en todas. No prometer que las 302 sean obtenibles en una única partida ni por métodos ordinarios. No confundir una línea evolutiva con especies individuales: conservar un Bulbasaur perfecto y obtener otro para Ivysaur o Venusaur; no evolucionar el último protegido de una especie sin plan.

La comparación de provisionales no debe reducirse necesariamente a suma de DV: un candidato domina a otro si no empeora ningún DV relevante y mejora al menos uno. Cuando haya compromisos, mantener frontera de Pareto dentro de un presupuesto razonable; política propuesta de desempate por rol competitivo, potencial al 100, coste y rareza. La decisión concreta de pesos no está fijada por el propietario; no llamarla una preferencia confirmada. La calidad shiny/perfecto se evalúa por predicados exactos, nunca por ranking. Un shiny con malos DV sigue protegido. Si no se conoce genética exacta, comparar conjuntos de candidatos sin fingir certeza.

### Modelo de datos propuesto (adaptar a código existente)

- Identidad: `specimen_id`, especie/ID interno, edición, idioma, SHA-256 ROM, partida, procedencia, lugar y método; nivel y OT/ID si observables.
- Genética: `dv_attack`, `dv_defense`, `dv_speed`, `dv_special`, `dv_hp`, candidatos compatibles, método de verificación, confianza y evidencia.
- Entrenamiento: nivel, EXP, Stat EXP por atributo exacta o estimada, estadísticas visibles, proyección al 100, estado de recalculado.
- Protección: `perfect_confirmed`, `shiny_confirmed`, `provisional`, `support`, `ambiguous`, `quarantined`; inventario, caja, posición y estado de custodia. Separar banderas de estado de la procedencia.
- Evidencia: hash de checkpoint/guardado, secuencia de entradas, frames, versión del emulador, origen de la afirmación y resultado de reproducción.

Usar un registro persistente con ID estable y operaciones idempotentes. Una copia de checkpoint no convierte el mismo individuo en dos capturas independientes. No cambiar OT/ID, DV, nivel o ubicación externamente para alcanzar objetivos en modo de juego. Etiquetar fixtures sintéticos exclusivamente para pruebas.

### Decisión de captura y descarte

1. Seleccionar especie, variante que falta y método elegible del catálogo.
2. Generar encuentro mediante entradas válidas, verificar especie y nivel; si observación antes de captura insuficiente, capturar y examinar menú. En modo instrumentado se permite oráculo de solo lectura antes de captura, no en modo ciego.
3. Clasificar: si todos los DV son 15, proteger; si cumplen patrón shiny, proteger; si incertidumbre, verificar sin riesgo; si ordinario y mejor candidato, conservar; si inferior, considerar liberar solo después de comprobar inventario, utilidad, rareza y ausencia de protección.
4. Confirmar captura en guardado válido, registrar evidencia y realizar checkpoint. No restaurar un estado anterior a una captura protegida en la línea canónica salvo que esté preservada y el cambio esté controlado.
5. Programar entrenamiento/evolución, no liberar a ciegas, no gastar recursos indefinidamente en rutas de baja alcanzabilidad. Bloquear liberación, intercambio o evolución destructiva de último ejemplar protegido sin una alternativa segura.

## Agente de combate

Propuesta técnica: construir observación de turno (especies, tipos, HP/estados, movimientos observados, PP conocidos, cambios, historial), mantener creencias sobre información oculta y enumerar acciones legales. Evaluar daño esperado y peor caso, probabilidad de KO, críticos, velocidad/orden, precisión, estados y respuestas probables. Utilizar búsqueda de varios turnos, juego adversarial o autojuego con presupuestos, y no asumir conocer las acciones ocultas. Aprender perfiles de oponentes y reevaluar cuando cambian. Considerar parálisis/sueño, recuperación, cobertura, sacrificios calculados, presión de PP, predicción de cambios, cebos de resistencias, ciclos de desgaste y control de tempo. Tácticas como Hiperrayo para rematar solo si la probabilidad compensa el riesgo de recarga. Medir victorias, eficiencia, pérdidas, recursos, diversidad de rivales y decisiones frente a un agente que solo maximiza daño.

Distinguir combate de aventura con objetos, combate link de cartucho y perfiles competitivos consensuados (p. ej. RBY OU de Smogon): las cláusulas externas no son mecánicas nativas. No usar glitches prohibidos, herramientas privilegiadas ni manipulación RNG en competitivo con terceros; ensayarlos en perfiles locales explícitos. Evitar bucles de combate infinito. No equiparar poder genético y pericia: equipos complementarios y movimientos adecuados son imprescindibles.

## Modos de investigación propuestos

- `blind`: observación de píxeles/menú y entradas de mando; sin acceso a código, memoria, tabla de conocimiento externo que revele el descubrimiento ni oráculo. Se pueden usar checkpoints controlados según protocolo.
- `informed`: conocimiento documentado de mecánicas, acciones de juego; mantiene trazabilidad de qué se conocía de antemano.
- `instrumented`: lectura de RAM/SAV y trazas de solo lectura para comprobación, diagnóstico y validación de hipótesis. No confundir sus resultados con descubrimiento autónomo ciego.
- `glitch_lab`: copias aisladas, acciones in-game, límites y rollback. ACE es una forma de manipulación interna y no equivale a obtención ordinaria; no editar binarios/guardados por fuera para simular una captura.

No trasladar conclusiones entre ediciones sin evidencia. Cada experimento registra ROM, hash, versión de emulador, inicialización, modo, entradas, estado inicial/final y criterio de éxito. Ante un evento desconocido, conservar prueba y buscar reproducción, no asignar significado automáticamente.
