# Estado del proyecto

Validación local del 9 de diciembre de 2026 en Windows 11 de 64 bits.

| Fase | Estado | Evidencia |
| --- | --- | --- |
| 0 · Infraestructura | Implementada y validada localmente | Instalación editable y desde un paquete construido localmente, diagnóstico del equipo, importación sintética de GB/GBC/GBA, deduplicación concurrente y control del índice de Git. |
| 1 · Control de Pokémon Rojo | Implementada. Aceptación con el cartucho pendiente | PyBoy superó los ensayos sintéticos, incluido el recorrido de importación y validación por CLI. La búsqueda local no encontró una exportación de Pokémon Rojo. |
| 2–9 | Planificadas | Se iniciarán cuando la fase anterior cumpla su criterio de aceptación. [Hoja de ruta](ROADMAP.md) |

## Diagnóstico del equipo

| Recurso | Resultado observado |
| --- | --- |
| CPU | Intel Core i7-9700, 8 núcleos físicos y 8 lógicos. |
| RAM | 31,93 GiB utilizables por el sistema. |
| GPU | NVIDIA GeForce GTX 1060 con 6 GiB de VRAM y controlador 581.57, confirmado con `nvidia-smi`. |
| Almacenamiento | Aproximadamente 188 GiB libres en el volumen de datos en el momento de la prueba. |
| Aceleración de aprendizaje | PyTorch ausente en el entorno inicial. Sus capacidades quedaron sin verificar. |

## Pruebas ejecutadas

- `python -m pip check` completado en CPython 3.12.10 y 3.14.7.
- `python -m pytest -q` completado en ambos intérpretes con PyBoy 2.9.0. **29 pruebas superadas en cada uno**. SDL2 emitió un aviso informativo sobre el binario de `pysdl2-dll` usado.
- `python -m pytest -q -m integration` completado en CPython 3.14.7. **10 pruebas de integración superadas**.
- El importador verificó tamaños y cabeceras sintéticas de GB/GBC/GBA. Las pruebas comprobaron el rechazo de entradas inválidas y de copias alteradas, la protección de la partida adyacente y una sola copia tras importaciones simultáneas.
- El adaptador arrancó sin interfaz gráfica, capturó RGB de 160 × 144, envió pulsaciones y liberaciones y avanzó del fotograma 480 al 732 en el ensayo. La observación de las pulsaciones difirió del control sin entrada en puntos de igual duración. La pantalla y el estado coincidieron tras restaurar el checkpoint. La secuencia repetida produjo los mismos hashes de imagen en los puntos de comparación y el mismo estado final. Otra prueba restauró el checkpoint en una instancia nueva.
- Un programa animado que ignora los botones sirvió como regresión. La pantalla cambió por el transcurso del tiempo y la validación rechazó atribuir el cambio a las pulsaciones.
- El archivo de CI prepara una matriz Windows/Linux con Python 3.12–3.14. La ejecución alojada en GitHub está pendiente.

La ejecución sintética independiente produjo `passed: true` para la ROM de prueba original con SHA-256 `7348025f92c09228358febfab6440654997ad5e69e4079582ba4afdc5f2c2603`. El informe JSON, la captura y el checkpoint quedaron en `%LOCALAPPDATA%\PokemonAILab\data\runs\synthetic-h5_belo0` en el equipo de validación.

## Cierre de la fase 1

En la comprobación posterior al aviso de exportación, Windows identificó `Downloads` como la carpeta activa de Descargas. La búsqueda recursiva no encontró archivos `.gb` o `.gbc`, tampoco en las ubicaciones habituales de documentos y sincronización. En Descargas se inspeccionó además el índice de 374 ZIP sin extraerlos y se buscaron archivos del tamaño esperado de 1 MiB. No se encontró una copia candidata. La edición, la región, los hashes y la aceptación con el cartucho quedan pendientes de localizar la exportación. Las pruebas anteriores corresponden a la ROM sintética.

Exporta el cartucho original con **Data → Backup Game** en Playback. Sigue el [procedimiento local](README.md#importar-y-validar-pokémon-rojo) para obtener el informe de `validate-red`. El criterio de cierre exige `passed: true` con la copia de Pokémon Rojo, además de las pruebas sintéticas. La fase 2 permanece sin iniciar hasta completar esa comprobación.
