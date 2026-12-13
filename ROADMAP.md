# Hoja de ruta

Las fases se validan en orden. Cada cierre adjunta pruebas unitarias, de integración y de regresión, un informe con resultados medidos, documentación técnica y las decisiones arquitectónicas que correspondan. Una prueba fallida mantiene abierta su fase. La fase 2 requiere una validación con la copia local de Pokémon Rojo, además de las pruebas sintéticas. [Estado actual y validación](PROJECT_STATE.md)

## Fase 0 · Infraestructura, importación y diagnóstico

- Preparar el paquete, la CLI, Git, la política de exclusión de datos privados y CI con archivos de prueba sintéticos.
- Importar copias de Playback de las tres familias de cartuchos. El SHA-256 del origen y el de la copia deben coincidir, y repetir la importación debe conservar una sola copia. Una cabecera o longitud inválida debe producir un error sin añadir el archivo a la biblioteca.
- Emitir un informe de sistema, CPU, GPU, RAM, almacenamiento y aceleración. Los campos que dependan de una herramienta ausente quedan identificados como no disponibles. Registrar la plataforma y las versiones usadas para la prueba.

## Fase 1 · Control de Pokémon Rojo con PyBoy

- Usar el contrato común de emulación y comprobar sus capacidades con una ROM sintética que reaccione a las pulsaciones.
- Ejecutar la validación privada desde la copia de Pokémon Rojo. La prueba debe arrancar, capturar un fotograma válido de 160 × 144, aplicar botones con un número conocido de fotogramas, observar una respuesta frente a una secuencia sin botones, guardar un checkpoint y repetir la secuencia desde la restauración. Los hashes de imagen en los puntos de comparación y los estados finales deben coincidir entre reproducciones equivalentes. El informe conserva la ROM por hash, la versión del backend, las secuencias y las comprobaciones.
- Comprobar la protección de los datos de partida. La prueba parte de una copia aislada de la ROM. La importación y la validación preservan los archivos de origen. En modo humano, el contrato expone pantalla y botones virtuales. La comprobación de estados se realiza en laboratorio.

## Fase 2 · Percepción visual

- Representar mapa, diálogo, menú y combate con observaciones tipadas y niveles de confianza. Evaluar primero métodos de imagen y activar un modelo multimodal local si los errores medidos lo justifican.
- Medir una matriz de confusión por escena y métricas por entidad con fotogramas privados reservados y etiquetados. Usar sus equivalentes sintéticos en CI. Cada escena debe superar la regla mayoritaria en el conjunto reservado. Las pruebas de modo humano deben detectar intentos de acceder a datos fuera de la pantalla.

## Fase 3 · Planificación y objetivos

- Añadir objetivos en español, prerrequisitos, verificación observable, prioridades y detección de bloqueos. El supervisor comienza con tareas acotadas de exploración, inventario o combate y amplía los objetivos hacia la historia y las capturas.
- Ejecutar un conjunto fijo de instrucciones que incluya objetivos alcanzables, prerrequisitos pendientes y objetivos inviables por edición, intercambio o evento. Los alcanzables deben tener al menos una ejecución satisfactoria dentro del presupuesto. Los restantes deben conservar la causa y evidencia. Verificar que la cola de objetivos se recupera tras reiniciar.

## Fase 4 · Memoria persistente y aprendizaje

- Implementar almacenamiento SQLite, migraciones, copia, restauración y recuperación. Introducir Gymnasium, PyTorch, recompensas intrínsecas y extrínsecas, aprendizaje jerárquico y continuo, y evaluación periódica de habilidades ya adquiridas.
- Migrar una base de la versión anterior conservando los registros y recuperar objetivos, episodios y evidencias desde una copia. En un entorno controlado, guardar parámetros iniciales y entrenados y medir el cambio de rendimiento en episodios reservados frente a una política básica y a la misma política sin actualización. Informar del resultado con varias semillas, incluyendo tareas anteriores para detectar olvido.

## Fase 5 · Exploración autónoma, hipótesis y descubrimientos

