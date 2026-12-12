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

### Corpus por ubicación y diagnóstico de generalización

Corpus piloto `corpus-pn5xkxm7`: **83 fotogramas**, con 50 de entrenamiento, 13 de validación y 20 de prueba. Se recorrieron la introducción, las dos plantas de la casa, el laboratorio, Pueblo Paleta y Ruta 1. Se incluyeron mapas, diálogos, menús, combate y transiciones. Se descartaron 22 imágenes repetidas o similares según el control de fugas. La prueba reservó Pueblo Paleta y Ruta 1 y sólo contiene 15 mapas y 5 menús.

| Método | Aciertos en prueba | Mapas | Menús | Latencia mediana aproximada |
| --- | ---: | ---: | ---: | ---: |
| Luminancia y contraste iniciales | 0/20 | 0/15 | 0/5 | 12 ms |
| Patrones de intensidad y bordes | 5/20 | 0/15 | 5/5 | 2 ms |
| Histogramas de textura | 0/20 | 0/15 | 0/5 | 0,7 ms |
| CNN de dos convoluciones | 0/20 | 0/15 | 0/5 | 0,9 ms |
| Patrones más regla de terreno | 14/20 | 9/15 | 5/5 | 1,7 ms |

La separación por ubicación expuso un problema que las pruebas con imágenes vecinas atenuaban. Los ejemplos de mapa de entrenamiento son interiores. El desplazamiento de la cámara y las texturas de la ruta cambian el descriptor global. El método de patrones confundió los mapas con nueve diálogos, cinco menús y un combate. La regla de terreno se diseñó después de revisar estos errores y se midió sobre el mismo conjunto como diagnóstico exploratorio. La mayoría global del conjunto es mapa, con 15/20.

El benchmark entrenó la CNN con PyTorch 2.7.1+cu126 en la GTX 1060 y guardó pesos y métricas en `benchmark-z0krn79b` dentro del corpus. El pico del proceso fue de aproximadamente 987 MiB de memoria residente y PyTorch registró unos 24 MiB de asignaciones CUDA máximas. La latencia corresponde a inferencias de un único fotograma. La captura del corpus y el benchmark se realizaron localmente.

La prueba piloto de entidades acertó 6/6 opciones de menú y 2/2 cuadros de diálogo, sin falsos positivos en esas tres imágenes. El OCR leyó cinco opciones, incluida «OPCIÓN», en un fotograma capturado en el exterior con un alfabeto calibrado sobre el mismo menú en el interior. El piloto mide transferencia del patrón entre ubicaciones. Faltan métricas con ejemplos reales por personaje, NPC, obstáculo, puerta, camino y elemento de combate.

La fase 2 sigue abierta. Faltan el mínimo de 500 imágenes variadas, más pueblos, rutas, cuevas y edificios, un conjunto de prueba independiente con todas las categorías y entidades, y los umbrales de 95 % global y 90 % por categoría.

### Verificación previa a la ampliación integral · 12 de diciembre de 2026

Se volvió a cargar el corpus privado con validación de sesiones, ubicaciones y similitud entre particiones. La prueba contiene 15 mapas y 5 menús. Diálogo, combate y transición carecen de ejemplos de prueba. Los resultados archivados confirman que el punto de partida sigue siendo la fase 2. El benchmark ahora informa por separado el tamaño mínimo, la exactitud, las categorías ausentes y las sensibilidades inferiores al umbral. La verificación de independencia y las métricas por entidad siguen siendo necesarias para cerrar la fase.

La ampliación integral de inteligencia centralizada y motores de investigación queda pendiente de la validación completa de la fase 2, según el orden de ejecución del encargo.

### Exploración automatizada y evaluación estructural

Seis sesiones ramificadas a partir de acciones reproducibles exploraron Pueblo Paleta, Ruta 1, el laboratorio y las dos plantas de la casa. El capturador eligió botones a partir de semillas y usó sólo lecturas de referencia para etiquetado. Tras eliminar firmas cercanas entre sesiones quedaron 1 039 propuestas. Una revisión estratificada comprobó la utilidad de los recuadros y las barras de salud y detectó ambigüedades en entradas y salidas de combate. Se recopilaron **584 RGB únicos** en el corpus privado `corpus-review-oviy6s1s`: 370 de entrenamiento, 162 de validación y 52 de prueba. Los dos primeros conjuntos incluyen etiquetas automáticas auditadas por muestreo. Las 52 etiquetas de prueba de Ruta 1 se revisaron individualmente antes de medir. Hay combates salvajes en la prueba y un combate de entrenador en el entrenamiento. Todas las particiones son disjuntas por sesión, ubicación y secuencia.

