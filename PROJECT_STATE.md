# Estado del proyecto

Validación local del 9 de diciembre de 2026 en Windows 11 de 64 bits.

| Fase | Estado | Evidencia |
| --- | --- | --- |
| 0 · Infraestructura | Implementada y validada localmente | Instalación editable y desde un paquete construido localmente, diagnóstico del equipo, importación sintética de GB/GBC/GBA, deduplicación concurrente y control del índice de Git. |
| 1 · Control de Pokémon Rojo | Cerrada | PyBoy superó los ensayos sintéticos, incluido el recorrido de importación y validación por CLI. Dos ejecuciones con la edición española y una restauración independiente completaron la aceptación. |
| 2 · Percepción visual | En desarrollo | Clasificador de escenas por píxeles y primera evaluación reservada con Pokémon Rojo. El criterio de aceptación sigue abierto. |
| 3–9 | Planificadas | Se iniciarán cuando la fase anterior cumpla su criterio de aceptación. [Hoja de ruta](ROADMAP.md) |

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
- El archivo de CI prepara una matriz Windows/Linux con Python 3.12–3.14. La ejecución inicial de GitHub se completó en las seis combinaciones.

La ejecución sintética independiente produjo `passed: true` para la ROM de prueba original con SHA-256 `7348025f92c09228358febfab6440654997ad5e69e4079582ba4afdc5f2c2603`. El informe JSON, la captura y el checkpoint quedaron en `%LOCALAPPDATA%\PokemonAILab\data\runs\synthetic-h5_belo0` en el equipo de validación.

## Cierre de la fase 1

En la comprobación posterior al aviso de exportación, Windows identificó `Downloads` como la carpeta activa de Descargas. La búsqueda recursiva no encontró archivos `.gb` o `.gbc`, tampoco en las ubicaciones habituales de documentos y sincronización. En Descargas se inspeccionó además el índice de 374 ZIP sin extraerlos y se buscaron archivos del tamaño esperado de 1 MiB. No se encontró una copia candidata. La edición, la región, los hashes y la aceptación con el cartucho quedan pendientes de localizar la exportación. Las pruebas anteriores corresponden a la ROM sintética.

Exporta el cartucho original con **Data → Backup Game** en Playback. Sigue el [procedimiento local](README.md#importar-y-validar-pokémon-rojo) para obtener el informe de `validate-red`. El criterio de cierre exige `passed: true` con la copia de Pokémon Rojo, además de las pruebas sintéticas. El resultado con el cartucho se documenta a continuación.

La fase 1 quedó **cerrada** al localizar la exportación original. La cabecera `POKEMON RED`, los 1 048 576 bytes y el checksum global `0x384A` se verificaron. El SHA-1 `fc17c5b904d551b1b908054ccd1c493f755f832a` coincide con Pokémon Edición Roja de España, compatible con Super Game Boy. El SHA-256 de origen y copia importada es `a756cf7ad888aa46de4b9699a177a0edf1775e59eb6330014c6f5c139be9c45d`. [Referencia de edición](https://openretro.org/gb/pokemon-red-version/edit)

Dos procesos de `validate-red` en PyBoy 2.9.0 pasaron del fotograma 480 al 732 con capturas RGB de 160 × 144. START, START y A produjeron diferencias frente al control de igual duración. Los informes técnicos coincidieron salvo por el directorio, y la captura y el checkpoint coincidieron byte por byte entre procesos. Una tercera instancia restauró el checkpoint desde disco y recuperó el fotograma 480 con la misma huella visual. Los informes y artefactos quedan en las carpetas privadas `red-bt6nosd9` y `red-hi5c1wuu`.

La matriz inicial de CI completó sus seis trabajos de Windows y Ubuntu con Python 3.12–3.14. [Ejecución](https://github.com/jarifais/PokemonAILab/actions/runs/48291458250)

## Evaluación inicial de la fase 2

Se etiquetaron visualmente seis referencias y ocho fotogramas reservados de Pokémon Rojo. Las huellas de ambos conjuntos fueron disjuntas. Las imágenes proceden del arranque, la introducción y la habitación inicial. El clasificador usa luminancia y contraste por regiones y recibe exclusivamente el fotograma RGB. La puntuación de confianza es heurística.

| Escena | Correctos | Desconocidos | Reservados |
| --- | ---: | ---: | ---: |
| Mapa | 1 | 2 | 3 |
| Diálogo | 3 | 0 | 3 |
| Menú | 1 | 1 | 2 |
| Combate | 0 | 0 | 0 |

El resultado global fue 5/8 frente a 3/8 de la regla mayoritaria global. El mapa tuvo demasiadas abstenciones para cerrar la fase. Faltan imágenes reales de combate, muestras de más zonas y métricas por entidad. Las tres pruebas nuevas verifican cuatro patrones sintéticos distintos, abstención ante ambigüedad y rechazo de referencias insuficientes. El informe de evaluación y los fotogramas están en la carpeta privada `data/vision`.

La evaluación ampliada añadió escenas del pueblo, el laboratorio y el primer combate. Con referencias y fotogramas reservados de huellas disjuntas, el resultado fue **16/23** frente a **8/23** de la regla mayoritaria global. Diálogo acertó 5/5, menú 4/4, combate 5/6 y mapa 2/8. Seis fotogramas quedaron sin clasificar y un mapa se clasificó como menú. El resultado reutiliza parte del conjunto inicial y describe esta sesión. El informe ampliado es `evaluation-final.json` en la carpeta privada. La sensibilidad de mapa y la validación por entidad siguen pendientes para cerrar la fase.