- Introducir archivo de novedad, generación de objetivos propios, control de estrategias improductivas y ensayos controlados. Permitir que el supervisor siga investigando cuando termine la historia o se vacíe la cola prioritaria.
- Cerrar un caso verificado mediante reproducción y otro refutado frente a su control en un escenario sintético con una interacción oculta y una hipótesis falsa. Comparar cobertura y coste con políticas básicas y sin aprendizaje. Registrar las condiciones de cada prueba, el modo y la procedencia de la información. Los hallazgos comerciales quedan sujetos a su propia reproducción.

## Fase 6 · Experimentación paralela y recuperación

- Introducir trabajadores dinámicos, copias de partida aisladas, ramificación, restauración, semillas, checkpoints periódicos y presupuestos de CPU, GPU, RAM, disco y tiempo. Aplicar reintentos limitados y registros estructurados.
- Demostrar que dos trabajadores parten del mismo estado, prueban rutas distintas y conservan intacta la partida de referencia. Interrumpir un trabajador, reanudar su tarea y comprobar el cumplimiento de los límites configurados. Ejecutar dos veces una rama con la misma semilla y documentar cualquier fuente observada de variación del emulador.

## Fase 7 · Panel local

- Integrar vídeo, edición, objetivos, seguimiento, decisiones, memoria, experimentos, descubrimientos, trabajadores, pausa y reanudación, costes, recursos y exportación. Usar español de España.
- Completar una sesión local desde la selección de ROM hasta la exportación de un informe. Verificar que el estado de pausa y el modo aparecen correctamente, que el control del proceso responde y que el informe respeta las restricciones de privacidad.

## Fase 8 · Resto de ediciones

- Completar la cobertura de PyBoy en Pokémon Azul, Amarillo, Oro, Plata y Cristal. Implementar el adaptador de mGBA para Rubí, Zafiro, Esmeralda, Rojo Fuego y Verde Hoja. Registrar peculiaridades del reloj, controles y guardado por edición.
- Ejecutar el mismo contrato con pruebas sintéticas de cada plataforma y la prueba privada de arranque, controles y restauración en las once ediciones. Identificar cada combinación probada por región o revisión, SHA-256, versión del emulador y capacidades.

## Fase 9 · Transferencia y validación integral

- Evaluar transferencia de habilidades y conocimientos entre ediciones y generaciones, mantener la procedencia de cada hipótesis y repetir las pruebas completas de autonomía y recuperación.
- Comparar transferencia y entrenamiento desde cero con el mismo presupuesto, semillas y conjunto de tareas. Medir éxito de objetivos, cobertura de estados, reproducciones verificadas, fotogramas y tiempo por objetivo, consumo de CPU/GPU, RAM máxima, almacenamiento y coste. Validar un recorrido completo con un objetivo en lenguaje natural, una reanudación y una investigación elegida por el agente.

## Especificaciones complementarias

Los requisitos detallados de [Gen I](docs/GEN1_REQUIREMENTS.md) y [las once ediciones](docs/OBJETIVOS_TRANSVERSALES.md) se integrarán en los hitos existentes, según la tabla de asignación del segundo documento. Incluyen colección genética independiente, Pokédex viviente, iniciales, entrenamiento, combate, contenido secundario y benchmark ciego de glitches ([issue #1](https://github.com/jarifais/PokemonAILab/issues/1)). No modifican la fase activa ni sus criterios de aceptación.

## Trazabilidad

| Bloque del encargo | Implementación o diseño |
| --- | --- |
| Misión, objetivos y autonomía | Fases 3, 5, 6 y 9. |
| Git, privacidad, diagnóstico y cartuchos | Fases 0 y 1, procedimiento de [README](README.md) y [decisión de almacenamiento](docs/adr/0001-almacenamiento-privado.md). |
| Arquitectura, tecnologías, roles y modos | [Arquitectura](ARCHITECTURE.md), fases 1–9 y [decisiones tecnológicas](docs/adr/0003-dependencias.md). |
| Aprendizaje, memoria y transferencia | Fases 3, 4 y 9. |
| Secretos, procedencia y resultados reproducibles | Fases 5 y 6 y [decisión de emulación](docs/adr/0002-emulacion-y-validacion.md). |
| Panel y soporte de ediciones | Fases 7 y 8. |
| Calidad, validación e instrucciones de ejecución | Criterios por fase, [estado del proyecto](PROJECT_STATE.md) y [README](README.md). |