En validación de desarrollo, la CNN con ponderación de clases obtuvo 114/162, los patrones 60/162 y los histogramas de textura 24/162. Se entrenó con PyTorch 2.7.1+cu126 tras superar una prueba de convolución y retropropagación en la GTX 1060. La estructura de recuadros obtuvo 162/162 en esa validación. Las etiquetas automáticas de validación usan evidencia visual parecida, por lo que este resultado se interpretó como guía de selección. La prueba de Ruta 1 fue la medida independiente del método seleccionado antes de cambiarlo.

| Escena en Ruta 1 | Correctos | Sensibilidad | F1 |
| --- | ---: | ---: | ---: |
| Mapa | 12/12 | 100 % | 0,73 |
| Diálogo | 4/4 | 100 % | 0,73 |
| Menú | 12/12 | 100 % | 1,00 |
| Combate | 11/16 | 69 % | 0,79 |
| Transición | 0/8 | 0 % | 0,00 |

La exactitud fue 39/52 (75 %) y la latencia mediana 0,86 ms. Se identificaron dos fallos concretos. Los combates antes de la aparición del HUD se confundieron con diálogos o mapas. Las transiciones de barrido conservaron suficiente textura para parecer mapas. Se añadió detección temporal de barridos y fundidos y se eliminó la detección falsa de barras en pantallas negras. En un clip de desarrollo del laboratorio, la estructura corregida reconoció 21/40 fotogramas del barrido y la variante temporal 38/40. Falta medir la variante temporal en secuencias nuevas reservadas. La prueba de Ruta 1 queda archivada como prueba de la versión anterior a esa corrección.

La prueba independiente de entidades de Ruta 1, anterior al ajuste de barras, detectó 18/24 barras de salud y 4/4 cuadros de diálogo, sin falsos positivos en las muestras anotadas. La cobertura de otras entidades y la evaluación independiente de OCR siguen incompletas. Se han añadido etiquetas de objetos, Pokémon en combate, barras, niveles, estados y elementos interactivos al detector por patrones. Todavía faltan referencias variadas y anotaciones verificadas para esas categorías. El conjunto de prueba cubre cinco escenas en una sola ruta. Se requiere ampliar la cobertura a otros pueblos, edificios y escenarios antes del cierre.

### Seguimiento causal de combates, OCR y reanudación

La exploración reproducible por novedad alcanzó otro interior de Pueblo Paleta. La deduplicación global dejó **2 101 propuestas**, todavía desequilibradas. El corpus ampliado privado contiene **788 fotogramas** con 483 de entrenamiento, 253 de validación y los 52 fotogramas congelados de la prueba anterior. Se mantuvieron fuera de los nuevos conjuntos de desarrollo Ruta 1 y el interior nuevo. La validación contiene etiquetas automáticas auditadas por muestreo y sólo cubre mapa, menú y diálogo.

Se evaluaron dos secuencias nuevas de Ruta 1, con anotaciones visuales y sin RAM en la inferencia. En la secuencia de Rattata, la estructura acertó 28/43, el modelo temporal 37/43, la CNN local 0/43 y el híbrido que usa la CNN sólo ante abstención 37/43. En la secuencia posterior de Pidgey, los resultados fueron 16/42 para estructura, 27/42 para estructura temporal y 41/42 para estructura temporal más silueta privada del entrenador. Esta variante acertó 20/20 fotogramas de combate, 13/13 de mapa y 8/9 de transición. El resultado corresponde a una secuencia y la sensibilidad de transición quedó en 88,9 %. En el interior nuevo se acertaron los 24 fotogramas revisados, 22 mapas, un diálogo y un menú.

En Windows se verificó la reanudación real de PyTorch en CUDA desde la época 3 hasta la 6. El checkpoint privado guarda pesos actuales y mejores, optimizador, época y huella de entrenamiento y validación. En el corpus ampliado, la CNN obtuvo 49,0 % en validación tras 20 épocas y una mediana de 0,79 ms por imagen. La estructura temporal más silueta es la variante más prometedora en los clips revisados. La evaluación definitiva aún debe cubrir más combates, transiciones y lugares.

El OCR leyó cinco palabras de menú en el interior nuevo (29 caracteres, CER y WER de 0 en esa muestra). En el encuentro salvaje, leyó el nivel 3 en nueve observaciones y se abstuvo en tres observaciones de PS 20 porque faltaban ejemplos exactos para sus dígitos. Son observaciones repetidas de dos campos, no doce casos independientes. La representación tipada expone escena, recuadros superpuestos, entidades, texto, campos numéricos opcionales, acciones respaldadas por la interfaz y confianza.

Antes de la prueba definitiva, se fija para cada entidad IoU ≥ 0,50, precisión y sensibilidad ≥ 90 %, y al menos 20 anotaciones positivas de más de una secuencia, con imágenes negativas y revisión exhaustiva. Para OCR se medirá CER ≤ 2 %, WER ≤ 5 % y exactitud de campos numéricos ≥ 99 %, contando abstenciones como errores y registrando por separado valores incorrectos aceptados. La fase sigue abierta hasta validar todos los umbrales de escena, entidad y OCR en una prueba independiente.

### Exploración dirigida y validación integral

El primer recorrido por fronteras quedó dentro de Ruta 1. Al puntuar desplazamiento de cámara calculado sobre píxeles, la segunda ejecución alcanzó el área exterior con identificador de laboratorio 1 y el interior 44. En 4 200 acciones registró 1 253 estados visuales y 39 checkpoints. Dos continuaciones desde checkpoints conservaron 40 checkpoints adicionales y registraron 1 317 estados visuales entre ambas. El identificador 43 apareció en una captura de seguimiento y queda por verificar. La política elige las acciones a partir de la pantalla. Las lecturas de memoria anotan la ubicación, la posición y el estado de combate después de la captura.

Reproduje en modo humano los dos recorridos de llegada y comprobé la igualdad del hash visual al final de cada uno. En 15 fotogramas de aproximación al área 1, ambos métodos reconocieron los 15 mapas. En la llegada al edificio, el método temporal acertó 15/15 y el estructural 13/15. La diferencia fueron dos fotogramas de fundido de puerta. El fallo observado en Pidgey motivó conservar durante un intervalo breve la evidencia de un destello. Los resultados nuevos describen esas secuencias de desarrollo y quedan fuera de la evaluación definitiva.

El catálogo privado incorpora 80 variantes obtenidas de los teclados de nombre, el reloj, menús y combates de laboratorio. Incluye los diez dígitos, mayúsculas, minúsculas, signos, símbolos de género y algunos acentos. En un clip de Ruta 1 ya usado como piloto, la ampliación permitió leer PS actuales, PS máximos y nivel en 15/15 observaciones. Son repeticiones de tres campos y no acreditan el 99 % exigido en la prueba definitiva. El detector de entidades admite máscaras que buscan también en posiciones impares. Una regresión sintética comprueba detección sobre otro fondo. Faltan calibraciones y métricas reales de cobertura para todas las entidades.

El comando `validate_phase2.py` se ejecutó sobre el corpus piloto de 788 imágenes. Verificó integridad, aislamiento del modo humano y regresiones. Su informe devolvió `passed: false` y código 1 por falta de prueba definitiva, cobertura independiente y métricas suficientes de escena, entidades y OCR. La fase 2 permanece abierta.

### Captura dirigida por carencias de evaluación

Se añadieron la matriz de cobertura, las métricas por campo OCR, el ámbito explícito de las anotaciones exhaustivas y la reproducción desde checkpoint con presupuesto de fotogramas y control de SHA-256. Los recorridos dirigidos capturaron la ficha de Charmander, su pantalla de experiencia y movimientos, la tarjeta de entrenador y el PC con una Poción. Se verificaron los hashes del camino de entrada a un interior nuevo y se capturó un diálogo con un NPC. Se retiraron tres fotogramas de desarrollo por similitud con la nueva reserva, antes de puntuarla. Los datos se guardaron en el corpus privado `corpus-targeted-e9nmjg9g` de 799 imágenes.

El informe piloto `phase2-c589p0qu/report.json` contiene la matriz completa. La evaluación piloto tuvo 57 escenas en dos ubicaciones. Exactitud global 45/57, combate 13/16 y transición 0/8. Se conservó la reserva previa y se indicó expresamente que el informe no era definitivo. Las escenas aún requieren secuencias contiguas nuevas para evaluar el método temporal sin reducir los umbrales.

La primera evaluación localizada encontró una colisión entre «U» y una anotación errónea de «Ñ», dos regiones de PS mal alineadas y una variante de nivel ausente del conjunto de calibración. Se corrigieron con capturas del laboratorio y se comprobó la corrección sobre el piloto. El OCR dio CER 0 % y WER 0 % en 51 caracteres y ocho palabras, y leyó 12/12 campos numéricos. La cantidad de una Poción se leyó correctamente en el PC mediante una comprobación separada. Aún falta incorporarla a la prueba integrada con suficiente diversidad. Un diálogo nuevo en otro interior obtuvo CER 1,79 % y WER 12,5 % antes de corregir la referencia de punto en el laboratorio.

La evaluación piloto contiene 24 barras de salud (18 detectadas), cuatro cuadros de diálogo (4 detectados), seis opciones de menú (6 detectadas) y un indicador de nivel pendiente de detección. Faltan 16 positivos de cuadro, 14 de opción y 19 de nivel. Las demás categorías carecen de positivos exhaustivos. El siguiente conjunto independiente debe cubrir esos déficits y verificar la corrección del OCR sin reutilizar el piloto como prueba definitiva.

### Auditoría del contexto temporal y máscaras de sprites

El 0/8 en transiciones comparaba imágenes aisladas con un experimento de fundido continuo. En la reserva dispersa los ocho fotogramas de transición eran el primero de su secuencia o estaban separados de su predecesor por más de 32 fotogramas. El detector temporal del validador era el correcto y se reiniciaba entre ramas. El corpus deduplicado no conservaba imágenes intermedias que aportaran contexto.

Se reprodujeron las ramas con los mismos botones y esperas y se verificó la igualdad de cada imagen anotada. Se añadieron 1 274 fotogramas intermedios sin etiqueta ni puntuación a una copia privada. El validador procesa ambas fuentes ordenadas por fotograma y rechaza contexto posterior o incompatible. En una comparación de los mismos 57 casos, con el mismo modelo, la sensibilidad de transición pasó de 0/8 a 8/8 y la exactitud global de 45/57 a 53/57. El combate quedó en 14/16. En una secuencia nueva de salida de un edificio se acertaron los siete puntos revisados, incluido un fotograma negro. Estos resultados no sustituyen la prueba definitiva.

La auditoría de barras mostró dos barras ocultas durante el envío de Pokémon y un HUD desplazado durante un golpe. El detector puede localizar ahora un par trasladado conjuntamente. Se conservaron los resultados con las anotaciones anteriores (18/24) para mantener trazabilidad. Falta validar la revisión de visibilidad y posición con un conjunto nuevo de combates.

Se verificaron cajas de tiles OAM por observación visual. Las máscaras del jugador se calibraron en la habitación inicial y se evaluaron en Ciudad Verde y un interior distinto, con 20 positivos filtrados por similitud y dos negativos. La coincidencia rectangular acertó 6/20. La máscara de píxeles opacos acertó 20/20 y no dio falsos positivos en esos negativos. El detector visual no recibe la OAM en inferencia. Las otras entidades siguen pendientes de cobertura suficiente. [Formato de objetos de Game Boy](https://github.com/gbdev/gb-asm-tutorial/blob/master/src/part2/objects.md)

El informe privado `phase2-b5djdghx/report.json` mantiene la fase abierta. En OCR se impide ahora que las lecturas repetidas del mismo valor y campo dentro de una secuencia engrosen las métricas. Sigue faltando la muestra integrada de cantidad y cobertura independiente de valores y pantallas.

### Integración de la prueba del jugador y nueva ruta al oeste

Se incorporaron al validador las máscaras calibradas en la habitación inicial y las cajas revisadas del jugador en Ciudad Verde y dos interiores. La matriz integrada conserva 23 positivos acertados, cuatro secuencias positivas y un fotograma negativo sin falsos positivos. El reconocimiento de NPC con máscaras de tres zonas de desarrollo obtuvo 0/18 positivos en el interior reservado. Una prueba alternativa de regiones en movimiento obtuvo 11/69 positivos con 21 falsos positivos. Sólo 13 de los 69 positivos presentaban movimiento visible en el intervalo. Ninguno de los dos métodos de NPC se incorporó al modelo seleccionado.

La exploración dirigida hacia el oeste alcanzó el área de laboratorio 33. Se reprodujeron encuentros de Rattata y Nidoran♂ desde el mismo checkpoint inicial, con planes, esperas y contexto registrados. Tres secuencias de Rattata aportaron 38 puntos de revisión acertados tras deduplicar dentro de esa recogida. La auditoría independiente de barras visibles de esa recogida acertó 20/20 y no detectó barras en el fotograma negativo. La incorporación al corpus integrado se hizo con el filtro también aplicado a todos los fotogramas ya existentes. Se conservó una muestra nueva de combate con Nidoran♂ y se rechazaron las visualmente cercanas.

El informe piloto integrado `phase2-lyvm2f52/report.json` puntuó 116 imágenes en cinco ubicaciones, dentro de un corpus de 862. La exactitud global fue 112/116 (96,6 %). Las sensibilidades fueron 50/51 en mapa, 4/4 en diálogo, 15/16 en menú, 18/20 en combate y 25/25 en transición. Se alcanzaron los umbrales de escena en este conjunto piloto ampliado. Tiene resultados de varias reservas ya abiertas y no constituye una prueba definitiva. El indicador global sigue siendo falso.

La muestra de Nidoran♂ expuso dos errores de preparación. El campo de nombre comenzaba un tile a la izquierda y omitía el símbolo de género. La referencia de «8» correspondía a un fotograma posterior al menú de PP. Se corrigieron con la posición de nombre del combate de desarrollo y con el fotograma de PP que muestra 38. El piloto releído obtuvo 15/15 campos numéricos y CER y WER de 0 %. Falta integrar una muestra independiente de cantidad y cubrir más valores. Sigue pendiente completar la validación independiente de las demás entidades y congelar la prueba definitiva.

### Localización visual y preparación de la prueba reservada

El informe privado `phase2-twk1nonb/report.json` evaluó el mismo piloto ampliado con localización automática de campos. La configuración de escenas dio de nuevo 112/116 aciertos (96,55 %). El OCR obtuvo 15/15 valores numéricos y CER y WER de 0 % en 59 caracteres y nueve palabras. El indicador de nivel acertó el único positivo integrado. La lectura del dinero se ancló en los rótulos de la ficha porque el clasificador de escenas la etiqueta como mapa. La mediana de la observación completa fue de 59,2 ms en 116 fotogramas. El informe confirmó el aislamiento humano y 60 pruebas de regresión.

El recorrido del PC reprodujo por hash la lista de objetos y el selector de unidades. Ambos campos se localizaron y devolvieron 1. Son dos pantallas de desarrollo con el mismo valor y la cantidad sigue pendiente en la prueba integrada. La silueta rival de Rattata y la de Nidoran♂ obtuvieron IoU de 0,887 y 0,893 frente a dos cajas de revisión de desarrollo. Se descartó la detección en la zona del Pokémon propio tras observar que confundía efectos de aparición con el sprite. Faltan secuencias independientes con positivos y negativos anotados para puntuar la categoría.

Se repitió desde checkpoint una interacción con un NPC del interior 43. El capturador verificó ambas huellas y propuso una caja de 16 × 16 tras constatar que los 44 píxeles que cambiaron por encima del diálogo se concentraban en un único grupo estable de tiles OAM. La propuesta requiere revisión y queda en la captura privada `session-125qzfdd`. Este mecanismo aporta anotaciones de laboratorio. La identificación general de NPC a partir de píxeles sigue pendiente. Los diagnósticos de cantidad, combate e interacción están en `phase2-directed-6e08bc6-audit.json`.

El validador exige una huella previa para el cierre. `--freeze` registra configuración, código del modelo y del validador, manifiestos y huellas de imágenes de todas las particiones, incluido el contexto. `--previous` declara cada corpus consultado y permite detectar reutilización por sesión, ubicación, secuencia y similitud visual. `--frozen` comprueba la huella antes de puntuar. La comprobación de independencia abarca el historial declarado y depende de que su inventario sea completo. El intento con el piloto detectó similitud entre su contexto de prueba y fotogramas de desarrollo y rechazó la congelación.

La fase 2 sigue abierta con `passed: false`. Quedan pendientes una reserva nueva apta para congelación, cantidad con valores variados y los positivos y negativos exhaustivos de las entidades sin cobertura suficiente. En el piloto integrado sólo el personaje cumple el umbral por entidad. Las fases posteriores siguen pendientes.

### Anotación de laboratorio verificable por píxel

El capturador admite `--reference-oam --verify-visibility` al reproducir un checkpoint en laboratorio. Reconstruye el fondo, la ventana y los sprites DMG a partir de VRAM, OAM y los registros de pantalla. Sólo atribuye píxeles si la reconstrucción coincide con toda la captura RGB. Elimina las partes tapadas o indistinguibles del fondo y omite las celdas vacías o superpuestas por sprites. Las animaciones y cambios de registros durante el dibujado pueden producir abstenciones válidas. Las referencias se generan fuera de la inferencia humana.

`scripts/propose_lab_annotations.py` compara celdas visibles con anclas revisadas de desarrollo y reúne las propuestas de interacción verificadas. Comprueba las huellas RGB, conserva mapa y checkpoint y marca los resultados para revisión. La coincidencia gráfica sirve como propuesta de entidad. Las propiedades de colisión, tránsito e interacción requieren evidencia adicional del juego. La ausencia de una propuesta tampoco acredita un negativo exhaustivo.

Se reprodujeron cinco recorridos dirigidos, incluidos un diálogo de NPC, la escuela y tres ramas de combate. Coincidieron con el RGB **41 de 49 fotogramas**. El primer lote generó **12 propuestas de nivel y una de NPC**. Las propuestas incluyen pantallas repetidas, proceden de recorridos de desarrollo y no se incorporaron al cómputo de aceptación. Una exploración acotada de Ciudad Verde desde checkpoint probó 740 acciones y abrió el acceso a la tienda. El dependiente activó el diálogo del recado para el Profesor Oak. Ese recorrido todavía no produjo cantidades de compra.

Se documenta la huella del checkpoint en las capturas nuevas. Si el manifiesto la declara, se rechaza su reutilización entre particiones y contra el historial de congelación, aunque cambien los nombres de sesión o secuencia. En la auditoría privada del piloto, de 1 936 fotogramas de contexto, **13 uniformes** coincidían exactamente con desarrollo, **87 uniformes** eran cercanos y **238 no uniformes** eran cercanos. Se conservaron los controles de similitud y el contexto causal. Los manifiestos antiguos sin huella de checkpoint siguen dependiendo de la procedencia disponible.

El informe `phase2-v6u7onxz/report.json` mantuvo el 96,55 % de escenas, 23/23 positivos del personaje y 15/15 valores numéricos. Confirmó el aislamiento humano y 63 pruebas de regresión. Devolvió `passed: false` sobre el piloto. La cobertura de entidades, la cantidad integrada y la reserva definitiva permanecen pendientes.

La revisión de los seis fallos de barras del piloto mostró cuatro barras desplazadas, dos por un movimiento horizontal de cuatro píxeles y dos por uno vertical de siete, además de dos barras ausentes. El lector de entidades busca ahora un par de contornos completos que compartan desplazamiento incluso cuando la escena se haya etiquetado como mapa. Se mantuvo la búsqueda original dentro del clasificador de escenas. Una copia de desarrollo con las cajas corregidas y las dos barras ausentes retiradas dio 24/24 y cero falsos positivos en diez negativos, con ocho secuencias positivas. El informe `phase2-jdkx8wkh/report.json` conserva el 96,55 % en escenas, 15/15 campos numéricos y 64 pruebas de regresión. El piloto original queda como referencia histórica. Esta revisión del HUD requiere prueba independiente y el global sigue en `passed: false`.

### Recorridos programados, compras y combate de entrenador

Se sustituyó la búsqueda de avance por secuencias programadas de botones. El recorrido privado `oak-mart-complete.json` salió de Ciudad Verde con el correo, atravesó la Ruta 1, entregó el recado en Pueblo Paleta, obtuvo la Pokédex y volvió a la tienda. Se reprodujeron **500 acciones**, **475 puntos con huella esperada** y **24 804 fotogramas**. El capturador guardó 230 imágenes, 200 reconstrucciones RGB exactas y diez checkpoints. La opción de plan `guardar_checkpoint` guarda una captura y su estado asociado con huella privada en laboratorio.

Se compraron tres Poké Balls por 600 y, desde una rama del checkpoint de tienda, cinco Antídotos por 500. La localización visual leyó cantidades de **1 a 5** y saldos de **3 175, 2 575 y 2 675**. Las dos ramas comparten ubicación y punto de partida y quedan como desarrollo. Una referencia de tiles puede usar anclas dispersas revisadas, por ejemplo las cuatro esquinas de un cuadro de diálogo. El primer lote generó 206 propuestas sin deduplicar de cuadros, opciones, niveles, puertas y Pokémon en combate. Se revisaron 17 cajas de desarrollo de puertas, opciones de tienda y Pidgey. La visibilidad de una opción cubierta en un submenú y su disponibilidad para el jugador se revisan de forma separada.

Otro recorrido reprodujo el Centro Pokémon, la Ruta 2, el acceso al Bosque Verde y un combate con un Cazabichos. El capturador conservó 140 imágenes, 126 reconstrucciones exactas y ocho checkpoints. Se documentó la aparición de `ENV` tras un Picotazo Veneno de Weedle y la victoria contra el entrenador con Weedle y Caterpie. La detección visual acertó nueve positivos y dos negativos revisados de una sola secuencia de desarrollo. Después del combate el OCR leyó nivel 8, PS 10/24, ataque 14, defensa 14, velocidad 16, especial 13, experiencia 361 y PP 27/35 y 40/40 en pantallas reproducidas.

Las pruebas sintéticas de congelación distinguen un recuadro común en imágenes distintas, una imagen reutilizada, un checkpoint compartido y un fotograma negro anterior a la muestra puntuada. Un negro idéntico procedente de otra sesión todavía puede bloquear toda la congelación. Para reconsiderar ese caso habría que acreditar por separado la procedencia y la reproducción causal de ambas ramas. Se mantienen los controles actuales de similitud y de orden temporal.

Una rama desde la entrada del Bosque Verde recogió una Poké Ball del suelo. Se reprodujeron los 74 pasos con sus huellas, se conservaron 72 reconstrucciones RGB exactas y se guardaron tres checkpoints. La revisión local vinculó la caja de 16 × 16 y sus cuatro tiles OAM visibles con la desaparición del objeto y el mensaje de recogida. Es un primer caso de desarrollo de la entidad objeto.

El informe `phase2-gn4rm045/report.json` conserva el 96,55 % de escenas, 23/23 positivos del personaje, 24/24 barras de salud en el piloto revisado y 15/15 campos numéricos. Confirma el aislamiento humano y 69 pruebas. La fase sigue abierta con `passed: false`. Queda pendiente integrar y validar de forma independiente las nuevas entidades y los valores OCR en una reserva definitiva.

### Integración de anotaciones y reproducción del contexto

Se procesaron las 206 propuestas. El conjunto privado `entity-development-mj35ut_3` contiene **124 anotaciones revisadas** en **102 fotogramas**. Se conservaron 71 cuadros de diálogo, 19 indicadores de nivel, dos opciones de menú activas, 12 siluetas de Pidgey y 20 puertas. Se descartaron 32 propuestas por revisión visual, 29 por duplicación exacta y 21 por proximidad temporal con la misma caja de contenido. Las pantallas de compra con el menú de fondo inactivo y los paneles de órdenes sin diálogo ilustran por qué la coincidencia del tile no basta. Estos datos pertenecen a desarrollo y preservan la procedencia de las capturas.

Se añadieron detecciones visuales para los paneles de combate, sus comandos y movimientos, y las opciones activas de compra y venta. El lector comprueba los cinco rótulos originales del estado del jugador, `DOR`, `ENV`, `QUE`, `CON` y `PAR`, mediante glifos exactos y la geometría del HUD. Las cinco alternativas pasaron pruebas sintéticas. La evidencia real disponible sigue siendo de envenenamiento. Se probó un candidato privado con máscaras para puertas y objetos y una plantilla de la vista trasera de Charmander. En desarrollo acertó 11 cajas de puertas de Ciudad Verde desde una referencia de Paleta, una Poké Ball en otra posición y dos vistas de Charmander, con abstención cuando el panel de movimientos la tapó. Estas comparaciones no constituyen una validación independiente ni una comprobación exhaustiva de todas las instancias visibles en pantalla.

La congelación puede exceptuar una imagen uniforme idéntica cuando en la reserva pertenece sólo al contexto anterior a la muestra puntuada y se reproducen ambos lados con PyBoy desde checkpoints distintos. También exige estados iniciales distintos y contrasta el identificador de mapa en las muestras anotadas. Se conservan el rechazo de coincidencias con muestras puntuadas de la reserva, de similitudes entre imágenes distintas y de sesiones, ubicaciones, secuencias o checkpoints compartidos. El archivo opcional privado `replays.json` enlaza cada par `sesion` y `secuencia` con el `directorio` de captura y el archivo `checkpoint`. Se congelan las huellas de ese manifiesto, los planes y las capturas reproducidas. Una prueba sintética usa el emulador real y detecta una huella alterada. Se reprodujeron también las ocho capturas de la rama de compra de Ciudad Verde con esta comprobación.

La reserva definitiva sigue pendiente. El informe de regresión `phase2-_ln8426j/report.json` mantiene 112/116 escenas, 23/23 positivos del personaje, 24/24 barras de salud revisadas y 15/15 valores numéricos. Confirma el aislamiento humano y 80 pruebas satisfactorias. El resultado integral sigue siendo `passed: false`. Los experimentos anteriores se conservan como desarrollo. Aún faltan detectores y cobertura independiente de NPC, obstáculos, caminos y elementos interactivos, además de evidencias suficientes para cerrar las categorías nuevas.

### Terreno por cuadrícula y catálogo privado

El lector visual admite un catálogo opcional de recortes RGB de 8 × 8 y 16 × 16. Busca firmas en distintas fases de la cuadrícula, se abstiene ante firmas compartidas por varias clases y evita proponer cajas cubiertas por interfaces o sprites detectados. Conserva apariencias de camino, hierba, árboles, muros, edificios y agua, entre otras. Las variantes de una animación se añaden como referencias de la misma clase. Las apariencias de árbol, muro y edificio no se traducen en propiedades de colisión. Se reutiliza el desplazamiento visible de la cámara como evidencia de movimiento después de una pulsación. La matriz del validador registra para las 14 entidades qué detectores carga, el soporte positivo y negativo, las secuencias, las métricas y el resultado de aceptación.

El catálogo privado `terrain-development-l0kels4x` parte de **340 recortes revisados** y conserva 35 firmas distintas de 8 × 8 y 20 de 16 × 16 sin conflicto. Se probó en imágenes de desarrollo de la Ruta 2, el Bosque Verde, Pueblo Paleta y Ciudad Verde. El cambio a una búsqueda ordenada conservó las detecciones en seis imágenes y redujo la mediana del ensayo de 17,0 a 7,3 ms. La segunda medición repitió diez veces cada imagen en CPU. Un patrón de puerta calibrado en Paleta no localizó el portal de la tienda de Ciudad Verde en la comprobación por bloques completos.

En un ensayo repetido desde checkpoint, pulsar arriba desde la casilla de Ciudad Verde con coordenadas YX (28, 19) permitió alcanzar (27, 19), con 16 píxeles de desplazamiento visible. Desde (28, 20) la misma pulsación dejó al personaje en su sitio. Los dos ensayos por rama reprodujeron las huellas RGB. Las coordenadas internas sirvieron de verificación de laboratorio. Un recorrido adicional en Bosque Verde verificó la recogida de un Antídoto. La máscara privada calibrada con una Poké Ball detectó el objeto antes de recogerlo y se abstuvo después. El tipo de objeto se confirmó por el mensaje de recogida. Se conservaron siete checkpoints, 109 capturas y 101 reconstrucciones exactas tras reproducir las 421 acciones del recorrido.

El banco privado de NPC acertó cuatro observaciones de otro actor del bosque, incluida una con cambio de posición. En doce fotogramas de la escuela con personajes ausentes de calibración obtuvo 0/36, incluidos seis desplazamientos. Al incorporar siete poses revisadas de esos mismos personajes acertó 12/33 en fotogramas posteriores de la misma secuencia, sin falsos positivos. Esas cifras de desarrollo muestran que ampliar las poses ayuda y que aún falta generalizar a otros personajes.

El informe `phase2-zx5f1tzc/report.json` contiene la matriz de las 14 categorías con la configuración de regresión. El piloto conserva 112/116 escenas, 23/23 positivos del personaje y 24/24 barras de salud revisadas. Verificó el aislamiento humano y 83 pruebas. El resultado fue `passed: false`. Quedan pendientes una reserva definitiva y la comprobación independiente de las demás categorías y de la cantidad de objetos.

### Generalización de actores y evaluación de la configuración candidata

Se reprodujeron cuatro sesiones con reconstrucción de VRAM y OAM y huellas RGB verificadas. El experimento generó automáticamente 16 000 parches de entrenamiento con 14 variantes de NPC, 28 del personaje y tres de objetos. Las figuras se compusieron sobre fondos privados distintos, con desplazamientos, volteos horizontales y oclusión parcial. Una CNN ligera entrenada en CUDA con la GTX 1060 reconoció 4/4 NPC en la secuencia usada para seleccionar el umbral. Obtuvo 0/54 positivos y 54 falsos positivos en la escuela. Se guardó el modelo como evidencia del experimento y se descartó del candidato.

El método seleccionado calcula el residuo entre la pantalla y los tiles de fondo que mejor la explican. Combina una biblioteca privada de fondos verificados con tiles recurrentes del propio fotograma. Excluye ventanas, figuras ya reconocidas y la posición central ambigua del jugador. La clase NPC se propone sólo para componentes compatibles por tamaño y forma. El método inicial acertó 54/54 instancias en 18 fotogramas de la escuela con los tres actores ausentes de calibración. Esos fotogramas contenían duplicados y secuencias correlacionadas. Se conserva esa comparación como diagnóstico del método.

Se montó un corpus de desarrollo de **908 imágenes** con 799 de entrenamiento, tres de validación y 106 de prueba del candidato. La configuración privada carga 249 referencias de terreno, 170 celdas de fondo y 18 plantillas, además de las calibraciones de escena y OCR. Se midieron las 14 categorías en el mismo validador. En el primer pase la precisión de puertas era del 50 % porque la máscara y los tiles devolvían cajas idénticas. La combinación de detectores conserva ahora una sola caja de cada entidad superpuesta.

Dos pulsaciones idénticas y reproducidas en la entrada del Bosque Verde dieron cero píxeles de desplazamiento de cámara. Una dejó al personaje frente al muro en Ruta 2 y la otra cambió del mapa 13 al 50 a través del portal. La segunda rama requirió desplazar primero al personaje una casilla a la izquierda. Se verifica así la interacción por su consecuencia, sin deducir una colisión de la ausencia de desplazamiento.

El intento de congelación con el piloto en el historial devolvió `passed: false` al encontrar coincidencias entre el contexto de prueba y desarrollo. El corpus candidato se conserva como diagnóstico de desarrollo. La reserva definitiva y la cobertura completa siguen pendientes.

La candidata final de desarrollo `phase2-full-development-6dcus7nh` conserva 913 imágenes y 129 fotogramas puntuados, con 225 referencias de terreno, 170 celdas de fondo y 18 plantillas activas. En las mismas 11 capturas revisadas y con la configuración restante fija, la segmentación pasó de 0/15 a **13/15 NPC** sin falsos positivos. En una comprobación separada en la caseta, los siete falsos positivos seguían la puerta junto al borde negro del mapa. Tras excluir ese borde acertó 24/24 instancias de esa secuencia. Las puertas pasaron de cuatro aciertos y cuatro duplicados a cuatro aciertos sin falsos positivos. Sigue faltando diversidad independiente para ambas categorías.

El informe `phase2-p8szz5p0/report.json` obtuvo 125/129 escenas (96,90 %), 24/24 barras de salud revisadas y 25/25 lecturas numéricas, con seis cantidades de dos secuencias de compra. Se cubrieron todos los campos OCR y el error de texto fue del 0 % en este diagnóstico. La observación completa tuvo una mediana de 115,3 ms. El aislamiento humano y las 85 pruebas de regresión pasaron. El informe conserva `passed: false`.
