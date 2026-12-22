# Estado del proyecto

Validación local del 9 de diciembre de 2026 en Windows 11 de 64 bits.

| Fase | Estado | Evidencia |
| --- | --- | --- |
| 0 · Infraestructura | Cerrada | Instalación editable y desde un paquete construido localmente, diagnóstico del equipo, importación sintética de GB/GBC/GBA, deduplicación concurrente y control del índice de Git. |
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

### Regla mayoritaria y revisión de cobertura · 14 de diciembre de 2026

El validador integral y el banco de pruebas comparan ahora la sensibilidad de cada una de las cinco escenas con la exactitud de la regla mayoritaria global de la reserva. Se usa la frecuencia de la escena más frecuente entre las referencias válidas. Las abstenciones de predicción cuentan como errores y una referencia desconocida impide la aceptación. En la regresión con 360 mapas de 400 imágenes y 9/10 diálogos correctos, el 90 % de diálogo empató con la mayoría y se rechazó pese a los 399/400 aciertos globales. Con 359 mapas y el resto de casos iguales, el 90 % superó la mayoría de 359/399.

El ensayo temporal de `--coverage-only` usó 500 imágenes RGB sintéticas generadas con semilla 14, repartidas en 90 de entrenamiento, 10 de validación y 400 de prueba. Se simularon 20 positivos por entidad en dos secuencias para las 14 categorías. Se omitieron a propósito el negativo exhaustivo de puerta y la cantidad en OCR. El informe identificó exactamente esas dos carencias, las cinco escenas presentes y una mayoría de mapa del 90 %. Conservó `passed: false`. Este ensayo comprueba el recuento de anotaciones. La inferencia y la independencia de la reserva comercial quedan pendientes.

Con el intérprete del proyecto, `python -m pip check` y `python scripts/check_git.py` terminaron correctamente. Tras 41 errores de preparación por falta de acceso al directorio temporal predeterminado, se asignó un directorio temporal nuevo bajo los datos privados a `TEMP`, `TMP` y `TMPDIR` del proceso. `python -m pytest -q` superó **88 pruebas** con un aviso informativo de SDL2. Windows denegó la lectura del manifiesto de la candidata de desarrollo y del informe previo. Sus cifras anteriores se mantienen como antecedentes.

El intento privado de `--coverage-only` devolvió código 1. El informe `phase2-udb090fe/report.json` registra el error de permisos al abrir `manifest.jsonl`, antes de calcular la cobertura. Al gestionar el error, el validador repitió las 88 pruebas con éxito y no pudo localizar la ROM por su huella para comprobar el aislamiento humano. Esa comprobación sigue pendiente en este entorno.

La fase 2 sigue abierta. El siguiente paso es repetir `--coverage-only` con acceso de lectura a la candidata de desarrollo y su configuración `candidate-reviewed.json` para priorizar nuevas capturas en ubicaciones independientes. Se mantienen los mínimos de 500 imágenes, 95 % global y 90 % por escena, además de superar la mayoría. Cada entidad requiere IoU ≥ 0,50, precisión y sensibilidad ≥ 90 %, 20 positivos en al menos dos secuencias y negativos revisados exhaustivamente. Los 11 campos numéricos y tres de texto deben estar representados, con CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %. Se registran por separado valores incorrectos aceptados y abstenciones. Faltan una reserva definitiva nueva, la congelación frente al historial y una ejecución satisfactoria de `validate_phase2.py --frozen` antes de la aceptación del supervisor.

### Coste del OCR y diagnóstico de cobertura · 14 de diciembre de 2026

El lector calcula la luminancia sólo en el recorte solicitado y representa cada glifo binario de 8 × 8 con 64 bits. La comparación cuenta los píxeles distintos. Si empatan caracteres diferentes, se conserva la abstención. Los campos numéricos siguen exigiendo coincidencia exacta.

Se compararon ambas versiones en CPU con 168 fotogramas RGB distintos de desarrollo y las 75 referencias accesibles de las 83 del piloto. Coincidieron las huellas de las lecturas de pantalla completa con tolerancias de cero y dos píxeles y las de ocho regiones fijas. En tres pasadas de 168 imágenes, la mediana por grupo de ocho regiones bajó de **13,85 a 0,38 ms**. Una repetición dio 0,38 ms. El directorio privado `ocr-timing-36ei81dy` conserva `measure.py`, `before.json` y `after.json`. La comparación mide equivalencia y tiempo de lectura. La exactitud frente a etiquetas independientes y la latencia de la observación completa quedan pendientes.

El inventario de las 50 entradas de `pilot-development-health-reviewed.json` encontró cinco categorías con revisión exhaustiva declarada. Los pares de positivos y fotogramas negativos fueron personaje 23/1, barra de salud 24/10, cuadro de diálogo 4/6, opción de menú 6/1 e indicador de nivel 1/0. Las otras nueve categorías carecían de revisión exhaustiva en ese archivo. Faltaba cantidad entre los 14 campos OCR. Estas cifras corresponden al piloto antiguo y sólo describen sus anotaciones. Sin el manifiesto asociado no se han verificado secuencias, escenas ni independencia.

El intento con la candidata `phase2-full-development-6dcus7nh` terminó con código 1 por falta de permiso de lectura de `manifest.jsonl`. El informe privado `phase2-2n7k2zu3/report.json` conserva el error y `passed: false`. Ante un fallo, `--coverage-only` ya termina sin iniciar el emulador ni las regresiones. La evaluación integral conserva ambos controles. Por separado pasaron `python -m pip check`, **93 pruebas** de `python -m pytest -q` con temporales privados y `python scripts/check_git.py`. SDL2 emitió un aviso informativo.

La fase 2 sigue abierta. Con acceso de lectura al manifiesto, las imágenes y `candidate-reviewed.json`, hay que repetir el recuento en la candidata y contrastar las 14 entidades, las cinco escenas y los 14 campos OCR antes de preparar la reserva independiente. Quedan pendientes el aislamiento humano con la copia local y la validación definitiva congelada.

### Lectura de la interfaz de combate desplazada · 14 de diciembre de 2026

El clasificador estructural aprovecha la búsqueda de dos barras completas con un desplazamiento común. El lector usa ese desplazamiento para localizar los nombres, los niveles, los PS y el estado alterado. Si el recuadro de un nombre sale de la pantalla, omite ese nombre y conserva la lectura del nivel visible. La inferencia utiliza únicamente píxeles.

Se aislaron las barras y el OCR desactivando la detección de ventanas en el ensayo. De los 168 RGB distintos de desarrollo, ocho mostraban ambas barras en su posición habitual. Por cada uno se simularon 32 desplazamientos de uno a ocho píxeles en los cuatro sentidos, con relleno blanco. Se comparó cada lectura con la del original trasladando su caja exactamente el mismo número de píxeles. La carpeta privada `hud-offset-cgfdehnt` conserva `measure.py`, `before.json` y `after.json`.

| Comprobación en las 256 variantes | Antes | Después |
| --- | ---: | ---: |
| Escena de combate | 52/256 | 256/256 |
| Valor numérico y caja exacta | 0/1 024 | 1 024/1 024 |
| Caja exacta del indicador de nivel | 0/512 | 512/512 |
| Nombre íntegramente visible y caja exacta | 0/384 | 384/384 |

El lector omitió los 128 nombres con la región recortada. La huella de las clasificaciones de las 168 imágenes originales permaneció idéntica. Estas variantes miden la respuesta a traslaciones simuladas. Proceden de ocho imágenes y se excluyen de la reserva y de los recuentos de aceptación. La detección desplazada de `ENV` se comprobó con glifos sintéticos. Falta verificar golpes reales independientes con el detector de ventanas activo.

Con el intérprete del proyecto pasaron `python -m pip check`, `python -m pytest -q` (**102 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. El intento de `--coverage-only` devolvió código 1. El informe privado `phase2-koxbi1nm/report.json` registra el error de acceso al manifiesto. La lectura directa de la configuración también devolvió un error de permisos. La fase 2 sigue abierta. Queda pendiente repetir el recuento en la candidata con acceso de lectura, comprobar las cinco escenas, las 14 entidades y los 14 campos OCR en una reserva nueva, verificar el aislamiento humano y superar `validate_phase2.py --frozen` con los umbrales originales.

### Diálogos de combate con el marco recortado · 14 de diciembre de 2026

Se recuperaron cuatro imágenes de desarrollo de la hoja de revisión de barras. Sus huellas RGB coincidieron con las cuatro entradas de `lab-health-pilot-misses.json`. Con el detector de ventanas activo, las seis barras coincidieron en posición y tamaño con las anotaciones revisadas. En dos golpes reales, con desplazamientos de cuatro píxeles a la derecha y siete hacia abajo, la búsqueda por cuadrícula perdió el diálogo. Los otros dos fotogramas mostraban una sola barra y conservaron el diálogo habitual.

El lector comprueba ahora el borde superior y la parte visible de las esquinas cuando dos barras completas indican un desplazamiento común. El divisor de un panel de órdenes invalida el marco. Se devuelve la parte visible de la caja y se desplazan las dos regiones OCR. El lector localizó dos líneas por golpe en ambos casos del piloto y en tres ejemplos exploratorios adicionales sin huella de origen contrastada. Faltan transcripciones independientes para medir CER y WER.

La comprobación privada `dialogue-hud-m8mujkry/audit.py` usa 76 referencias de glifos y una calibración de ventana de desarrollo. El informe `report.json` conserva la comparación. En 96 traslaciones simuladas de tres diálogos se mantuvo el texto del original. Otras 96 traslaciones de dos paneles de órdenes y uno de movimientos dieron cero detecciones de diálogo. Estos controles quedan fuera de la reserva. Pasaron `python -m pip check`, `python -m pytest -q` (**110 pruebas** con temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El intento de `--coverage-only` devolvió código 1 por falta de permiso de lectura del manifiesto, según `phase2-uvnlx0xp/report.json`. La configuración y la copia de la ROM tampoco se pudieron leer. Queda pendiente repetir el recuento con acceso a la candidata y recoger golpes de otras secuencias con cajas y texto revisados. La prueba definitiva exige comprobar las 14 entidades, las cinco escenas, los 14 campos OCR y el aislamiento humano con los umbrales originales, congelar una reserva independiente y superar `validate_phase2.py --frozen`.

### Transcripción de diálogos y cobertura de glifos · 14 de diciembre de 2026

Se transcribieron visualmente 12 líneas en siete imágenes de desarrollo antes de comparar el texto con el lector. Cuatro imágenes coincidían con las huellas del piloto y tres procedían de una hoja exploratoria sin verificación independiente. El ensayo usó el detector de ventanas y las posiciones exactas de las líneas. El catálogo parcial de 76 referencias produjo 20 errores en 142 caracteres (CER del 14,08 %) y 15 en 18 palabras (WER del 83,33 %). Faltaban los caracteres `¡`, `ó` y `Á` y una variante de punto. En cinco casos el lector aceptó una vocal sin tilde.

Se calibraron los cuatro patrones en tres imágenes distintas, con distancia perceptual mínima de 21 frente a las siete revisadas. Con las 80 referencias resultantes, CER y WER fueron del 0 % en las mismas 12 líneas. Al conservar sólo la primera aparición de cada texto quedaron seis líneas, 67 caracteres y nueve palabras, también sin errores. Se eligieron los patrones tras examinar los fallos y los resultados sólo describen ese ajuste. La carpeta privada `dialogue-transcript-ziutn0op` conserva las transcripciones por huella y caja, las etiquetas adicionales, el catálogo complementario, `audit.py` y `report.json`. El ensayo no modificó la candidata.

El recuento de cobertura ahora informa por campo de los caracteres ausentes del catálogo y del número de muestras revisadas afectadas. No detecta variantes gráficas ausentes de un carácter ya registrado. En una prueba sintética por CLI con las cinco escenas, el informe señaló exactamente dos caracteres de diálogo y un dígito de cantidad omitidos. Al completar el catálogo, los avisos desaparecieron y `passed` siguió en `false`. Pasaron `python -m pip check`, `python -m pytest -q` (**111 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El recuento privado devolvió código 1 por falta de acceso al manifiesto (`phase2-cssxjzli/report.json`). Windows también denegó la lectura de la configuración y la ROM. El siguiente paso es repetir `--coverage-only` sobre la candidata con acceso de lectura y comprobar los glifos en diálogos de secuencias nuevas. Quedan pendientes la cobertura independiente de las 14 entidades, cinco escenas y 14 campos OCR, el aislamiento humano y la validación congelada con los umbrales originales.

### Indicador de continuación del diálogo · 14 de diciembre de 2026

Se transcribieron ocho líneas distintas de cuatro capturas de desarrollo, sin repetir textos del ajuste anterior. Se contrastaron sus huellas RGB con dos archivos de propuestas. Dos imágenes tuvieron una única coincidencia cada una, en sesiones, ubicaciones y checkpoints distintos. Las otras dos aparecieron en varios registros y se contaron una sola vez por imagen. La distancia perceptual mínima frente a las referencias disponibles y las siete imágenes del ajuste fue de 7 bits. Esta comprobación parcial no acredita independencia frente a todo el historial.

Con el catálogo de 80 referencias, el OCR interpretó la flecha de avance como un glifo desconocido en dos imágenes. Ahora excluye la última celda de la segunda línea sólo cuando reconoce la forma completa del indicador. Se mantiene la lectura de la celda si contiene una letra o un patrón desconocido. La comprobación también cubre desplazamientos de la interfaz en los cuatro sentidos.

| Muestra de desarrollo | Caracteres | Palabras | CER anterior | WER anterior | CER y WER tras el ajuste |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dos imágenes con una coincidencia por huella | 54 | 7 | 5,56 % | 14,29 % | 0 % |
| Cuatro imágenes en total | 112 | 16 | 3,57 % | 12,50 % | 0 % |

Las mediciones usan las mismas imágenes antes y después de corregir el lector. Quedan fuera de la reserva. La carpeta privada `dialogue-continuation-c8gauevr` conserva `audit.py`, `before.json` y `after.json`. Se repitieron los dos ensayos privados anteriores de diálogos y coincidieron sus informes. Pasaron `python -m pip check`, `python -m pytest -q` (**112 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El informe `phase2-qf4o7ve1/report.json` registra el error de permisos al abrir el manifiesto con `--coverage-only`. Tampoco se pudo leer la configuración ni la ROM. El siguiente paso es repetir el recuento con acceso a la candidata y comprobar la flecha en secuencias nuevas, con y sin indicador. Siguen pendientes la cobertura independiente de las 14 entidades, cinco escenas y 14 campos OCR, el aislamiento humano y la ejecución definitiva de `validate_phase2.py --frozen` con los umbrales originales.

### Observación de la flecha con y sin OCR · 14 de diciembre de 2026

`VisualState.dialogue_continuation` devuelve la posición de la flecha en el fotograma actual si se reconoce el diálogo. Funciona sin OCR y deja intactas las acciones. Con OCR, el texto bruto y los campos localizados reutilizan una sola lectura por línea. Las regresiones sintéticas cubren el parpadeo, los desplazamientos, la ausencia de ventana, los menús y los glifos de forma parecida.

Se revisaron 64 fotogramas de cuatro hojas privadas de desarrollo. Quedaron 49 imágenes distintas por SHA-256 y se excluyeron otras seis a distancia perceptual de seis bits o menos de las referencias y ajustes consultados. La posición o ausencia de la flecha coincidió con las anotaciones en **43 de 43 imágenes** en ambos modos, con 10 positivos y 33 negativos. De ellas, 27 coincidían con archivos RGB sueltos. En seis fotogramas que sólo variaban en la celda del indicador, el texto permaneció estable. Sólo había dos imágenes distintas en esa serie. No se ha acreditado la independencia de las sesiones y se excluye toda la muestra de la reserva.

Para repetir el ensayo desde la raíz del proyecto, ejecutar el `audit.py` privado de `vision/dialogue-indicator-vk6twubr` y comparar el JSON con `report.json` de la misma carpeta. Se reprodujeron ese informe y los tres anteriores de diálogos. Pasaron `python -m pip check`, `python -m pytest -q` (**113 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. En la configuración del piloto accesible sólo cinco de las 14 categorías figuran en alguna revisión exhaustiva y falta el campo OCR `cantidad`. La cobertura de la candidata sigue sin medirse. El intento con `--coverage-only` terminó con código 1 por falta de permiso para abrir el manifiesto (`phase2-n_3ux1al/report.json`). También se denegó la lectura de la configuración y la ROM, y falló la solicitud de acceso adicional.

El siguiente paso es recuperar el acceso de lectura y repetir `--coverage-only` con `candidate-reviewed.json` para priorizar nuevas secuencias. Se mantienen los requisitos de al menos 500 imágenes y dos ubicaciones de prueba, exactitud global de escenas ≥ 95 % y sensibilidad en cada una de las cinco escenas ≥ 90 % y superior a la regla mayoritaria. Cada entidad requiere 20 positivos como mínimo en al menos dos secuencias, algún fotograma negativo, IoU ≥ 0,5 y precisión y sensibilidad ≥ 90 %. Siguen pendientes los 14 campos OCR con CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %, el aislamiento humano y la validación íntegra de una reserva nueva con `validate_phase2.py --frozen`.

### Figuras de NPC fragmentadas por el fondo · 14 de diciembre de 2026

En la escuela, una franja de píxeles coincidente con el fondo separaba partes de algunos NPC. El segmentador conserva las figuras completas y hace una segunda búsqueda sobre fragmentos separados por un píxel. La unión debe caber en 16 × 16, tener al menos 54 píxeles y respetar las zonas ocultas. Se excluyen trazos finos y se exige que algún fragmento cruce un límite de celda de 8 × 8. Estas restricciones eliminaron confusiones con una estantería y con dos celdas diagonales de terreno observadas durante el ajuste.

Se comparó el segmentador aislado de `d53dfd2` con el actual sobre los mismos píxeles, fondos y cajas de NPC revisadas visualmente, con IoU ≥ 0,50. Se corrigieron etiquetas al revisar los desacuerdos de posición y la presencia de un NPC entre la hierba. Ambos lotes sirvieron para el ajuste y se excluyen de la reserva.

| Muestra de desarrollo | Imágenes | Sin NPC | Aciertos anteriores | Aciertos actuales | Falsos positivos antes y después |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dos lotes sin duplicados RGB | 104 | 34 | 117/128 | 123/128 | 0 y 0 |
| Subconjunto con distancia perceptual superior a seis bits | 64 | 25 | 61/66 | 62/66 | 0 y 0 |

Al filtrar por similitud sólo se conserva una de las seis mejoras. En el conjunto de 104 imágenes todavía se omiten cuatro NPC del Centro Pokémon y uno entre la hierba. La independencia por sesión y ubicación queda sin acreditar. Para repetir la comparación desde la raíz del proyecto, ejecutar el archivo privado `vision/npc-fragments-_afv5w80/repeat.py` con el intérprete del proyecto. Se reprodujeron los cuatro informes y el resumen `summary.json`. Pasaron `python -m pip check`, `python -m pytest -q` (**116 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. `--coverage-only` devolvió código 1 al abrir el manifiesto de la candidata por falta de permisos (`phase2-m9_x8mhg/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional. El piloto accesible sigue sin revisión exhaustiva de nueve categorías, incluida NPC, y sin muestras de cantidad. El siguiente paso es repetir el recuento con acceso a la candidata y `candidate-reviewed.json` y contrastar las omisiones en secuencias nuevas de interiores y hierba. Siguen pendientes la reserva independiente, las 14 entidades, cinco escenas y 14 campos OCR con los umbrales anteriores, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### NPC entre la hierba y confusiones con el terreno · 14 de diciembre de 2026

El lector visual ahora reconoce primero los bloques completos de terreno de 16 × 16 y excluye sus píxeles de la segmentación de NPC. Las celdas aisladas de 8 × 8 siguen cediendo prioridad a las figuras. En la hierba, el segmentador puede reunir una parte superior compacta y otra inferior menos visible cuando tienen la misma extensión horizontal y las separan dos filas de textura no uniforme que se repiten en un bloque vecino. Una zona oculta entre ambas impide la unión.

Se compararon las dos versiones con el clasificador estructural, detección de ventanas, segmentación y dos referencias de terreno elegidas durante el diagnóstico. A las 104 imágenes anteriores se añadieron 43 imágenes de desarrollo distintas, con 16 NPC y 27 negativos. Las dos imágenes de calibración del terreno quedaron fuera de la medición. La comparación usa las mismas anotaciones y un IoU mínimo de 0,50.

| Muestra | Aciertos antes | Aciertos después | Falsos positivos antes | Falsos positivos después |
| --- | ---: | ---: | ---: | ---: |
| 147 imágenes distintas por SHA-256 | 139/144 | 140/144 | 5 | 0 |
| 99 imágenes tras descartar distancias perceptuales de seis bits o menos | 74/78 | 74/78 | 5 | 0 |

El acierto recuperado entre la hierba queda fuera del subconjunto filtrado. Persisten cuatro omisiones en dos imágenes del Centro Pokémon. Los resultados dependen del catálogo de terreno empleado y no acreditan independencia por ubicación o sesión. Las muestras quedan fuera de la reserva. El archivo privado `vision/npc-grass-kf0et5bv/repeat.py`, ejecutado desde la raíz del proyecto, reprodujo `pipeline-before.json` y `pipeline-after.json`. Pasaron `python -m pip check`, `python -m pytest -q` (**118 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. Los informes `phase2-yhgpmh35/report.json` y `phase2-azed8z8z/report.json` registran el error de acceso al manifiesto. Ambos intentos de `--coverage-only` devolvieron código 1. También fallaron la lectura de la configuración y la solicitud de acceso adicional. El piloto accesible sigue sin revisión exhaustiva de nueve categorías y sin el campo OCR de cantidad. El siguiente paso es repetir el recuento con acceso a la candidata y `candidate-reviewed.json` y contrastar los NPC parcialmente ocultos por mostradores en interiores nuevos. Siguen pendientes la reserva independiente, los umbrales originales para 14 entidades, cinco escenas y 14 campos OCR, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### NPC junto a mostradores y coste de las máscaras · 14 de diciembre de 2026

Se calibraron dos plantillas con máscara a partir de un fotograma anterior del mismo recorrido del Centro Pokémon. Una figura estaba recortada por el borde superior y se usó su parte visible de 16 × 12. La segunda referencia mide 16 × 16. Al cargar ambas con `build_reader`, las dos cajas coincidieron con las anotaciones en los dos fotogramas afectados, con IoU de 0,75 y 1,00 respectivamente. La distancia perceptual a la referencia fue de 55 y 60 bits. Las poses se repiten y se eligieron tras revisar los fallos. El ensayo sólo mide el ajuste en desarrollo.

Al añadir estas referencias al lector del ensayo anterior, el resultado pasó de **140/144 a 144/144 NPC** en 147 imágenes, sin falsos positivos. Sólo cambiaron las detecciones en los dos fotogramas del Centro Pokémon. El subconjunto de 99 imágenes filtrado por similitud pasó de 74/78 a 78/78. Las referencias privadas se conservan por separado en `vision/npc-counter-mlr3up87/templates.json`. La configuración candidata sigue intacta.

La búsqueda calcula la máxima similitud posible a partir de hasta 24 píxeles distribuidos por la máscara. Descarta una posición sólo si ni siquiera la coincidencia perfecta de los píxeles restantes permitiría alcanzar el umbral. La puntuación de cada detección usa la máscara completa. En CPU, con tres máscaras disponibles del personaje y las dos de NPC, la mediana de 441 búsquedas por versión pasó de **29,55 a 3,85 ms por imagen**. El tiempo mide sólo la búsqueda de esas cinco plantillas. El script privado `vision/npc-counter-mlr3up87/repeat.py`, ejecutado desde la raíz del proyecto, reprodujo las cajas, el orden y las puntuaciones de ambas versiones. El resumen está en `summary.json`.

Pasaron `python -m pip check`, `python -m pytest -q` (**124 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. Las regresiones contrastan cinco tamaños de máscara con la búsqueda exhaustiva y comprueban que un error en cualquiera de 192 posiciones impide una coincidencia exacta.

La fase 2 permanece abierta. `--coverage-only` devolvió código 1 por falta de permiso al abrir el manifiesto (`phase2-mg166i78/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional. En el piloto accesible siguen faltando nueve categorías con revisión exhaustiva y el campo OCR de cantidad. El siguiente paso es repetir el recuento con acceso a la candidata y `candidate-reviewed.json` y comprobar las máscaras en otros interiores con personajes y mostradores distintos. Quedan pendientes la reserva independiente, las 14 entidades, las cinco escenas, los 14 campos OCR, el aislamiento humano y la ejecución de `validate_phase2.py --frozen` con los umbrales originales.

### Objetos y NPC en interiores · 14 de diciembre de 2026

Se añadieron 39 imágenes distintas de interiores al ensayo de desarrollo. Las dos máscaras del Centro Pokémon no se activaron en ninguna de ellas. Al incorporar una máscara de objeto del bosque a ambas versiones del lector, cinco personajes se confundieron con objetos. La puntuación de 0,9709 superaba el umbral de búsqueda pese a tres discrepancias en 55 píxeles. La caja detectada impedía segmentar el NPC. Ahora los objetos con máscara exigen coincidencia exacta de luminancia. Las variantes gráficas ausentes del catálogo podrían provocar omisiones. También se conserva la segmentación fuera de las ventanas cuando un menú de respuesta deja visible parte del mapa sobre el diálogo.

| Categoría revisada | Imágenes | Negativas | Aciertos antes | Aciertos después | Falsos positivos antes y después |
| --- | ---: | ---: | ---: | ---: | ---: |
| NPC | 186 | 65 | 202/211 | 211/211 | 0 y 0 |
| Objeto | 52 | 23 | 57/57 | 57/57 | 5 y 0 |

El recuento de objetos se limita a las imágenes revisadas para esa categoría. Se anotaron las bolas visibles sobre la mesa y en el suelo sin inferir su contenido. Con distancia perceptual superior a seis bits quedaron 121 imágenes para NPC y 29 para objetos. Los aciertos de NPC pasaron de 106/112 a 112/112 y se mantuvieron los 30/30 objetos, con dos falsos positivos antes y ninguno después.

Las huellas RGB de 16 de las 39 imágenes coincidieron con dos registros de reproducción, ocho por registro. En esas 16 imágenes los aciertos pasaron de 22/24 a 24/24 NPC y se mantuvieron los 8/8 objetos con dos falsos positivos menos. Este contraste de huellas no acredita independencia respecto al historial de calibración. Todas las imágenes quedan fuera de la reserva. El script privado `vision/npc-item-q4vpsz66/repeat.py` reprodujo `before.json` y `after.json` desde la raíz del proyecto. `summary.json` conserva la comparación por subconjunto. Pasaron `python -m pip check`, `python -m pytest -q` (**126 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El informe `phase2-tl9hau7u/report.json` registra el error de permisos al abrir el manifiesto con `--coverage-only` (código 1). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional. El piloto accesible sigue sin revisión exhaustiva de nueve categorías y sin el campo OCR de cantidad. Hay que repetir el recuento con acceso a la candidata y `candidate-reviewed.json` y medir las omisiones de objetos con variantes de apariencia en secuencias nuevas. Siguen pendientes los umbrales originales de las 14 entidades, cinco escenas y 14 campos OCR en una reserva independiente, el aislamiento humano y la validación definitiva con `validate_phase2.py --frozen`.

### Variedad de objetos dentro de la máscara · 14 de diciembre de 2026

En las 57 cajas de objeto del ensayo anterior había cuatro recortes de luminancia distintos de 16 × 16, pero **un solo patrón en los 55 píxeles de la máscara**. La variación observada quedaba fuera de la máscara. Esos aciertos no acreditan que el detector reconozca otra apariencia del objeto.

El informe `coverage.entities.objeto.mask_coverage` distingue los patrones observados en la posición anotada, los ausentes del entrenamiento y las cajas sin máscara del tamaño adecuado. Agrupa máscaras equivalentes y cuenta cada anotación una sola vez aunque coincida con varias referencias. Una regresión sintética cambió un píxel dentro de la máscara y desplazó las dos variantes a coordenadas impares. Con una referencia se detectó una de las dos variantes y el recuento señaló la otra. Con ambas referencias se detectaron las dos. Los mínimos de positivos, secuencias y negativos siguieron pendientes.

Se preparó un subconjunto privado de desarrollo con una referencia del bosque y 16 imágenes distintas de dos planes de reproducción, contrastadas por SHA-256. Se usaron fotogramas relativos al inicio de cada plan y se omitió la repetición final de la primera imagen. Con `--coverage-only` hubo ocho positivos de objeto, todos de una misma secuencia, y ocho negativos. Una ejecución separada del detector de objetos obtuvo 8/8 y cero falsos positivos. Faltan al menos 12 positivos y otra secuencia positiva en este subconjunto. Sólo hay escenas de mapa, 13 categorías con soporte insuficiente y ningún campo OCR anotado. El conjunto carece de partición de validación y queda excluido de la reserva.

Desde la raíz del proyecto, el archivo privado `vision/item-coverage-shc4odli/audit.py` reprodujo `summary.json`. Los informes `phase2-c104_3no/report.json` y `phase2-of4r6jm2/report.json` conservaron `passed: false`. Pasaron `python -m pip check`, `python -m pytest -q` (**129 pruebas**, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El intento con la candidata original devolvió código 1 por falta de acceso al manifiesto (`phase2-ub77lx0v/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional. El siguiente paso es repetir `--coverage-only` con acceso a `candidate-reviewed.json` y buscar una segunda secuencia positiva con cambios dentro de la máscara. Quedan pendientes la independencia del corpus definitivo, los umbrales originales para 14 entidades, cinco escenas y 14 campos OCR, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### Integridad de las cajas de referencia · 14 de diciembre de 2026

En una copia en memoria de las anotaciones de desarrollo, añadir 12 repeticiones de la primera caja de objeto elevaba de 8 a 20 tanto los positivos como las cajas representadas por la máscara. La prueba seguía teniendo una sola secuencia positiva. Ahora el recuento, el diagnóstico de máscaras y la evaluación rechazan el duplicado e identifican el fotograma y el índice de la anotación. También se rechazan cajas vacías, fuera de pantalla o con coordenadas no enteras.

La regresión `test_duplicate_box_cannot_supply_twentieth_positive` comprueba las 14 categorías con 19 cajas, dos secuencias positivas y un fotograma negativo. En cada categoría el intento de alcanzar 20 repitiendo una caja produjo un error. Se admiten cajas iguales en categorías distintas y en fotogramas diferentes.

Desde la raíz del proyecto, `vision/item-coverage-shc4odli/audit.py` del directorio privado reprodujo el resumen anterior. El nuevo informe `phase2-yq108w8j/report.json` fue idéntico byte a byte a `phase2-c104_3no/report.json`. En 16 imágenes de prueba sólo NPC alcanzó el soporte mínimo (24 positivos, dos secuencias y cuatro negativos). Objeto tuvo ocho positivos de una secuencia y ocho negativos. Siguen faltando 12 positivos de objeto y una segunda secuencia positiva. Sólo se observó un patrón dentro de la máscara. El subconjunto de desarrollo cubre una de cinco escenas, carece de los 14 campos OCR y no tiene partición de validación.

Pasaron `python -m pip check`, `python -m pytest -q` (141 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. En la candidata completa, `--coverage-only` devolvió código 1 al abrir el manifiesto por falta de permisos (`phase2-czczauk5/report.json`). También se denegó la lectura de `candidate-reviewed.json` y falló la solicitud de acceso adicional.

La fase 2 sigue abierta. El siguiente paso es repetir el recuento de la candidata con acceso de lectura y obtener otra secuencia positiva con variación dentro de la máscara. Queda pendiente comprobar en un corpus definitivo independiente de al menos 500 imágenes las cinco escenas (exactitud global ≥ 95 %, sensibilidad por escena ≥ 90 % y superior a la regla mayoritaria), las 14 entidades (IoU ≥ 0,50, precisión y sensibilidad ≥ 90 %, revisión exhaustiva, 20 positivos de al menos dos secuencias y algún negativo por categoría) y los 14 campos OCR (CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %). También se requieren dos ubicaciones de prueba, aislamiento humano y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### Objetos en dos secuencias y tilde del diálogo de recogida · 14 de diciembre de 2026

Se vincularon por SHA-256 34 imágenes distintas de desarrollo con cinco planes registrados. Se conservó la primera aparición de cada imagen y sólo se puntuaron las categorías con revisión exhaustiva. La comprobación de huellas no implicó una nueva ejecución del emulador. En este recuento se incluyó como muestra de desarrollo una imagen del bosque ya utilizada para calibrar la máscara. Todo el subconjunto queda excluido de la reserva.

| Categoría | Positivos | Secuencias positivas | Imágenes negativas |
| --- | ---: | ---: | ---: |
| NPC | 51 | 4 | 5 |
| Objeto | 10 | 2 | 9 |
| Cuadro de diálogo | 1 | 1 | 0 |

Con la misma máscara de 55 píxeles y una referencia del laboratorio se detectaron los dos objetos del bosque. En sentido inverso se detectaron los ocho del laboratorio. Ambas comprobaciones usaron las mismas nueve imágenes negativas y dieron cero falsos positivos. Las diez cajas comparten un solo patrón dentro de la máscara. Faltan diez positivos para el mínimo en este subconjunto y sigue pendiente comprobar otra apariencia.

En las dos líneas del mensaje de recogida, el lector con 80 referencias leyó «e» en lugar de «é». La referencia añadida procede de un menú distinto, a 61 bits de distancia perceptual del diálogo. Se contrastaron las tres palabras con la revisión previa y el signo final con una referencia exacta. En esos 18 caracteres el CER pasó del 5,56 % al 0 % y el WER del 33,33 % al 0 %. Las 12 líneas de combate anteriores (142 caracteres, 18 palabras) conservaron CER y WER del 0 %. Son resultados de calibración. La configuración candidata permanece intacta.

El calibrador distingue las colisiones exactas de los pares separados por uno o dos píxeles. El catálogo privado de 81 referencias dio cinco pares cercanos y ninguna colisión. Desde la raíz del proyecto, `repeat.py` y `regression.py` en el directorio privado `vision/item-dialogue-fe3ou4iq` reproducen las comprobaciones. Los informes de `--coverage-only` de `phase2-4gm40jd0` y `phase2-bma5re1_` fueron idénticos y conservaron `passed: false`. La configuración de recuento contiene sólo anotaciones, sin catálogo ni particiones de entrenamiento o validación. El ensayo del lector utiliza el catálogo por separado.

Pasaron `python -m pip check`, `python -m pytest -q` (142 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. En la candidata completa, el recuento terminó con código 1 por falta de acceso al manifiesto (`phase2-srzcxsud/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional.

La fase 2 sigue abierta con los umbrales anteriores. En las 34 imágenes sólo hay mapa y diálogo, sólo NPC alcanza el soporte mínimo de las 14 entidades y sólo hay anotaciones de diálogo entre los 14 campos OCR. El siguiente paso es recuperar el acceso a la candidata, repetir `--coverage-only` con `candidate-reviewed.json` y contrastar el catálogo con otra secuencia de recogida que incluya tildes y objetos de apariencia distinta. Quedan pendientes el corpus definitivo independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### Dígitos del OCR y salida de la tienda · 14 de diciembre de 2026

El catálogo de desarrollo de 81 referencias carecía de los dígitos 6, 7 y 8. Se localizaron las tres referencias del piloto en imágenes privadas de calibración y se comprobaron sus SHA-256. El calibrador distingue ahora dígitos ausentes de los que sólo tienen variantes ambiguas. El catálogo ampliado a 84 referencias cubre los diez dígitos sin colisiones. La lectura numérica sigue exigiendo coincidencia exacta.

Se añadieron nueve imágenes vinculadas por SHA-256 a dos planes registrados. En las 43 imágenes de desarrollo el clasificador estructural acertó 33 mapas, siete combates, un menú, un diálogo y una transición. La regla mayoritaria acertó 33/43. Tres escenas tienen una sola muestra. La transición uniforme se registró sin atribuirle una ubicación del juego. No se repitió la emulación y todas las imágenes quedan excluidas de la reserva.

| Comprobación | Lector anterior con 81 referencias | Lector anterior con 84 | Lector actualizado con 84 |
| --- | ---: | ---: | ---: |
| Campos numéricos tras eliminar repeticiones | 0/3 | 3/3 | 3/3 |
| Indicadores de nivel | 4/10 | 10/10 | 10/10 |
| Opciones de tienda | 2/3 | 2/3 | 3/3 |
| Estados alterados | 3/3 | 3/3 | 3/3 |

Las siete lecturas recuperadas se reducen a dos muestras de nivel y una de dinero. Las tres eran abstenciones. El nivel se contrastó con la celda de calibración etiquetada y el saldo con la cifra registrada en el recorrido de compras. La revisión de la tienda añadió la salida «¡ADIÓS!» a las dos opciones anotadas previamente. El lector comprueba la tercera fila mientras el listado de artículos esté cerrado y evita duplicar una opción ya localizada por plantilla. Las tres categorías de entidades de la tabla tuvieron cero falsos positivos en las imágenes puntuadas para cada una.

Dos ejecuciones de `vision/shop-digits-xwglx8el/repeat.py` del directorio privado desde la raíz del proyecto reprodujeron `summary.json`. Los informes `phase2-dmx73dzl/report.json` y `phase2-d3biza28/report.json` de `--coverage-only` fueron idénticos y conservaron `passed: false`. El recuento usa sólo anotaciones, sin particiones de entrenamiento ni validación. La comparación de lectores usa los catálogos por separado. Pasaron `python -m pip check`, `python -m pytest -q` (144 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. Sólo NPC alcanza el soporte mínimo entre las 14 categorías y hay anotaciones de 3 de los 14 campos OCR. No se encontró una imagen accesible vinculada a la recogida del Antídoto. La candidata completa devolvió código 1 por falta de permiso para abrir el manifiesto (`phase2-4aiqylz5/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional. El siguiente paso es repetir `--coverage-only` con acceso a `candidate-reviewed.json` y ampliar las referencias de PS y PP de los combates con transcripciones independientes. Siguen pendientes los umbrales originales en un corpus definitivo independiente, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### PS de tres cifras y lectura de PP · 14 de diciembre de 2026

En una prueba sintética el lector devolvía 23/40 al mostrar 123/240. Las regiones de PS actuales y máximos sólo abarcaban las dos últimas cifras. En combate y en la ficha de estadísticas, el lector amplía ahora cada región de 16 a 24 píxeles si la celda de las centenas contiene trazos. La lectura exacta se abstiene si esa cifra resulta irreconocible. Las regresiones cubren también el desplazamiento del combate, la ausencia del separador y la distinción entre PP actuales y máximos cuando coinciden. La lectura de centenas sólo se ha comprobado con imágenes sintéticas.

Se revisaron siete fotogramas de combate de dos secuencias ya utilizadas en desarrollo. Se transcribieron los números a partir de los trazos visibles antes de compararlos con el OCR. Se contrastaron los PS con la proporción de barra rellena y los PP con las posiciones a ambos lados del separador. Las 18 lecturas coincidieron con las transcripciones. Al eliminar repeticiones por secuencia, campo, posición y valor quedaron **3/3 PS actuales, 3/3 PS máximos y 4/4 PP**. Se localizaron 13/13 barras de salud sin falsos positivos. Las observaciones numéricas del lector anterior y del actualizado coincidieron en las 43 imágenes. Ninguna de las siete capturas de combate tenía PS de tres cifras.

Desde la raíz del proyecto, dos ejecuciones de `vision/health-pp-ndk63mzw/repeat.py` del directorio privado reprodujeron `summary.json`. El script contrasta las transcripciones, las huellas RGB y las lecturas con el catálogo de 84 referencias. Los informes de `--coverage-only` de `phase2-mnd3dxxn` y `phase2-16e0_nrg` fueron idénticos y conservaron `passed: false`. Este subconjunto sólo contiene imágenes de desarrollo, sin particiones de entrenamiento ni validación. Pasaron `python -m pip check`, `python -m pytest -q` (149 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El subconjunto cubre las cinco escenas, tres con una sola muestra, y 6 de los 14 campos OCR. Sólo NPC alcanza el soporte mínimo entre las 14 entidades. A las barras les faltan siete positivos. La candidata completa devolvió código 1 por falta de permiso para leer el manifiesto (`phase2-91jovl_5/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional. El siguiente paso es repetir el recuento con acceso a `candidate-reviewed.json` y comprobar los PS de tres cifras en otra secuencia real de combate y en la ficha de estadísticas. Quedan pendientes los umbrales originales en una reserva independiente, el aislamiento humano y la validación definitiva con `--frozen`.

### Nombre durante un estado alterado y cobertura de los 14 campos OCR · 15 de diciembre de 2026

El lector descartaba el nombre del Pokémon propio cuando el estado alterado ocupaba el lugar del nivel. Ahora conserva el nombre visible si reconoce el estado por coincidencia exacta y localiza la barra de salud correspondiente. Omite el nivel oculto. Las regresiones comprueban los cinco códigos de estado, un código desconocido, la ausencia de barra, los desplazamientos y los nombres recortados.

Se localizaron 474 imágenes RGB distintas en los PNG del directorio privado de recorridos de laboratorio. En las posiciones habituales se encontraron 102 separadores de PS de combate y uno en la ficha de estadísticas. Ninguno tenía trazos en las centenas. La comprobación de tres cifras en secuencias reales independientes sigue pendiente. Se recuperaron también imágenes de la recogida del Antídoto. Hubo una detección antes de la recogida y ninguna en el diálogo ni en la imagen posterior. Los 55 píxeles de la máscara coincidían con la referencia anterior, por lo que sigue pendiente otra apariencia.

Se incorporaron 15 imágenes a las 43 de desarrollo. Se contrastaron sus huellas RGB con pasos de los planes guardados, sin volver a ejecutar el emulador. En los diez fotogramas de combate añadidos, el recorte del nombre coincidía píxel a píxel con el de la ficha. Las diez lecturas del mismo nombre en esa posición y secuencia cuentan una sola vez en las métricas. La referencia de «Í» procede del listado de una tienda, a 45 bits de distancia perceptual del diálogo de recogida.

| Configuración de desarrollo | Nombres recuperados en los diez fotogramas | CER en 69 caracteres | WER en 9 palabras | Campos numéricos |
| --- | ---: | ---: | ---: | ---: |
| Lector anterior y 84 referencias | 0/10 | 15,94 % | 22,22 % | 27/27 |
| Lector corregido y 84 referencias | 10/10 | 1,45 % | 11,11 % | 27/27 |
| Lector corregido y 85 referencias | 10/10 | 0 % | 0 % | 27/27 |

El clasificador estructural acertó las 58 escenas de desarrollo (33 mapas, 17 combates, cinco menús, dos diálogos y una transición). La regla mayoritaria acertó 33/58. Se revisaron 30 barras de salud y 13 estados alterados sin omisiones ni falsos positivos en las imágenes puntuadas para cada categoría. De las 14 entidades, sólo NPC y barra de salud reúnen el soporte mínimo. Hay anotaciones de los 14 campos OCR, seis de ellos con una sola muestra. Se conservaron los umbrales originales. Este material se utilizó para el ajuste y queda excluido de la reserva.

Desde la raíz del proyecto, `repeat.py` y `extra.py` en el directorio privado `vision/status-names-zsjtje8n` reproducen las comprobaciones. Se descartó la comparación preliminar de `summary.json` porque mezclaba las clases de diálogo de dos versiones. La comparación corregida `comparison.json` carga cada lector con su propia clase. Los informes de `--coverage-only` de `phase2-zzj2mjfw` y `phase2-jmqfokeg` fueron idénticos y conservaron `passed: false`. El recuento sólo usa anotaciones, sin catálogo ni particiones de entrenamiento o validación. Los catálogos se evaluaron por separado. `previous_health.py` reprodujo el ensayo anterior con la versión correspondiente del lector.

Pasaron `python -m pip check`, `python -m pytest -q` (149 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. En la candidata completa, el recuento terminó con código 1 por falta de acceso al manifiesto (`phase2-ymal6s_s/report.json`). También se denegó la lectura de la configuración y falló la solicitud de acceso adicional.

La fase 2 sigue abierta. El siguiente paso es revisar exhaustivamente los objetos y cuadros de diálogo de los planes recuperados, contrastando las cajas con las imágenes previas y posteriores a cada interacción. Hay que repetir el recuento de la candidata cuando sea legible. Siguen pendientes la reserva definitiva independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Objetos y cuadros de diálogo en 90 imágenes de desarrollo

Se incorporaron 32 fotogramas distintos de tres planes recuperados. Se comprobaron sus huellas RGB contra los pasos guardados sin ejecutar el emulador. Se revisaron las dos categorías en las 90 imágenes. Se contrastaron las cajas de objeto con recortes completos de 16 × 16 y los cuadros de diálogo con la franja perimetral de ocho píxeles. En dos recogidas, los 55 y 72 píxeles que cambiaron por encima del diálogo quedaron dentro de la caja del objeto. En el laboratorio se comprobó también que el objeto seguía visible al abrirse el cuadro.

| Categoría | Positivos | Negativos | Secuencias positivas | Máximo de cajas en una secuencia | Recortes distintos |
| --- | ---: | ---: | ---: | ---: | ---: |
| Objeto | 34 | 56 | 4 | 17 | 3 |
| Cuadro de diálogo | 28 | 62 | 5 | 16 | 27 |

El nuevo apartado `coverage.entity_diversity` calcula estos dos últimos recuentos para las 14 categorías. La concentración de objetos limita lo que se puede concluir sobre su aspecto en otras secuencias. Al excluir la imagen usada para la plantilla, el lector acertó 89/89 escenas y localizó 33 objetos y 28 cuadros sin falsos positivos ni omisiones con IoU mínimo de 0,50. Son resultados de desarrollo con material de calibración y secuencias compartidas. Las 90 imágenes quedan excluidas de la reserva definitiva.

El recuento incluye 51 mapas, 17 combates, 16 diálogos, cinco menús y una transición. Hay cuadros de diálogo también en combate y menú. Sólo objeto, cuadro de diálogo, NPC y barra de salud reúnen el soporte mínimo. Faltan 17 positivos y otra secuencia para opción de menú, diez positivos para indicador de nivel y siete para estado alterado. Siguen sin positivos revisados el personaje, los obstáculos, las puertas, los caminos, los elementos de combate, los Pokémon en combate y los elementos interactivos. Los 14 campos OCR conservan sus anotaciones, seis con una sola muestra. La configuración de recuento omite el catálogo de glifos y no se volvieron a puntuar las lecturas OCR.

Se mantienen los mínimos de 500 imágenes, dos ubicaciones de prueba, 95 % global y 90 % por escena, superando la regla mayoritaria en las cinco escenas. Por entidad se requieren 20 positivos, dos secuencias positivas, algún negativo y al menos el 90 % de precisión y sensibilidad. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Desde la raíz del proyecto, el intérprete del entorno y el script privado `vision/items-dialogues-dxcj9_sf/repeat.py` reproducen el ensayo y comprueban `summary.json`. Los informes de `--coverage-only` de `phase2-d6778grw` y `phase2-o2h255z2` fueron idénticos byte a byte. El conjunto sólo contiene la partición de prueba de desarrollo y mantiene `passed` e `integrity` en falso. En la candidata completa, el recuento terminó con código 1 por falta de permisos de lectura del manifiesto (`phase2-y26i90j3/report.json`). También se denegó el acceso a `candidate-reviewed.json` y falló la solicitud de acceso adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (150 pruebas, un aviso de SDL2 y temporales privados) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es revisar los indicadores de nivel y los estados alterados en otras secuencias de combate y repetir `--coverage-only` con `candidate-reviewed.json` cuando se pueda leer la candidata. Quedan pendientes la reserva independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Nombre desplazado con el nivel y la barra inmóviles

Se recuperaron 25 capturas de combate de dos planes guardados, con comprobación de la huella RGB de cada paso. Se conservó la ubicación como desconocida en 15 de ellas. No se volvió a ejecutar el emulador. En un par de imágenes, la fila del nombre del rival coincidió exactamente al compensar seis píxeles de desplazamiento horizontal. Las filas del nivel y la barra eran idénticas sin compensación. El lector anterior omitía el nivel al fallar la lectura del nombre.

El lector puede ahora usar la barra de salud del lado correspondiente para leer el nivel aunque falle el nombre. Si la lectura inicial del nombre falla con glifos desconocidos, busca desplazamientos horizontales de hasta siete píxeles. Sólo recupera el nombre con una alineación única de glifos exactos que abarque todos los trazos. Las pruebas sintéticas cubren desplazamientos en ambos sentidos, la barra del lado equivocado, dos alineaciones posibles y daños en el nombre y en el dígito.

| Medida en desarrollo | Lector anterior | Lector corregido |
| --- | ---: | ---: |
| Indicadores de nivel detectados | 52/53 | 53/53 |
| Estados alterados detectados | 24/24 | 24/24 |
| CER en 81 caracteres | 7,41 % | 0 % |
| WER en 11 palabras | 9,09 % | 0 % |
| Valores numéricos tras deduplicar | 34/34 | 34/34 |

No hubo falsos positivos en las dos categorías revisadas. El nivel tenía siete negativos y cuatro secuencias positivas. El estado tenía 20 negativos y tres secuencias positivas, todas con el mismo recorte de envenenamiento. La omisión del nivel se aprecia en el recuento de cajas y en la comprobación individual del fotograma. La deduplicación del OCR ya había contado ese valor y posición en la misma secuencia. Hay referencias de los 14 campos OCR, seis con una sola muestra. El clasificador estructural acertó 115/115 escenas de desarrollo (51 mapas, 42 combates, 16 diálogos, cinco menús y una transición), frente a 51/115 de la regla mayoritaria. Se excluye este conjunto de ajuste de la reserva definitiva.

Seis de las 14 entidades reúnen el soporte mínimo de desarrollo. A las opciones de menú les faltan 17 positivos y otra secuencia. Siguen sin positivos revisados el personaje, los obstáculos, las puertas, los caminos, los elementos de combate, los Pokémon en combate y los elementos interactivos. Se mantienen los umbrales de 500 imágenes, dos ubicaciones de prueba, 95 % global y 90 % por escena superando la mayoría en las cinco. Cada entidad requiere 20 positivos en al menos dos secuencias, negativos revisados, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Desde la raíz del proyecto, ejecutar el script privado `vision/battle-rows-ibzfti_4/repeat.py` con `--previous` reproduce la referencia anterior y sin argumentos comprueba el lector corregido. Los informes de `--coverage-only` de `phase2-gmlghzzf` y `phase2-nvypy5l_` fueron idénticos byte a byte. El recuento usa sólo la partición de prueba de desarrollo y sus anotaciones, sin catálogo. La evaluación del lector emplea el catálogo privado por separado. Ambos informes conservan `passed` e `integrity` en falso. La candidata completa dio código 1 por falta de permisos en el manifiesto (`phase2-7lghgzpe/report.json`). También se denegó la lectura de `candidate-reviewed.json` y falló la solicitud de acceso adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (156 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es revisar los paneles de órdenes y movimientos y todas sus opciones visibles en secuencias distintas, y repetir el recuento de la candidata cuando sea legible. Quedan pendientes el corpus definitivo independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Paneles de combate y opciones visibles

Se añadieron siete imágenes de desarrollo con huellas RGB coincidentes con los pasos de dos planes guardados. Tres figuraban como capturas solicitadas y otras cuatro proceden de PNG conservados de pasos intermedios sin esa marca. Las siete mantienen la ubicación sin determinar. No se ejecutó el emulador. En los 49 combates se revisaron las dos categorías completas mediante los bordes y los rótulos visibles. Se distinguieron 15 pantallas de órdenes, cuatro de movimientos y 30 de diálogo.

El panel de tipo y PP cubre una esquina de la lista de movimientos. El lector recupera la lista cuando identifica el panel superpuesto, las otras tres esquinas y el tramo superior visible. Para localizar el símbolo del equipo comprueba el panel de órdenes, los tres rótulos de texto y los trazos de dos celdas distintas. Es una detección por posición y forma. El símbolo se repite en los 15 ejemplos y el cursor aparece junto a él en uno. Falta contrastar esta regla en secuencias independientes. Las flechas izquierda y derecha se ofrecen para las órdenes y se mantienen los controles verticales de la lista.

| Categoría | Lector anterior | Lector corregido | Negativos revisados | Secuencias positivas | Recortes distintos |
| --- | ---: | ---: | ---: | ---: | ---: |
| Elementos de combate | 19/23 | 23/23 | 31 | 4 | 8 |
| Opciones de menú | 57/72 | 72/72 | 31 | 4 | 10 |

No hubo falsos positivos en las dos categorías puntuadas. Los 23 paneles corresponden a 19 imágenes. Las 72 opciones incluyen 60 órdenes, nueve movimientos y tres opciones de tienda. El clasificador estructural acertó las 122 escenas de desarrollo (51 mapas, 49 combates, 16 diálogos, cinco menús y una transición), frente a 51/122 de la regla mayoritaria. Con el catálogo privado y tras deduplicar, el OCR obtuvo 34/34 valores numéricos, CER de 0 % en 129 caracteres y WER de 0 % en 18 palabras. Se cubren los 14 campos OCR, seis con una sola muestra. Estas imágenes de ajuste quedan excluidas de la reserva definitiva.

Ocho de las 14 entidades alcanzan el soporte mínimo de desarrollo. Siguen sin positivos revisados el personaje, los obstáculos, las puertas, los caminos, los Pokémon en combate y los elementos interactivos. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global y 90 % por escena, superando la regla mayoritaria en las cinco. Cada entidad requiere 20 positivos, dos secuencias positivas, algún negativo, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Desde la raíz del proyecto, el script privado `vision/battle-panels-vv_lk0xv/repeat.py` compara con `baseline.json` al usar `--previous` y comprueba `summary.json` sin argumentos. Los informes de `--coverage-only` de `phase2-ap0yk4hb` y `phase2-4hx82lhb` fueron idénticos byte a byte. El recuento usa las anotaciones de desarrollo sin catálogo ni particiones de entrenamiento o validación. Ambos informes conservan `passed` e `integrity` en falso. En la candidata completa el recuento dio código 1 por falta de permisos en el manifiesto (`phase2-dx74yzkm/report.json`). También se denegó la lectura de `candidate-reviewed.json` y falló la solicitud de acceso adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (158 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es revisar las siluetas de ambos Pokémon en los combates recuperados, distinguiendo las vistas tapadas por la lista de movimientos y las ausencias tras un debilitamiento. Hay que repetir el recuento de la candidata cuando sea legible. Quedan pendientes el corpus definitivo independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Siluetas de ambos Pokémon en combate

Se añadieron cuatro imágenes de dos planes guardados, una captura solicitada y tres PNG intermedios cuyas huellas RGB coinciden con los pasos correspondientes. Se conservó la ubicación como desconocida. No se ejecutó el emulador. En los 53 fotogramas de combate se revisaron las dos zonas de la pantalla. Las cajas de las poses cubiertas por efectos se contrastaron con poses sin efectos. En dos impactos se comprobó el desplazamiento mediante comparación de los píxeles de ambas figuras.

El lector localiza la vista trasera mediante bloques uniformes de 2 × 2 píxeles junto a la base del área del jugador. Exige la barra de salud correspondiente y omite la vista cubierta por el panel de PP. Para el rival prioriza el contorno más oscuro, evitando ampliar la caja por efectos grises. Si sólo queda la barra rival, comprueba los trazos de las dos filas de su cabecera. Dos barras desplazadas de forma coherente permiten trasladar las zonas de búsqueda. Las coincidencias por plantilla y por geometría se cuentan una sola vez.

| Siluetas en desarrollo | Lector anterior | Lector corregido |
| --- | ---: | ---: |
| Vistas traseras | 0/47 | 47/47 |
| Rivales | 41/46 | 46/46 |
| Falsos positivos | 1 | 0 |
| Omisiones | 52 | 0 |

Se puntuaron 93 cajas con IoU mínimo de 0,50 en cuatro secuencias. La figura propia estaba tapada en cuatro pantallas y ausente en otras dos. En siete pantallas faltaba el Pokémon rival, incluida una con el entrenador en su lugar. Los 73 negativos de la categoría proceden de otras escenas. Todas las vistas traseras corresponden a una misma especie y se revisaron cinco apariencias rivales. Se necesitan otras especies y secuencias independientes para medir la generalización. Estas imágenes de desarrollo quedan excluidas de la reserva definitiva.

El clasificador estructural acertó 126/126 escenas (53 combates, 51 mapas, 16 diálogos, cinco menús y una transición), frente a 53/126 de la regla mayoritaria. Con el catálogo privado y tras deduplicar, el OCR mantuvo 34/34 valores numéricos y CER y WER de 0 % en 129 caracteres y 18 palabras. Hay referencias de los 14 campos OCR, seis con una sola muestra. Nueve de las 14 entidades reúnen el soporte mínimo de desarrollo. Siguen sin positivos revisados el personaje, los obstáculos, las puertas, los caminos y los elementos interactivos.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, el 95 % global y el 90 % por escena, superando la regla mayoritaria en las cinco. Cada entidad requiere 20 positivos en al menos dos secuencias, negativos revisados, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Desde la raíz del proyecto, el script privado `vision/battle-silhouettes-zjauqzwa/repeat.py` reproduce la referencia anterior con `--previous` y comprueba el lector actual sin argumentos. Los informes de `--coverage-only` de `phase2-gl49mn1y` y `phase2-k7h98kky` fueron idénticos byte a byte. El recuento usa sólo la partición de prueba de desarrollo y sus anotaciones, sin catálogo. Ambos informes conservan `passed` e `integrity` en falso. En la candidata completa el recuento terminó con código 1 por falta de permisos en el manifiesto (`phase2-a6beu7f4/report.json`). También se denegó la lectura de `candidate-reviewed.json` y falló la solicitud de acceso adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (167 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es revisar la posición del personaje en los mapas de interior y exterior mediante pares de imágenes antes y después de un desplazamiento, incluidos los casos con NPC próximos. Hay que repetir el recuento de la candidata cuando sea legible. Quedan pendientes el corpus definitivo independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Personaje entre la hierba y junto a NPC

Se añadieron 15 imágenes de tres planes con huellas RGB coincidentes con los pasos de captura. Se dejó su ubicación sin determinar. En este ensayo de desarrollo se separaron las ocho imágenes de la planta baja de la casa para entrenamiento. Cuatro proporcionaron las poses de referencia con máscaras de opacidad del piloto de laboratorio. La distancia perceptual mínima entre entrenamiento y prueba fue de 17 bits. La inferencia sólo utilizó píxeles. No se ejecutó el emulador ni se leyó memoria del juego.

En 23 pares se comprobó que el fondo se desplazaba 16 píxeles en un único sentido compatible con la orientación final del personaje en la caja (64, 60, 16, 16). Siete pares proceden de la casa, siete del laboratorio del juego, siete de Pueblo Paleta y dos del bosque. En las demás imágenes se contrastaron las poses por sus píxeles visibles. Esta comprobación de desarrollo comparte referencias visuales con el ajuste. Las 141 imágenes quedan excluidas de la reserva definitiva.

Cuando falla la plantilla completa, el lector comprueba la parte superior de la máscara, la textura que interrumpe el cuerpo y los trazos visibles de los pies. Exige otra franja parecida en la cuadrícula del mapa. Si hay empate, los pies deben distinguirse de todos los fondos con la mejor puntuación. El lector omite esta búsqueda si una ventana u otro actor ocupa la caja central. Se conserva la tolerancia original de las plantillas completas.

| Prueba de desarrollo | Lector anterior | Lector corregido |
| --- | ---: | ---: |
| Personaje con el cuerpo parcialmente cubierto | 0/24 | 24/24 |
| Personaje sin esa ocultación | 51/51 | 51/51 |
| Imágenes con NPC próximo, incluidas en el total | 14/14 | 14/14 |
| Falsos positivos en 58 negativos | 0 | 0 |

La sensibilidad del personaje pasó del 68 % al 100 % en 75 positivos de siete secuencias. Los 24 casos cubiertos incluyen doce orientaciones hacia arriba, ocho hacia abajo, tres hacia la izquierda y una hacia la derecha. Queda por comprobar la generalización con otras secuencias, especialmente hacia la derecha. El clasificador estructural acertó 133/133 escenas (58 mapas, 53 combates, 16 diálogos, cinco menús y una transición), frente a 58/133 de la regla mayoritaria. El OCR con catálogo privado mantuvo 34/34 valores numéricos y CER y WER de 0 % en 129 caracteres y 18 palabras. Hay referencias de los 14 campos OCR, seis con una sola muestra.

Diez de las 14 entidades reúnen el soporte mínimo de desarrollo. Siguen sin positivos revisados los obstáculos, las puertas, los caminos y los elementos interactivos. Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, el 95 % global y el 90 % por escena, superando la regla mayoritaria en las cinco. Cada entidad requiere 20 positivos, dos secuencias positivas, algún negativo, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Desde la raíz del proyecto, el script privado `vision/player-grass-lt9bbra4/repeat.py` reproduce la referencia anterior con `--previous` y comprueba el lector actual sin argumentos. Los informes de `--coverage-only` de `phase2-w2kqbgn_` y `phase2-9gud5jcq` fueron idénticos byte a byte. El recuento incluye las cuatro plantillas del personaje y las anotaciones, con el catálogo OCR evaluado aparte. Falta la partición de validación. Ambos informes conservan `passed` e `integrity` en falso. En la candidata completa el recuento dio código 1 por falta de permisos en el manifiesto (`phase2-id1f7m__/report.json`). También se denegó la lectura de `candidate-reviewed.json` y falló la solicitud de acceso adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (169 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es revisar puertas y salidas de edificios mediante pares de imágenes antes y después de cruzarlas, con negativos de fachadas y ventanas. Hay que repetir el recuento de la candidata cuando sea legible. Quedan pendientes el corpus definitivo independiente, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Puertas al cruzar el umbral

Se revisaron tres entradas y tres salidas mediante pares de imágenes y la secuencia de botones. En dos fotogramas de una misma salida, el personaje cambiaba 24 píxeles de las cuatro filas inferiores de la puerta. Al desplazarse el fondo 64 píxeles reapareció el bloque completo. El lector compara las doce filas visibles solo encima de un personaje o NPC detectado. Descarta coincidencias ambiguas, interferencias de la interfaz y conflictos con bloques completos. La prueba sintética incluye una ventana idéntica en la parte visible.

El diagnóstico privado añade 34 mapas distintos tras excluir dos duplicados. Las nueve imágenes de Pueblo Paleta pasan juntas a calibración en esta copia porque una aporta el patrón de puerta. Hay 17 imágenes de entrenamiento y 158 de prueba, sin partición de validación. El conjunto previo se conserva intacto.

| Puertas en 35 imágenes con revisión exhaustiva | Antes | Ahora |
| --- | ---: | ---: |
| Completas | 29/29 | 29/29 |
| Parcialmente tapadas | 0/2 | 2/2 |
| Falsos positivos en seis negativos | 0 | 0 |

La sensibilidad pasó del 93,55 % al 100 % y la precisión se mantuvo en el 100 % con IoU ≥ 0,50. Los 31 positivos proceden de 29 imágenes de tres secuencias en una sola ubicación. Hay dos recortes distintos y cuatro negativos conservan bloques de la fachada. Se necesita comprobar la generalización con otras apariencias y ubicaciones. Las nuevas anotaciones cubren puertas, sin dar por ausentes las demás entidades.

El clasificador estructural acertó 158/158 escenas frente a 83/158 de la regla mayoritaria. Se revisaron 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. El OCR con el catálogo privado externo de 85 glifos mantuvo 34/34 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras. Los 14 campos tienen referencias, seis con una sola muestra. La configuración de recuento carece de los glifos y no evalúa el OCR por sí sola.

Once de las 14 entidades reúnen el mínimo de ejemplos en desarrollo. Obstáculos, caminos y elementos interactivos siguen sin positivos revisados. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la regla mayoritaria en las cinco. Por entidad se exigen 20 positivos en al menos dos secuencias, negativos exhaustivos, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Desde la raíz del proyecto, ejecutar el script privado `vision/door-crossings-8h2ql1e3/repeat.py` con `--previous` reproduce la referencia anterior y sin argumentos comprueba el lector actual. Los informes de `--coverage-only` de `phase2-2_h6hdce` y `phase2-rho94gbn` coinciden byte a byte, con `integrity` y `passed` en falso. En la candidata completa el recuento devolvió código 1 por falta de permiso de lectura del manifiesto (`phase2-4y4tj0za/report.json`). También se denegó la lectura de `candidate-reviewed.json` y falló la solicitud de acceso adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (172 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es contrastar obstáculos y caminos mediante pares de fotogramas con y sin desplazamiento del fondo en dos secuencias distintas. Hay que repetir `--coverage-only` con `candidate-reviewed.json` cuando se recupere el acceso. Quedan pendientes el corpus definitivo independiente, la configuración completa, la congelación frente al historial, el aislamiento del modo humano y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Movimiento de cámara en caminos y ante posibles obstáculos

Al revisar las pulsaciones sobre fondos repetidos, el lector anterior aceptaba tanto subir como bajar en cinco pares distintos. Ahora compara la cámara fija y los desplazamientos de 8 y 16 píxeles en los cuatro sentidos sobre la misma región, antes de consultar el botón. Exige coincidencia ≥ 75 % y una ventaja de al menos ocho puntos sobre la segunda hipótesis. La exploración registra por separado la estimación y su compatibilidad con el botón.

Se compararon 85 pares de imágenes de mapa sin ventanas, deduplicados por los dos hashes y procedentes de cuatro planes de desarrollo. Se observaron 20 desplazamientos de 16 píxeles, 60 pares compatibles con cámara fija y cinco abstenciones. De los cinco pares antes contradictorios, cuatro quedaron sin dirección suficiente y uno se resolvió hacia arriba con once celdas únicas concordantes. Los 15 pares con al menos dos celdas de 8 × 8 únicas en ambas imágenes, desplazadas de forma coherente y sin referencias únicas contradictorias, conservaron la dirección y distancia esperadas. La derecha y los desplazamientos de 8 píxeles solo tienen comprobación sintética en este ensayo.

Se comprobaron 13 controles en los que dos pulsaciones seguidas de la misma dirección conservaron la imagen. En cada uno de los cuatro planes se contrastó un avance de 16 píxeles con dos intentos posteriores sin cambio visible. La inmovilidad de la cámara por sí sola no acredita una colisión. Estas observaciones sirven para revisar las casillas y no se añadieron como anotaciones exhaustivas de caminos u obstáculos.

Desde la raíz del proyecto, el script privado `vision/scroll-pairs-qc0xnubl/repeat.py` compara ambos lectores. Dos ejecuciones dieron el mismo `results.json` byte a byte. Se repitió también `vision/door-crossings-8h2ql1e3/repeat.py`. El informe de `--coverage-only` de `phase2-lme7hfe9` coincide con el de `phase2-rho94gbn`. Hay 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. En la candidata completa volvió a fallar el recuento con código 1 por permisos del manifiesto (`phase2-o2nkev8q/report.json`). La lectura de `candidate-reviewed.json` también devolvió error 13 y falló la solicitud de acceso adicional.

- Once de las 14 entidades reúnen el mínimo de ejemplos. Siguen sin positivos revisados los obstáculos, caminos y elementos interactivos. Cada entidad requiere 20 positivos en al menos dos secuencias, negativos exhaustivos, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El diagnóstico de puertas mantiene 31/31 y cero falsos positivos.
- El clasificador estructural acertó 158/158 frente a 83/158 de la regla mayoritaria en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Se mantienen los mínimos de 500 imágenes, dos ubicaciones de prueba, 95 % global y 90 % por escena, superando la regla mayoritaria en las cinco.
- Los 14 campos OCR tienen referencias. Con el catálogo privado evaluado aparte se mantuvieron 34/34 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras. Se exigen CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (176 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es localizar las casillas de destino en los cuatro recorridos anteriores, contrastar los posibles obstáculos desde otra dirección y revisar todas las cajas de camino y obstáculo de las imágenes elegidas. Repetir el recuento de la candidata cuando sea legible. Siguen pendientes la reserva definitiva independiente, la configuración completa, la congelación frente al historial, el aislamiento del modo humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Casillas de camino y barreras del bosque

Se localizaron las cuatro casillas de destino tras un avance de 16 píxeles y dos pulsaciones sin cambio. Se contrastó la parte visible con el bloque despejado del fotograma anterior. En la tienda, pulsar A abrió un diálogo. En el segundo recorrido se verificó un avance lateral por el mismo tipo de suelo. En el tercero se observó un desplazamiento de siete casillas hacia la izquierda en dos tramos, seguido de imágenes sin avance hacia la izquierda y hacia arriba en una esquina. La barrera superior coincidió en sus doce filas visibles con la del cuarto recorrido. Estas observaciones describen barreras visuales. Queda por probar una misma casilla desde dos lados con controles equivalentes.

En una copia privada se revisaron las 90 posiciones de cada uno de dos mapas de secuencias diferentes. Se marcaron como camino los bloques de suelo despejado y como obstáculo los bloques de la barrera arbolada. Se distinguieron la hierba y las dos casillas que tapa el personaje en cada mapa. La única imagen negativa exhaustiva para ambas categorías es una transición. Se usaron seis referencias de otro plan para el diagnóstico, fuera de la configuración de recuento. El ensayo comparte entorno visual y no demuestra generalización por ubicación.

El suelo repetía una celda de 8 × 8. El lector proponía bloques de 16 × 16 solapados a intervalos de ocho píxeles. Ahora elige la alineación con más patrones distintos de bloque y se abstiene en caso de empate. Las puertas parcialmente cubiertas también respetan esa alineación.

| Entidad con IoU ≥ 0,50 | Aciertos antes y después | Falsos positivos antes | Falsos positivos después |
| --- | ---: | ---: | ---: |
| Camino | 31/31 | 39 | 0 |
| Obstáculo | 94/94 | 0 | 0 |

La precisión de camino pasó del 44,29 % al 100 % en estas dos imágenes positivas. Solo hay una apariencia de camino y cinco de obstáculo. Una imagen figura como `sin-localizar`. El validador ya excluye ese marcador de las ubicaciones distintas sin perder las anotaciones. Hay 42 imágenes de prueba sin ubicación identificada. La configuración de desarrollo reúne el mínimo de ejemplos en 13 de 14 categorías. Sigue sin positivos revisados `elemento_interactivo`.

Desde la raíz del proyecto, el script privado `vision/ground-grid-kdrav3d7/repeat.py` reproduce la comparación, la revisión por casilla y el recuento. Los informes de `--coverage-only` de `phase2-w5pql085` y `phase2-7_bptxyy` coinciden byte a byte. Hay 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. Tanto `integrity` como `passed` siguen en falso. En la candidata completa el recuento devolvió código 1 por falta de permiso sobre el manifiesto (`phase2-zqogechm/report.json`). También se denegó el acceso a `candidate-reviewed.json` y a la copia de la ROM. Fallaron las solicitudes de acceso adicional.

La regresión con `vision/door-crossings-8h2ql1e3/repeat.py` mantuvo 31/31 puertas sin falsos positivos y 158/158 escenas frente a 83/158 de la regla mayoritaria en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Hay referencias de los 14 campos OCR. Con el catálogo privado separado se mantuvieron 34/34 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Siguen vigentes los mínimos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la regla mayoritaria en las cinco. Por entidad se requieren 20 positivos en dos o más secuencias, negativos exhaustivos, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (179 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es contrastar elementos interactivos mediante pares anteriores y posteriores a pulsar A en dos secuencias, con controles de diálogo de NPC y recogida de objetos. Faltan más ubicaciones y negativos de mapa, el recuento de la candidata cuando sea legible, la reserva definitiva independiente, la configuración completa, la congelación frente al historial, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Control sin pulsación para revisar interacciones

Se revisaron cuatro planes privados de desarrollo. Entre imágenes disponibles consecutivas se encontraron nueve intervalos de mapa a diálogo que terminaban con A. Quedaron siete pares distintos tras comparar las dos huellas RGB. En tres se mantuvo un objeto lateral, en dos desapareció un objeto previamente anotado, en uno había un NPC revisado al otro lado del mostrador y el último correspondía a la tienda. Solo el de la tienda aislaba una única pulsación de A sin otras entradas entre imágenes. El diálogo es compatible con la atención del dependiente. Ninguno de los pares justifica por sí solo atribuir la interacción a una casilla fija. No se asignaron positivos ni negativos exhaustivos nuevos.

Desde la raíz del proyecto, dos ejecuciones del script privado `vision/interaction-review-ak4a48uc/repeat.py` reprodujeron el mismo `review.json`. La revisión contrasta las huellas de los planes, las ventanas, las cajas de objetos antes y después y la referencia de NPC. Las observaciones anteriores carecen de un control sin entrada de igual duración.

Se añadió `control_a` a los pasos de captura con A de `scripts/record_vision.py`, limitado al laboratorio con `--checkpoint`. Guarda la pantalla inicial y compara los resultados durante la pulsación y al final de la espera con una rama sin botones de idéntica duración. La restauración comprueba el fotograma y la imagen. Se conserva el presupuesto de la secuencia principal y el límite de ejecución incluye ambas ramas. Las imágenes auxiliares se guardan por separado y requieren revisión.

Los ensayos con PyBoy y dos cartuchos sintéticos distinguieron una respuesta transitoria a A de una animación que ignoraba el botón. Coincidieron con el recorrido sin controles las huellas del contexto, la imagen final y la captura siguiente. Se rechazó un presupuesto de 33 fotogramas y se admitió el de 34 (18 principales y 16 de control). La comparación nueva con Pokémon Rojo sigue pendiente por falta de acceso a la copia de la ROM. El recuento de la candidata completa devolvió código 1 por permisos del manifiesto (`phase2-cx07hyeu/report.json`). También se denegó la lectura de `candidate-reviewed.json`. Fallaron las solicitudes de acceso adicional.

- El informe privado `phase2-9wmwl0so` mantiene 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. Trece de las 14 categorías reúnen el mínimo de ejemplos. Para `elemento_interactivo` hay cero positivos y un negativo. Las comparaciones separadas mantuvieron 31/31 caminos, 94/94 obstáculos y 31/31 puertas sin falsos positivos.
- El clasificador estructural acertó 158/158 frente a 83/158 de la regla mayoritaria en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere 20 positivos en al menos dos secuencias, negativos exhaustivos, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %.
- Hay referencias de los 14 campos OCR. Con el catálogo privado separado se mantuvieron 34/34 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras. Se exigen CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (185 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. El siguiente paso es recuperar el acceso de lectura a la copia privada y registrar con `control_a` un PC y un cartel en secuencias distintas, con un NPC y una recogida como controles. Se necesita repetir la cobertura de la candidata, preparar la reserva definitiva independiente y su configuración, comprobar el aislamiento humano, congelar frente al historial y superar `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Reproducción de los controles de interacción

Se prepararon cuatro planes privados de desarrollo. Los cuatro estados iniciales se pudieron leer y corresponden a la huella prevista de la ROM y a la versión instalada de PyBoy. Dos ejecuciones de `vision/controls-development-sjr_9iu7/prepare.py` desde la raíz del proyecto generaron o comprobaron los mismos planes y el índice `inputs.json` byte a byte. El presupuesto incluye la liberación del botón y la rama sin entrada.

| Ensayo previsto | Secuencia principal | Control sin entrada | Total de fotogramas |
| --- | ---: | ---: | ---: |
| PC de la habitación | 349 | 103 | 452 |
| Posible cartel de Pueblo Paleta | 375 | 103 | 478 |
| NPC del mostrador | 103 | 103 | 206 |
| Recogida de objeto | 135 | 103 | 238 |

Se cotejaron los tiempos y botones del acceso a la habitación y las huellas de los tramos de NPC y recogida con los planes anteriores. En Pueblo Paleta se siguió un mismo patrón de 16 × 16 en cinco imágenes hasta quedar al sur del personaje. Su identidad y la respuesta a A siguen sin confirmar. Los cuatro ensayos están preparados, sin capturas nuevas ni etiquetas añadidas. La lectura de la copia de Pokémon Rojo volvió a fallar con error 13. La candidata completa tampoco permitió leer el manifiesto ni `candidate-reviewed.json`. El recuento terminó con código 1 (`phase2-yn4adm28/report.json`) y falló la solicitud de acceso adicional.

El reproductor de laboratorio `scripts/phase2_replay.py` ahora comprueba las dos ramas de cada `control_a`. Verifica el estado inicial, el presupuesto, las cinco imágenes por control, las huellas, los tiempos y las diferencias declaradas. Con PyBoy y cartuchos sintéticos se reprodujeron una respuesta transitoria, una animación independiente del botón y una sesión con dos controles. Las regresiones rechazaron cambios en cualquiera de las cinco imágenes, un control omitido, indicadores adulterados, una duración incorrecta y una huella de paso errónea. La revisión de los siete pares distintos anteriores se reprodujo sin obtener evidencia adicional de elementos interactivos.

El informe de desarrollo `phase2-mtiqnues` coincide byte a byte con `phase2-9wmwl0so`. Hay 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. Trece de 14 categorías alcanzan el mínimo de ejemplos. Para `elemento_interactivo` siguen constando cero positivos y un negativo. El clasificador estructural acertó 158/158 frente a 83/158 de la regla mayoritaria en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Con el catálogo privado separado se mantuvieron 34/34 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se conservan los mínimos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere 20 positivos en al menos dos secuencias, negativos exhaustivos, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (186 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. Al recuperar el acceso de lectura a la ROM, ejecutar el script privado `prepare.py --run` indicado arriba desde la raíz, revisar las cuatro comparaciones y anotar solo los elementos respaldados por la evidencia. Siguen pendientes el recuento de la candidata, la reserva definitiva independiente con su configuración y congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Cambios intermedios tras soltar A

El reproductor de laboratorio compara ahora cada imagen intermedia de la rama con A con el mismo fotograma sin entrada. Comprueba los archivos RGB, las huellas, la procedencia y el intervalo de las capturas. Las sesiones nuevas registran el intervalo. En las anteriores sólo se puede inferir de la primera muestra. El informe separa las filas 0–95 y 96–143 y conserva los tiempos relativos a la liberación. Las muestras siguen fuera de la puntuación y no generan etiquetas.

En `tests/test_interaction_control.py`, con un cartucho sintético y cambios de pantalla simulados, las imágenes durante la pulsación y al terminar coincidían con sus controles. Con dos fotogramas de pulsación, uno de liberación, 100 de espera y muestreo cada cuatro se compararon 24 pares intermedios. Se detectaron diferencias en la parte inferior a los 4 y 96 fotogramas y en la superior a los 8. Se rechazaron muestras ausentes, adicionales, mal marcadas y alteradas. Los cambios entre muestras pueden pasar inadvertidos.

En los siete pares distintos de `openings()` de `vision/interaction-review-ak4a48uc/repeat.py`, deduplicados por las dos huellas, `changed_regions(a, b.rgb)` dio tres cambios sólo en la parte inferior y cuatro en ambas zonas. Son imágenes anteriores y posteriores sin control simultáneo. No justifican anotar elementos interactivos. El intento de ejecutar `vision/controls-development-sjr_9iu7/prepare.py --run` se detuvo antes de la emulación por error 13 al abrir la ROM. El recuento con `candidate-reviewed.json` terminó con código 1 por el mismo error en el manifiesto (`phase2-bc1srh13/report.json`). Falló la solicitud de acceso adicional.

El recuento de desarrollo de `ground-grid-kdrav3d7/repeat.py` produjo `phase2-pct5jyq5/report.json`, idéntico a `phase2-mtiqnues/report.json`. Hay 175 de las 500 imágenes mínimas, repartidas en 17 de entrenamiento, cero de validación y 158 de prueba. De 14 entidades, 13 alcanzan los mínimos de cobertura. Para `elemento_interactivo` hay cero positivos, un negativo y ninguna secuencia positiva. Siguen siendo necesarios al menos 20 positivos en dos o más secuencias por entidad, negativos, anotación exhaustiva, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %.

El ensayo de desarrollo de `door-crossings-8h2ql1e3/repeat.py` volvió a acertar 158/158 escenas frente a 83/158 de la mayoría, con 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Se mantienen los requisitos de dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Los 14 campos OCR tienen referencias. La configuración de recuento carece de glifos y el ensayo con catálogo separado obtuvo CER y WER del 0 % sobre 129 caracteres y 18 palabras y 34/34 valores numéricos correctos. Los límites son CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (187 pruebas con temporales privados y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 permanece abierta. Al recuperar la lectura de la ROM, repetir `prepare.py --run` y revisar las muestras intermedias y finales del PC y del posible cartel junto con los controles de NPC y recogida. Quedan pendientes el recuento de la candidata, la reserva definitiva independiente con configuración y congelación, la comprobación de aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Alcance de las anotaciones y detecciones sin puntuar

El validador desglosa en `coverage.entity_review` la revisión exhaustiva por escena y categoría. La evaluación con inferencia añade `unscored_entities` para contar detecciones sin referencia exhaustiva y fotogramas afectados. Varias cajas de la misma categoría en un fotograma cuentan una sola vez al medir imágenes. Los aciertos, errores y umbrales permanecen iguales.

El recuento privado con `--coverage-only` sobre `vision/ground-grid-kdrav3d7` y su `coverage.json` terminó con código 0. El informe `phase2-cc4iy5qs/report.json` coincide con `phase2-pct5jyq5` salvo por el nuevo desglose. De 175 imágenes hay 17 de entrenamiento, ninguna de validación y 158 de prueba. Sólo la transición está revisada para las 14 categorías. Los 83 mapas, 53 combates, 16 diálogos y cinco menús tienen revisión parcial de entidades. Trece categorías alcanzan los mínimos de ejemplos. Para `elemento_interactivo` constan cero positivos, cero secuencias positivas y un negativo.

Para reproducir el diagnóstico conjunto desde la raíz, ejecutar con el intérprete indicado el script privado `vision/joint-review-fzpx81fb/repeat.py` bajo el directorio de datos. Dos ejecuciones dieron el mismo `joint.json` byte a byte. El ensayo combina el clasificador estructural, máscaras, terreno, segmentación y catálogo OCR auxiliar. Las 158 imágenes dieron 617 coincidencias dentro de las categorías puntuadas y 1.734 detecciones fuera de ellas. Entre estas últimas hay 1.130 obstáculos en 26 imágenes, 403 caminos en 24, 67 barras de salud en 36 y 56 NPC en 39. Queda por comprobar qué detecciones son correctas.

De las 158 imágenes, una coincide exactamente con la referencia auxiliar de objeto y otras nueve están a distancia perceptual ≤ 6 de alguna de las 27 imágenes completas de calibración. Al excluir las diez sólo del diagnóstico, quedaron 148 aciertos de escena frente a 80 de la mayoría y 581 coincidencias de entidades sin falsos positivos ni omisiones dentro de las categorías puntuadas. Otras 1.573 detecciones quedaron sin puntuar. Hubo referencias de los 14 campos OCR, con 31/31 números y CER y WER del 0 % en 129 caracteres y 18 palabras. La configuración de recuento por sí sola carece de glifos. El filtrado no acredita independencia de sesiones, ubicaciones ni del catálogo auxiliar de fondos. Todo el material sigue siendo de desarrollo.

Siguen vigentes las 500 imágenes mínimas, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (189 pruebas con temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. El intento de ejecutar `vision/controls-development-sjr_9iu7/prepare.py --run` se detuvo antes de la emulación por error 13 de lectura de la ROM. La candidata con `candidate-reviewed.json` devolvió código 1 por error 13 en el manifiesto (`phase2-utqmhu10/report.json`). Falló la solicitud de acceso adicional.

La fase 2 sigue abierta. Revisar de forma independiente las barras de salud de los combates pendientes, incluidos los negativos y las ocultaciones, y repetir el diagnóstico. Al recuperar el acceso, ejecutar los cuatro controles con A y el recuento de la candidata. Quedan pendientes la reserva definitiva nueva, la configuración, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Barras de salud en combate y en la ficha

Se completó la revisión de `barra_salud` en las 158 imágenes de prueba de desarrollo. Se contrastaron los rótulos de PS con el contorno, las dos filas interiores y los paneles ausentes, sin usar predicciones para generar las cajas. En los 36 combates pendientes había 67 barras. Cinco imágenes mostraban un solo panel y dos mostraban ambas barras desplazadas. Una ficha de estadísticas también mostraba una barra. Las 30 anotaciones positivas anteriores coincidieron con la revisión. El recuento privado `phase2-03at08bu/report.json` registra 98 barras en cuatro secuencias y 104 imágenes negativas. Se conservaron el corpus y la configuración originales.

Para reproducir la comparación desde la raíz, ejecutar con el intérprete del proyecto el script privado `vision/health-review-3n3bnee1/compare.py` bajo el directorio de datos, primero con `--before` y después sin opciones. Cada ejecución comprueba `review.json`, repite `--coverage-only` con el corpus `ground-grid-kdrav3d7` y la configuración derivada `health-review-3n3bnee1/coverage.json`, y coteja el diagnóstico conjunto con `before.json` o `after.json`. La única omisión correspondía a la ficha. El lector ahora comprueba su barra por píxeles en la escena de menú. Pasó de 97/98 a 98/98 sin falsos positivos. Al excluir las diez imágenes iguales o próximas a referencias auxiliares, pasó de 86/87 a 87/87. También se comprobó la detección sin OCR en la ficha revisada y en otra del catálogo de calibración. Las ocultaciones parciales, los bordes rotos y el relleno discontinuo se ensayaron con imágenes sintéticas.

Las otras 13 categorías, las escenas y el OCR conservaron sus resultados. Hubo 158/158 aciertos de escena frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Con catálogo auxiliar se obtuvieron 34/34 valores numéricos y CER y WER del 0 % sobre 129 caracteres y 18 palabras. La configuración de recuento carece de glifos. Son ensayos de desarrollo con 17 imágenes de entrenamiento, cero de validación y 158 de prueba. Sólo una imagen tiene revisión exhaustiva de las 14 categorías. Quedan 1.667 detecciones sin puntuar. Trece categorías alcanzan los mínimos de ejemplos y `elemento_interactivo` sigue con cero positivos y un negativo.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Por entidad se requieren anotaciones exhaustivas, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (195 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. El intento de ejecutar `vision/controls-development-sjr_9iu7/prepare.py --run` se detuvo antes de la emulación por error 13 de lectura de la ROM. El recuento de la candidata con `candidate-reviewed.json` terminó con código 1 por el mismo error en el manifiesto (`phase2-upmawpv3/report.json`). Falló la solicitud de acceso adicional.

La fase 2 sigue abierta. Revisar los cuadros de diálogo en los 53 combates, incluidas las 24 detecciones pendientes, los paneles de órdenes y movimientos y los desplazamientos. Repetir los cuatro controles con A y el recuento de la candidata cuando se recupere el acceso. Quedan pendientes la reserva definitiva nueva, la configuración, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Cuadros de diálogo y órdenes de combate

Se revisaron los 53 fotogramas de combate por el borde visible de la ventana inferior, las divisiones de los paneles y la posición anotada de las barras de salud. Hay 34 diálogos, incluidas las 24 detecciones pendientes, 15 paneles de órdenes y cuatro listas de movimientos. Dos diálogos están desplazados, uno cinco píxeles hacia abajo y otro un píxel hacia la derecha. Se anotó la parte visible. También se revisaron los 49 mapas pendientes para esta categoría y se completaron los negativos de órdenes y opciones en los cuatro combates restantes. Las capturas y anotaciones originales se conservaron.

El recuento privado `phase2-qyqojkt0/report.json` cubre `cuadro_dialogo` en las 158 imágenes de prueba de desarrollo, con 52 positivos de cinco secuencias y 106 negativos. Para reproducirlo desde la raíz, ejecutar con el intérprete indicado el script privado `vision/dialogue-review-_zkvk8kd/compare.py`, primero con `--before` y después sin opciones. Cada ejecución comprueba `review.json`, repite `--coverage-only` con `ground-grid-kdrav3d7` y la configuración derivada `dialogue-review-_zkvk8kd/coverage.json`, y coteja el informe conjunto correspondiente.

El lector original acertó los 52 cuadros sin falsos positivos. Al simular en memoria la ocultación de una esquina interior de las órdenes, interpretó los 30 casos como diálogo. El lector corregido comprueba el divisor completo y las otras tres esquinas dentro del marco exterior de combate. Reconoció el panel y sus cuatro opciones en los 30 casos sin activar el OCR de diálogo. Son dos variantes de ocultación por imagen sobre 15 imágenes con dos diseños de panel. No acreditan ocultaciones reales independientes ni cuentan como muestras adicionales.

En las imágenes originales, ambas versiones dieron los mismos resultados de entidades, escenas y OCR. Se acertaron 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Tras excluir las diez imágenes iguales o similares a referencias auxiliares, se mantuvieron 47/47 cuadros de diálogo sin falsos positivos y 148/148 escenas. Hay referencias de los 14 campos OCR. Con catálogo auxiliar se obtuvieron 34/34 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras. La configuración de recuento carece de glifos.

El corpus tiene 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. Sólo una imagen tiene revisión exhaustiva de las 14 categorías. Quedan 1.643 detecciones sin puntuar. Trece categorías alcanzan los mínimos de ejemplos. Para `elemento_interactivo` siguen faltando positivos y consta un negativo. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (197 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. La ejecución de `vision/controls-development-sjr_9iu7/prepare.py --run` se detuvo antes de la emulación por error 13 de lectura de la ROM. El recuento con `candidate-reviewed.json` terminó con código 1 por el mismo error en el manifiesto (`phase2-sf1sg01g/report.json`). Falló la solicitud de acceso adicional.

La fase 2 sigue abierta. Revisar los indicadores de nivel y los estados alterados pendientes en combate, incluidas las 16 y cuatro detecciones sin puntuar, respectivamente. Al recuperar el acceso, repetir los cuatro controles con A y el recuento de la candidata. Quedan pendientes la reserva definitiva nueva, la configuración, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 15 de diciembre de 2026 · Niveles y estados alterados en combate y en las fichas

Se revisaron las dos categorías en las 158 imágenes de prueba de desarrollo. En los 11 combates pendientes se confirmaron las 16 detecciones de nivel y las cuatro de estado. Había además un nivel omitido. En ese fotograma, las dos primeras filas de la cifra del rival permanecen en la posición original y las seis siguientes aparecen un píxel a la derecha. Se contrastaron ambas franjas con tres imágenes previas. En la copia derivada se corrigió un negativo de la ficha de estadísticas porque el rótulo junto a ESTADO coincide exactamente con el de envenenamiento. Se incluyó el indicador de nivel siguiente de la página de experiencia como entidad visual, separado del campo OCR de nivel actual. Se conservaron las referencias y capturas originales.

El lector comprueba el nombre en su posición inicial y el desplazamiento horizontal común de las dos barras antes de intentar alinear las filas del nivel que no pudo leer. Exige un único valor con glifos exactos y conserva los trazos de ambas cifras. Las pruebas sintéticas cubren desplazamientos en ambos sentidos, daños y dos soluciones incompatibles.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/level-review-z3zp8j2p/repeat.py` con `--before` y después sin opciones. Comprueba las referencias, ejecuta `--coverage-only` con el corpus `ground-grid-kdrav3d7` y la configuración derivada `level-review-z3zp8j2p/coverage.json`, y coteja los informes privados. El recuento `phase2-c_ewnl7h/report.json` registra 71 indicadores en cuatro secuencias y 109 imágenes negativas, además de 29 estados en tres secuencias y 129 negativas. Los 29 estados reales corresponden a un único patrón de envenenamiento.

| Diagnóstico de desarrollo | Antes | Después |
| --- | ---: | ---: |
| Indicadores de nivel | 69/71 | 71/71 |
| Estados alterados | 28/29 | 29/29 |
| Valores numéricos deduplicados | 36/37 | 37/37 |

No hubo falsos positivos en ambas categorías. Se eliminó una abstención numérica. Se mantuvieron las métricas de las otras 12 categorías y los 158/158 aciertos de escena frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Tras excluir las diez imágenes iguales o similares a referencias auxiliares se obtuvieron 62/62 indicadores, 27/27 estados y 34/34 números. Hay referencias de los 14 campos OCR. Con catálogo auxiliar se mantuvieron CER y WER del 0 % en 129 caracteres y 18 palabras. La configuración de recuento carece de glifos.

Hay 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. Sólo una tiene revisión exhaustiva de las 14 categorías. Quedan 1.623 detecciones sin puntuar. Trece categorías alcanzan los mínimos de ejemplos. Para `elemento_interactivo` constan cero positivos y un negativo. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Por entidad se requieren revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (203 pruebas, temporales privados y un aviso de SDL2) y `python scripts/check_git.py`. El intento de ejecutar `vision/controls-development-sjr_9iu7/prepare.py --run` se detuvo antes de la emulación por error 13 de lectura de la ROM. El recuento con `candidate-reviewed.json` terminó con código 1 por el mismo error en el manifiesto (`phase2-qxwteh8l/report.json`). Falló la solicitud de acceso adicional.

La fase 2 sigue abierta. Revisar las 34 detecciones del personaje sin puntuar en mapas y contrastar su posición antes y después de los cruces de puertas. Repetir los controles con A y el recuento de la candidata al recuperar la lectura. Quedan pendientes la reserva definitiva nueva, la configuración, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 19 de diciembre de 2026 · Posición del personaje al cruzar puertas

Se revisaron las 34 imágenes de mapa pendientes en una copia de las anotaciones. A partir de 66 cajas previas se obtuvieron 14 patrones interiores de 8 × 9 píxeles. La búsqueda exacta en toda la pantalla, sin consultar las predicciones, devolvió una sola posición por mapa y ninguna en los 58 negativos previos. En 33 mapas el personaje conservó su posición habitual. Al contrastar tres entradas y tres salidas por botones y por la presencia de la puerta, se observó en una salida un desplazamiento de 11 píxeles hacia arriba. La imagen anterior al cruce y la siguiente disponible tras la salida muestran al personaje en su posición habitual.

El recuento de diversidad ahora indica cuántas posiciones distintas ocupa cada entidad y cuántos positivos concentra la más frecuente. En desarrollo hay 47 recortes del personaje, pero 99 de sus 100 cajas comparten posición. El lector acertó las 100 en seis secuencias, sin falsos positivos. Al excluir diez imágenes iguales o similares a las referencias auxiliares, acertó 97 de 97, incluida la desplazada. Hace falta más variedad de posiciones para evaluar la generalización.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/player-review-mzrx6k3j/repeat.py`. Comprueba los pares, guarda la revisión y coteja las métricas con el ensayo anterior. Dos ejecuciones de `--coverage-only` sobre `ground-grid-kdrav3d7` con `player-review-mzrx6k3j/coverage.json` produjeron informes idénticos en `phase2-euyo7cgs` y `phase2-doz909rh`, con `integrity`, `definitive` y `passed` en falso.

| Revisión exhaustiva por entidad | Imágenes de prueba sobre 158 |
| --- | ---: |
| Personaje, cuadro de diálogo, barra de salud, indicador de nivel y estado alterado | 158 cada una |
| Pokémon en combate | 109 |
| Objeto | 73 |
| Opción de menú | 55 |
| Elemento de combate | 54 |
| Puerta | 35 |
| NPC | 16 |
| Obstáculo y camino | 3 cada una |
| Elemento interactivo | 1 |

Sólo una imagen cubre las 14 categorías. Quedan sin puntuar 56 detecciones de NPC, 1.130 de obstáculos y 403 de caminos. Trece categorías alcanzan los mínimos de ejemplos. El elemento interactivo sólo tiene un negativo. El ensayo auxiliar mantuvo 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Con catálogo auxiliar se obtuvieron 37/37 números y CER y WER del 0 % en 129 caracteres y 18 palabras. La configuración de recuento carece de glifos.

Son 175 imágenes de desarrollo, 17 de entrenamiento, ninguna de validación y 158 de prueba, 42 sin ubicación conocida. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (204 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El error de lectura 13 impidió abrir la ROM para los controles con A y el manifiesto para el recuento con `candidate-reviewed.json` (`phase2-xhl8t8uu/report.json`). Falló la solicitud de acceso adicional.

La fase 2 sigue abierta. Revisar primero los NPC en los 13 diálogos y 26 mapas con detecciones pendientes, incluyendo las zonas tapadas por ventanas. Quedan pendientes los controles con A, el recuento de la candidata, la nueva reserva independiente, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 19 de diciembre de 2026 · NPC junto al borde superior y en diálogos

Se contrastaron las 56 detecciones pendientes en 13 diálogos y 26 mapas mediante poses revisadas, cambios entre imágenes y desplazamientos del fondo. Se confirmaron 52. Una franja de fachada y tres apariciones de un bloque repetido eran falsos positivos. Al revisar también tres mapas sin detecciones se localizaron en total cinco omisiones, cuatro figuras recortadas por arriba y una completa cerca del borde. Las 42 imágenes añadidas a la revisión contienen 57 NPC. En los diálogos se comprobó la parte visible del mapa y se excluyó la zona cubierta por la ventana.

El segmentador acepta figuras completas en las primeras filas y conserva una caja de 16 × 12 cuando sólo se ven las doce filas inferiores. Ante un residuo escaso, exige trazos conectados sobre suelo blanco visible a ambos lados y debajo. Descarta franjas alineadas de dos celdas y marcos con líneas negras horizontales. Las pruebas sintéticas cubren el borde negro, las ventanas, el suelo parcialmente oculto y las confusiones con el terreno.

| NPC en las mismas 58 imágenes revisadas | Antes | Después |
| --- | ---: | ---: |
| Aciertos con IoU ≥ 0,50 | 90/95 | 95/95 |
| Falsos positivos | 4 | 0 |
| Omisiones | 5 | 0 |

La copia de desarrollo incluye 55 imágenes positivas y tres negativas de NPC, con positivos en seis secuencias. Tras excluir diez imágenes iguales o similares a las referencias auxiliares se mantuvieron los 95 aciertos. En las 147 imágenes auxiliares anteriores ambas versiones obtuvieron 144 aciertos sin falsos positivos. Estas referencias se utilizaron durante la revisión y el ajuste. Los resultados no acreditan generalización independiente.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/npc-review-jj4wqrxg/repeat.py` con `--before` y después sin argumentos. Comprueba las referencias, conserva las anotaciones derivadas y compara los resultados con los informes guardados. Las dos ejecuciones de `--coverage-only` con `ground-grid-kdrav3d7` y `npc-review-jj4wqrxg/coverage.json` produjeron informes idénticos en `phase2-6ggkeoaa` y `phase2-j9q096i6`, con `integrity`, `definitive` y `passed` en falso. El recuento por sí solo carece del segmentador y del catálogo OCR auxiliares.

Las otras 13 categorías mantienen la cobertura de la tabla anterior. Sólo una imagen tiene las 14 revisadas. Quedan 1.130 detecciones de obstáculos y 403 de caminos sin puntuar. El elemento interactivo sigue con cero positivos y un negativo. El ensayo auxiliar mantuvo 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Se mantuvieron 37/37 valores numéricos y CER y WER del 0 % en 129 caracteres y 18 palabras.

El conjunto de desarrollo tiene 17 imágenes de entrenamiento, ninguna de validación y 158 de prueba. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en cada una de las cinco. Por entidad se exigen revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (207 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Quedan 100 imágenes sin revisión exhaustiva de NPC. Revisar primero los 39 mapas y tres diálogos restantes, contrastando figuras en los bordes con fotogramas contiguos antes de anotar negativos. Siguen pendientes los controles con A, el recuento de la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 19 de diciembre de 2026 · Revisión de ausencias de NPC en mapas y diálogos

Se revisaron los 39 mapas y tres diálogos pendientes y se añadieron 42 negativos a una copia de las anotaciones. Se compararon 57 pares distintos de imágenes vecinas en los recorridos disponibles. Se excluyeron los píxeles cubiertos por el personaje, los objetos y las ventanas. En una imagen junto a una transición no se pudo establecer una alineación fiable con las contiguas. Sus once patrones de celda completa aparecen cada uno en al menos once imágenes de referencia.

La herramienta de revisión `BackgroundReview` de `scripts/label_vision.py` busca coincidencias exactas de luminancia con celdas completas de otra imagen. Comprueba también las partes visibles de celdas cortadas por los bordes y por ventanas. Ninguna de las 42 imágenes aportó referencias al catálogo de 313 celdas de 195 imágenes de desarrollo. Al dejar visibles los 95 NPC conocidos, todos solapaban alguna celda señalada para revisión. Este control mide la utilidad de la herramienta para localizar zonas dudosas. El catálogo no interviene en la inferencia ni asigna etiquetas.

De 14.672 celdas con píxeles visibles, cuatro quedaron sin coincidencia en un mapa con la cuadrícula desplazada cuatro filas. Otra vista del mismo lugar permitió comparar 19.440 píxeles comunes. Los 67 que cambiaron pasaron a negro. Una mancha ovalada de ocho filas centrada bajo el personaje reproduce exactamente la diferencia. Se anotó la imagen sin NPC visible, sin atribuir una causa a la mancha.

El ensayo auxiliar de desarrollo conservó 95 aciertos y cero falsos positivos en 100 imágenes con revisión exhaustiva de NPC. Hay 55 imágenes positivas y 45 negativas. Se cubren los 83 mapas, los 16 diálogos y la transición. Quedan cinco menús y 53 combates. Las otras 13 categorías mantienen sus recuentos. Sólo una imagen tiene las 14 revisadas. Faltan positivos de elementos interactivos y siguen sin puntuar 1.130 detecciones de obstáculos y 403 de caminos.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/npc-background-gagn7hul/repeat.py`. Dos ejecuciones cotejaron las referencias y las métricas y produjeron informes idénticos de `--coverage-only` en `phase2-tjx_1lao` y `phase2-owwhsml2` con `integrity`, `definitive` y `passed` en falso. La configuración de recuento carece del segmentador y del catálogo OCR auxiliares. Con ellos se mantuvieron 158/158 escenas frente a 83/158 de la mayoría, referencias de los 14 campos OCR, 37/37 números y CER y WER del 0 % en 129 caracteres y 18 palabras.

Hay 175 imágenes de desarrollo, 17 de entrenamiento y 158 de prueba, sin partición de validación. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Por entidad se requieren revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (210 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los cinco menús, especialmente las zonas de mapa que dejan visibles, y distinguir las figuras de entrenador en combate de los NPC del mapa en los 53 fotogramas restantes. Siguen pendientes los controles con A, el recuento de la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 19 de diciembre de 2026 · NPC en la tienda y figuras de entrenador en combate

Se revisaron los cinco menús y los 53 fotogramas de combate pendientes. Se añadió una caja para el dependiente de la tienda y 57 negativos de NPC en una copia de las anotaciones. Las dos fichas muestran el mismo retrato y en las dos vistas de compra con el listado abierto el dependiente queda cubierto. En seis fotogramas de combate la zona rival está vacía y en otro aparece el entrenador tras la victoria. Este retrato queda fuera de la categoría de NPC del mapa. La revisión de NPC cubre las 158 imágenes de prueba, con 96 cajas en 56 imágenes de seis secuencias y 102 negativos.

Las esquinas de los paneles de opciones y dinero y las del diálogo formaban una ventana aparente de pantalla completa. El lector comprueba los laterales entre paneles para conservar el mapa visible. Filtra coincidencias de plantillas de NPC en combate y dentro de ventanas. El segmentador descarta uniones de fragmentos que atraviesan la separación entre dos motivos contiguos idénticos cuando ambos están a la vista.

| Ensayo de desarrollo de NPC | Aciertos | Falsos positivos | Omisiones |
| --- | ---: | ---: | ---: |
| Lector anterior con 174 o 176 celdas de fondo | 95/96 | 0 | 1 |
| Lector actual con 174 celdas | 95/96 | 0 | 1 |
| Lector actual con 176 celdas | 96/96 | 0 | 0 |

La geometría por sí sola no recupera al dependiente. La calibración privada añade dos celdas de mobiliario de una imagen anterior de la misma secuencia. Se descartó una ampliación inicial a 194 celdas que produjo 24 falsos positivos en los mapas de desarrollo. El ajuste final conservó 96 aciertos tras excluir las diez imágenes iguales o similares a las referencias auxiliares y obtuvo 144 aciertos sin falsos positivos en las 147 imágenes auxiliares. Falta comprobar la generalización en otra tienda y otra secuencia independientes.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/npc-shop-review-nnz_0he2/repeat.py` con `--before` y después sin argumentos. Comprueba las referencias, contrasta ambas calibraciones y coteja los resultados privados. Los informes de `--coverage-only` de `phase2-nj7dgeyy` y `phase2-7mgqlzw8` son idénticos, con `integrity`, `definitive` y `passed` en falso. La configuración de recuento carece del segmentador y del catálogo OCR auxiliares.

Las otras 13 categorías mantienen sus métricas. Sólo una imagen tiene las 14 revisadas. Faltan positivos de elementos interactivos. Quedan sin puntuar 1.130 detecciones de obstáculos y 403 de caminos. Con las referencias auxiliares se mantuvieron 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Se obtuvieron 37/37 números y CER y WER del 0 % en 129 caracteres y 18 palabras.

Hay 175 imágenes de desarrollo, 17 de entrenamiento y 158 de prueba, sin partición de validación. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Por entidad se requieren revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (213 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los obstáculos y caminos en los tres diálogos con detecciones pendientes, contrastando las celdas visibles con el mapa antes de abrir la ventana. Siguen pendientes los controles con A, el recuento de la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 19 de diciembre de 2026 · Terreno visible durante dos recogidas

Se revisaron los tres diálogos con detecciones de terreno pendientes y tres mapas de dos recorridos. En cada diálogo, 57 bloques de 16 × 16 coincidieron exactamente con el último mapa disponible antes de la recogida. Falta la captura del paso inmediatamente anterior en los dos recorridos. Dos diálogos comparten el mismo fondo. En cada recogida quedó al descubierto un bloque que antes tapaba el objeto. Se contrastó con referencias revisadas de hierba en un recorrido y de camino en el otro. En este último, 47 bloques del diálogo coincidieron con un mapa posterior al desplazar el fondo 64 píxeles hacia abajo.

La función `compare_terrain_blocks` de `scripts/label_vision.py` separa las coincidencias, los cambios y los bloques sin referencia completa. Se excluyeron los bloques tapados por la ventana, el personaje o el objeto en la imagen revisada. Las franjas negras del borde quedaron sin etiqueta de terreno. Las anotaciones describen la apariencia de los bloques y no prueban colisiones.

En una copia privada se añadieron 242 cajas de obstáculo y 67 de camino. La revisión exhaustiva de ambas categorías abarca nueve imágenes, incluida la transición. Una variante del camino difiere del suelo habitual en 28 píxeles de un solo cuadrante. La referencia de calibración procede de otro plan y su distancia mínima de firma a las imágenes de prueba es 34. Las tres omisiones corresponden a vistas de la misma casilla. Falta comprobar la generalización en otra ubicación.

| Ensayo auxiliar de desarrollo | Aciertos iniciales | Aciertos con la variante | Falsos positivos en las imágenes revisadas |
| --- | ---: | ---: | ---: |
| Camino | 95/98 | 98/98 | 0 |
| Obstáculo | 336/336 | 336/336 | 0 |

Al excluir diez imágenes iguales o similares a las referencias auxiliares se conservaron 95/95 caminos y 289/289 obstáculos. Las otras doce categorías mantuvieron sus métricas. Quedan 888 detecciones de obstáculos y 345 de caminos sin puntuar en mapas, incluidas seis detecciones adicionales de la variante. En los diálogos ya no quedan detecciones sin puntuar, aunque falta revisar categorías en las que el lector no propuso cajas.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/ground-dialogues-4rym1o23/repeat.py`. Dos ejecuciones cotejaron las anotaciones y resultados y generaron informes idénticos de `--coverage-only` en `phase2-vepw6il1` y `phase2-kyldb2av`, con `integrity`, `definitive` y `passed` en falso. La configuración de recuento no incluye los detectores de camino y obstáculo ni el catálogo OCR del ensayo auxiliar.

De las 158 imágenes de prueba, sólo la transición tiene las 14 categorías revisadas. Faltan positivos de elementos interactivos y 42 imágenes carecen de ubicación conocida. Con las referencias auxiliares se mantuvieron 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Hay referencias de los 14 campos OCR, 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

El conjunto de desarrollo tiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin partición de validación. Siguen vigentes los mínimos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (215 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los seis mapas con detecciones adicionales de la variante de camino y contrastar las casillas vecinas con imágenes desplazadas. Siguen pendientes los controles con A, el recuento de la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 19 de diciembre de 2026 · Variante de camino en seis mapas del bosque

Se revisaron las seis detecciones pendientes de la variante en dos recorridos. Se compararon cuatro pares de imágenes sin usar la variante, las figuras, los objetos ni el posible cartel para calcular la alineación. La función de revisión `matching_terrain_shifts` de `scripts/label_vision.py` conserva los desplazamientos de bloques enteros compatibles con todos los píxeles de los bloques comunes. Para este diagnóstico se exigieron al menos 20 bloques no uniformes coincidentes.

| Desplazamiento del fondo en píxeles (x, y) | Bloques coincidentes para alinear | Casillas vecinas comparables |
| --- | ---: | ---: |
| (48, 16) | 49 | 5 |
| (0, 16) | 74 | 8 |
| (64, 0) | 49 | 8 |
| (0, 32) | 58 | 3 |

El cuarto par también admitía (−96, −64) con 20 coincidencias. Se eligió (0, 32) porque las cinco pulsaciones registradas fueron hacia arriba y la alternativa exigía movimiento horizontal. Al descubrir la variante coincidieron sus píxeles en los cuatro pares y los de las 24 casillas vecinas comparables. Los recuentos por par incluyen vistas repetidas de las mismas posiciones.

En la copia privada se añadieron 77 cajas de camino en seis mapas y 166 de obstáculo en tres. Los otros tres muestran un mismo patrón con aspecto de cartel. Queda pendiente su clasificación antes de marcar como exhaustiva la revisión de obstáculos en esas imágenes. Las coincidencias visuales no prueban una colisión ni una interacción.

El ensayo auxiliar de desarrollo obtuvo 166/175 caminos sin la variante y 175/175 con ella. Los obstáculos conservaron 502/502 aciertos. Ambas categorías tuvieron cero falsos positivos en las imágenes revisadas. Al excluir diez imágenes iguales o similares a las referencias auxiliares se obtuvieron 172/172 caminos y 455/455 obstáculos. Permanecen sin puntuar 268 detecciones de camino en 14 mapas y 722 de obstáculo en 17 mapas.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/ground-variants-9sq0qz9z/repeat.py`. Dos ejecuciones cotejaron las referencias, anotaciones y resultados. Los informes de `--coverage-only` de `phase2-f6k3rpyw` y `phase2-y2oge5ri` fueron idénticos, con `integrity`, `definitive` y `passed` en falso. La configuración de recuento carece de los detectores de terreno y del catálogo OCR auxiliares.

Las otras doce categorías conservaron sus métricas. Sólo la transición tiene las 14 revisadas. Faltan positivos de elementos interactivos y 42 imágenes carecen de ubicación conocida. Con las referencias auxiliares se mantuvieron 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Se obtuvieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

El conjunto de desarrollo tiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin partición de validación. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Por entidad se requieren revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (217 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 14 mapas con caminos sin puntuar, empezando por los que no contienen el posible cartel. Siguen pendientes los controles con A, el recuento de la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Caminos con flechas y repetición de vistas

Se revisaron los 14 mapas con detecciones de camino sin puntuar. Se añadieron 274 cajas de camino en una copia privada y 148 de obstáculo en los tres mapas sin el posible cartel. Se contrastaron once pares con una única alineación de al menos 20 bloques coincidentes. En un pasillo repetitivo había ocho alineaciones posibles y se comprobó la distribución de terreno con una vista ya revisada, sin atribuir un desplazamiento concreto.

Tres imágenes repiten dos casillas contiguas de suelo con flechas. Cada casilla difiere del camino habitual en 30 píxeles de un solo cuadrante de 8 × 8. Se anotaron por su apariencia de suelo con señalización, sin deducir que sea una puerta o que se pueda cruzar en ambos sentidos. Para el ensayo auxiliar se añadieron dos referencias de otro recorrido. Se contrastaron 45 bloques de fondo tras cuatro pulsaciones hacia arriba y un desplazamiento visible de 64 píxeles. La imagen de calibración también aparece en otro plan. La distancia mínima de su firma a la prueba es 50. Las seis omisiones corresponden a dos casillas repetidas y falta comprobar la generalización en otro lugar.

| Categoría | Aciertos previos | Con las dos referencias | Falsos positivos | Imágenes revisadas exhaustivamente |
| --- | ---: | ---: | ---: | ---: |
| Camino | 443/449 | 449/449 | 0 | 29/158 |
| Obstáculo | 650/650 | 650/650 | 0 | 15/158 |

Al excluir diez imágenes iguales o similares a las referencias auxiliares se obtuvieron 440/440 caminos y 509/509 obstáculos. En el ensayo completo ya no quedan detecciones de camino sin puntuar. Todavía pueden faltar caminos en las imágenes sin revisión exhaustiva. Siguen sin puntuar 574 detecciones de obstáculos en 14 mapas con el posible cartel, incluidos tres de la revisión anterior.

El diagnóstico de distribución de cajas cuenta 19 distribuciones de camino en 26 imágenes positivas y diez de obstáculo en 14. La más frecuente aparece tres veces en cada categoría. Ambas categorías sólo tienen una ubicación positiva conocida. Al repetir el recuento anterior, el informe `phase2-o5mouo7w` coincide con `phase2-f6k3rpyw` al excluir los dos campos nuevos `distinct_layouts` y `max_frames_per_layout`.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/ground-paths-95jkx_ez/repeat.py`. Dos ejecuciones cotejaron las referencias, anotaciones y resultados. Los informes de `--coverage-only` en `phase2-tfehlrkm` y `phase2-a08a3fxx` son idénticos, con `integrity`, `definitive` y `passed` en falso. La configuración de recuento carece de los detectores de terreno y el catálogo OCR del ensayo auxiliar.

Se revisaron los recuentos de las 14 categorías. Seis tienen revisión exhaustiva en las 158 imágenes y sólo la transición tiene las 14 revisadas. Faltan positivos de elementos interactivos y 42 imágenes carecen de ubicación conocida. Con las referencias auxiliares se mantuvieron 158/158 escenas frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Se obtuvieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Hay 175 imágenes de desarrollo, 17 de entrenamiento y 158 de prueba, sin partición de validación. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (218 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. El siguiente paso es localizar aproximaciones al posible cartel en los recorridos y contrastar el avance hacia su casilla con el avance por el suelo contiguo antes de anotar obstáculos. Siguen pendientes los controles con A, el recuento de la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Contraste del posible cartel con el suelo contiguo

En los registros privados de desarrollo, las cuatro primeras pulsaciones a la derecha de `trainer` terminaron con la misma huella de imagen. Se tomó el primer resultado como referencia para las tres pulsaciones siguientes. En `retryFight`, una fila más abajo, tres pulsaciones a la derecha desplazaron el fondo 48 píxeles a la izquierda. Cada pulsación duró nueve fotogramas y la espera fue de 22. En este segundo tramo se compararon los extremos disponibles, sin asignar un desplazamiento a cada paso. El resultado final también aparece en `trainer2` y se contó una sola vez.

Se excluyeron el personaje, el NPC y el posible cartel en las dos vistas de cada comparación. La función `terrain_shift_evidence` de `scripts/label_vision.py` cuenta también los patrones distintos para saber cuánto se repite el fondo. Cada par admitió una única alineación con al menos 20 bloques completos no uniformes.

| Comparación | Desplazamiento del fondo en píxeles (x, y) | Bloques | Patrones distintos |
| --- | ---: | ---: | ---: |
| Ante el posible cartel, misma imagen según las huellas | (0, 0) | 85 | 10 |
| De la primera fila al inicio del tramo contiguo | (0, −16) | 74 | 10 |
| Tramo contiguo | (−48, 0) | 56 | 9 |
| De la primera fila al final del tramo contiguo | (−48, −16) | 49 | 10 |

Se anotó el patrón como obstáculo visual de desarrollo. Sólo se contrastó el avance desde un lado en una posición. Las 14 apariciones tienen la misma luminancia en el bloque completo. No se verificaron colisiones en las demás posiciones. Tras cuatro pulsaciones de A se observa una ventana de diálogo con la parte superior de la pantalla intacta. Falta comparar con una espera sin pulsaciones desde el mismo estado para atribuir la respuesta al cartel. No se añadió ningún positivo de elemento interactivo. La lectura de la ROM importada devolvió `PermissionError` y la solicitud para repetir la comprobación fuera del entorno restringido fue rechazada.

En la copia privada se revisaron las 574 detecciones pendientes y se añadieron además las 14 cajas omitidas del posible cartel. El ensayo auxiliar pasó de 1.224/1.238 a 1.238/1.238 obstáculos al incorporar una referencia privada del patrón, sin falsos positivos en las 29 imágenes revisadas para esa categoría. La referencia tiene distancia mínima de firma 38 respecto a la prueba. La imagen de aproximación tiene distancia mínima 1. Tras excluir diez imágenes iguales o similares a las referencias auxiliares hubo 1.097/1.097 aciertos. Sólo hay una ubicación positiva conocida y falta comprobar la generalización.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/ground-sign-01z_9nbq/repeat.py`. Dos ejecuciones cotejaron las comparaciones, las anotaciones y las métricas. Los informes de `--coverage-only` de `phase2-cngcdlhz` y `phase2-4552g9oa` son idénticos, con `integrity`, `definitive` y `passed` en falso. La configuración de recuento carece de los detectores de terreno y del catálogo OCR auxiliares.

El ensayo auxiliar ya no tiene detecciones sin puntuar. Aún pueden faltar entidades que el lector no propuso. Seis categorías están revisadas en los 158 fotogramas de prueba. En las otras ocho se revisaron 29 imágenes para obstáculos, 29 para caminos, 35 para puertas, 55 para opciones de menú, 54 para elementos de combate, 73 para objetos, 109 para Pokémon en combate y una para elementos interactivos. Sólo la transición tiene las 14 categorías revisadas. Hay 42 imágenes sin ubicación conocida.

Las cinco escenas conservan 158/158 aciertos frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Se mantuvieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras. Las 175 imágenes de desarrollo se reparten entre 17 de entrenamiento y 158 de prueba, sin partición de validación. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (219 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 49 mapas pendientes de la categoría Pokémon en combate y comprobar que las figuras visibles pertenecen al mapa antes de anotar negativos. Al recuperar la lectura de la ROM, contrastar el diálogo del posible cartel con una rama sin A. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Figuras de combate y menús en mapas

Se revisaron los 49 mapas pendientes de la categoría Pokémon en combate, de tres secuencias. Las anotaciones previas sitúan en ellos 49 personajes y 22 NPC, tres de estos últimos parcialmente visibles. La función `BackgroundReview.reference_counts` cuenta las imágenes distintas que explican cada celda visible. Excluye la propia imagen y evita contar dos veces referencias que contienen varios patrones compatibles con un fragmento.

Se usaron 188 imágenes de desarrollo ajenas a esos 49 mapas. Tras ocultar las figuras ya revisadas, 17.413 de 17.517 celdas visibles coincidieron con al menos dos referencias. De las 104 restantes, 100 corresponden a bloques de fachada contrastados con otras vistas junto a puertas, incluidos cuatro casos en que la puerta queda fuera de pantalla. Las otras cuatro contienen la mancha bajo el personaje desplazado. Se repitió la comparación de 19.440 píxeles comunes con otra vista y se localizaron los 67 cambios dentro del óvalo ya documentado.

Se amplió la comprobación de paneles y opciones a los 83 mapas. Las tres celdas adicionales sin coincidencia están junto a dos NPC. En las zonas visibles comunes se observaron cero diferencias respecto a tres imágenes de la secuencia y cinco píxeles distintos junto a las figuras respecto a otras dos. Se comprobaron también los marcos, paneles parciales de órdenes, barras de salud e indicadores. Como control, las 93 cajas de Pokémon en combate, las 23 de paneles y las 72 de opciones ya anotadas solaparon celdas sin referencia de fondo. Este control localiza zonas que requieren inspección y no determina su categoría.

En la copia privada se añadieron 49 negativos de Pokémon en combate y 83 de cada una de las otras dos categorías. El ensayo auxiliar mantuvo 93/93 figuras, 23/23 paneles y 72/72 opciones, sin falsos positivos en las imágenes revisadas. Los resultados completos y los de las 148 imágenes tras excluir referencias iguales o similares coincidieron con el ensayo anterior.

Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/battle-map-review-cfnu36vx/repeat.py`. Dos ejecuciones cotejaron las referencias, las anotaciones y las métricas. Los informes de `--coverage-only` de `phase2-vtjnlixs` y `phase2-phgrzuhq` son idénticos, con `integrity`, `definitive` y `passed` en falso. La configuración de recuento carece de los detectores de terreno y del catálogo OCR auxiliares.

Siete categorías están revisadas en los 158 fotogramas de prueba. En las otras siete se revisaron 29 imágenes para obstáculos, 29 para caminos, 35 para puertas, 138 para opciones de menú, 137 para elementos de combate, 73 para objetos y una para elementos interactivos. Sólo la transición tiene las 14 categorías revisadas. Faltan positivos de elementos interactivos y 42 imágenes carecen de ubicación conocida.

Las cinco escenas conservan 158/158 aciertos frente a 83/158 de la mayoría en 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición. Los 14 campos OCR tienen referencias. Se mantuvieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras. Las 175 imágenes de desarrollo se reparten entre 17 de entrenamiento y 158 de prueba, sin partición de validación. Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (220 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 16 diálogos y cinco menús para completar los elementos de combate y las opciones de menú, incluidas las listas de compra y las respuestas visibles. Siguen pendientes los controles con A, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Opciones activas en la tienda y paneles de combate

Se revisaron los 16 diálogos y cinco menús de desarrollo pendientes. En tres diálogos se contrastaron 57 bloques visibles por imagen con el mapa de referencia. En los otros 13 coincidieron todos los píxeles comunes del fondo tras excluir figuras y ventanas. Sólo se localizó el marco inferior. En los menús se distinguieron dos fichas, la tienda con tres opciones ya anotadas y dos vistas de compra con el selector de cantidad. Se añadieron 21 negativos de elementos de combate y 20 de opciones de menú a una copia privada de las anotaciones.

Las plantillas podían volver a ofrecer el menú de la tienda al abrir la lista. El lector ahora excluye esos rótulos y, con el selector de cantidad visible, también los nombres de artículo de la columna x = 48 y sus repeticiones en el diálogo. En nueve imágenes con selector se probaron dos plantillas extraídas del propio desarrollo. Las coincidencias inactivas pasaron de 20 a cero (nueve del menú, nueve de la lista y dos del diálogo). Se conservaron las nueve lecturas de cantidad y las tres opciones del menú inicial. Esta prueba dirigida usa plantillas ajenas al ensayo conjunto. La conservación de una respuesta en otra ventana se comprobó con datos sintéticos.

Para reproducirlo, ejecutar desde la raíz con el intérprete indicado el script privado `vision/shop-options-_c8ecmdj/repeat.py`. Los informes de `--coverage-only` de `phase2-ybz_zy45` y `phase2-6go8s0bq` coincidieron byte a byte. Los tres indicadores `integrity`, `definitive` y `passed` siguen en falso. La configuración de recuento carece del catálogo de glifos y de los detectores auxiliares de terreno. El ensayo conjunto mantuvo 23/23 paneles y 72/72 opciones, sin falsos positivos. Las métricas se mantuvieron también al excluir las diez imágenes iguales o similares a referencias.

Nueve categorías tienen revisión exhaustiva en las 158 imágenes de prueba. Se han revisado 29 para obstáculos, 29 para caminos, 35 para puertas, 73 para objetos y una para elementos interactivos. Faltan positivos de esta última categoría y 42 imágenes carecen de ubicación conocida. Sólo la transición tiene las 14 categorías revisadas. El conjunto de desarrollo contiene 17 imágenes de entrenamiento y 158 de prueba, sin validación. En el ensayo auxiliar se clasificaron correctamente 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a 83/158 de la regla mayoritaria. Hay referencias de los 14 campos OCR, con 37/37 números correctos y CER y WER del 0 % sobre 129 caracteres y 18 palabras.

Siguen vigentes las 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (221 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 49 mapas pendientes de objetos, contrastando figuras y terreno con vistas desplazadas antes de anotar negativos. Quedan pendientes los controles con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Revisión de objetos en 49 mapas

Se revisaron los 49 mapas pendientes de tres secuencias. Se contrastaron las cajas del personaje y de 22 NPC con las referencias de fondo. La nueva función de laboratorio `compare_visible_pixels` compara la luminancia común tras desplazar el fondo y excluir las zonas tapadas en cada vista. Incluye los fragmentos de bloques que antes quedaban fuera de la comparación. En dos recogidas ya documentadas, los 55 y 72 píxeles que cambiaron entre los 15.104 comparables quedaron dentro de las cajas de objeto correspondientes.

En 111 pares de los 49 mapas había una única alineación compatible de al menos 15 bloques completos no uniformes, con desplazamiento distinto de cero y tres o más patrones distintos. En 110 pares coincidieron también los píxeles visibles de los bloques parciales. Se descartó un par con 12 diferencias. Estas comparaciones cubrieron 37 mapas y otras vistas de desarrollo aportaron coincidencias para siete más. Son criterios exploratorios de alineación, sin cambios en los umbrales de aceptación.

De los cinco mapas restantes, tres admitían varios desplazamientos y en otro no se encontró una alineación única con las referencias examinadas. En los cuatro se comprobó que cada celda completa visible de 8 × 8 aparecía en otra posición en una referencia externa al grupo. En el quinto se reprodujo el desplazamiento de 20 píxeles con 67 diferencias entre 19.440 píxeles comunes, todas en el óvalo bajo el personaje. Se repitió también el contraste de los bloques de fachada junto a las puertas.

La búsqueda exacta con una máscara de 55 píxeles recuperó las 34 cajas de objeto conocidas y no encontró coincidencias en los 49 mapas, incluidos recortes de borde con al menos ocho filas y ocho columnas dentro de la pantalla. Esta comprobación sólo cubre la apariencia calibrada. Tras contrastarla con los fondos se añadieron 49 negativos a una copia privada. Hay 34 positivos de cuatro secuencias y 88 negativos en las 122 imágenes revisadas para objetos. Faltan 36 fotogramas de combate.

Para reproducir el diagnóstico desde la raíz, ejecutar con el intérprete indicado el script privado `vision/map-items-dntmoma_/repeat.py`. Los informes de `--coverage-only` de `phase2-iijdmaj3` y `phase2-pk3fc2ce` coincidieron byte a byte. Los indicadores `integrity`, `definitive` y `passed` siguen en falso. La configuración de recuento omite los glifos y los detectores auxiliares de terreno. Las métricas del ensayo conjunto se mantuvieron en las 158 imágenes de prueba y también en el subconjunto de 148 tras excluir las referencias iguales o similares.

Nueve de las 14 categorías están revisadas en los 158 fotogramas de prueba. Además de los objetos, quedan pendientes obstáculos y caminos (29 imágenes revisadas por categoría), puertas (35) y elementos interactivos (una, sin positivos). Sólo la transición cuenta con las 14 revisiones. Hay 42 imágenes sin ubicación conocida. En desarrollo hay 175 imágenes, 17 de entrenamiento y 158 de prueba, sin validación. El ensayo auxiliar acertó 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a 83/158 de la regla mayoritaria. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (223 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 36 fotogramas de combate pendientes para objetos, distinguiendo los rótulos del menú y las figuras de combate de los objetos recogibles. Quedan pendientes los controles con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Objetos recogibles y rótulos de combate

Se revisaron los 36 fotogramas de combate pendientes de tres secuencias. Se comprobaron 67 barras de salud, 65 figuras, 24 cuadros de diálogo, diez paneles de órdenes y dos listas de movimientos. Entre las 45 opciones había diez rótulos `OBJ.` confirmados por OCR exacto. Se conservaron como opciones de menú.

Antes de filtrar por escena se buscó la máscara de 55 píxeles en todas las posiciones, incluidos los bordes con al menos ocho filas y ocho columnas visibles. Se recuperaron los 34 objetos conocidos en 21 mapas y 13 diálogos. No hubo coincidencias exactas en los 53 fotogramas de combate. En los 36 pendientes, la mejor posición de la máscara completa discrepó en 18 píxeles como mínimo. Contando empates hubo 70 posiciones. En todas, al menos 46 de los 55 píxeles caían dentro de una figura de combate. Esta comprobación se limita a la apariencia calibrada.

Una regresión sintética reprodujo dos detecciones de objeto en combate y una dentro de un menú de respuesta. El lector ahora exige que el mapa sea visible y descarta las cajas de objeto contenidas por completo en una ventana. Se comprobaron también el diálogo y el menú parcial con objetos a la vista. El fallo sintético no se observó en las imágenes privadas.

Se añadieron 36 negativos a una copia privada. El ensayo auxiliar mantuvo 34 aciertos de objeto en cuatro secuencias y 124 imágenes negativas, sin omisiones ni falsos positivos. Las métricas se mantuvieron también al excluir diez imágenes iguales o similares a las referencias. Desde la raíz, ejecutar con el intérprete indicado el script privado `vision/battle-items-bgdam95b/repeat.py`. Los informes de `--coverage-only` de `phase2-u4ddv22_` y `phase2-e9cqofxn` coincidieron byte a byte. Siguen en falso `integrity`, `definitive` y `passed`. La configuración de recuento omite los glifos y los detectores auxiliares de terreno.

Diez categorías tienen revisión exhaustiva en las 158 imágenes de prueba. Se han revisado 29 para obstáculos, 29 para caminos, 35 para puertas y una para elementos interactivos, sin positivos de esta última categoría. Sólo la transición tiene las 14 revisiones. Hay 42 imágenes sin ubicación conocida. Las 175 imágenes de desarrollo se distribuyen entre 17 de entrenamiento y 158 de prueba, sin validación. El ensayo auxiliar acertó los 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a 83/158 de la regla mayoritaria. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Siguen vigentes las 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (224 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 53 fotogramas de combate para puertas, obstáculos, caminos y elementos interactivos, contrastando posibles coincidencias con los paneles y las figuras antes de anotar negativos. Quedan pendientes los controles con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Terreno e interacciones en las escenas de combate

Se revisaron 53 fotogramas de combate de cuatro secuencias. Se comprobaron 97 barras de salud, 93 figuras, 34 diálogos, 15 paneles de órdenes y cuatro listas de movimientos con sus paneles de tipo y PP. Tras excluir las figuras anotadas y las zonas de interfaz quedaron píxeles distintos del blanco en 12 imágenes. Se contrastaron cuatro franjas visibles de la figura propia sobre el panel de PP, siete efectos con poses de referencia y el retrato de entrenador ya revisado.

Se compararon todas las posiciones de 16 × 16 con los recortes de las anotaciones, sin aplicar el filtro de escena. Se usaron seis patrones de obstáculo, dos de puerta y cuatro de camino. Los mínimos de píxeles diferentes fueron 121, 165 y 23 de 256 respectivamente. El recorte más parecido al camino sólo tenía un píxel distinto del blanco, dentro de un efecto. Al limitar la comparación de puertas a las doce filas superiores, el mínimo fue 117 de 192. No hay patrones positivos de elementos interactivos. Los negativos de esa categoría se basan en la revisión de las figuras, la interfaz y el fondo de combate, sin inferir la respuesta a pulsaciones de A.

Las regresiones sintéticas reprodujeron falsos positivos de las cuatro categorías al presentar plantillas idénticas en combate. El lector aplica ahora a todas las plantillas vinculadas al terreno el mismo filtro de visibilidad que a NPC y objetos. Se conservaron las coincidencias en las partes visibles del mapa durante diálogos y menús de respuesta. El fallo sintético no se observó en la configuración privada de desarrollo.

Se añadieron 53 negativos por categoría en una copia privada. Para reproducir la revisión desde la raíz, ejecutar con el intérprete indicado `vision/battle-terrain-mjiir6ds/repeat.py` del directorio privado. Los informes de `--coverage-only` de `phase2-bu78zvns` y `phase2-5kv1m7cl` coincidieron byte a byte. Los indicadores `integrity`, `definitive` y `passed` siguen en falso. La configuración de recuento omite los glifos y los detectores auxiliares de terreno. El ensayo auxiliar mantuvo las métricas anteriores en las 158 imágenes de prueba y en el subconjunto de 148 tras excluir las referencias iguales o similares.

Las 14 categorías están revisadas en los 53 combates y la transición. Diez están revisadas en las 158 imágenes. Hay 82 revisiones para obstáculos, 82 para caminos, 88 para puertas y 54 para elementos interactivos, sin positivos de esta última categoría. Hay 42 imágenes sin ubicación conocida. El conjunto de desarrollo contiene 17 imágenes de entrenamiento y 158 de prueba, sin validación. El ensayo auxiliar acertó los 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a 83/158 de la regla mayoritaria. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (229 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación las cuatro categorías pendientes en los cinco menús, contrastando las partes de la tienda visibles detrás de las ventanas con el mapa anterior. Quedan pendientes los controles con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Terreno visible en los cinco menús

Se revisaron dos fichas, el menú principal de la tienda y dos vistas de compra. La nueva función de laboratorio `terrain_block_visibility` cuenta los píxeles expuestos y los niveles de luminancia por bloque. En las dos vistas de compra se comprobaron por separado las ventanas superpuestas, que el lector agrupa en un aparente marco de pantalla completa. Los 1.280 píxeles que quedan entre ellas coinciden con el mapa anterior y forman un margen negro uniforme.

En el menú principal, tras excluir las ventanas y las figuras, quedaron 50 bloques tapados, 14 parciales, cuatro completos uniformes y 22 completos con textura. Se contrastó un paso lateral de 16 píxeles con 20.224 píxeles comunes idénticos. Respecto al último mapa antes de hablar, cambiaron 80 de 8.192 píxeles expuestos. Los cambios se localizaron en dos zonas de figuras y se contrastaron con el suelo y el mobiliario contiguos.

En la copia privada se anotaron 11 bloques de camino y 11 de obstáculo visual en el menú principal. Se contaron los estantes y el mostrador como barreras visuales, sin atribuirles colisiones individuales. Se revisaron las puertas en los cinco menús y se añadieron cuatro negativos de elementos interactivos. **La interacción con el mobiliario del menú principal queda pendiente.** El diálogo del dependiente no permite determinar si una casilla fija responde a A.

El ensayo auxiliar omitía los 22 bloques. Con dos referencias privadas de suelo y siete de mobiliario de la vista anterior al paso lateral se recuperaron los 22 sin falsos positivos en las imágenes revisadas. Se mantuvo la mejora en el subconjunto de 148 imágenes. La calibración y la prueba comparten secuencia y tienda. Falta comprobar otra ubicación. Para reproducir la comparación, ejecutar desde la raíz con el intérprete indicado el script privado `vision/menu-terrain-il8u_gu9/repeat.py`. Los informes de `--coverage-only` de `phase2-9j_2wbhp` y `phase2-vnmxn3r1` coincidieron byte a byte. Siguen en falso `integrity`, `definitive` y `passed`. La configuración de recuento omite los glifos y el catálogo auxiliar de terreno.

Hay 58 imágenes con las 14 categorías revisadas, incluidos cuatro menús. Diez categorías cubren las 158 imágenes de prueba. Se han revisado 87 para obstáculos, 87 para caminos, 93 para puertas y 58 para elementos interactivos, sin positivos de esta última categoría. Hay 42 imágenes sin ubicación conocida. Las 175 imágenes de desarrollo se reparten entre 17 de entrenamiento y 158 de prueba, sin validación. En el ensayo auxiliar se acertaron 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a 83/158 de la regla mayoritaria. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % sobre 129 caracteres y 18 palabras.

Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (230 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación las puertas en los 16 diálogos y contrastar el suelo y los obstáculos de los 13 diálogos pendientes con vistas del laboratorio sin ventanas. Quedan pendientes los controles con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Puertas y terreno visibles durante los diálogos

Se revisaron las puertas en los 16 diálogos. Las dos apariencias anotadas de puerta discreparon en al menos 137 de 256 píxeles al buscar en todas las posiciones. Para las doce filas superiores, el mínimo fue 104 de 192. Como control, hubo coincidencia de las doce filas en los 29 mapas con puertas anotadas. En los tres diálogos de recogida, 57 bloques por imagen coincidieron con el mapa previo. El bloque que antes tapaba el objeto se contrastó con otros recortes visibles. Se añadieron 16 negativos de puerta.

La nueva función `compare_terrain_references` separa las referencias coincidentes, discrepantes e incompletas por bloque y evita contar dos veces una imagen. En los 13 diálogos del laboratorio, los 695 bloques completos visibles coincidieron con al menos uno de cuatro mapas sin ventanas. Una de esas vistas requirió desplazar el fondo 48 píxeles. En dos posiciones cambiaron 96 y 95 píxeles entre las vistas anterior y posterior. Se contrastó cada versión por separado.

Se excluyeron 195 bloques negros del margen y se anotaron 188 de suelo despejado y 312 de obstáculos visuales, incluidos pared y mobiliario. Estas etiquetas describen la apariencia. Faltan pruebas de colisión y de interacción con A. El catálogo anterior omitía los 500 bloques. Se añadieron 14 patrones privados de dos mapas de desarrollo sin ventanas y se recuperaron los 500 sin falsos positivos en las imágenes puntuadas. Se mantuvo la mejora en 145 imágenes tras excluir referencias iguales o similares, incluidos los dos mapas usados para calibrar. Las vistas comparten secuencia y ubicación. Quedan sin puntuar 356 detecciones de obstáculo y 450 de camino en 12 mapas del conjunto completo.

Para reproducir el ensayo desde la raíz, ejecutar con el intérprete indicado el script privado `vision/dialog-terrain-525p1wze/repeat.py`. Los informes de `--coverage-only` de `phase2-lfxrc62c` y `phase2-vnrkj8g2` coincidieron byte a byte. Siguen en falso `integrity`, `definitive` y `passed`. La configuración de recuento omite los glifos y el catálogo auxiliar de terreno.

Hay 58 imágenes con las 14 categorías revisadas. Diez categorías cubren las 158 imágenes de prueba. Se han revisado 100 para obstáculos, 100 para caminos, 109 para puertas y 58 para elementos interactivos, sin positivos de esta última categoría. Hay 42 imágenes sin ubicación conocida. Las 175 imágenes de desarrollo se reparten entre 17 de entrenamiento y 158 de prueba, sin validación. El ensayo auxiliar acertó los 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a 83/158 de la regla mayoritaria. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los requisitos de 500 imágenes, dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (231 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación las 806 detecciones sin puntuar en los 12 mapas del laboratorio, empezando por los nueve que permanecen tras excluir las referencias similares. Quedan pendientes los controles con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Terreno contiguo a los NPC del laboratorio

Se revisaron primero los nueve mapas que permanecen al excluir referencias iguales o similares y después los otros tres. De 980 bloques completos visibles, 970 coincidieron en la misma posición del fondo con al menos otra vista alineada. En la última fila de una vista quedaron siete bloques de suelo y uno negro sin otra vista de esa posición. Dos bloques de mobiliario cambiaron y se contrastaron con el diálogo correspondiente. Se cotejaron los recortes con los 14 motivos ya anotados en los diálogos, independientemente de las predicciones. Se excluyeron los 171 bloques negros y las celdas parciales. Los píxeles visibles de estas últimas también coincidieron con los motivos conocidos o el margen negro. Se añadieron 12 negativos de puerta tras comprobar además ambas apariencias completas y las doce filas superiores.

De las 809 referencias de terreno, 610 pertenecen a los nueve mapas prioritarios. Las 806 detecciones pendientes eran correctas. Faltaban tres obstáculos en dos mapas porque el margen de la caja de un NPC invadía un píxel de la columna contigua. El ajuste lateral conserva la silueta y recuperó los tres. En total se anotaron 450 caminos y 359 obstáculos visuales. Las vistas comparten ubicación y secuencia. Queda por comprobar la colisión mediante botones.

Para reproducir la comparación desde la raíz, ejecutar con el intérprete indicado el script privado `vision/lab-maps-x72zxxea/repeat.py`. Los informes de `--coverage-only` de `phase2-67twqerx` y `phase2-wh4zx7ti` coincidieron byte a byte. La configuración de recuento omite los glifos y el catálogo auxiliar de terreno. Siguen en falso `integrity`, `definitive` y `passed`.

En el ensayo auxiliar de desarrollo no quedaron detecciones sin puntuar ni errores en las categorías revisadas, tanto en las 158 imágenes de prueba como en las 145 filtradas. La ausencia de detecciones pendientes no descarta omisiones. Sólo 58 imágenes tienen las 14 categorías completas. Diez categorías cubren las 158 imágenes, caminos y obstáculos cubren 112 cada una, puertas 121 y elementos interactivos 58 sin positivos. Faltan 42 ubicaciones por identificar. Hay 17 imágenes de entrenamiento y ninguna de validación. Se acertaron los 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a la mayoría de 83/158. Los 14 campos OCR tienen referencias, con 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (235 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación las puertas en los 37 mapas pendientes, empezando por las vistas de interiores con salidas parcialmente tapadas. Quedan 46 mapas por revisar para caminos y obstáculos, los controles de interacción con A, la candidata, la nueva reserva definitiva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Revisión de puertas fuera de la cuadrícula

Se revisaron 37 mapas de cinco secuencias. En las seis vistas de la escuela, al excluir las figuras anotadas, coincidieron al menos 21 504 píxeles por comparación con la primera vista. Las figuras dejaban despejadas las 48 filas inferiores. En otros seis pares con desplazamiento del fondo coincidieron al menos 38 bloques con textura y 10 240 píxeles visibles por par.

La función `matching_visible_blocks` de `scripts/label_vision.py` compara la luminancia en todas las posiciones donde cabe una referencia de 16 × 16. Con una puerta despejada de calibración y las figuras anotadas como exclusiones se recuperaron las 31 cajas de control en 29 imágenes. Había 29 cajas con 256 píxeles visibles y dos con 192. Una de las completas estaba desplazada respecto de la cuadrícula. Los dos recortes distintos del diagnóstico anterior se explican con el mismo patrón al excluir los píxeles tapados.

En los 37 mapas pendientes no coincidió la puerta ni siquiera al exigir un solo píxel expuesto y coincidencia en todos los visibles. Tampoco coincidieron siete motivos adyacentes a las puertas con un mínimo de 192 píxeles visibles. Se anotaron 37 negativos de desarrollo. Esta comprobación se limita a las apariencias conocidas y no demuestra que se pueda cruzar una salida. Las 31 instancias positivas proceden de tres secuencias de una sola ubicación.

Desde la raíz, el script privado `vision/door-review-e27vkju8/repeat.py` reproduce la revisión con el intérprete indicado. Los informes de `--coverage-only` de `phase2-6sklvynp` y `phase2-el5ndub4` coincidieron byte a byte. Siguen en falso `integrity`, `definitive` y `passed`. La configuración de recuento omite los glifos y el catálogo auxiliar de terreno.

Once de las 14 categorías cubren las 158 imágenes de prueba, incluida puerta con 129 imágenes negativas. Caminos y obstáculos cubren 112 cada una y elementos interactivos 58 sin positivos. Sólo 58 imágenes tienen las 14 categorías completas. Hay 42 imágenes sin ubicación conocida, 17 de entrenamiento y ninguna de validación. El ensayo auxiliar mantuvo los resultados en las 158 imágenes y en las 145 filtradas. En el conjunto completo acertó 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a la mayoría de 83/158. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (237 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. De los 46 mapas pendientes de caminos y obstáculos, revisar primero los seis de la escuela y comprobar el suelo y los muebles que dejan visibles los NPC al moverse. Quedan pendientes los controles de interacción con A, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Terreno visible entre los NPC de la escuela

Se contrastaron las 15 parejas de seis mapas de la escuela. La función `visible_pixel_masks` de `scripts/label_vision.py` localiza los cambios de luminancia en el fondo común y separa los píxeles que quedan al descubierto de los que entran en pantalla al desplazarse la cámara. En una vista, cinco píxeles de dos NPC quedaban fuera de las cajas anotadas. En la copia privada se desplazó una caja un píxel hacia la derecha y otra un píxel hacia abajo. Tras el ajuste, el fondo común coincidió en las 15 comparaciones.

Entre la primera y la quinta vista se despejaron 512 píxeles y quedaron completos cuatro bloques de suelo. En sentido inverso se vieron completos tres de suelo y uno de mobiliario. De los 488 bloques completos, 487 coincidieron con otra vista en la misma posición. El restante coincidió con 35 bloques de suelo en la quinta vista. Se excluyeron los 156 bloques negros del margen. Se anotaron por apariencia 216 bloques de camino y 116 de obstáculo, sin inferir colisiones ni interacciones.

El catálogo auxiliar anterior omitía los 332 bloques. Se añadieron dos patrones de suelo y 15 de pared y mobiliario de la primera imagen. Se recuperaron los 332 sin falsos positivos en las categorías puntuadas. Esta imagen forma parte del ensayo de desarrollo. Al excluir las referencias de calibración y las firmas a distancia de Hamming ≤ 6 quedaron 141 imágenes, dos de ellas de la escuela. En esas dos se recuperaron 74 caminos y 38 obstáculos. Comparten ubicación y secuencia con la referencia, por lo que queda pendiente comprobar la generalización.

El script privado `vision/school-terrain-3bqake1l/repeat.py` reproduce la comparación desde la raíz con el intérprete indicado. Los informes de `--coverage-only` de `phase2-0wtdp859` y `phase2-s1wc9a1t` coincidieron byte a byte. La configuración de recuento omite los glifos y el catálogo auxiliar de terreno. Siguen en falso `integrity`, `definitive` y `passed`.

Once de las 14 categorías cubren las 158 imágenes de prueba. Caminos y obstáculos cubren 118 cada una y elementos interactivos 58 sin positivos. Sólo 58 imágenes tienen las 14 categorías completas. Hay 42 imágenes sin ubicación conocida, 17 de entrenamiento y ninguna de validación. El ensayo auxiliar acertó 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a la mayoría de 83/158. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (239 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. De los 40 mapas pendientes de caminos y obstáculos, revisar primero los de Ciudad Verde con fachadas y puertas, contrastando el terreno a ambos lados de los cruces. Quedan pendientes los controles de interacción con A, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Suelo blanco y fachadas de Ciudad Verde

Se revisaron 34 mapas de desarrollo y se contrastaron las vistas interiores y exteriores de tres entradas y tres salidas con los botones registrados. En una salida se ajustó la cuadrícula a la puerta desplazada. De 2 954 bloques completos libres de las cajas anotadas, se clasificaron 1 802 como camino y 817 como obstáculo visual. Se separaron 29 puertas completas, 305 bloques de vegetación animada y un bloque parcialmente cubierto al salir. Los dos umbrales tapados por el personaje ya quedaban fuera de los bloques completos. La revisión describe la apariencia del terreno y no demuestra la transitabilidad de cada casilla.

De las 2 619 cajas nuevas, 2 569 coincidieron con otra vista en la posición correspondiente tras alinear los fondos. Para las 50 restantes se contrastó el motivo en otras posiciones. En tres avances hacia suelo blanco se observó un desplazamiento de 16 píxeles. La inferencia de camino blanco exige una referencia explícita junto a dos texturas distintas de camino en la misma imagen de calibración. Ambas deben aparecer en la cuadrícula actual. El lector comprueba los vecinos inmediatos despejados y se abstiene si el blanco tiene etiquetas incompatibles.

Se usaron 28 referencias de cuatro vistas externas a la prueba y tres de dos imágenes de desarrollo incluidas en ella. En el catálogo auxiliar se unificó un motivo de muro bajo la categoría de obstáculo. Con las demás referencias constantes, añadir la referencia blanca redujo las omisiones de camino de 508 a cero, sin falsos positivos en las imágenes puntuadas. Al excluir las referencias y las firmas a distancia de Hamming ≤ 6 quedaron 139 imágenes, 32 de Ciudad Verde. En ellas se recuperaron 461 bloques blancos. Las vistas comparten escenarios y recorridos con la calibración. Falta comprobar la generalización en una reserva independiente.

Desde la raíz, el script privado `vision/city-terrain-y4ix_eq8/repeat.py` reproduce la comparación con el intérprete indicado. Los informes de `--coverage-only` de `phase2-t3mw0l87` y `phase2-a78ebztx` coincidieron byte a byte. La configuración de recuento omite los glifos y el catálogo auxiliar completo. Siguen en falso `integrity`, `definitive` y `passed`.

Once categorías cubren las 158 imágenes de prueba. Caminos y obstáculos cubren 152 cada una y elementos interactivos 58 sin positivos. Sólo 58 imágenes tienen las 14 categorías completas. Hay 42 imágenes sin ubicación conocida, 17 de entrenamiento y ninguna de validación. El ensayo auxiliar acertó 83 mapas, 53 combates, 16 diálogos, cinco menús y una transición frente a la mayoría de 83/158. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos y CER y WER del 0 % en 129 caracteres y 18 palabras.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (241 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación las 170 detecciones de camino y 121 de obstáculo sin puntuar en los seis mapas pendientes, incluidos los bloques sin detectar y los márgenes uniformes. Quedan pendientes los controles de interacción con A, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Terreno visible durante el barrido diagonal

Se revisaron las seis vistas pendientes en una copia privada de desarrollo. De 540 bloques de 16 × 16, se excluyeron los 12 que tocaban al personaje. Se anotaron 184 caminos y 133 obstáculos. Se distinguieron además 117 bloques de hierba, 26 de vegetación animada, 52 negros y 16 cortados por el barrido. Las 170 detecciones previas de camino y 121 de obstáculo coincidieron con las anotaciones. Faltaban 14 caminos y 12 obstáculos.

Se contrastó el suelo en dos desplazamientos del fondo con 50 y 74 coincidencias de bloques conocidos, diez del nuevo motivo de camino en cada par. Dos bloques de borde siguieron visibles tras un desplazamiento vertical de 48 píxeles. La clasificación es visual y no demuestra una colisión. Se añadieron dos referencias privadas de terreno y se agrupó una referencia de árbol con los obstáculos en el ensayo auxiliar. Las tres proceden de fuera de las 158 imágenes de prueba, con distancia de Hamming mínima de 37. Comparten recorridos con la prueba.

Una vista etiquetada como mapa tenía 251 celdas negras de 8 × 8 y dos frentes escalonados opuestos. Las dos capturas siguientes estaban completamente negras. Se corrigió esa etiqueta a transición sólo en la copia. El lector conserva la búsqueda de figuras y terreno visibles durante el barrido. Las regresiones sintéticas comprueban las dos orientaciones, un frente aislado, márgenes rectos y pantalla negra.

Desde la raíz, el intérprete indicado y el script privado `vision/route-terrain-74azl_zc/repeat.py` reproducen el ensayo. Con la calibración ampliada se recuperaron las 26 omisiones tanto en las 158 imágenes como en las 139 del subconjunto filtrado. En el conjunto de desarrollo se puntuaron 3 300 caminos y 2 986 obstáculos sin errores. El ensayo auxiliar acertó 82 mapas, 53 combates, 16 diálogos, cinco menús y dos transiciones frente a una mayoría de 82/158. Los 14 campos OCR tienen referencias. Hubo 37/37 números correctos y CER y WER del 0 % sobre 129 caracteres y 18 palabras.

Los informes de `--coverage-only` de `phase2-q640v3nd` y `phase2-kzqn1kvh` coincidieron byte a byte. Trece categorías cubren las 158 imágenes de prueba. Elementos interactivos tiene 58 negativos y ningún positivo. Faltan 82 mapas, 16 diálogos, un menú y una transición. Hay 42 imágenes de prueba sin ubicación conocida, 17 de entrenamiento y ninguna de validación. La configuración de recuento omite los glifos y el catálogo auxiliar completo. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (244 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los elementos interactivos de la escuela y la tienda con las ventanas abiertas y cerradas. Contrastar las posibles interacciones mediante pulsación de A y espera sin pulsación. Quedan pendientes la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Cambios por región en la escuela y la tienda

El plan de la escuela contiene 24 esperas de 18 fotogramas sin botones. Las 18 primeras posiciones del plan coinciden por huella con las seis vistas de desarrollo. Las otras seis quedan fuera de esta comparación. En los 15 pares distintos cambiaron entre 69 y 495 píxeles RGB por par, todos dentro de las cajas de NPC de alguna de las dos vistas. En ocho pares, un NPC cubrió parte de un mismo bloque de mobiliario despejado en la vista anterior. No hay una pulsación de A emparejada en este plan.

En la tienda se contrastaron el mapa, el diálogo y el menú tras dos pulsaciones consecutivas de A. La casilla del mostrador y las cajas del personaje y del dependiente conservaron los mismos píxeles en ambos pasos. En las 48 filas inferiores cambiaron 5 718 píxeles y después 64. Al aparecer las opciones y el dinero también cambiaron 3 221 y 1 097 píxeles en sus respectivas ventanas. Fuera de las seis regiones hubo 29 y 51 cambios. Estas comparaciones anteriores y posteriores a A dejan abierta la causa de la respuesta. No se añadieron positivos ni negativos de elementos interactivos.

El reproductor de laboratorio admite varias opciones `--region` para medir diferencias RGB entre A y su control contemporáneo sin entrada. Las pruebas sintéticas cubren cambios durante la pulsación, muestras transitorias, regiones solapadas y cambios de color con igual luminancia redondeada. Dos ejecuciones desde la raíz del script privado `vision/interaction-regions-ipsgllzf/repeat.py` reprodujeron la revisión y el plan de la tienda. El plan comprueba las huellas previstas y reserva 302 fotogramas de recorrido y 206 de control. La lectura de la ROM devolvió `PermissionError` y falló la solicitud de acceso adicional. No se ejecutaron los dos controles reales.

El informe de `--coverage-only` de `phase2-hixxv50j` coincide byte a byte con `phase2-kzqn1kvh`. Hay 158 imágenes de prueba, 42 sin ubicación. Trece categorías tienen revisión exhaustiva. La de elementos interactivos tiene 58 negativos y ningún positivo. Faltan 82 mapas, 16 diálogos, un menú y una transición. Los 14 campos OCR tienen referencias, pero la configuración de recuento carece de glifos. No se repitió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (245 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Con acceso de lectura a la ROM, ejecutar el script privado con `--run` para contrastar ambas pulsaciones con sus esperas. Para la escuela falta una secuencia con A frente al mobiliario y su control. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Plantillas de mapa ocultas por varias ventanas

El intento de ejecutar `vision/interaction-regions-ipsgllzf/repeat.py --run` devolvió `PermissionError` al iniciar la captura. La solicitud de acceso adicional falló. Los dos controles de la tienda con y sin A siguen pendientes.

El lector comprobaba cada ventana por separado. Una plantilla situada entre dos paneles podía pasar el filtro aunque todos sus píxeles estuvieran cubiertos. Además, una coincidencia oculta podía eliminar otra visible al resolver solapamientos. Ahora se comprueba la unión de las ventanas y, cuando existe, la máscara de la plantilla antes de resolver los solapamientos. Las cinco regresiones sintéticas nuevas fallaron antes del cambio y pasaron después.

Dos ejecuciones del script privado `vision/shop-occlusion-3gqtwq3v/repeat.py` desde la raíz reprodujeron el contraste con cinco vistas de la tienda. De 323 posiciones de 16 × 16 a intervalos de ocho píxeles en el menú principal, 173 estaban totalmente cubiertas. Dos requerían considerar juntos el panel de opciones y el de dinero. Se forzaron coincidencias exactas con recortes de la propia vista. El lector descartó ambas posiciones y una tercera con la máscara completamente tapada. Conservó una plantilla parcialmente visible y otra despejada. El ensayo comprueba la geometría y no acredita interacciones. No se añadieron etiquetas.

El ensayo auxiliar de `vision/route-terrain-74azl_zc/repeat.py` reprodujo los resultados de desarrollo en 158 imágenes y en el subconjunto de 139. Acertó las 158 escenas, con 82 mapas, 53 combates, 16 diálogos, cinco menús y dos transiciones. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos, CER del 0 % en 129 caracteres y WER del 0 % en 18 palabras.

El informe de `--coverage-only` de `phase2-wgz0jt19` coincide byte a byte con `phase2-hixxv50j`. Trece categorías cubren las 158 imágenes de prueba. Elementos interactivos tiene 58 negativos y ningún positivo. Faltan 82 mapas, 16 diálogos, un menú y una transición. Hay 42 imágenes sin ubicación y la configuración de recuento carece de glifos. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (250 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación las zonas visibles de la transición parcial con la vista anterior al barrido para determinar si hay elementos interactivos identificables. Con acceso de lectura a la ROM, repetir los controles de la tienda. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Elementos interactivos durante el barrido diagonal

Se revisó la transición parcial con dos vistas anteriores de la misma secuencia. De las 360 celdas de 8 × 8, 251 quedaron negras y cuatro contenían parte del personaje. Las otras 105 coincidieron con texturas de la vista del paso 40. De ellas, 78 coincidieron en posición al compensar 48 píxeles de desplazamiento y 27 quedaron fuera del área común. En la vista inmediatamente anterior, tras ajustar la paleta del fondo, coincidieron 101 de las 105. Las cuatro restantes mostraron dos variantes de vegetación que también se alternan en seis posiciones de otro par de mapas. Se comprobaron los fragmentos junto a la cabeza. No se identificaron elementos interactivos visibles. Se añadió un negativo en una copia privada de las anotaciones. La revisión no determina qué hay bajo las franjas negras.

El lector excluye las franjas contiguas a los dos frentes del barrido al evaluar plantillas, terreno y figuras. En el primer ensayo se perdió la detección del personaje al quedar tapados los pies. Se corrigió la comprobación de la hierba para exigir que sigan visibles la cabeza y la franja del cuerpo, con otra referencia despejada de esa textura. Cuando el barrido cubre los pies por completo, la confianza baja de 0,9 a 0,8. Las pruebas sintéticas cubren ambas orientaciones, un bloque cortado, una celda negra aislada y la ausencia de evidencia de cabeza o hierba.

Desde la raíz, el script privado `vision/wipe-review-6tkrrjqb/repeat.py` reproduce la revisión y ejecuta `--coverage-only` con el corpus de desarrollo `vision/route-terrain-74azl_zc` y la nueva copia de la configuración. Los informes `phase2-hyljxq8v` y `phase2-fkf5u1dl` coincidieron byte a byte. Ambas transiciones tienen revisión completa. Trece categorías cubren las 158 imágenes de prueba. Elementos interactivos tiene 59 negativos y ningún positivo. Quedan 82 mapas, 16 diálogos y un menú. Hay 42 imágenes sin ubicación y faltan los glifos en la configuración de recuento. Siguen en falso `integrity`, `definitive` y `passed`.

El ensayo auxiliar de `vision/route-terrain-74azl_zc/repeat.py` con las anotaciones anteriores reprodujo los resultados de desarrollo en las 158 imágenes y el subconjunto de 139. Acertó las cinco escenas en las 158 imágenes. Los 14 campos OCR tienen referencias. Se midieron 37/37 números correctos, CER del 0 % en 129 caracteres y WER del 0 % en 18 palabras. No se evaluó una reserva independiente.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (253 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El intento de ejecutar `vision/interaction-regions-ipsgllzf/repeat.py --run` devolvió `PermissionError` al leer la ROM y falló la solicitud de acceso adicional. La fase 2 sigue abierta. Revisar a continuación las cinco vistas de ruta que acompañaban al barrido y distinguir la vegetación animada de posibles elementos interactivos fijos. Con acceso a la ROM, repetir los controles de la tienda. Quedan pendientes la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Vegetación animada y motivos fijos en cinco vistas de ruta

Se revisaron 440 bloques completos de las cinco vistas y los fragmentos junto al personaje. La función `terrain_variations` de `scripts/label_vision.py` agrupa los bloques visibles que comparten una secuencia exacta de texturas tras alinear los fondos. Entre los pasos 158 y 165 del primer recorrido, seis posiciones cambiaron en dos grupos de tres. Ambos grupos mostraron tres variantes y regresaron a su textura inicial. Al comparar los pasos 146 y 154 con un desplazamiento de 64 píxeles, coincidieron 41 bloques completos y los otros seis comparables cambiaron entre esas variantes de vegetación.

Se añadió un negativo visual de elementos interactivos en la primera vista. Sus 88 bloques despejados incluían 45 caminos, 22 obstáculos, 15 bloques de hierba y seis de vegetación animada. En tres vistas se mantuvo un motivo fijo que también aparece a la izquierda del personaje en otro tramo. La quinta vista contiene un árbol en el borde que se contrastó con cinco posiciones de otra secuencia del plan. Las cuatro vistas quedan pendientes. La coincidencia visual no demuestra una respuesta a A.

Desde la raíz, el script privado `vision/route-variants-pkiln_eu/repeat.py` reproduce la revisión, prepara dos planes desde un mismo checkpoint y ejecuta `--coverage-only` con el corpus de desarrollo `vision/route-terrain-74azl_zc` y la nueva copia de la configuración. Los informes `phase2-kh_2ihwp` y `phase2-6eosc_74` coincidieron byte a byte. Sólo cambió una anotación. Trece categorías cubren las 158 imágenes de prueba. Elementos interactivos tiene 60 negativos y ningún positivo. Quedan 81 mapas, 16 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y la configuración de recuento carece de glifos. No se repitió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (255 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El intento de repetir los controles de la tienda devolvió `PermissionError` al leer la ROM y falló la solicitud de acceso adicional. Con acceso a la copia, ejecutar el nuevo script con `--run` y revisar el giro a la izquierda y la espera sin giro, cada uno con A y su control sin pulsación. Se presupuestan 231 fotogramas por plan. No se ejecutaron esos controles.

La fase 2 sigue abierta. Revisar a continuación las otras ocho vistas de mapa sin ubicación conocida y comprobar si contienen el mismo motivo fijo, árboles o posibles carteles. Quedan pendientes los controles de la tienda, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Motivos fijos en los mapas sin ubicación conocida

El recuento anterior omitía una vista. De los 14 mapas sin ubicación, se habían examinado cinco. Se revisaron los nueve restantes con 32 patrones de luminancia de otros fotogramas. La función `terrain_pattern_candidates` de `scripts/label_vision.py` conserva todas las coincidencias por bloque de 16 × 16 y distingue los bloques sin coincidencia de los que no alcanzan el mínimo de píxeles expuestos. Se compararon 776 bloques completos y 32 parciales con al menos 64 píxeles visibles. Dos quedaron totalmente tapados.

La búsqueda adicional en todas las posiciones con al menos 32 píxeles expuestos encontró el patrón completo del posible cartel en siete vistas. No encontró el motivo fijo de la ruta ni el árbol de referencia. Los siete mapas siguen pendientes de comprobar la interacción con A frente a una espera. No se asignaron ubicaciones por parecido visual.

Se añadieron dos negativos visuales de elementos interactivos. En esas vistas se alternaron dos filas de terreno repetido. Los 64 píxeles bajo el personaje admitían tres texturas. De ocho desplazamientos compatibles entre las dos vistas, tres permitían ver entero el bloque en la otra imagen y los tres coincidieron en la textura para cada sentido de comparación. Se conservó la ambigüedad del desplazamiento.

Desde la raíz, el script privado `vision/unlocated-review-5lyx7j37/repeat.py` reproduce la revisión y ejecuta `--coverage-only` con `vision/route-terrain-74azl_zc` y la nueva copia de la configuración. Los informes `phase2-tgt99jnk` y `phase2-kl6axl7l` coincidieron byte a byte. Sólo cambiaron dos anotaciones. Trece categorías tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos suma 62 negativos y ningún positivo. Quedan 79 mapas, 16 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (257 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 16 mapas y los tres diálogos de Bosque Verde, contrastando los patrones visibles antes y después de abrir la ventana. Quedan pendientes los controles con A, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Terreno visible tras dos recogidas en Bosque Verde

Se revisaron 16 mapas y tres diálogos de desarrollo. En cada comparación entre el mapa previo y el diálogo coincidió la luminancia de los 14.848 píxeles de fondo comunes. Al desaparecer el objeto quedaron expuestos los 256 píxeles de su caja. Dos diálogos corresponden a la misma recogida. En la otra, la comparación con el mapa posterior al cierre de la ventana mostró un desplazamiento de 64 píxeles y 12.352 píxeles comunes sin diferencias. Se usaron las imágenes privadas existentes. La huella del mapa previo a la primera recogida coincide con la del plan, aunque esa vista no estaba entre las reconstrucciones auxiliares disponibles.

La función `terrain_pattern_candidates` de `scripts/label_vision.py` admite vistas alineadas con oclusiones propias. El mínimo de visibilidad se exige en la imagen principal y las discrepancias descartan las coincidencias del bloque. Frente a 35 patrones de otras imágenes se compararon 1.560 bloques completos y 56 parciales. Se excluyeron los 94 completamente ocultos. Al añadir las vistas alineadas quedaron ocho bloques ambiguos de los 25 iniciales. Todas las alternativas restantes eran texturas anotadas como camino.

Se añadieron 12 negativos visuales de elementos interactivos fijos, nueve de mapa y tres de diálogo. Los otros siete mapas muestran el patrón del posible cartel y siguen pendientes del contraste entre A y una espera sin pulsación. No se atribuyó la interacción con un cartel a partir de la recogida de un objeto.

Desde la raíz, el script privado `vision/forest-windows-m17xv5gx/repeat.py` reproduce la revisión y ejecuta `--coverage-only` con `vision/route-terrain-74azl_zc` y la nueva copia de la configuración. Los informes `phase2-526xev05` y `phase2-azntd49d` coincidieron byte a byte. Sólo cambiaron las 12 anotaciones indicadas. Trece categorías tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos suma 74 negativos y ningún positivo. Quedan 70 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (259 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar a continuación los 12 mapas y 13 diálogos del laboratorio, contrastando los elementos fijos con las vistas despejadas y separando las conversaciones con NPC. Quedan pendientes los controles con A, la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Cambios de fondo durante la conversación del laboratorio

Se contrastaron los 12 mapas y 13 diálogos del laboratorio. En los 13 diálogos la pose del personaje coincide con la vista previa a pulsar A hacia arriba y hay un NPC justo delante. Entre las muestras de los pasos 284 y 287 cambian dos bloques de la mesa situados a la izquierda. No hay reconstrucciones auxiliares disponibles de los pasos 285 y 286 para precisar el instante. La posición del NPC y el cambio en la mesa no permiten atribuir el diálogo a una interacción directa con la mesa.

La función `stable_terrain_changes` de `scripts/label_vision.py` compara dos grupos de vistas alineadas. Excluye las oclusiones anotadas y los píxeles que varían dentro de cada grupo. Cada imagen distinta aporta como máximo un voto de visibilidad por píxel. Con 19 vistas del primer patrón y seis del segundo, 191 de los 14.336 píxeles comparables cambiaron, 96 en un bloque y 95 en el otro. Se obtuvo la misma máscara al exigir tres vistas por grupo en lugar de dos, al usar sólo los ocho diálogos iniciales y los cinco finales y al comparar los dos mapas despejados correspondientes. Dos comparaciones internas entre subconjuntos de diálogos de un mismo patrón dieron cero cambios en 14.336 píxeles cada una.

Desde la raíz, el script privado `vision/lab-table-_8ow69po/repeat.py` reproduce la revisión, comprueba el checkpoint inicial y prepara cuatro planes con control sin pulsación. El intento con `--run` devolvió `PermissionError` al leer la ROM privada y falló la solicitud de acceso adicional. No se ejecutaron los planes frente al NPC, el suelo y los dos lados de la mesa. Quedan por comprobar el desplazamiento y la pose alcanzados en cada rama antes de interpretar una respuesta. No se añadieron positivos ni negativos de elementos interactivos.

Las ejecuciones de `--coverage-only` con `vision/route-terrain-74azl_zc` y la configuración de `vision/forest-windows-m17xv5gx` generaron los informes idénticos `phase2-n3795ah5` y `phase2-3b8_t968`. Trece categorías tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos suma 74 negativos y ningún positivo. Quedan 70 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (261 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar los 34 mapas de Ciudad Verde para distinguir elementos fijos de fachadas, puertas y ventanas mediante vistas desplazadas. Cuando se pueda leer la copia de laboratorio, ejecutar los cuatro controles con `--run`. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, la congelación, el aislamiento humano y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Rótulos, ventanas y motivos aislados de Ciudad Verde

Se revisaron los 34 mapas de desarrollo con referencias de otros fotogramas. Las 31 cajas de puerta coincidieron con el patrón de entrada, incluidas dos parcialmente tapadas. Se distinguieron diez apariciones de una ventana cuya mitad superior coincide con las ventanas de otra fachada. Dos variantes de rótulo comparten la mitad inferior y aparecen 22 y tres veces. En cuatro vistas con el rótulo en el borde izquierdo, el desplazamiento del fondo permitió comprobar la puerta contigua en otra imagen. El motivo aislado de la ruta apareció en 16 mapas, siempre a más de dos casillas de las puertas visibles en al menos un eje. Las apariciones de rótulos y del motivo aislado se solapan en algunos mapas.

Las funciones `terrain_block_visibility` y `terrain_pattern_candidates` de `scripts/label_vision.py` admiten una cuadrícula desplazada. Se compararon 2.954 bloques completos y 116 parciales. Los 20 fragmentos de borde de la salida con desfase vertical se contrastaron con bloques completos desplazados. De las 3.070 regiones, 3.044 admitieron un único patrón y 24 admitieron varios. Las dos sin coincidencia corresponden al óvalo bajo el personaje. Al desplazar el fondo 20 píxeles, los 67 cambios entre 19.440 píxeles comunes quedaron dentro de esa zona.

Se añadieron cuatro negativos visuales de elementos interactivos. En cada mapa se contrastaron las 90 casillas con otra vista desplazada y se comprobaron entre 10.560 y 19.712 píxeles comunes sin diferencias de luminancia. Los otros 30 mapas quedan pendientes. La apariencia de los rótulos y del motivo aislado no demuestra que respondan a A. No se ejecutaron nuevos controles con la ROM.

Desde la raíz, el script privado `vision/city-facades-pcpcqha9/repeat.py` reproduce la revisión y ejecuta `--coverage-only` con `vision/route-terrain-74azl_zc` y la nueva copia de la configuración. Los informes `phase2-jmjc5ypu` y `phase2-11drijwt` coincidieron byte a byte. Sólo cambiaron las cuatro anotaciones. Trece categorías tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos suma 78 negativos y ningún positivo. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (263 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Localizar en los recorridos las aproximaciones a los dos rótulos y al motivo aislado de Ciudad Verde. Preparar controles con A y esperas desde el mismo estado, con una ventana de fachada como comparación. Siguen pendientes los controles anteriores, la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Comprobación visual antes de pulsar A en Ciudad Verde

Se localizaron cuatro puntos de partida entre los 34 mapas revisados. Las imágenes coinciden con las de los recorridos y las referencias de los puntos de control. Se prepararon aproximaciones a los dos rótulos y al motivo aislado, con una ventana de fachada como comparación. Las casillas de paso figuran como camino en las vistas de partida. Quedan por comprobar el desplazamiento real y el giro final.

Los pasos con `control_a` admiten `regiones_antes`. Tanto al capturar como al reproducir, una discrepancia de píxeles detiene el paso antes de la espera y de la pulsación. Los cuatro planes comprueban 16 × 12 píxeles del objetivo y 10 × 12 del personaje mirando hacia arriba. Los cuatro objetivos tienen huellas distintas. La referencia de orientación coincidió en 13 vistas y se distinguió de dos vistas laterales. Una prueba con cartucho sintético comprueba que una segunda región incorrecta impide pulsar A incluso si la primera coincide.

Desde la raíz del proyecto, el script privado `vision/city-controls-8u_bsm0v/repeat.py` reproduce la preparación y el recuento. Con `--run` prevé comparar 103 fotogramas con A frente a 103 sin entrada desde el mismo estado, con 24 muestras intermedias por recorrido. La lectura de la ROM devolvió `PermissionError` y la solicitud de aprobación del reintento con acceso adicional falló. No se ejecutó ninguno de los cuatro controles privados ni se cambiaron anotaciones.

Los informes de `--coverage-only` de `phase2-8w_n7l35` y `phase2-dvmca_v9` coinciden byte a byte con `phase2-11drijwt`. Trece de las 14 entidades tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos sigue con 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Faltan ubicaciones en 42 imágenes y glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (265 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Extender las comprobaciones de objetivo y orientación a los controles de la tienda y del laboratorio. Cuando se pueda leer la ROM, ejecutar los cuatro planes de Ciudad Verde con `--run` y revisar las comparaciones antes de anotar positivos. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Referencias visuales de la tienda y del laboratorio

Se prepararon cinco planes privados con seis controles de A. La función `control_reference` de `scripts/record_vision.py` calcula la huella RGB del recorte de origen y desplaza la caja de comprobación según el movimiento previsto del fondo. Rechaza los recortes de origen o destino fuera de pantalla. La referencia de orientación del personaje permanece centrada.

En la tienda se contrastaron los pasos 486 a 491. El mostrador, el dependiente y el personaje coinciden en los pasos 487 a 491. Las 48 filas inferiores distinguen la vista previa a la primera pulsación de la vista previa a la segunda y del menú posterior. Una prueba sintética con dos controles consecutivos comprueba que tanto la captura como la reproducción se detienen si se reutiliza la referencia inicial del diálogo para el segundo paso.

En el laboratorio se prepararon controles frente al NPC, el suelo y los dos lados de la mesa. Las cuatro regiones de objetivo de 16 × 16 tienen huellas distintas. Cada una y sus 12 filas superiores de contexto coincidieron en ocho vistas desplazadas al compensar el movimiento del fondo. En las 16 vistas alineadas se conserva la pose y se mantienen las cuatro regiones de objetivo. En las seis vistas del segundo patrón cambian las referencias de contexto de ambos lados de la mesa. Los planes exigen la apariencia inicial. Las vistas disponibles no acreditan que las aproximaciones previstas alcancen el destino.

Desde la raíz del proyecto, dos ejecuciones de `vision/indoor-controls-q0p_pefo/repeat.py` reprodujeron la preparación con un presupuesto de 1.599 fotogramas, incluidas las esperas sin entrada. Los informes de `--coverage-only` de `phase2-j2qps3rg` y `phase2-9a1pzp0z` coinciden byte a byte con `phase2-20o9ikfg` y `phase2-dvmca_v9`. El intento de ejecutar `vision/city-controls-8u_bsm0v/repeat.py --run` dio `PermissionError` al leer la ROM y falló la solicitud de aprobación del reintento con acceso adicional. No se ejecutaron los cuatro controles de Ciudad Verde ni los seis de interiores. No se cambiaron anotaciones.

Trece de las 14 entidades tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos sigue con 78 negativos y ningún positivo. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (267 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar las referencias de objetivo y orientación disponibles para los planes del PC, posible cartel, NPC y recogida. Cuando se pueda leer la ROM, ejecutar los planes de Ciudad Verde e interiores con `--run` y revisar las comparaciones. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Regresión de temporales y referencias previas a tres controles

Con el intérprete indicado y sin redirigir las variables de temporales, `python -m pytest -q` dio 208 pruebas superadas y 59 errores de preparación. El primer fallo, reproducido con `-x --tb=short`, fue un `PermissionError` de Windows al enumerar la carpeta compartida de pytest del usuario. La ejecución anterior había usado una carpeta temporal privada. No se dispone de la traza del supervisor para confirmar que su fallo tuviera la misma causa.

En Windows, `tests/conftest.py` asigna a cada sesión una carpeta temporal exclusiva y registra su limpieza al terminar. Respeta las rutas explícitas de pytest. Se repitió el comando habitual sin redirigir los temporales y pasaron las 267 pruebas con un aviso de SDL2. También pasaron `python -m pip check` y `python scripts/check_git.py`. Desde la raíz, el script privado `vision/approach-controls-fv4w30aa/check_tmp.py` ejecuta la regresión de los diálogos consecutivos en dos procesos simultáneos. Comprobó que usaron raíces distintas, que ambas se retiraron y que otras dos ejecuciones respetaron `--basetemp` y `PYTEST_DEBUG_TEMPROOT`.

Se prepararon tres controles con A y una aproximación al PC sin pulsar A, en copias separadas de los planes anteriores. El patrón del posible cartel de Pueblo Paleta coincidió en RGB en cinco vistas. La última muestra el objetivo debajo del personaje, que todavía mira a la derecha. Un recorte de 10 × 6 píxeles de la cabeza permitió contrastar la orientación hacia abajo en las vistas de Paleta y de recogida, donde difiere la parte inferior del personaje. En la recogida, el objeto coincidió antes y después del giro y desapareció en la vista posterior a A. Frente al NPC del mostrador, la región inferior distingue la vista previa de la del diálogo posterior aunque coincidan personaje, NPC y mostrador. Estas comparaciones de desarrollo no establecen la causa de los cambios.

Dos ejecuciones de `vision/approach-controls-fv4w30aa/repeat.py` desde la raíz reprodujeron la preparación de 1.168 fotogramas presupuestados y el recuento. Los informes de `--coverage-only` de `phase2-kfuyynwq` y `phase2-v_ycf3f2` son idénticos byte a byte a `phase2-fl1r8wiz` y `phase2-9a1pzp0z`. La ROM y los metadatos de las sesiones de referencia del PC devolvieron `PermissionError`. Fallaron las solicitudes de aprobación para repetir las pruebas fuera del entorno aislado y para consultar los datos privados afectados. No se ejecutaron los planes con la ROM ni se añadieron etiquetas.

Trece de las 14 entidades tienen revisión exhaustiva en las 158 imágenes de prueba. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

La fase 2 sigue abierta. Con lectura de la ROM, ejecutar `vision/approach-controls-fv4w30aa/repeat.py --run`, revisar la vista final de la aproximación al PC antes de preparar su control con A y contrastar las otras tres comparaciones. Siguen pendientes los controles de Ciudad Verde e interiores, la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Revisión exhaustiva y contexto de los controles con A

Se reprodujo un caso en el que el validador aceptaba una categoría con 20 positivos de dos secuencias, un negativo, precisión y sensibilidad del 100 % y una imagen pendiente sin detecciones. Ahora `validate_phase2.py` conserva las métricas parciales y exige revisión exhaustiva de la categoría en toda la partición de prueba para que supere la evaluación. La regresión sintética omite una categoría cada vez y comprueba las 14. El recuento distingue `incomplete_entity_review` de la falta de ejemplos y detalla las imágenes pendientes por escena y ubicación.

El intento de ejecutar `vision/approach-controls-fv4w30aa/repeat.py --run` produjo el informe de cobertura `phase2-4don2dvo` antes de detenerse con `PermissionError` al leer la ROM. El sistema rechazó el reintento con acceso adicional porque falló la solicitud de aprobación. No se ejecutó la aproximación al PC ni se obtuvieron nuevas comparaciones con A.

Se contrastaron las referencias previas a A de 13 controles con las 158 imágenes de prueba de desarrollo mediante `record_vision.control_mismatches`. Las del NPC del laboratorio coincidían con tres mapas y 13 diálogos. Las del suelo coincidían con un mapa en otra posición. En dos copias privadas se añadió como referencia el estado de la mesa y, para el NPC, una franja inferior. En las mismas imágenes, solo la vista inicial prevista coincide con todas las referencias del NPC. La referencia de suelo descarta la posición equivocada y no tiene coincidencias completas. Su proyección se contrastó con tres vistas del fondo. Falta comprobar la posición tras el movimiento real.

Desde la raíz, dos ejecuciones de `vision/control-context-nl3ov2am/repeat.py` reprodujeron el contraste y los informes idénticos de `--coverage-only` de `phase2-acbolnil` y `phase2-14trcqct`. Al retirar los nuevos campos del informe en memoria se recuperó el contenido anterior. No se modificaron las anotaciones. Trece categorías tienen revisión exhaustiva. Elementos interactivos suma 78 negativos y cero positivos. Quedan 80 imágenes, repartidas en 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR con 54 muestras en total. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (269 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar las seis vistas de la escuela para identificar aproximaciones al mobiliario sin interferencia de NPC. Con lectura de ROM, ejecutar `vision/control-context-nl3ov2am/repeat.py --run` para el NPC y el suelo del laboratorio y retomar la aproximación al PC y los demás controles. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Posiciones despejadas junto a los muebles de la escuela

Se revisaron las seis vistas distintas de la escuela, correspondientes a las 18 primeras esperas de una misma secuencia. Se compararon 18 parejas de posición y objetivo en cada vista. Para elegirlas se usaron las casillas anotadas como camino en alguna vista y la posición del personaje, junto a los 12 obstáculos situados bajo la fila superior de pared. No se infirieron pasos por las casillas sin anotación. La función `interaction_occlusion` de `scripts/label_vision.py` mide por separado la cobertura de las cajas de NPC en la posición prevista, el objetivo y la casilla inmediatamente posterior. Los 108 resultados coincidieron con el cálculo independiente de intersecciones.

Doce parejas, con diez objetivos distintos, quedaron despejadas en las seis vistas. En tres parejas faltaba ver la casilla posterior y en otras tres se observó algún solapamiento. En una de estas últimas, la posición y el mueble estaban despejados en dos vistas, pero la caja de un NPC cubría 192 píxeles de la casilla posterior en las seis. Las cajas delimitan las figuras. Estas medidas no demuestran la accesibilidad de los muebles ni una respuesta a A.

Se prepararon cuatro planes privados con un presupuesto total de 1.340 fotogramas, incluidas las esperas sin pulsación. Dos parten de la posición observada y prevén pulsar A tras 36 y 198 fotogramas. La referencia de la cabeza coincide con dos vistas de desarrollo tras un movimiento a la derecha. Al incluir las posiciones de ambos NPC móviles, cada referencia lateral coincidió únicamente con su vista prevista entre las 158 imágenes de prueba. Los otros dos planes proyectan las referencias de los muebles desde abajo. No hay una vista completa de esas posiciones en la prueba de desarrollo.

Desde la raíz, dos ejecuciones de `vision/school-approaches-tyfz158q/repeat.py` reprodujeron la preparación y el recuento. Los informes de `--coverage-only` de `phase2-qyn2q_kt` y `phase2-l00hnkd7` coinciden byte a byte con `phase2-14trcqct`. La lectura de la ROM falló con `PermissionError` al intentar repetir los controles del laboratorio. También se denegó el acceso a la sesión original de la escuela y a los metadatos de su reproducción. El sistema rechazó los reintentos porque fallaron las solicitudes de aprobación. No se pudo identificar el checkpoint inicial de la escuela. No se ejecutaron los planes con la ROM ni se modificaron las anotaciones.

Trece entidades tienen revisión exhaustiva. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR con 54 muestras en total. Hay 42 imágenes sin ubicación y faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (271 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Revisar las aproximaciones al posible cartel en los siete mapas pendientes de Bosque Verde, incluida la casilla posterior. Cuando se pueda leer la ROM e identificar el estado inicial de la escuela, ejecutar el script privado con `--run --checkpoint` y la ruta absoluta de ese estado. Siguen pendientes los demás controles, la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Aproximaciones al posible cartel de Bosque Verde

Se compararon las 21 parejas de los siete mapas pendientes de desarrollo. Los 256 píxeles del motivo coinciden en los siete. Al alinear ese bloque y excluir las figuras y los objetos, nueve parejas compartían fondo sin diferencias de luminancia. Corresponden a dos grupos de cuatro y tres vistas. En las 12 parejas entre grupos cambiaban 161 píxeles de la casilla superior. En las ocho con la casilla derecha visible cambiaban 138 píxeles de esa casilla. La función `compare_target_context` de `scripts/label_vision.py` separa la evidencia del motivo y de cada casilla contigua, incluidos los bordes y las oclusiones.

Se revisaron las cuatro direcciones en cada mapa. En 24 de las 28 combinaciones se veían la posición prevista, el objetivo y la casilla posterior sin solapamiento con las cajas revisadas de NPC u objetos. En dos quedaba fuera de pantalla la posición y en otras dos la casilla posterior. Estas medidas de visibilidad no demuestran que se pueda llegar a la posición ni que el motivo responda a A.

Se prepararon cuatro controles privados, uno lateral y otro desde abajo para cada grupo. El presupuesto total es de 1.148 fotogramas, incluidas las esperas sin pulsación. Entre 494 imágenes distintas de desarrollo y auxiliares, ocho coincidían con la referencia lateral del objetivo y cuatro también con la orientación a la derecha. La referencia de la casilla posterior descartó las cuatro coincidencias en ambos grupos. En la aproximación desde abajo se excluyeron las cuatro filas del objetivo que puede tapar el personaje. Ninguna de las cuatro combinaciones completas de referencias se observó en esas imágenes.

Desde la raíz, el script privado `vision/forest-approaches-rmko6lv3/repeat.py` reproduce la comparación, la preparación y el recuento con `--coverage-only`. Los informes `phase2-4q8y2_d6` y `phase2-i2feyycs` coincidieron byte a byte con `phase2-l00hnkd7`. Con `--run`, la lectura de la ROM privada devolvió `PermissionError` antes de iniciar la emulación. El sistema rechazó el reintento al fallar la solicitud de aprobación. No se ejecutaron los planes ni se modificaron las anotaciones.

El corpus de desarrollo contiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin partición de validación poblada. Hay seis ubicaciones conocidas en prueba y 42 imágenes sin localizar. Trece entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos tiene 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Están representadas las cinco escenas y los 14 campos OCR con 54 muestras en total. Faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % de sensibilidad por escena y superar la mayoría en las cinco. Cada una de las 14 entidades requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (273 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Comparar el entorno de los motivos fijos de los 11 mapas sin localizar con las vistas revisadas para distinguir apariencias repetidas antes de preparar nuevos controles. Al recuperar la lectura de la ROM, ejecutar el script privado con `--run` y revisar las cuatro comparaciones. Quedan pendientes los demás controles, la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Motivos repetidos en los 11 mapas pendientes sin localizar

Se compararon tres vistas del motivo fijo con 15 mapas de Ciudad Verde y siete vistas del posible cartel con siete mapas de Bosque Verde. En 12 de las 94 parejas coincidieron el motivo y todas las casillas contiguas que se pudieron comparar, aunque difería el fondo más alejado. Para el árbol de la undécima vista se examinaron seis coincidencias en cinco imágenes auxiliares. En cinco difería la casilla superior y en la sexta esa casilla quedaba fuera de pantalla. No se asignaron ubicaciones por parecido.

La opción `require_all=True` de `stable_terrain_changes` en `scripts/label_vision.py` exige que cada píxel se vea en todas las imágenes distintas de cada grupo y conserva el mínimo de vistas. En las 12 parejas ambiguas, formadas por cuatro vistas de Bosque Verde y tres sin localizar, se pudieron comparar 1.792 píxeles en todas ellas. Los 504 píxeles distintos se repartían entre tres bloques completos. El más cercano estaba dos casillas a la izquierda y difería en 138 píxeles en las 12 parejas. Se añadió su referencia RGB a copias privadas de los dos controles de Bosque Verde afectados.

Se preparó un quinto control desde una vista lateral. Entre 494 imágenes de desarrollo y auxiliares, cuatro coincidían en el motivo, la orientación y la casilla posterior. Sólo la vista anterior a la apertura del diálogo coincidía también en las 48 filas inferiores. En otro recorrido, entre una vista sin ventana y la siguiente disponible con diálogo, el plan registraba izquierda y arriba, sin A. Faltaba la captura intermedia. Las 199 diferencias de luminancia por encima del diálogo se concentraban junto al NPC. Queda por comprobar qué provocó la apertura. No se añadieron positivos ni negativos.

Desde la raíz, dos ejecuciones del script privado `vision/motif-context-14coobse/repeat.py` reprodujeron la revisión y la preparación de cinco planes con un presupuesto total de 1.354 fotogramas. Los informes de `--coverage-only` de `phase2-z__xevgm` y `phase2-0s2sq9ij` coincidieron byte a byte con `phase2-i2feyycs`. El intento de ejecutar los cuatro controles originales de Bosque Verde con `--run` se detuvo antes de la emulación por `PermissionError` al leer la ROM privada. El sistema rechazó el reintento porque falló la solicitud de aprobación. Los cinco planes preparados siguen pendientes de ejecución.

El recuento de desarrollo mantiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin imágenes de validación. Hay seis ubicaciones conocidas en prueba y 42 imágenes sin localizar. Trece entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR con 54 muestras en total. Faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % de sensibilidad por escena y superar la mayoría en las cinco. Las 14 entidades requieren revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias por entidad, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (274 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Preparar una comparación desde la última vista sin ventana entre la secuencia izquierda y arriba y una espera de igual duración, siguiendo el desplazamiento del NPC sin pulsar A. Al recuperar la lectura de la ROM, ejecutar el nuevo script privado con `--run`. Siguen pendientes los demás controles, la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 20 de diciembre de 2026 · Diálogo tras movimientos sin pulsar A

Se cotejaron dos tramos de los planes privados con las imágenes disponibles. El primero registra izquierda y arriba desde la última vista sin ventana. El segundo registra izquierda y tres pulsaciones de arriba desde otra vista. Las huellas de las dos últimas imágenes de ambos tramos coinciden por parejas. Falta la imagen intermedia del primer tramo. En la imagen final disponible se detectó el mismo marco de diálogo en ambos recorridos. Ninguno de los tramos incluía A. Falta la espera sin entrada desde cada estado inicial para comprobar si el diálogo aparece igualmente.

Entre el inicio y el final del tramo corto cambiaron 199 píxeles RGB por encima de la ventana y 4.769 en las 48 filas inferiores. En una región de 64 × 16 junto al NPC, 618 píxeles coincidieron en cuatro vistas de desarrollo y 406 en tres de ellas. Respecto al color mayoritario de cada píxel, las diferencias se concentraban en las columnas 110–121 en el mapa anterior, 95–106 al inicio del tramo corto y 82–93 al final. La cuarta vista procede del otro recorrido. Es un indicio visual de desplazamiento y no demuestra qué abrió el diálogo.

La función `compare_direction_control` de `scripts/phase2_replay.py` restaura el mismo checkpoint en dos instancias de laboratorio, comprueba la pantalla inicial y contrasta una secuencia direccional con una espera continua. Registra el marco de diálogo y las diferencias RGB por región entre ramas y respecto al inicio. El tramo corto dura 64 fotogramas por rama y compara 48 pares. El largo dura 128 y compara 96 pares. Se observa el final de la pulsación, la liberación y cada fotograma de espera. Pueden escapar cambios durante los ocho primeros fotogramas de cada pulsación.

Desde la raíz, dos ejecuciones del script privado `vision/direction-control-p2hqiyuk/repeat.py` reprodujeron el contraste de imágenes, la preparación de ambos planes y el recuento. Los informes de `--coverage-only` de `phase2-z132_m6m` y `phase2-6fkbnp9e` coincidieron byte a byte con `phase2-0s2sq9ij`. El script con `--run` prevé dos repeticiones de 384 fotogramas cada una entre los dos planes y sus esperas. La lectura de la ROM y la búsqueda de huellas en los manifiestos de sesión devolvieron `PermissionError`. El sistema rechazó ambos reintentos porque fallaron las solicitudes de aprobación. No se ejecutaron las ramas con Pokémon Rojo ni se modificaron las anotaciones.

El corpus de desarrollo mantiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin imágenes de validación. Hay seis ubicaciones conocidas en prueba y 42 imágenes sin localizar. Trece entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos tiene 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú. Están representadas las cinco escenas y los 14 campos OCR con 54 muestras en total. Faltan glifos en los 14 campos de la configuración de recuento. No se midió la inferencia. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % de sensibilidad por escena y superar la mayoría en las cinco. Las 14 entidades requieren revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias por entidad, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (278 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. Las cuatro pruebas nuevas incluyen diálogos transitorios simulados y dos repeticiones con PyBoy y un cartucho sintético animado. La fase 2 sigue abierta. Revisar la lectura del diálogo en las imágenes posteriores disponibles y contrastarla con las conversaciones ya anotadas. Cuando se pueda leer la ROM, ejecutar el script privado con `--run` y comparar el primer marco observado en cada rama. Siguen pendientes los demás controles, la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · Revisión del OCR tras los movimientos direccionales

Se localizaron por huella 14 fotogramas disponibles en los dos tramos del plan, con cinco imágenes distintas. El lector reconoció por coincidencia exacta los 105 caracteres de las cinco vistas tras retirar los espacios de los extremos. Ambos recorridos comparten la misma primera vista parcial. En el segundo se ve cómo la segunda línea pasa de 15 a 16 caracteres. La flecha de avance aparece y desaparece sin cambiar el texto completo. Tras tres pulsaciones de A en cada recorrido vuelve a coincidir la imagen. Ninguna de las seis líneas distintas figura entre las transcripciones disponibles. Sigue pendiente medir su error y determinar qué abrió el diálogo.

La función `review_dialogue_glyphs` de `scripts/calibrate_glyphs.py` localiza los caracteres que carecen de coincidencia exacta y unívoca, incluso si la tolerancia produce una letra válida. Al comparar dos catálogos con el lector estructural en las 158 imágenes de prueba de desarrollo se revisaron 52 cuadros de diálogo, incluidos dos desplazados. El catálogo inicial de 85 glifos leía sin tilde 13 vocales en seis escenas de diálogo, cinco de combate y una de menú. Dos referencias auxiliares reproducen la máscara de la tilde de «é» y «ó» sobre las vocales correspondientes. Con 87 glifos sin colisiones se obtuvieron tres «á» y diez «í» por coincidencia exacta. No cambiaron las demás lecturas localizadas, los valores numéricos ni las detecciones de ese lector.

En las 16 líneas ya transcritas, con nueve textos distintos, 177 caracteres y 23 palabras, ambos catálogos dieron CER y WER del 0 %. Esas referencias no contienen «á» ni «í». Las dos imágenes nuevas de calibración tienen distancias perceptuales mínimas de 35 y 37 bits respecto a las 170 imágenes comparadas. Cinco variantes del catálogo anterior proceden de vistas similares a siete de esas imágenes a distancia máxima de seis bits. Ninguna de las siete pertenece a las cinco vistas del recorrido ni a las doce con cambios. El ensayo es de desarrollo. Las propuestas del lector no se incorporaron a las anotaciones.

Desde la raíz del proyecto, dos ejecuciones del script privado `vision/direction-ocr-cgj333y_/repeat.py` reprodujeron el catálogo y el diagnóstico. Los informes de `--coverage-only` de `phase2-l2ga0wy4` y `phase2-6wx092kh` coincidieron byte a byte con `phase2-6fkbnp9e`. La configuración de recuento sigue separada del catálogo auxiliar. El intento de ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run` se detuvo por `PermissionError` al leer la ROM privada. El sistema rechazó el reintento porque falló la solicitud de aprobación. Ambos controles siguen sin ejecutar.

El corpus de desarrollo mantiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin imágenes de validación. Hay seis ubicaciones conocidas en prueba y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, cinco menús, 53 combates y dos transiciones. Trece de las 14 entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Los 14 campos OCR suman 54 muestras y en todos faltan glifos en la configuración de recuento. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % de sensibilidad por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (280 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Contrastar las lecturas de «á» e «í» con transcripciones independientes de otras secuencias y repetir los dos controles direccionales cuando se pueda leer la ROM. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · Contraste de las tildes con transcripciones independientes del OCR

Se revisaron las formas de los glifos por separado, ordenadas por huella y sin consultar las predicciones. Se asignaron 65 caracteres distintos y se dejó sin resolver un símbolo de una línea auxiliar. Antes de comparar los dos catálogos se guardaron las transcripciones privadas. La función `dialogue_line_patterns` de `scripts/calibrate_glyphs.py` compara los trazos de líneas completas aunque cambien de fila, se desplacen o parpadee la flecha. Conserva los espacios interiores y distingue una tilde de un píxel.

En 11 vistas auxiliares seleccionadas por la presencia de tildes, la distancia perceptual mínima fue de 11 bits respecto a las imágenes de calibración y de diez respecto a 187 vistas anteriores. De las 20 líneas transcritas se descontaron dos ya vistas y una repetida. En las 17 restantes, con 224 caracteres y 37 palabras, el catálogo de 85 glifos acertó siete líneas y el de 87 acertó las 17. El segundo recuperó cinco «á» y cinco «í» y mantuvo 17 «a» y seis «i». Dos vistas se cotejaron con las huellas de planes de botones. No se presupone que todas las imágenes de archivo procedan de sesiones independientes. En tres controles adicionales se pasó de dos a cinco aciertos en seis líneas con el catálogo ampliado. Quedó sin reconocer una «É». En las cinco vistas posteriores a los movimientos ambos catálogos coincidieron con las seis líneas distintas transcritas.

En los 52 cuadros de diálogo del conjunto de desarrollo se transcribieron 97 líneas no vacías. La primera transcripción asignó «ñ» a un mismo patrón que aparece en siete palabras con las demás letras en mayúsculas y cinco con las demás en minúsculas. El lector devuelve «Ñ» en las doce. Conservando la transcripción inicial en `coverage.json` y aplicando el recuento por secuencia del validador quedaron 86 lecturas. El catálogo ampliado pasó de 64 a 77 aciertos. El CER bajó del 2,12 % al 0,87 % y el WER del 12,43 % al 5,08 %, todavía por encima del 5 % en este diagnóstico provisional de diálogo.

Las doce líneas ambiguas se mantienen en `pending.json` para otra revisión. La copia de desarrollo `reviewed.json` conserva las cuatro líneas anteriores y añade 81. Tras descontar repeticiones quedan 77 muestras de diálogo en cinco secuencias y 127 muestras OCR en total, frente a las 54 anteriores. La selección excluye las discrepancias de la eñe y no sirve para estimar la precisión global. Se mantienen los umbrales y las anotaciones originales.

Desde la raíz, dos ejecuciones privadas de `vision/accent-review-ldk_rbft/repeat.py` reprodujeron el contraste y el recuento con `--coverage-only`. Los informes `phase2-rt2ppimc` y `phase2-3o92afnd` coincidieron byte a byte. El intento de ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run` se detuvo por `PermissionError` al leer la ROM privada. El sistema rechazó el reintento porque falló la solicitud de aprobación. Ambos controles direccionales siguen pendientes.

El corpus de desarrollo contiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin validación. Hay seis ubicaciones conocidas en prueba y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, cinco menús, 53 combates y dos transiciones. Trece de las 14 entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos mantiene 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Están representados los 14 campos OCR y en todos faltan glifos en la configuración de recuento. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % de sensibilidad por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (282 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Contrastar las doce eñes con referencias de mayúsculas y minúsculas del teclado y de otras palabras antes de incorporarlas al recuento revisado. Repetir ambos controles cuando se pueda leer la ROM. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · La eñe compartida en los diálogos

Se contrastaron las 26 letras de cada teclado con sus referencias de calibración. Ninguno de los dos teclados mostraba la eñe buscada. En las doce líneas pendientes, la celda de la eñe era idéntica en RGB y coincidía con la referencia «Ñ» de un movimiento. Al retirar las dos filas superiores de la máscara quedaba la «n» del teclado. La máscara completa difería en seis píxeles de la «n» y en 23 de la «N». Por tanto, la forma por sí sola no distingue las dos lecturas.

Se revisaron las otras letras de cada palabra contra las teclas antes de modificar el lector. Siete palabras tenían el resto de las letras en mayúsculas y cinco en minúsculas. Se corrigieron las siete transcripciones provisionales que asignaban «ñ» en un contexto de mayúsculas y se conservaron las otras cinco. Las doce se incorporaron a una copia de desarrollo, sin cambiar los originales. Quedaron 97 líneas en 52 cuadros de diálogo. El recuento por secuencia pasó de 77 a 86 lecturas de diálogo en cinco secuencias y de 127 a 136 muestras OCR en total.

El campo localizado `dialogo` interpreta la eñe compartida como minúscula sólo cuando es interior y única, la rodean letras minúsculas, coinciden exactamente el glifo y el cuerpo de la «n» y no hay una «ñ» propia en el catálogo. Se conserva el texto literal en `VisualState.text`. Un apodo escrito dentro del diálogo con una «Ñ» mayúscula aislada entre minúsculas sigue siendo ambiguo. En las 158 imágenes de prueba sólo cambiaron cinco líneas localizadas. El resto del estado visual se mantuvo.

Con las mismas transcripciones revisadas y el catálogo auxiliar de 87 glifos, el lector estructural pasó de 81 a 86 aciertos en 86 lecturas de diálogo, con 1.038 caracteres y 177 palabras. El CER bajó del 0,48 % al 0 % y el WER del 2,82 % al 0 %. En ocho vistas auxiliares con tres palabras adicionales se pasó de cuatro a ocho eñes correctas, incluidos dos controles de movimiento. Tres de las ocho vistas están a seis bits o menos de imágenes anteriores. Son resultados de desarrollo y no acreditan el rendimiento global en una reserva independiente.

Desde la raíz, dos ejecuciones del script privado `vision/enye-review-knj6nzd0/repeat.py` reprodujeron la revisión y compararon la lectura contextual con la literal registrada antes del cambio. Los informes de `--coverage-only` de `phase2-lfdcylys` y `phase2-oi0mi22m` coincidieron byte a byte. El intento de ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run` se detuvo por `PermissionError` al abrir la ROM privada. El sistema rechazó el reintento porque falló la solicitud de aprobación. Ambos controles direccionales siguen pendientes.

El corpus de desarrollo mantiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin imágenes de validación. Hay seis ubicaciones conocidas en prueba y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, cinco menús, 53 combates y dos transiciones. Trece de las 14 entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Están representados los 14 campos OCR y en todos faltan glifos en la configuración de recuento, separada del catálogo auxiliar. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % global, 90 % de sensibilidad por escena y superar la mayoría en las cinco. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (285 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Buscar una referencia de entrenamiento de «É» distinta del control auxiliar con la omisión y contrastarla con «E» y «é» en otras secuencias. Repetir ambos controles direccionales cuando se pueda leer la ROM. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · La «É» en el OCR y cobertura por carácter

Se amplió el catálogo auxiliar de 87 a 88 glifos sin colisiones. La nueva referencia de «É» procede de otra imagen y otra palabra. Su distancia perceptual al control con el error es de 53 bits y la mínima respecto a 202 vistas anteriores es de siete. La máscara difiere de «E» en 24 píxeles y de «é» en 16. Las dos filas superiores coinciden con la tilde de «Á», «Í» y «Ó». Se excluyeron dos continuaciones de la misma línea de calibración. Se desconoce si las imágenes proceden de sesiones independientes.

El lector estructural pasó de cinco a seis líneas correctas en las seis transcripciones previas de tres controles auxiliares. Se recuperó la «É» y desapareció la única celda sin coincidencia exacta del control afectado. Se comprobó otra palabra en una línea de 16 caracteres reconstruida con las correspondencias manuales anteriores. La línea aparecía en dos recortes y se contó una vez. Sólo cambió la «É». Estos ensayos auxiliares quedan fuera del corpus.

Las 158 imágenes de prueba conservaron el mismo estado visual con ambos catálogos. Coincidieron con la referencia las 86 lecturas de diálogo, nueve de movimientos y cuatro de nombres. El diagnóstico `coverage.ocr.<campo>.glyph_support` desglosa las apariciones, las muestras y las secuencias por carácter. En diálogo hubo 34 «E» en 23 muestras de cuatro secuencias y ocho «é» en ocho muestras de tres secuencias. En nombres hubo ocho «E» en cuatro muestras de dos secuencias. Ninguna de las 136 muestras OCR contiene «É». Falta comprobarla en una secuencia identificada de prueba.

Desde la raíz, dos ejecuciones del script privado `vision/capital-acute-svt1xf4s/repeat.py` reprodujeron el contraste. Los informes de `--coverage-only` de `phase2-bbijyrzu` y `phase2-y0j12_yt` coincidieron byte a byte. Al retirar sólo el nuevo desglose, el contenido coincide con el de `phase2-oi0mi22m`. La ejecución de `vision/direction-control-p2hqiyuk/repeat.py --run` se detuvo por `PermissionError` al leer la ROM. El sistema rechazó el reintento al fallar la solicitud de aprobación. Ambos controles direccionales siguen pendientes.

El conjunto de desarrollo mantiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin validación. En prueba hay seis ubicaciones conocidas y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, cinco menús, 53 combates y dos transiciones. Trece de las 14 entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Los 14 campos OCR tienen muestras y en todos faltan glifos en la configuración de recuento, separada del catálogo auxiliar. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % de exactitud global y 90 % de sensibilidad por escena. Cada una de las cinco escenas debe superar la regla mayoritaria. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (286 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. El siguiente paso es contrastar el símbolo pendiente de la línea auxiliar con referencias de otros campos y transcribir la línea antes de evaluar el OCR. Repetir ambos controles direccionales cuando se recupere la lectura de la ROM. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · Símbolo monetario y lectura del saldo

El símbolo pendiente coincide en RGB con el que sigue al saldo en tres menús revisados y dos fichas del jugador. Las tres cifras y el símbolo de la línea coinciden también con el importe del selector en dos de los menús. Se adoptó «₽» como convención de transcripción. La vista auxiliar lleva una marca de revisión sobre la opción superior. Se comprobó que la marca queda fuera de las líneas de diálogo y se excluyó la vista de la medición de menús.

Se guardó la transcripción antes de evaluar el OCR. Una referencia de la ficha del jugador amplió el catálogo auxiliar de 88 a 89 glifos sin colisiones. El lector recuperó la línea de la tienda y otras dos líneas de combate, con una celda pendiente en cada una. Las cifras de combate se contrastaron con campos numéricos distintos del saldo. Los dos fotogramas de combate están a seis bits de distancia perceptual entre sí. Las tres líneas son controles auxiliares de desarrollo y quedan fuera del corpus.

En una prueba sintética de la ficha del jugador, con la última cifra dañada y sin símbolo, se aceptó 12 en lugar de 123. Si se ha proporcionado la etiqueta «₽», el lector exige una coincidencia exacta y unívoca antes de separar las cifras del símbolo. La regresión incluye un símbolo ambiguo, otro alterado en un píxel, una letra en su lugar y un saldo válido de seis cifras. Los catálogos sin la etiqueta conservan el riesgo de aceptar una cifra dañada como delimitador. Se conservó la lectura del saldo en ambas fichas privadas, una de ellas usada para calibrar.

Desde la raíz, dos ejecuciones de `vision/currency-review-ma0428wc/repeat.py` reprodujeron el contraste. Los informes de `--coverage-only` de `phase2-3ez9ijl2` y `phase2-rhnlwtzx` coincidieron byte a byte con `phase2-y0j12_yt`. Con ambos catálogos, el lector estructural produjo el mismo estado visual en las 158 imágenes de prueba y acertó las 99 referencias de texto y 37 numéricas tras eliminar lecturas repetidas. Ninguna de las 136 muestras incluye «₽». En la configuración de recuento, separada del catálogo auxiliar, los 14 campos OCR tienen muestras y en todos faltan glifos.

De las 175 imágenes de desarrollo, 17 son de entrenamiento y 158 de prueba, sin validación. En prueba hay seis ubicaciones conocidas y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, cinco menús, 53 combates y dos transiciones. Trece de las 14 entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % de exactitud global, 90 % de sensibilidad por escena y superar la regla mayoritaria en las cinco escenas. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (287 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El intento de ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run` se detuvo por `PermissionError` al abrir la ROM. El sistema rechazó el reintento al fallar la solicitud de aprobación. Ambos controles direccionales siguen pendientes.

La fase 2 sigue abierta. En los dos selectores de cantidad revisados, el signo anterior a las cifras difiere en dos píxeles de la «x» del catálogo y sólo se reconoce con tolerancia. Contrastar el signo con otra secuencia y con la «x» del teclado antes de calibrarlo. Repetir los controles direccionales cuando se recupere la lectura de la ROM. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · El signo de cantidad en la tienda y en el PC

Se comparó el signo que precede a las cifras con tres teclas. La celda de «×» coincide en RGB con el signo de las nueve vistas de compra de tres planes, de una lista del PC y de dos selectores de retirada. La máscara difiere en dos píxeles de la «x» y en 22 de la «X». Se añadió al catálogo auxiliar la referencia del teclado. Pasó de 89 a 90 glifos sin colisiones y con un nuevo aviso de proximidad entre «x» y «×».

Con 89 glifos el lector acertaba las doce cantidades porque la tolerancia convertía el signo en «x». Con la referencia nueva, el OCR devolvía «×» por coincidencia exacta y la localización perdía las doce cantidades. Tras corregir las tres posiciones de lectura, ambos catálogos acertaron las doce. Cuando se ha proporcionado «×», se rechazan «x», «X», las coincidencias ambiguas y el signo alterado en un píxel. Los catálogos anteriores conservan el riesgo de confundir el signo con una letra. Las tres regresiones sintéticas fallaron antes de la corrección y pasaron después.

Los tres planes de compra se cotejaron con sus huellas y se contrastaron cinco cantidades distintas mediante cifras revisadas en otros campos. Dos de las nueve imágenes ya pertenecían a la prueba de desarrollo. Las otras siete están a cinco bits o menos de imágenes de prueba. Las tres vistas auxiliares del PC proceden de una hoja de revisión sin secuencia acreditada. En las dos retiradas sólo se puntuó el selector activo aunque seguía visible la cantidad de la lista. Ninguna de estas comprobaciones amplía la reserva ni el recuento de prueba.

Desde la raíz, dos ejecuciones del script privado `vision/quantity-marker-5kad_1vo/repeat.py` reprodujeron el contraste con los resultados previos guardados. Los informes de `--coverage-only` de `phase2-4q4xdb1n` y `phase2-sv7yl4v5` coincidieron byte a byte con `phase2-rhnlwtzx`. Los dos catálogos produjeron el mismo estado visual en las 158 imágenes de prueba. El lector estructural acertó las 99 referencias de texto y 37 numéricas. Tras descartar repeticiones queda una sola muestra de `cantidad`. Los 14 campos OCR tienen muestras y en todos faltan glifos en la configuración de recuento, separada del catálogo auxiliar.

El corpus de desarrollo mantiene 175 imágenes, 17 de entrenamiento y 158 de prueba, sin validación. En prueba hay seis ubicaciones conocidas y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, cinco menús, 53 combates y dos transiciones. Trece entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 78 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % de exactitud global, 90 % de sensibilidad por escena y superar la regla mayoritaria en las cinco escenas. Cada una de las 14 entidades requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (290 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El intento de ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run` se detuvo por `PermissionError` al abrir la ROM. El sistema rechazó el reintento al fallar la solicitud de aprobación. Ambos controles direccionales siguen pendientes.

La fase 2 sigue abierta. Buscar las capturas originales de las tres vistas del PC y cotejar sus huellas con los planes de botones antes de incorporar referencias de cantidad de otra secuencia. Repetir ambos controles direccionales cuando se recupere la lectura de la ROM. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · Correspondencia de las capturas con los planes de cantidad

El plan largo de la habitación comparte los primeros 72 pasos de entrada con el plan corto. Solicita 15 capturas finales y carece de huellas. La hoja de revisión contiene 18 posiciones. Las tres últimas repiten la misma imagen que la decimoquinta. Al asignar provisionalmente las primeras 15 posiciones en orden, la lista y los dos selectores del PC corresponderían a los fotogramas 8266, 8399 y 8532. El cálculo desde el arranque coincide con el realizado desde el checkpoint de la habitación. La posición en la hoja no acredita el origen y se han excluido las tres vistas del recuento.

Se localizaron dos sesiones candidatas por la fecha de creación de los directorios. La lectura de ambos manifiestos y el intento de ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run` devolvieron `PermissionError`. El sistema rechazó los reintentos de lectura de los manifiestos y de la ROM al fallar las solicitudes de aprobación. Siguen pendientes los originales del PC y ambos controles direccionales.

Las funciones `capture_schedule` y `match_plan_captures` de `scripts/phase2_replay.py` cotejan el número de fotograma y la huella RGB de cada captura con el final del paso correspondiente. Distinguen imágenes idénticas obtenidas en momentos distintos. Dos regresiones sintéticas comprueban las esperas, la liberación de botones, las repeticiones, el orden y el rechazo de referencias ausentes o incorrectas.

Se ampliaron las referencias de cantidad con siete vistas de compra de dos recorridos distintos. Las huellas coinciden con los planes y los números de fotograma de los checkpoints asociados coinciden con los tiempos calculados. En una rama se alcanzó el mismo número de fotograma que en una vista previa con una imagen diferente. Se conservaron separadas las dos secuencias nuevas dentro de un mismo grupo de desarrollo. No se reprodujeron los botones. Las siete imágenes están a cinco bits o menos de vistas anteriores de prueba y a 41 bits como mínimo del entrenamiento. No acreditan generalización independiente.

Se compararon las celdas con dos menús ya revisados. Las diferencias se limitan al cursor, las cifras, las esquinas de una ventana y las líneas de texto. Se revisaron las 14 entidades en las siete vistas, con seis cuadros de diálogo y siete negativos de elementos interactivos. Se contrastaron las cifras con las de otros campos y las líneas con los glifos transcritos previamente. Tras descontar repeticiones, `cantidad` pasó de una a cinco muestras en tres secuencias, `dinero` de dos a seis y `dialogo` de 86 a 96. El lector estructural con el catálogo auxiliar acertó las 109 referencias de texto y 45 numéricas. Los 14 campos OCR tienen muestras y en todos faltan glifos en la configuración de recuento, separada del catálogo auxiliar.

Desde la raíz, dos ejecuciones del script privado `vision/quantity-plan-hclw65bv/repeat.py` reprodujeron la copia de desarrollo y generaron los informes de `--coverage-only` de `phase2-0p96wlb1` y `phase2-c3dlb750`, idénticos byte a byte. Hay 182 imágenes, 17 de entrenamiento y 165 de prueba, sin validación. En prueba hay seis ubicaciones conocidas y 42 imágenes sin localizar. Las cinco escenas reúnen 82 mapas, 16 diálogos, 12 menús, 53 combates y dos transiciones. Trece entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 85 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. Siguen en falso `integrity`, `definitive` y `passed`.

Siguen vigentes los mínimos de 500 imágenes y dos ubicaciones de prueba, 95 % de exactitud global, 90 % de sensibilidad por escena y superar la regla mayoritaria en las cinco escenas. Cada una de las 14 entidades requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %.

Pasaron `python -m pip check`, `python -m pytest -q` (292 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar desde la raíz el script privado `vision/quantity-plan-hclw65bv/plans.py --check-session RUTA_ABSOLUTA` con la sesión candidata `session-74nuopfn`. Comprobar las 15 capturas originales antes de añadir las tres vistas del PC. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.

### 21 de diciembre de 2026 · Opciones inactivas al seleccionar una cantidad en el PC

Se intentó cotejar las 15 capturas de la sesión candidata `session-74nuopfn` con `vision/quantity-plan-hclw65bv/plans.py --check-session` y ejecutar `vision/direction-control-p2hqiyuk/repeat.py --run`. La lectura de `session.json` y de la ROM devolvió `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Las tres vistas del PC siguen excluidas del corpus y los dos controles direccionales siguen pendientes.

El diagnóstico privado `vision/pc-selector-s3knfsxj/repeat.py` compara cuatro posiciones de la hoja auxiliar. Usa dos plantillas tomadas de la primera lista y comprueba la igualdad de los píxeles de los rótulos. Con el selector abierto, el lector ofrecía el artículo y la salida en las dos vistas y también el nombre repetido en uno de los diálogos. Las cinco coincidencias inactivas se descartan con y sin OCR. Se conservan las dos opciones de la primera lista y la salida de la última. Las lecturas de texto y cantidad coinciden con las del lector sin plantillas. El ensayo comparte la fuente de las plantillas y carece de confirmación temporal de los originales.

Dos regresiones sintéticas fallaron antes de la corrección. Ahora se filtran las opciones inactivas aunque el diálogo oculte el borde de la lista y se conservan las respuestas de otra ventana. Si se detectan ambos recuadros del PC, el selector tiene prioridad. Si su signo es ilegible, el OCR omite la cantidad de la lista. Esta última combinación se comprobó con datos sintéticos.

Dos ejecuciones del diagnóstico desde la raíz produjeron informes de `--coverage-only` en `phase2-6nann_a1` y `phase2-3mm19aoy` idénticos byte a byte al de `phase2-c3dlb750`. El corpus de desarrollo mantiene 182 imágenes, 17 de entrenamiento y 165 de prueba, sin validación. Ninguna contiene el recuadro del selector del PC detectado en la hoja. En prueba hay 82 mapas, 16 diálogos, 12 menús, 53 combates y dos transiciones, con seis ubicaciones conocidas y 42 imágenes sin localizar. Trece entidades tienen revisión exhaustiva y cubren los mínimos de ejemplos. Elementos interactivos suma 85 negativos y cero positivos. Quedan 66 mapas, 13 diálogos y un menú por revisar. El catálogo auxiliar mantuvo 109 aciertos de texto y 45 numéricos, con cinco cantidades en tres secuencias. En la configuración de recuento faltan glifos para los 14 campos OCR. Siguen en falso `integrity`, `definitive` y `passed`.

Se mantienen los mínimos de 500 imágenes y dos ubicaciones de prueba, exactitud global ≥ 95 %, sensibilidad ≥ 90 % por escena y superar la regla mayoritaria en las cinco escenas. Cada una de las 14 entidades exige revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %. Pasaron `python -m pip check`, `python -m pytest -q` (294 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La fase 2 sigue abierta. Revisar el borde del cuadro de diálogo en las dos vistas de lista del PC. En ambas, la lectura directa de las dos líneas termina en pregunta y el lector de ventanas omite el cuadro. Cuando vuelva a haber acceso, cotejar las 15 capturas originales antes de incorporar las tres vistas y repetir los dos controles direccionales. Siguen pendientes la candidata, la reserva definitiva nueva, la configuración completa, el aislamiento humano, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.


### 21 de diciembre de 2026 · Cuadros de diálogo parcialmente cubiertos por la lista del PC

En dos vistas auxiliares, la última fila de la lista cubre parte del borde superior del diálogo, incluida la esquina derecha. El lector recupera el cuadro cuando coinciden las otras tres esquinas, el tramo superior expuesto, los laterales y el borde inferior. La regla se aplica sin OCR y mantiene la clasificación de menú. Excluye las geometrías de pantalla completa y de selector superpuesto. Una regresión sintética comprueba la recuperación y el rechazo de bordes dañados y del selector de tienda.

Dos ejecuciones del diagnóstico privado `vision/pc-dialogue-8d56h51a/repeat.py` recuperaron los dos cuadros y sus dos líneas. Se conservó la lectura de la cantidad en la lista y en los dos selectores. La lista vacía siguió sin producir cantidades. Las otras 16 posiciones de la hoja y las 182 imágenes de desarrollo conservaron sus cajas de ventana. Entre ellas hay dos controles de tienda que comparten parte del marco. Esta comprobación usa los píxeles de la hoja auxiliar. Sigue pendiente cotejarlos con los originales.

Los informes de `--coverage-only` de `phase2-no7c3xs7` y `phase2-j520kvji` coinciden byte a byte con el informe anterior. Hay 17 imágenes de entrenamiento y 165 de prueba. En prueba hay 82 mapas, 16 diálogos, 12 menús, 53 combates y dos transiciones, con seis ubicaciones conocidas y 42 imágenes sin localizar. Trece de las 14 entidades completan la revisión y alcanzan los mínimos de cobertura. Elementos interactivos tiene 85 negativos, cero positivos y 80 imágenes por revisar. El ensayo auxiliar mantuvo 154 aciertos entre los 14 campos OCR. En la configuración de recuento faltan glifos para los 14 campos.

La fase 2 sigue abierta. Los criterios incluyen al menos 500 imágenes y dos ubicaciones de prueba, exactitud global ≥ 95 %, sensibilidad ≥ 90 % por escena y superar la regla mayoritaria en las cinco escenas. Cada entidad requiere revisión exhaustiva, negativos, 20 positivos en al menos dos secuencias, IoU ≥ 0,50 y precisión y sensibilidad ≥ 90 %. El OCR exige CER ≤ 2 %, WER ≤ 5 % y exactitud numérica ≥ 99 %. La aceptación requiere el corpus definitivo nuevo, la configuración, la congelación, el aislamiento humano y un resultado satisfactorio con `validate_phase2.py --frozen`.

Pasaron `python -m pip check`, `python -m pytest -q` (295 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El cotejo de las 15 capturas y la ejecución de los dos controles direccionales se detuvieron por errores de acceso a la sesión candidata y a la ROM. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso, cotejar las capturas antes de incorporar las tres vistas del PC y repetir ambos controles.


### 21 de diciembre de 2026 · Capturas finales exigidas por el plan de reproducción

Una sesión sintética con un control A válido seguía superando la reproducción al eliminar la captura final del paso posterior. La comprobación de `scripts/phase2_replay.py` coteja ahora el manifiesto con los fotogramas finales de todos los pasos que piden captura. Rechaza antes de abrir la ROM una captura final ausente, adelantada o marcada como contexto. Conserva la lectura de manifiestos antiguos sin la marca y la verificación posterior de los tiempos y las huellas. Se comprobó con un cartucho sintético sensible a A y otro que mantiene la pantalla al pulsarlo.

Pasaron `python -m pip check`, `python -m pytest -q` (295 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El diagnóstico privado del diálogo del PC volvió a recuperar los dos cuadros. El informe `--coverage-only` de `phase2-cy2exsrn` coincidió byte a byte con la referencia de desarrollo. Hay 182 imágenes, 165 de prueba en las cinco escenas, y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan la revisión y alcanzan los mínimos de cobertura. Faltan 80 revisiones y positivos de elementos interactivos. Los criterios de tamaño, separación de la prueba, escenas, entidades, OCR y aislamiento humano siguen recogidos en el apartado anterior.

La fase 2 sigue abierta. El cotejo de las 15 capturas y los dos controles direccionales se detuvieron por errores de acceso a la sesión candidata y a la ROM. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, cotejar el manifiesto y los píxeles de las 15 capturas antes de incorporar las tres vistas del PC, y repetir los dos controles. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `validate_phase2.py --frozen`.


### 21 de diciembre de 2026 · Integridad de los archivos RGB de las capturas finales

La auditoría de reproducción comprueba el archivo RGB de cada entrada marcada como captura final antes de abrir la ROM. Exige el nombre correspondiente al fotograma, un archivo local de 160 × 144 píxeles RGB888 y la huella registrada en el manifiesto. Una captura de seguimiento podía pasar la comprobación previa aunque su archivo RGB hubiese cambiado. Dos variantes de una sesión sintética confirmaron el fallo y verificaron el rechazo de un píxel alterado, un archivo truncado, un archivo ausente y una entrada que apunta al archivo de otro fotograma. Las entradas antiguas sin marca conservan la comprobación de su huella durante la reproducción.

Pasaron `python -m pip check`, `python -m pytest -q` (295 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-eo420lu1` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas, y 154 referencias para 14 campos OCR. En la configuración de recuento faltan glifos para los 14 campos. Trece de las 14 entidades completan la revisión y alcanzan los mínimos de cobertura. Para elementos interactivos quedan 80 imágenes por revisar y faltan ejemplos positivos en dos secuencias. Siguen abiertos los criterios de corpus definitivo, tamaño, métricas y aislamiento humano descritos arriba.

La sesión candidata y la ROM volvieron a devolver errores de acceso. El sistema rechazó el reintento al fallar la solicitud de aprobación. Las tres vistas del PC quedan pendientes del cotejo de las 15 capturas originales. También quedan pendientes los dos controles direccionales y la validación con `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Cotejo documental de una sesión desde el arranque

`scripts/phase2_replay.py` admite `--check-boot-captures` con un plan de referencia privado y la huella de ROM esperada. Coteja la sesión registrada con ese plan, comprueba la sesión de procedencia de las entradas y su orden temporal, y verifica el archivo y la huella de cada captura final contra el manifiesto y la referencia. Devuelve los índices de paso cotejados. La comprobación de archivos RGB se comparte con la auditoría de reproducción. El resultado documenta coincidencias con la referencia suministrada. La reproducción de los botones es una prueba separada.

Una prueba con una sesión grabada mediante PyBoy y un cartucho sintético cotejó dos capturas finales con un fotograma intermedio. Confirmó el rechazo de una huella de ROM distinta, un plan cambiado, una captura final ausente y un manifiesto desordenado. El cotejo se ejecutó con el acceso a la ROM y la creación del emulador deshabilitados en la prueba. Pasaron `python -m pip check`, `python -m pytest -q` (296 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

El informe `--coverage-only` de `phase2-bgwzz2s9` coincidió byte a byte con la referencia de desarrollo. Hay 182 imágenes, 165 de prueba en cinco escenas, y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Los umbrales de tamaño, ubicaciones, escenas, entidades y OCR siguen siendo los registrados en el apartado de los cuadros de diálogo del PC.

El plan auxiliar contiene 15 capturas finales previstas. El nuevo cotejo devolvió `PermissionError` al acceder a la sesión candidata. La ROM también denegó la lectura durante el intento de repetir los controles direccionales. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso, cotejar las 15 capturas originales antes de incorporar las tres vistas del PC y repetir ambos controles. La fase 2 sigue abierta. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.


### 21 de diciembre de 2026 · Origen de las referencias del OCR auxiliar

El diagnóstico privado `vision/ocr-source-review-5eiiev5s/repeat.py` compara las 18 imágenes de origen del catálogo auxiliar con las 165 de prueba. Una coincide exactamente y otras tres distan entre cuatro y seis bits según la firma perceptual del corpus. Los 17 fotogramas de entrenamiento son mapas y ninguna de sus celdas alineadas de 8 × 8 coincide con las máscaras del catálogo auxiliar.

Con el catálogo completo se repitieron los 109 aciertos de texto y los 45 numéricos. Al excluir la imagen exacta aparecieron dos errores de texto. Al excluir también las tres imágenes similares quedaron 22 aciertos numéricos de 45 y un WER del 10,53 %. La pérdida afecta a las referencias de «0», «4», «7», «Í» y «ó». Se localizaron máscaras idénticas para «0», «4», «Í» y «ó» en imágenes a 47, 11, 43 y nueve bits de la prueba, respectivamente. Con estas referencias alternativas, el diagnóstico recupera los 109 textos y 36 de los 45 números. Falta una referencia alternativa del «7». Las etiquetas de las coincidencias se trasladaron por identidad de máscara desde el catálogo auxiliar. Queda por transcribirlas de forma independiente y acreditar la procedencia de las secuencias antes de usarlas para una evaluación definitiva.

Dos ejecuciones reprodujeron el resultado. Sus informes de `--coverage-only` coinciden byte a byte con la referencia de desarrollo. Se mantienen 182 imágenes, cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Trece entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Las 36 lecturas numéricas correctas de 45 equivalen al 80 %, por debajo del umbral del 99 %. Pasaron `python -m pip check`, `python -m pytest -q` (296 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM volvieron a devolver `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Buscar una referencia nueva y transcrita para el «7» fuera de las secuencias de prueba. Cuando se restablezca el acceso, cotejar las 15 capturas originales antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. La fase 2 sigue abierta y quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`.


### 21 de diciembre de 2026 · Referencia archivada del «7»

Se transcribieron visualmente las dos cifras de un campo que muestra 17 en una captura archivada de menú. La máscara del «7» coincide con la variante que faltaba en el catálogo filtrado. La huella RGB coincide con el paso del plan y el número de fotograma del checkpoint coincide con el cálculo desde el estado inicial. La imagen difiere al menos en 29 bits de cada imagen de prueba según la firma perceptual del corpus. El mismo plan produjo cuatro imágenes presentes en una secuencia de prueba con 34 fotogramas, por lo que la captura sirve para el diagnóstico de desarrollo y queda pendiente una referencia de una sesión de calibración separada.

El script privado `vision/ocr-seven-review-vbwjyrba/repeat.py` reprodujo el contraste dos veces. Sobre las 165 imágenes de prueba de desarrollo, incorporar la cifra recuperó nueve lecturas numéricas y elevó el resultado de 36 a 45 aciertos sobre 45. Al retirar las 34 imágenes de la secuencia compartida, el OCR pasó de 33 a 40 aciertos sobre 40, con 84 textos correctos y muestras de los 14 campos. Este ensayo comprueba la aportación del glifo. Quedan por acreditar la procedencia de las otras referencias auxiliares y la separación de todas las secuencias de una evaluación definitiva.

Los dos nuevos informes de `--coverage-only` coinciden byte a byte con la referencia de desarrollo. Se mantienen 182 imágenes, 165 de prueba en cinco escenas y 154 referencias OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Pasaron `python -m pip check`, `python -m pytest -q` (296 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso, cotejar las 15 capturas originales antes de incorporar las tres vistas del PC, repetir los dos controles direccionales y preparar una sesión de calibración OCR separada. La fase 2 sigue abierta. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.


### 21 de diciembre de 2026 · Plan de captura y separación de la calibración OCR

Se preparó `vision/ocr-calibration-run-qi8kmuy1/prepare.py` para volver a capturar el «7» del menú en una sesión privada de calibración. El plan contiene los primeros 32 pasos del recorrido archivado y conserva sus huellas RGB. Registra una sola captura final con un presupuesto de 3296 fotogramas desde el checkpoint de laboratorio. El diagnóstico sin emulación cotejó el tiempo y la huella de esa captura con el archivo archivado. El plan y su informe previo se reprodujeron en dos ejecuciones.

Se compararon 16 imágenes archivadas de la ruta y de su tramo anterior con las 165 de prueba de desarrollo. Hay 37 imágenes iguales o a seis bits o menos, repartidas en cuatro secuencias. Al retirar esas cuatro secuencias completas quedan 37 imágenes de prueba. En ese subconjunto faltan combate, transición y 11 de los 14 campos OCR. La captura prevista se destina a calibración. Para la prueba definitiva harán falta secuencias nuevas separadas de esta ruta y de sus antecedentes. El contraste anterior de 40 aciertos sobre 40 sólo había retirado la secuencia con coincidencias exactas del plan.

El diagnóstico de cobertura reprodujo el informe de desarrollo con 182 imágenes, cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Los umbrales permanecen vigentes. Pasaron `python -m pip check`, `python -m pytest -q` (296 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La grabación de calibración con `--run`, el cotejo de las 15 capturas de la candidata y la repetición de los controles direccionales devolvieron `PermissionError`. El sistema rechazó los reintentos al fallar las solicitudes de aprobación. Al recuperar el acceso de lectura, ejecutar el plan de calibración en la instancia aislada y cotejar las 15 capturas originales antes de incorporar las tres vistas del PC. Quedan pendientes los dos controles direccionales, el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Fotogramas con el mismo tiempo dentro de una secuencia

El lector de corpus rechaza dos imágenes con el mismo número de fotograma dentro de una misma sesión y secuencia declaradas. Antes se podían contar ambas en la cobertura y llegar a la congelación. La evaluación temporal detectaba el conflicto más tarde al ordenar las imágenes. La nueva comprobación señala la línea del manifiesto. Dos ramas con identificadores distintos pueden conservar el mismo número de fotograma, como ocurre al continuar un checkpoint con entradas distintas.

La regresión sintética reprodujo el fallo y comprobó que la validación reconoce la misma sesión y secuencia aunque cambien las mayúsculas o los espacios del manifiesto. Pasaron `python -m pip check`, `python -m pytest -q` (297 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

El diagnóstico privado de calibración volvió a producir un informe de cobertura idéntico al de desarrollo. Las 182 imágenes incluyen 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. La exclusión de las cuatro secuencias relacionadas con la calibración vuelve a dejar 37 imágenes, sin combates ni transiciones y con tres campos OCR. Los umbrales de aceptación siguen vigentes.

La grabación de calibración, el cotejo de las 15 capturas de la candidata y la repetición de los controles direccionales se detuvieron por `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Entradas repetidas en el contexto de prueba

El lector de contexto rechaza una segunda entrada para el mismo fotograma dentro de una sesión y secuencia, incluso si ambas copias corresponden a una imagen anotada. Antes se omitían ambas entradas al comprobar que sus píxeles coincidían con la anotación. Ahora el error indica la línea repetida antes de la congelación. Una sola copia idéntica sigue siendo válida y el fotograma anotado se procesa una vez.

La prueba sintética reprodujo el fallo con dos archivos RGB idénticos bajo nombres distintos. Pasaron `python -m pip check`, `python -m pytest -q` (298 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

El informe `--coverage-only` de `phase2-ua_iz9sj` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Al excluir las cuatro secuencias relacionadas con la calibración quedan 37 imágenes, sin combates ni transiciones y con tres campos OCR. Siguen vigentes los umbrales de tamaño, separación de la prueba, escenas, entidades, OCR y aislamiento humano.

La grabación de calibración, el cotejo de las 15 capturas de la candidata y la repetición de los controles direccionales volvieron a detenerse por `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Integridad del contexto antes del recuento

El comando `validate_phase2.py --coverage-only` lee el manifiesto y los archivos RGB de contexto cuando están presentes. Un contexto inválido devuelve código 1 y registra el motivo antes de producir el recuento. Antes, un contexto duplicado podía obtener código 0 en esta modalidad y ser rechazado al congelar el corpus. La prueba sintética reprodujo esa diferencia y confirmó que la comprobación sigue ejecutándose sin inferencia, emulación ni lanzamiento de regresiones desde el validador.

Pasaron `python -m pip check`, `python -m pytest -q` (299 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-9pmtsb7w` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. El contraste con la calibración vuelve a mostrar que, al excluir cuatro secuencias relacionadas, quedan 37 imágenes, sin combates ni transiciones y con tres campos OCR. Los umbrales de aceptación siguen vigentes.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Procedencia de la calibración antes del recuento

El validador comprueba antes del recuento que cada referencia declarada de ventanas, entrada de combate, plantillas, glifos, terreno y fondos de figuras apunte a un fotograma de entrenamiento del mismo corpus. Informa de la sección y la entrada que debe corregirse. Se mantiene la posibilidad de consultar una configuración de desarrollo con referencias aún por recopilar.

Dos casos sintéticos reprodujeron el fallo previo. El recuento daba código 0 cuando un glifo apuntaba a un fotograma de prueba o a uno ausente. Ahora ambos se detienen antes de la inferencia y la congelación. La prueba también cubre una referencia válida de entrenamiento. Pasaron `python -m pip check`, `python -m pytest -q` (301 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

El informe `--coverage-only` de `phase2-k7e8m1dt` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. La configuración de recuento aún carece de glifos de entrenamiento. Los umbrales de aceptación siguen vigentes.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Regiones de calibración antes del recuento

El validador comprueba que las cajas de calibración declaradas sean enteras, tengan área positiva y quepan en su fotograma de entrenamiento. Para un glifo, exige un solo carácter y una caja de 8 × 8. Antes, el recuento podía incluir caracteres de una región inutilizable y la construcción del lector fallaba más tarde. Tres casos sintéticos reprodujeron el fallo con una caja fuera de pantalla, una celda de tamaño incorrecto y una etiqueta de dos caracteres. Pasaron 304 pruebas con un aviso de SDL2, además de `pip check` y `scripts/check_git.py`.

El informe privado `--coverage-only` de `phase2-kyzt9tkb` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. La configuración de recuento todavía carece de glifos de entrenamiento. Los umbrales de aceptación siguen vigentes.

La calibración aislada, el cotejo de las 15 capturas y los controles direccionales se detuvieron por `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración, cotejar las capturas antes de incorporar las tres vistas del PC y repetir ambos controles. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Referencias OCR sin colisión en el recuento

El recuento OCR usa el mismo catálogo de máscaras que el lector. Un carácter queda cubierto si conserva al menos una máscara exacta y sin colisión. Antes bastaba con declarar su etiqueta. La regresión sintética comprueba que una celda en blanco etiquetada como letra y un dígito con una sola máscara ambigua siguen apareciendo como carencias. Comprueba también que otro dígito conserva la cobertura gracias a una segunda máscara inequívoca. Este diagnóstico mide la disponibilidad de referencias exactas. La exactitud se mide durante la evaluación.

Pasaron `python -m pip check`, `python -m pytest -q` (305 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`. El informe privado `--coverage-only` de `phase2-efozff33` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. La configuración de recuento todavía carece de glifos de entrenamiento. Se comprobaron los umbrales vigentes de tamaño, separación, escenas, entidades y OCR.

La calibración aislada, el cotejo de las 15 capturas y los controles direccionales se detuvieron por `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración, cotejar las capturas antes de incorporar las tres vistas del PC y repetir ambos controles. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Índices de referencias OCR que requieren revisión

El recuento incluye `coverage.ocr_calibration` cuando la configuración declara glifos. El informe indica los índices de las entradas cuya lectura exacta difiere de su etiqueta y los caracteres declarados que se quedan sin referencia inequívoca. En la prueba sintética aparecieron tres entradas para revisar, pero sólo dos caracteres carecían de referencia. El tercer carácter conservaba una variante utilizable. El diagnóstico no modifica las etiquetas ni puntúa la exactitud del OCR.

Pasaron `python -m pip check`, `python -m pytest -q` (305 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-borjs1z0` coincide byte a byte con la referencia de desarrollo, cuya configuración todavía carece de glifos de entrenamiento. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Validación de referencias OCR repetidas

El recuento y la evaluación comparten la comprobación de cada referencia OCR antes de deduplicar por secuencia, campo, instancia y valor. Antes, una anotación numérica válida podía ocultar otra con un valor booleano o fuera de su rango si ambas producían la misma clave. Dos casos sintéticos reprodujeron el fallo y confirmaron que la referencia inválida se rechaza en ambos órdenes. Las repeticiones válidas siguen contando una vez.

Pasaron `python -m pip check`, `python -m pytest -q` (307 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-0zz2_gza` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Referencias OCR contradictorias en un fotograma

El recuento y la evaluación rechazan dos valores distintos para el mismo campo OCR en la misma caja de un fotograma, aunque las anotaciones tengan identificadores de instancia distintos. Antes, ambos valores podían incrementar el soporte y producir puntuaciones incompatibles para los mismos píxeles. La regresión sintética comprueba el rechazo, el recuento único de una anotación repetida y la aceptación de valores que cambian entre fotogramas. Las cajas distintas de un mismo campo siguen admitiendo referencias separadas.

Pasaron `python -m pip check`, `python -m pytest -q` (308 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-92y41u8q` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Cajas de referencia de las lecturas OCR

El recuento y la evaluación comprueban las cajas declaradas en cada anotación OCR antes de deduplicar. Rechazan cajas que carecen de cuatro coordenadas enteras, tienen área nula o se salen del fotograma. El error identifica el campo y el número de fotograma. Cuatro casos sintéticos reprodujeron el fallo previo. Para comprobar que dos lecturas válidas siguen contando una vez, se ajustó el tamaño de las imágenes sintéticas de otra prueba a su caja de referencia.

Pasaron `python -m pip check`, `python -m pytest -q` (312 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-sclvhp11` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Identificadores duplicados de una lectura OCR

El recuento y la evaluación rechazan identificadores de instancia distintos para el mismo campo y la misma caja de un fotograma. Antes, cambiar el identificador de una copia de la anotación podía hacer que la misma lectura contara dos veces. Una regresión sintética reprodujo el fallo y confirmó que el error identifica el campo y el fotograma. Se mantienen el recuento único de las copias idénticas y la posibilidad de distinguir lecturas en cajas diferentes.

Pasaron `python -m pip check`, `python -m pytest -q` (313 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-zkf4kbln` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Ubicación de una instancia OCR dentro del fotograma

El recuento y la evaluación rechazan que una misma instancia de un campo OCR tenga dos cajas distintas en un fotograma. Antes, una caja podía quedar descartada por la deduplicación. La regresión reproduce el caso de dos cajas de PP con el mismo identificador y valor. Verifica también que una instancia puede cambiar de posición entre fotogramas sin duplicar la lectura.

Pasaron `python -m pip check`, `python -m pytest -q` (314 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-xoatc6y3` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Localización de fallos numéricos del OCR

El informe de evaluación añade `ocr.numeric_failures`. Cada entrada identifica la sesión, la secuencia, el fotograma, el campo y su caja. Distingue la abstención de la lectura incorrecta y omite ambos valores. La regresión sintética comprueba que una lectura correcta queda fuera de esta lista y que la lista coincide con los totales de errores y abstenciones. El cambio añade un diagnóstico para revisar los fallos sin cambiar la puntuación.

Pasaron `python -m pip check`, `python -m pytest -q` (315 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-x6oheqgf` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Localización de fallos de texto del OCR

El informe de evaluación añade `ocr.text_failures` con la sesión, la secuencia, el fotograma, el campo y la caja. Distingue la ausencia de lectura de una lectura incorrecta. El diagnóstico omite tanto el texto esperado como el leído y usa el mismo formato que los fallos numéricos. La regresión sintética cubre una lectura correcta, una abstención y una lectura incorrecta en texto y números. Confirma que las tasas de error se conservan.

Pasaron `python -m pip check`, `python -m pytest -q` (315 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-x62ivn47` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Asociación de los fallos OCR con su caja

Los diagnósticos numéricos y de texto incluyen el resultado de la asociación con la caja anotada. Distinguen la falta de candidatos para el campo, un solapamiento insuficiente, un empate y una caja asociada. Así se puede separar un problema de localización de una caja asociada cuya lectura quedó vacía o fue incorrecta. Las pruebas sintéticas cubren los cuatro resultados. Se mantiene el umbral IoU de 0,50 utilizado para asociar lecturas y la puntuación OCR.

Pasaron `python -m pip check`, `python -m pytest -q` (316 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El informe privado `--coverage-only` de `phase2-gpce3bcf` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Una sola anotación por lectura OCR

La evaluación asocia cada lectura OCR con una sola anotación del fotograma. Si dos anotaciones eligen la misma lectura, se asigna a la de mayor solapamiento cuando hay una ganadora única. Las demás quedan como abstenciones con el motivo `contested_reading`. Un empate deja ambas sin asignar. Se mantiene el mínimo IoU de 0,50. La prueba sintética reprodujo un doble acierto indebido y comprobó el resultado con ambos órdenes de anotación y con un empate.

Pasaron `python -m pip check`, `python -m pytest -q` (317 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. En el diagnóstico con el lector auxiliar, ninguna de las 154 lecturas de referencia cambió al aplicar la nueva asociación. El informe privado `--coverage-only` de `phase2-380dd77j` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. El sistema rechazó el reintento al fallar la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Asociación de anotaciones OCR repetidas

La evaluación asocia las lecturas con todas las cajas anotadas del fotograma antes de excluir del recuento las referencias ya puntuadas en la secuencia. Así, una lectura que corresponde a una caja repetida no puede puntuar indebidamente para otra caja. Las copias idénticas dentro del mismo fotograma siguen formando una sola referencia. En la regresión sintética, la exactitud numérica pasa del 100 % indebido al 50 % esperado con ambos órdenes de anotación y con una copia idéntica adicional.

Pasaron `python -m pip check`, `python -m pytest -q` (318 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. En el diagnóstico con el lector auxiliar, ninguna de las 154 asociaciones cambió. El informe privado `--coverage-only` de `phase2-ttepo6zf` coincide byte a byte con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Cuadros obligatorios en las referencias OCR

El recuento aceptaba anotaciones de texto y números sin caja, aunque la evaluación necesita sus coordenadas para asociar la lectura. Ambos usan ahora la misma comprobación y rechazan esas referencias con un error que identifica el campo y el fotograma. Las dos regresiones sintéticas reprodujeron la aceptación indebida y verificaron el rechazo tras el cambio.

Pasaron `python -m pip check`, `python -m pytest -q` (320 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-z25c5vg1` coincide con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM volvieron a devolver `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Validación de intervalos numéricos del OCR

El recuento y la evaluación exigen que cada referencia numérica declare dos límites enteros en orden ascendente o iguales. Los cinco casos de regresión cubren un límite booleano, uno decimal, uno de texto, un intervalo invertido y un límite ausente. El error identifica el campo y el fotograma. La comprobación de que el valor anotado pertenece al intervalo se mantiene.

Pasaron `python -m pip check`, `python -m pytest -q` (325 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-vaz_55a9` coincide con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Rechazo temprano de una congelación fallida

El validador devuelve un informe privado con el error y código 1 si falla la creación de la congelación o si no se puede verificar la huella solicitada. En esos casos se detiene antes de abrir la ROM para comprobar el aislamiento humano y antes de lanzar las regresiones. Las pruebas sintéticas reprodujeron el arranque indebido de esas comprobaciones con un historial sin declarar y con una huella ausente.

Pasaron `python -m pip check`, `python -m pytest -q` (327 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-zcl1qtpl` coincide con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Permisos del manifiesto de contexto

En Python 3.14, la comprobación de existencia ocultaba un error de permisos y el recuento terminaba correctamente como si el corpus careciera de contexto. El lector devuelve un contexto vacío cuando falta el manifiesto y propaga los errores de acceso. Una regresión sintética reprodujo el código 0 indebido y verificó que ahora se registra el error y se devuelve código 1 antes de abrir la ROM.

Pasaron `python -m pip check`, `python -m pytest -q` (328 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-kr1ax8sv` coincide con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Permisos de los manifiestos de congelación

La congelación distingue un manifiesto opcional ausente de un fallo de acceso. La carga de las reproducciones y el cálculo de las huellas de contexto y reproducción propagan los errores de permisos. Tres casos sintéticos reprodujeron la omisión de esos errores y comprobaron que ahora se interrumpe la operación.

Pasaron `python -m pip check`, `python -m pytest -q` (331 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-55chr7wb` coincide con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Referencias de secuencia en el manifiesto de reproducción

La congelación comprueba que el manifiesto de reproducción sea una lista y que cada entrada identifique una sesión y una secuencia presentes en el corpus. Las secuencias sin muestras podían quedar sin comprobar. El error identifica ahora la entrada afectada. Cuatro casos sintéticos cubren una raíz con formato incorrecto, identificadores ausentes o mal tipados y una secuencia sin muestras.

Pasaron `python -m pip check`, `python -m pytest -q` (335 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-n_6uxesp` coincide con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Déficit de imágenes y ubicaciones en el recuento

El informe de cobertura indica cuántas imágenes faltan para alcanzar el mínimo de 500 y cuántas ubicaciones conocidas faltan en la partición de prueba para alcanzar dos. Reutiliza los umbrales de aceptación. La regresión comprueba que las imágenes de entrenamiento cuentan para el tamaño total y que ni sus ubicaciones ni las de prueba sin identificar cuentan para el mínimo de ubicaciones.

Pasaron `python -m pip check`, `python -m pytest -q` (335 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento directo `--coverage-only` de `phase2-mfljmt8w` registra un déficit de 318 imágenes y cumple el mínimo de ubicaciones. Los demás campos coinciden con la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. La comparación histórica byte a byte del diagnóstico privado falló por los dos campos añadidos. Ajusté el diagnóstico para comprobar sus valores y comparar el resto del JSON con la referencia. La preparación de la calibración volvió a completarse sin abrir la ROM y generó el recuento privado `phase2-k0ih2s95`.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Aislamiento de VRAM y OAM en modo humano

La comprobación de aislamiento del validador prueba el rechazo de lecturas de RAM, VRAM y OAM y de las operaciones de checkpoint. Con el cartucho sintético y PyBoy, comprobé que el aislamiento pasa con las restricciones activas y falla al simular una lectura permitida en cualquiera de las dos regiones de vídeo. Antes, esas dos simulaciones pasaban inadvertidas.

Pasaron `python -m pip check`, `python -m pytest -q` (338 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-981800bl` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Pantalla y botones en modo humano

La comprobación de aislamiento valida también las operaciones permitidas. Comprueba los fotogramas de 160 × 144 y su numeración tras avanzar un fotograma y pulsar B durante otro en una instancia aislada. Con PyBoy y un cartucho sintético reproduje dos fallos que antes pasaban inadvertidos, una pantalla de tamaño incorrecto y una pulsación que no avanzaba la emulación. La prueba rechaza ambos y conserva los controles de acceso a memoria y checkpoints.

Pasaron `python -m pip check`, `python -m pytest -q` (340 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-rlb0ukk0` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Diagnóstico de fallos del modo humano

El informe privado identifica la operación que causa un fallo de aislamiento. La comprobación distingue los errores de pantalla y botones, un acceso indebido a memoria o a checkpoints y un rechazo que no procede de la comprobación de modo. La prueba de restauración usa un checkpoint vacío construido en memoria y verifica que el modo humano lo rechaza antes de validar su contenido. Con PyBoy y el cartucho sintético comprobé los diagnósticos de pantalla, botón, VRAM, OAM y restauración.

Pasaron `python -m pip check`, `python -m pytest -q` (341 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-mssokuwr` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y ejemplos positivos. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Validación del alcance de revisión de entidades

El recuento y la evaluación rechazan valores mal formados de `exhaustive_entities`. El error identifica el fotograma cuando se recibe un tipo incorrecto o una categoría desconocida. Las cinco regresiones cubren texto, un número, un valor nulo, un objeto y una lista con una categoría inválida.

Pasaron `python -m pip check`, `python -m pytest -q` (346 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-ilb_jtkx` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos quedan 66 fotogramas de mapa, 13 de diálogo y uno de menú por revisar. Hay 85 negativos revisados y faltan 20 positivos repartidos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Claves duplicadas en la configuración visual

El validador rechaza las claves duplicadas de la configuración, incluidas las anotaciones anidadas. Una segunda entrada para el mismo fotograma podía sobrescribir la primera durante la lectura del JSON. El validador también registra un error si el documento no es un objeto. Dos regresiones sintéticas confirman que el recuento devuelve código 1 con el diagnóstico correspondiente antes de evaluar.

Pasaron `python -m pip check`, `python -m pytest -q` (348 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-lgeqlwqb` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Claves duplicadas en los manifiestos visuales

Los manifiestos del corpus y de contexto comparten con la configuración visual la comprobación de claves duplicadas. Antes, un segundo valor de fotograma en la misma línea podía ocultar el primero y alterar la cronología usada en la evaluación. Los dos casos de regresión reproducen esa situación y verifican que el diagnóstico indica el manifiesto, la línea y la clave.

Pasaron `python -m pip check`, `python -m pytest -q` (350 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-ln7uf6_6` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Claves duplicadas en los datos de reproducción

El cotejo desde el arranque y la reproducción desde checkpoint rechazan claves duplicadas en los planes y los índices de capturas. La misma comprobación se aplica al manifiesto de reproducciones y al plan de referencia del comando de cotejo. Los casos sintéticos detectan una huella de ROM duplicada en el plan, un número de fotograma duplicado en el cotejo y una huella de captura duplicada en la reproducción.

Pasaron `python -m pip check`, `python -m pytest -q` (350 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-ytfcfwj2` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Huella del archivo de congelación verificado

La verificación rechaza las claves JSON duplicadas del archivo de congelación y calcula la huella sobre los mismos bytes que cotejó. Antes, una clave posterior podía ocultar la primera y una segunda lectura podía registrar la huella de un archivo distinto si se sustituía durante la comprobación. La prueba sintética cubre una versión duplicada, una sustitución durante la verificación y un cambio de configuración.

Pasaron `python -m pip check`, `python -m pytest -q` (350 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-eiqs7zzo` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Huella de la configuración que carga el validador

El validador crea y verifica la congelación usando los mismos bytes de configuración que ya cargó para el recuento y la evaluación. Una prueba sintética sustituyó el archivo en disco después de cargar una configuración distinta de la congelada. Antes, el validador verificaba el archivo sustituido y llegaba a evaluar la configuración anterior. Ahora devuelve código 1 antes de la evaluación y del aislamiento humano.

Pasaron `python -m pip check`, `python -m pytest -q` (351 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-n2_y1uf7` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Huella del manifiesto del corpus cargado

El validador usa los mismos bytes del manifiesto para cargar las etiquetas y para crear o verificar la congelación. Al cotejar el historial, aplica la misma comprobación a cada corpus declarado. La regresión sintética sustituyó un manifiesto que cambiaba la etiqueta de escena mientras conservaba el archivo RGB. Antes se verificaba el manifiesto sustituido y se llegaba a evaluar la etiqueta que se había cargado. Ahora el validador termina con código 1 antes de evaluar.

Pasaron `python -m pip check`, `python -m pytest -q` (352 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-kdmz30l7` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Huella del contexto temporal cargado

El validador crea y verifica la congelación con el manifiesto que usó para cargar los fotogramas de contexto. Aplica la misma comprobación al historial. Conserva la distinción entre un manifiesto ausente y uno vacío. La regresión cambia el número de un fotograma sin alterar sus píxeles y restituye el manifiesto original después de cargarlo. Antes se aceptaba la congelación y se llegaba a evaluar con un orden temporal distinto. Ahora el validador se detiene antes de evaluar.

Pasaron `python -m pip check`, `python -m pytest -q` (354 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-68wte135` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Huella del manifiesto de reproducciones cargado

La congelación registra la huella de los bytes que se usaron para cargar el manifiesto de reproducciones. La comprobación se aplica tanto al corpus evaluado como al historial declarado. Dos regresiones sintéticas reproducen una sustitución del archivo tras cargarlo. Antes se aceptaba la congelación porque se calculaba la huella de la copia en disco. Ahora se rechaza cuando el manifiesto leído difiere del congelado.

Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-jo765k98` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Comprobación previa de la duración de reproducción

El validador compara la duración declarada con la suma de las pulsaciones, los fotogramas de liberación y las esperas antes de buscar la ROM. La prueba con PyBoy y un cartucho sintético comprueba que un plan correcto se reproduce y que declarar un fotograma de más o de menos se rechaza antes de arrancar la emulación. Antes, los dos casos llegaban a la búsqueda de la ROM.

Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-oc2f16uf` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Comprobación previa de los controles A

Antes de buscar la ROM, el validador coteja el fotograma final de cada control A con su paso y comprueba la duración total declarada de las ramas sin pulsación. La prueba con PyBoy y un cartucho sintético reproduce dos controles válidos y verifica el rechazo temprano de un control ausente y de una duración incorrecta por exceso o por defecto.

Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-l62j73xa` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Duración del cotejo desde el arranque

El cotejo documental desde el arranque comprueba que la duración registrada coincide con los pasos del plan. También rechaza capturas de contexto posteriores al último fotograma del plan. La prueba con PyBoy y un cartucho sintético verifica ambos excesos de duración y el déficit de un fotograma sin abrir la ROM durante el cotejo.

Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-0qewn4m3` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Límites y procedencia de las capturas desde checkpoint

La reproducción desde checkpoint rechaza antes de abrir la ROM las capturas posteriores al último fotograma del plan y las que declaran una huella de checkpoint distinta de la sesión. Las capturas históricas sin ese campo siguen cotejándose por fotograma y huella RGB durante la reproducción. La prueba con PyBoy y un cartucho sintético comprueba una reproducción válida y el rechazo temprano de los dos casos inválidos.

Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`. El recuento privado `--coverage-only` de `phase2-x7vsal78` reproduce la referencia de desarrollo. Reúne 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Evaluación exploratoria del OCR por secuencias

Ejecuté el evaluador de escenas y OCR con el lector auxiliar de desarrollo en los 165 fotogramas etiquetados. Acertó las cinco escenas y las 154 referencias OCR de los 14 campos. Al retirar las cuatro secuencias con coincidencias perceptuales con el archivo de la ruta, quedaron 37 fotogramas. Acertó las 22 referencias restantes, repartidas entre diálogo, dinero y cantidad. Ese subconjunto carece de 11 campos OCR y de las escenas de combate y transición. Las coincidencias se agruparon por sesión y secuencia con el umbral vigente de seis bits. El experimento reutiliza datos de desarrollo y su catálogo auxiliar. El script reproducible y el informe detallado se conservan en el almacenamiento privado de visión con el identificador `ocr-coverage-audit-c451c4d3`.

El recuento privado `phase2-adgym9qu` verificó 182 imágenes de desarrollo y trece de las 14 entidades con revisión exhaustiva y cobertura mínima. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. La reserva definitiva requiere nuevas secuencias de combate y transición y referencias para los 11 campos ausentes, además de satisfacer los demás umbrales vigentes. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas antes de incorporar las tres vistas del PC y repetir los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Prioridad de captura para escenas y campos OCR

Crucé las 11 carencias OCR del subconjunto de desarrollo con los campos que ya se habían anotado por escena. Combate aporta nombre, nivel, PS actuales y máximos, movimiento y PP. Ataque, defensa, especial, velocidad y experiencia sólo aparecen en menús en este conjunto, por lo que la captura nueva debe incluir pantallas de estadísticas. En el historial, una secuencia aporta transición y combate y otra aporta los once campos que faltaban. Esta combinación orienta la captura en ubicaciones nuevas. El diagnóstico privado reproducible `capture-priority-3c14ce4e` conserva la cobertura por escena y secuencia.

El recuento privado `phase2-rbgx2c_w` reprodujo las 182 imágenes de desarrollo, las 165 de prueba en cinco escenas y las 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. Priorizar una transición completa a combate y pantallas de estadísticas en secuencias nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Soporte de las escenas de transición

Comparé el lector estructural y el temporal con límites de separación de 1, 4, 8, 16 y 32 fotogramas. Las seis variantes acertaron los 165 fotogramas de prueba de desarrollo. Las dos transiciones pertenecen a una única secuencia. Una encabeza la secuencia y la otra se separa 32 fotogramas de su predecesora. El conjunto carece de capturas dedicadas a contexto. El resultado mide sólo la secuencia disponible y no acredita que se pueda prescindir de contexto para otras transiciones. El diagnóstico privado reproducible `temporal-capture-audit-85a42a38` conserva las seis matrices de confusión.

El recuento de desarrollo mantiene 182 imágenes en total, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. En ubicaciones nuevas, capturar transiciones de mapa a combate con contexto anterior y posterior y recoger pantallas de estadísticas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Cobertura al retirar secuencias de desarrollo

Recalculé la cobertura de las 14 entidades, las cinco escenas y los 14 campos OCR retirando por turno cada una de las nueve secuencias de prueba. Retirar una secuencia concreta elimina toda la cobertura de transición. Los campos ataque, defensa, especial, experiencia y velocidad también desaparecen al retirar la secuencia que los aporta. Elemento de combate y estado alterado dejan de cumplir los mínimos al retirar cualquiera de dos secuencias. Puerta y objeto pierden su cobertura mínima al retirar una secuencia en cada caso. El diagnóstico privado reproducible `sequence-support-6eaa3416` conserva los nueve recuentos. El ensayo mide la concentración de las anotaciones y conserva los criterios originales.

El conjunto completo mantiene 182 imágenes de desarrollo, 165 de prueba y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. En ubicaciones nuevas, priorizar transiciones completas a combate, estados alterados y pantallas de estadísticas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Motivo de las carencias al retirar secuencias

Desglosé los nueve recuentos de desarrollo para las cuatro entidades que pierden cobertura. En todos los casos, el motivo fue bajar de 20 positivos. Al retirar la secuencia de mayor aporte para cada entidad, los positivos pasan de 23 a 13 en elemento de combate, de 29 a 16 en estado alterado, de 31 a 13 en puerta y de 34 a 17 en objeto. En los nueve recuentos, las cuatro categorías conservan negativos y positivos en al menos dos secuencias. El diagnóstico privado reproducible `entity-support-23d7ecc7` conserva los recuentos por secuencia y mide la concentración en desarrollo con los umbrales vigentes.

El conjunto completo mantiene 182 imágenes de desarrollo, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. En ubicaciones nuevas, capturar transiciones a combate y pantallas de estadísticas. Repartir los positivos de elementos de combate, estados alterados, puertas y objetos entre secuencias nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 21 de diciembre de 2026 · Preparación del contexto para una secuencia nueva

Preparé una utilidad privada que importa capturas intermedias de una sesión a un corpus que ya tiene sus fotogramas de prueba anotados. Coteja la sesión, la secuencia y las huellas RGB, y deja los fotogramas intermedios fuera del manifiesto puntuado. Esta versión importa una secuencia y requiere que el corpus todavía carezca de directorio de contexto. El código se conserva en el almacenamiento privado de visión con el identificador `transition-context-72c5c2f9`.

Con PyBoy y un cartucho sintético grabé una espera con `--context-step 4`, importé tres fotogramas de contexto y comprobé que el lector los intercala cada cuatro fotogramas hasta llegar a la única captura puntuada. Un segundo intento rechazó el directorio de contexto existente. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La referencia de desarrollo mantiene 182 imágenes, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan su revisión y alcanzan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Siguen vigentes todos los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. En una ubicación nueva, grabar una transición completa a combate, anotar sus fotogramas de prueba e incorporar el contexto de la secuencia. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Importación conjunta de contexto

Amplié la utilidad privada para preparar el contexto de varias sesiones en un único corpus ya anotado. Coteja las capturas puntuadas de cada secuencia, verifica las huellas RGB de contexto y comprueba el lote con el lector del validador antes de instalarlo. El importador y su comprobación reproducible se conservan en el almacenamiento privado de visión con el identificador `batch-transition-context-98d826ea`. La utilidad requiere un destino sin contexto previo.

La prueba sintética importó dos secuencias con los mismos números de fotograma. El lector conservó cuatro fotogramas de contexto y dos puntuados, e indicó un reinicio al principio de cada secuencia. Una captura alterada en la segunda sesión detuvo el lote sin crear el directorio de contexto. El segundo intento con el lote ya instalado también se rechazó. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

El recuento privado `phase2-55tkhu54` confirmó 182 imágenes de desarrollo, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan la cobertura mínima. Para elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Siguen vigentes los umbrales de aceptación.

La sesión candidata y la ROM devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. Después, grabar transiciones a combate en ubicaciones nuevas e importar el contexto de las secuencias anotadas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen` con la copia local. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Continuidad temporal de las capturas puntuadas

Preparé una auditoría privada que recorre el mismo orden cronológico que el validador. Distingue el inicio de secuencia, los saltos superiores a 32 fotogramas y las observaciones que tienen un predecesor anotado o de contexto dentro de ese intervalo. La comprobación sintética confirma el reinicio entre secuencias, acepta una separación de 32 fotogramas y registra una de 33 como salto. El diagnóstico sólo comprueba la cadencia y no añade un criterio de aceptación. El código y los resultados se conservan en `continuity-audit-a6999d30` dentro del almacenamiento privado de visión.

En desarrollo, 12 de 165 fotogramas puntuados tienen un predecesor dentro del intervalo vigente. Los otros 153 se reparten entre 144 saltos y nueve inicios de secuencia. Sólo uno de los 53 fotogramas de combate tiene un predecesor dentro del intervalo. No hay fotogramas de contexto incorporados a este corpus. Este recuento permite localizar los cortes y comprobar las secuencias nuevas tras importarlas.

El recuento privado `phase2-n5kjduis` confirmó 182 imágenes de desarrollo, las cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan la cobertura mínima. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La ROM y la sesión candidata devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. Después, grabar transiciones a combate en ubicaciones nuevas, importar el contexto y comprobar la continuidad alrededor de las capturas puntuadas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y la ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cobertura al retirar ubicaciones de desarrollo

Recalculé la cobertura de los 165 fotogramas de prueba al retirar por turno cada una de las seis ubicaciones conocidas. Las cinco escenas conservan ejemplos en todos esos casos. Ocho campos OCR quedan sin muestras al retirar su única ubicación de prueba. Cuatro entidades pierden el mínimo de cobertura en al menos un caso. Los elementos de combate caen por debajo del mínimo al retirar cualquiera de dos ubicaciones. Los otros casos afectan a los estados alterados, las puertas y los objetos.

Al retirar los 42 fotogramas sin ubicación identificada, desaparecen todas las transiciones y pierden el mínimo de cobertura los elementos de combate y los estados alterados. El diagnóstico se reproduce con `audit.py` en el directorio privado `location-support-3bfd650f`. La prueba definitiva necesita transiciones con ubicación documentada y secuencias independientes para repartir el resto de la cobertura.

El recuento privado `phase2-9md_myq3` confirmó 182 imágenes de desarrollo, 165 de prueba en cinco escenas y 154 referencias para 14 campos OCR. Trece de las 14 entidades completan los mínimos de cobertura. Para los elementos interactivos faltan 80 revisiones y 20 positivos repartidos en al menos dos secuencias. Siguen vigentes los umbrales de aceptación. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2) y `python scripts/check_git.py`.

La ROM y la sesión candidata devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. Después, grabar transiciones a combate en ubicaciones nuevas, importar el contexto y comprobar la continuidad. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Escenas sin ubicación identificada

El validador desglosa por escena los fotogramas de prueba sin ubicación identificada y enumera las escenas con ejemplos exclusivamente sin localizar. La prueba sintética distingue una escena ausente, una con ubicaciones mixtas y una con todos sus ejemplos sin localizar. Comprueba también que el diagnóstico sigue apareciendo cuando el conjunto supera el mínimo global de ubicaciones.

El recuento privado `phase2-gju8u7q3` confirmó 42 fotogramas sin localizar, repartidos entre 14 de mapa, 26 de combate y las dos transiciones. El conjunto de desarrollo contiene 182 imágenes y alcanza el mínimo global de ubicaciones, pero le faltan 318 imágenes para alcanzar 500. Los 165 fotogramas de prueba cubren las cinco escenas y aportan 154 referencias para 14 campos OCR. En los 14 campos hay al menos un carácter sin referencia exacta inequívoca. Trece de las 14 entidades completan los mínimos de cobertura. Para elementos interactivos faltan 80 revisiones y 20 positivos en al menos dos secuencias.

Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`. El desglose es informativo y se conservan los criterios de aceptación.

La calibración aislada, el cotejo del PC y los controles direccionales se detuvieron por `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura a la ROM y a la sesión candidata, repetir esas tres comprobaciones. Después, grabar transiciones a combate en ubicaciones nuevas e incorporar y comprobar su contexto. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Comprobación previa de la calibración OCR

La comprobación privada de calibración se detenía al comparar el informe actual con uno archivado antes del desglose por escena de fotogramas sin ubicación. Actualicé el script de contraste para verificar ese desglose y su total por separado. Tras retirar de la comparación esos dos campos nuevos, el resto del informe sigue cotejándose íntegramente con el archivo histórico.

La comprobación previa terminó correctamente y reprodujo el plan existente de 3296 fotogramas con una sola captura final. Volvió a identificar cuatro secuencias que comparten imágenes iguales o visualmente similares con el recorrido archivado. Al retirarlas quedan 37 fotogramas, sin combate ni transición y con tres de los 14 campos OCR. La grabación aislada llegó a la lectura de la ROM y devolvió `PermissionError`. El cotejo del PC y los controles direccionales también devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El recuento privado `phase2-u9jik3we` confirmó 182 imágenes de desarrollo, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar el mínimo de 500. Elementos interactivos sigue siendo la única entidad por debajo del mínimo de cobertura, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Los 14 campos OCR tienen algún carácter sin referencia exacta inequívoca. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Al recuperar el acceso de lectura a la ROM y a la sesión candidata, ejecutar la calibración aislada, cotejar las 15 capturas del PC y repetir los dos controles direccionales. Después, grabar transiciones a combate en ubicaciones nuevas e incorporar y comprobar su contexto. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Prioridad de referencias exactas para OCR

Preparé una auditoría privada que ordena los caracteres pendientes por el número de lecturas que tendrían todos sus caracteres cubiertos al añadir una referencia exacta e inequívoca. Usa las mismas lecturas deduplicadas y el mismo catálogo de entrenamiento que el validador. Una comprobación sintética distingue los caracteres que faltan en varias lecturas de los que bastan por sí solos para completar una lectura. Dos ejecuciones sobre desarrollo produjeron el mismo informe byte a byte. El código y el informe están en el directorio privado `ocr-glyph-priority-5b3e984c`.

Con la configuración auditada, las 154 lecturas de los 14 campos tienen algún carácter sin referencia exacta. A 19 lecturas les falta un solo carácter distinto y a otras 19 les faltan dos. El carácter de mayor prioridad dejaría cubiertas cinco lecturas de las ocho en las que falta. El recuento mide el catálogo de glifos y no mide la precisión del OCR. Usar la lista privada para buscar referencias en secuencias de entrenamiento independientes.

El recuento privado `phase2-tkwsbqqz` confirmó 182 imágenes de desarrollo, 165 de prueba en las cinco escenas y 318 imágenes pendientes para alcanzar 500. Elementos interactivos sigue siendo la única de las 14 entidades por debajo del mínimo de cobertura, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales volvieron a devolver `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura a la ROM y a la sesión candidata, repetir esas comprobaciones y grabar transiciones a combate en ubicaciones nuevas. Incorporar su contexto y comprobar la continuidad. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Fuentes para los cinco glifos prioritarios

Cotejé los cinco caracteres de mayor prioridad con referencias de calibración ya transcritas en el archivo privado. Encontré una máscara exacta e inequívoca para cada carácter, en cuatro fotogramas de origen. La menor distancia entre sus firmas visuales y las de los 165 fotogramas de prueba fue de 7, por encima del umbral de similitud de 6. Dos ejecuciones reprodujeron el mismo informe byte a byte. El informe y el procedimiento se guardaron en el directorio privado `ocr-priority-sources-802ba151`.

Ninguno de los cuatro fotogramas pertenece al entrenamiento del corpus de desarrollo. El cotejo visual sólo comprueba los fotogramas candidatos y queda pendiente verificar la separación de sus secuencias completas. Una de las referencias procede del recorrido archivado que ya comparte cuatro capturas con una secuencia de desarrollo. Las referencias quedan como candidatas de calibración y no se incorporaron a la configuración.

El recuento privado `phase2-e1ggtlnh` confirmó 182 imágenes, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue siendo la única de las 14 entidades por debajo del mínimo, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales volvieron a devolver `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y capturar los glifos prioritarios en secuencias de entrenamiento independientes de las nuevas secuencias de prueba. Grabar transiciones a combate en ubicaciones nuevas e incorporar y comprobar su contexto. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Similitud entre archivos de calibración y prueba

Cotejé los dos conjuntos RGB archivados que contienen referencias para «1», «3» y «6» con los 165 fotogramas de prueba de desarrollo. Entre ambos archivos hay una imagen idéntica en común. Ninguno contiene una copia exacta de una imagen de prueba. Con el umbral vigente de distancia visual de 6, en el primero coinciden 12 de 22 capturas con imágenes de tres secuencias de prueba. En el segundo coinciden 27 de 50 con imágenes de cuatro secuencias. Dos ejecuciones del script privado `ocr-archive-overlap-93cd721a/audit.py` reprodujeron el mismo informe byte a byte.

El cotejo abarca todos los RGB disponibles en esos dos directorios. Falta acreditar la cronología de las sesiones originales. Mantengo los dos conjuntos fuera del entrenamiento frente a esta prueba. Queda por rastrear la procedencia de la referencia del «2». Para el «7» ya consta solapamiento entre el recorrido archivado y la prueba de desarrollo.

El recuento privado `phase2-nr_ca65s` confirmó 182 imágenes de desarrollo, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue siendo la única de las 14 entidades por debajo del mínimo, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir las tres comprobaciones y grabar secuencias independientes para calibración y transiciones a combate con contexto. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Procedencia de la referencia OCR del «2»

Rastreé el fotograma de referencia del «2» hasta la celda 27 del montaje archivado, contando desde cero. El fotograma extraído coincide byte a byte con las copias de los tres catálogos históricos y su recorte reproduce el dígito con tolerancia cero. Su distancia visual mínima a la prueba de desarrollo es 11, frente al umbral de similitud de 6. Al cotejar las 48 celdas del montaje, tres resultaron similares a fotogramas de dos secuencias de prueba. Ninguna fue idéntica. El informe privado de `ocr-two-origin-3b4e692a/audit.py` se reprodujo byte a byte en dos ejecuciones.

El montaje permite identificar el origen de la imagen en los catálogos. La sesión original y la cronología de sus capturas siguen sin acreditarse. La referencia queda fuera de la configuración de entrenamiento para esta prueba.

El recuento privado `phase2-3hmq6c7g` confirmó 182 imágenes de desarrollo, 165 de prueba en las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue por debajo del mínimo de cobertura entre las 14 entidades, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y grabar secuencias independientes para calibración y transiciones a combate con contexto. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Similitud visual entre secuencias de prueba

Comparé los 165 fotogramas de las nueve secuencias de prueba de desarrollo con el umbral vigente de seis bits de distancia visual. El diagnóstico encontró 211 pares similares dentro de una misma secuencia y 171 entre secuencias. Los pares entre secuencias abarcan 48 de los 53 fotogramas de combate, nueve de los 12 menús y dos de los 82 mapas. Todos los pares similares comparten etiqueta de escena. Dos ejecuciones de `test-visual-density-2cd7a103/audit.py` reprodujeron el mismo informe byte a byte.

El recuento describe similitud de fotogramas dentro de la partición de prueba. En las próximas capturas de combate conviene variar las ubicaciones y las pantallas, además de la secuencia de botones. El recuento privado `phase2-n6zijc_i` confirmó 182 imágenes de desarrollo, las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue por debajo del mínimo entre las 14 entidades, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y grabar transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cambios de anotación entre imágenes similares

Crucé las anotaciones de los 171 pares visualmente similares entre secuencias de prueba. Para entidades comparé el número de cajas de las categorías revisadas exhaustivamente en ambos fotogramas. Para OCR comparé el valor esperado cuando coincidían el tipo, el campo y la caja. Entre los 155 pares de combate, 145 cambian al menos un valor OCR y 99 cambian el recuento de alguna entidad. El nivel cambia en 138 pares y el recuento de estados alterados, en 93. En menú cambian las cantidades de los 15 pares comparados. Dos ejecuciones de `test-similar-annotation-5c96d412/audit.py` reprodujeron el mismo informe byte a byte.

El diagnóstico muestra que la similitud de la pantalla completa puede ocultar cambios en las regiones puntuadas. Al revisar las capturas nuevas, comprobar también las anotaciones locales antes de decidir si una imagen aporta un caso distinto. El recuento privado `phase2-lv1pshxy` confirmó 182 imágenes de desarrollo, las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue por debajo del mínimo entre las 14 entidades, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y grabar transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cambios visibles en recortes OCR de combate

Cotejé los recortes de los 155 pares de combate visualmente similares. Para cada par comparé referencias OCR del mismo tipo, campo y caja con distinto valor esperado. Las 245 diferencias anotadas coinciden con cambios en los píxeles RGB y en la máscara de luminancia que usa el OCR. El desglose es 167 de nivel, 73 de diálogo, tres de PS actuales, una de PS máximos y una de PP. Dos ejecuciones de `test-ocr-crop-changes-6c8d20a1/audit.py` reprodujeron el mismo informe byte a byte. El cotejo verifica que los recortes cambian. La lectura correcta de cada valor requiere su propia evaluación OCR.

El recuento privado `phase2-me8ljal_` confirmó 182 imágenes de desarrollo, las cinco escenas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue por debajo del mínimo entre las 14 entidades, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y grabar transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Consistencia de transcripciones en recortes OCR idénticos

Agrupé las 252 apariciones anotadas de los 14 campos OCR por tipo, campo, tamaño del recorte y máscara binaria de luminancia. El cotejo abarca todas las escenas de prueba de desarrollo y dio 116 grupos. En cada grupo todas las apariciones tienen el mismo valor esperado. Dos ejecuciones de `test-ocr-equal-mask-62bf310d/audit.py` reprodujeron el mismo informe byte a byte. El diagnóstico comprueba la consistencia de las transcripciones cuando la máscara coincide exactamente. La exactitud de las transcripciones y del lector sigue pendiente de su evaluación.

El recuento privado `phase2-8pcjt1u_` confirmó 182 imágenes de desarrollo, las cinco escenas y 154 referencias para 14 campos OCR tras deduplicar por secuencia. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue por debajo del mínimo entre las 14 entidades, con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y grabar transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cola de revisión de elementos interactivos

Preparé una cola privada con los 80 fotogramas de prueba pendientes de revisión exhaustiva. Son 66 mapas, 13 diálogos y un menú. La cola empieza por los fotogramas más alejados visualmente de los negativos revisados de su misma escena. Comparé cada pendiente con los 85 negativos de desarrollo que le correspondían por escena. Ninguna comparación quedó dentro del umbral de seis bits. La distancia sirve para ordenar la revisión y cada fotograma sigue pendiente de inspección visual. Dos ejecuciones de `interactive-review-queue-61c8e572/audit.py` reprodujeron el mismo informe byte a byte.

El informe `phase2-1hd8l_0_` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue por debajo del mínimo, con cero positivos y 20 pendientes repartidos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y grabar transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Motivos de cartel en la cola de revisión

Busqué los dos motivos de cartel ya revisados en los 80 fotogramas pendientes de elementos interactivos. Comparé los 256 píxeles de luminancia de cada motivo en todas las posiciones de cada imagen. Encontré una coincidencia por imagen en 33 mapas de cuatro secuencias. El motivo de Pueblo Paleta aparece en 19 mapas y el de Bosque Verde en 14. Cada motivo está representado en tres secuencias. Dos ejecuciones de `interactive-queue-motifs-572dc8e1/audit.py` reprodujeron el mismo informe byte a byte.

El informe localiza las cajas para la revisión visual. Las coincidencias establecen la presencia del motivo y queda pendiente comprobar su respuesta al botón A frente a una espera. El recuento privado `phase2-95uiveac` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

La grabación de calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, repetir esas comprobaciones y ejecutar los controles de los dos motivos antes de anotar positivos. Grabar también transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Correspondencia de los motivos de cartel con los planes

Cotejé los 33 mapas con motivo de cartel contra cinco planes archivados. Encontré pasos con la misma huella RGB para los 14 mapas con el motivo de Bosque Verde y para 10 de los 19 con el de Pueblo Paleta. En 23 mapas, el tiempo relativo del paso es compatible con el mismo fotograma inicial inferido a partir de al menos otra captura del plan. Una coincidencia de Paleta queda aislada y otros nueve mapas de Paleta carecen de coincidencia en esos planes. Dos ejecuciones de `interactive-motif-plan-links-37e4b901/audit.py` reprodujeron el mismo informe byte a byte. El cotejo documental permite localizar las capturas en los planes. La respuesta a A sigue pendiente de reproducción.

El informe `phase2-0w006062` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de ambos carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, ejecutar primero A y la espera desde el mismo estado para cada cartel. Repetir las demás comprobaciones y grabar transiciones a combate con contexto en ubicaciones nuevas. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Validación previa de las regiones de control A

El grabador y el reproductor rechazan las regiones previas a A vacías o fuera de los 160 × 144 píxeles antes de buscar la ROM. Las regresiones con cartucho sintético comprueban que ambos rechazan una caja que cruza el borde incluso si la búsqueda de la ROM está bloqueada. El analizador acepta una caja de un píxel en la esquina inferior derecha. Los cinco planes archivados de ambos carteles pasan la comprobación con sus 14 regiones.

El informe `phase2-w_auxl30` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (356 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Claves duplicadas en los planes de grabación

El grabador rechaza claves JSON duplicadas al leer el plan, antes de buscar la ROM. Una regresión comprueba que una segunda clave `control_a` no puede ocultar la primera. El grabador usa el mismo analizador de claves que el reproductor. Los cinco planes archivados de los carteles se leyeron con el analizador estricto y cada uno conserva su control A.

El informe `phase2-al5f3sm1` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500. Elementos interactivos sigue con 80 revisiones y 20 positivos pendientes en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Comprobación de los tiempos del control A

El reproductor coteja los fotogramas declarados de ambas ramas del control A con los tiempos del plan antes de buscar la ROM. También comprueba los tipos de los indicadores del control. Una regresión con cartucho sintético desplaza un fotograma la muestra de la espera durante la pulsación y verifica que el reproductor la rechaza antes de buscar la ROM. La reproducción sigue contrastando los píxeles de ambas ramas.

El recuento privado `phase2-44irw0vj` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Integridad de los archivos auxiliares del control A

El reproductor comprueba antes de buscar la ROM que las cuatro capturas auxiliares de cada control A tienen el nombre local previsto, el tamaño RGB correcto y la huella declarada en el manifiesto. La regresión con cartucho sintético alteró y truncó cada uno de esos archivos y la captura final. Los diez casos se rechazaron antes de buscar la ROM. La reproducción conserva el cotejo de píxeles de ambas ramas.

El recuento privado `phase2-gdvwvjdi` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Indicadores del control A y capturas archivadas

Antes de buscar la ROM, el reproductor coteja los indicadores de diferencia del control A con las huellas RGB de las dos ramas, durante la pulsación y al terminar la espera. La regresión con cartucho sintético invierte cada indicador por separado y confirma que ambos casos se rechazan antes de buscar la ROM. La reproducción conserva el cotejo con las imágenes generadas por el emulador.

El recuento privado `phase2-aoc09oug` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Regiones de referencia en la captura previa a A

El reproductor coteja las regiones previstas por el plan con los píxeles de la captura archivada anterior a A antes de buscar la ROM. Una regresión con cartucho sintético comprueba que una región válida con una huella incorrecta se rechaza en ese punto. El cotejo de las regiones durante la reproducción se conserva.

El recuento privado `phase2-vso2jzf2` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Captura previa a A y secuencia principal

Cuando el fotograma anterior a A también figura en la secuencia principal, el reproductor exige que ambas capturas tengan la misma huella RGB antes de buscar la ROM. La regresión con cartucho sintético reproduce el caso válido y rechaza una captura auxiliar modificada incluso después de actualizar su huella en el manifiesto.

El recuento privado `phase2-l28tilor` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cadencia de las capturas del control A

El reproductor coteja los números de fotograma del manifiesto con la cadencia del control A antes de buscar la ROM. Para las sesiones antiguas, conserva la inferencia del intervalo a partir de la primera captura del paso. La regresión con cartucho sintético comprueba que las capturas ausentes, adicionales o mal clasificadas se rechazan antes de buscar la ROM.

El recuento privado `phase2-g_l7fnns` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Integridad de las capturas intermedias del control A

El reproductor verifica el nombre, tamaño RGB y huella de cada captura intermedia del control A antes de buscar la ROM. La regresión con cartucho sintético comprueba que una referencia a otro archivo, una imagen alterada y una imagen truncada se rechazan en ese punto. El cotejo de píxeles durante la reproducción se conserva.

El recuento privado `phase2-4u2x2ubp` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Huellas del plan y capturas finales

Antes de buscar la ROM, el reproductor coteja la huella prevista de cada paso con captura con la que figura en el manifiesto. La regresión con cartucho sintético comprueba que una contradicción en el primer paso se rechaza en ese punto. Los pasos sin captura archivada se siguen cotejando durante la reproducción.

El recuento privado `phase2-wkf14c2x` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Capturas de contexto entre las muestras puntuadas

El reproductor rechaza antes de buscar la ROM una muestra puntuada cuya captura está marcada como contexto. Una regresión con cartucho sintético comprueba el rechazo incluso cuando la huella RGB coincide. La primera ejecución detectó que exigir un paso con captura explícita también excluía manifiestos antiguos sin clasificación. Ajusté la comprobación para conservar esos manifiestos y la suite completa pasó.

El recuento privado `phase2-07q00hj_` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Integridad del contexto fuera de los controles A

El reproductor verifica el archivo RGB, su huella y su vínculo con el checkpoint para todas las capturas marcadas como contexto antes de buscar la ROM. La regresión con cartucho sintético comprueba que una captura truncada de un paso sin control A se rechaza en ese punto. Los manifiestos antiguos sin marca de contexto se siguen cotejando durante la reproducción.

El recuento privado `phase2-el6i7xfl` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Capturas anteriores a la espera de un paso

El reproductor coteja los números de fotograma del manifiesto con el plan antes de buscar la ROM. Rechaza una captura registrada durante la pulsación o en el fotograma de liberación, ya que el grabador toma las capturas durante la espera posterior. La regresión con cartucho sintético comprueba ambos límites en un paso sin control A y conserva la reproducción de las capturas válidas de un manifiesto antiguo.

El recuento privado `phase2-6ppok5hc` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A y la espera desde el mismo estado para cada cartel y repetir el resto de comprobaciones. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cronología del contexto en sesiones desde el arranque

El cotejo documental desde el arranque aplica la misma comprobación temporal que la reproducción desde checkpoint. Rechaza capturas durante una pulsación y en el fotograma de liberación. La regresión reproduce primero una sesión válida con cartucho sintético y después comprueba que el cotejo rechaza las dos posiciones inválidas sin acceder a la ROM.

El recuento privado `phase2-cuulphlb` confirmó 182 imágenes de desarrollo, las cinco escenas, las 14 entidades previstas y 154 referencias para 14 campos OCR. Faltan 318 imágenes para alcanzar 500, además de 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Los 14 campos OCR conservan alguna carencia de glifos. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los intentos con datos originales encontraron errores de acceso. La revisión automática rechazó el reintento de lectura para los controles de los carteles porque falló la solicitud de aprobación. Al recuperar el acceso, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración, cotejar las 15 capturas del PC y ejecutar los controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Integridad del contexto desde el arranque

El cotejo documental desde el arranque comprueba que cada captura de contexto tiene el nombre correspondiente a su fotograma, el tamaño RGB de 160 × 144 y la huella registrada. También rechaza las capturas de arranque que declaran un checkpoint. La regresión con una sesión sintética confirmó el rechazo de un nombre incorrecto, un checkpoint ajeno, un truncado y una alteración de un byte sin cambiar el tamaño. El cotejo se realizó sin abrir la ROM.

El recuento privado `phase2-f9xao4k6` confirmó 182 imágenes de desarrollo, 17 de entrenamiento y 165 de prueba. Las cinco escenas están representadas. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Hay 154 referencias para 14 campos OCR y los 14 presentan alguna carencia de glifos. El mínimo de 500 imágenes deja 318 pendientes. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cadencia de las capturas desde el arranque

El grabador registra el intervalo de contexto en las sesiones nuevas. El cotejo desde el arranque calcula los fotogramas esperados a partir de ese intervalo y del plan. La regresión con cartucho sintético comprobó el rechazo de una captura de contexto ausente, otra desplazada un fotograma dentro de la espera y tres intervalos inválidos. También comprobó que una sesión archivada sin ese dato sigue pasando el cotejo documental.

El recuento privado `phase2-8j9z11pc` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Las 154 referencias OCR cubren los 14 campos y todos conservan carencias de glifos. El mínimo de dos ubicaciones de prueba se cumple, aunque las transiciones carecen de ubicación identificada. Se revisó el criterio de escena del 95 % global y 90 % por escena, además de superar la regla mayoritaria. El criterio por entidad exige precisión y exhaustividad del 90 % con IoU de 0,50. El OCR exige un CER máximo del 2 %, un WER máximo del 5 % y una exactitud numérica mínima del 99 %. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Cadencia de las capturas desde checkpoint

La reproducción desde checkpoint comprueba el intervalo de contexto registrado para todo el plan, incluidos los pasos que carecen de control A. La regresión con cartucho sintético reprodujo el plan completo y comprobó que la ausencia o el desplazamiento de una captura de contexto en un paso sin control A se detectan antes de abrir la ROM. Las sesiones antiguas que carecen del intervalo general siguen usando las comprobaciones disponibles en su manifiesto.

El recuento privado `phase2-gbzx8vfg` confirmó 182 imágenes de las 500 requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Hay 154 referencias para 14 campos OCR y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Procedencia de las capturas desde checkpoint

En sesiones cuyo plan registra la cadencia, cada captura debe declarar la huella del checkpoint y si es de contexto. La regresión con cartucho sintético confirmó que quitar cualquiera de esos datos de una captura final provoca el rechazo antes de abrir la ROM. Las sesiones antiguas sin cadencia registrada siguen admitiendo los metadatos de su formato original.

El recuento privado `phase2-4dlh8r6d` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Modo de origen de las capturas

El cotejo desde el arranque verifica el modo humano y la reproducción desde checkpoint verifica el modo de laboratorio. Si la sesión registra la cadencia, también debe declarar el modo. Las regresiones con cartucho sintético comprueban que un modo incoherente o ausente se rechaza sin abrir la ROM, incluso en una reproducción sin control A. Las sesiones antiguas cuyos metadatos carecen de modo y cadencia conservan la compatibilidad con las comprobaciones aplicables.

El recuento privado `phase2-ajl4meul` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Emulador y versión de las sesiones desde checkpoint

El reproductor coteja el emulador y la versión declarados por la sesión con los del checkpoint antes de buscar la ROM. Las sesiones con cadencia registrada deben incluir ambos datos. Las antiguas mantienen la compatibilidad cuando esos campos están ausentes. La regresión con cartucho sintético confirmó el rechazo de los cuatro casos de ausencia o discrepancia de los dos campos.

El recuento privado `phase2-hl6x1e8x` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Identificador de sesión en las capturas desde checkpoint

En las sesiones con cadencia registrada, el reproductor verifica que cada captura identifica el directorio de sesión que la contiene. La regresión con cartucho sintético confirmó que un identificador ajeno o ausente se rechaza antes de abrir la ROM, tanto en las capturas finales como en las de contexto. Una sesión con cadencia registrada puede trasladarse conservando el nombre de su directorio.

El recuento privado `phase2-pgfgcsif` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Estructura JSON del plan y del manifiesto de capturas

El cotejo desde el arranque y la reproducción desde checkpoint comprueban que el plan y cada registro de captura son objetos JSON. Si el manifiesto contiene un valor de otro tipo, el error identifica su línea. La regresión con cartucho sintético confirmó que ambos modos rechazan un plan con una lista y un manifiesto con un valor nulo en la segunda línea sin abrir la ROM.

El recuento privado `phase2-ev1a6lpu` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (357 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles y los direccionales fallaron al abrir la ROM con `PermissionError`. La calibración y el cotejo del PC también devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Validación de los pasos de captura

El grabador y el reproductor comprueban que cada paso sea un objeto JSON y que la marca `captura`, cuando figure, sea booleana. Antes, un valor como `1` podía omitir la captura en silencio. La regresión confirmó que las herramientas identifican el paso inválido antes de buscar la ROM. El cotejo desde el arranque aplica la misma comprobación al plan de referencia.

El recuento privado `phase2-o4ql9pcq` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (359 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Formato de las huellas previstas en el plan

El grabador, el cotejo desde el arranque y la reproducción desde checkpoint validan cada huella SHA-256 prevista antes de abrir la ROM. Una huella indicada debe usar 64 dígitos hexadecimales en minúsculas. Se conserva la posibilidad de omitirla. Las regresiones comprobaron el rechazo de longitudes incorrectas, caracteres ajenos al formato y valores numéricos. El error identifica el paso afectado.

El recuento privado `phase2-yoeexxnn` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas en la prueba de desarrollo. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (361 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales devolvieron `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Regresión de importación concurrente en Windows

El registro de pruebas del supervisor mostró un fallo en `test_concurrent_imports_deduplicate_and_leave_source_untouched`. Una importación recibió `PermissionError` al abrir para verificación la copia que acababa de publicar otra importación. La suite local pasó al repetirla antes del cambio. La verificación de una copia ya publicada vuelve a intentar la lectura de forma acotada en Windows cuando el error puede corresponder a una infracción de uso compartido. Si el acceso sigue fallando, se propaga el error. La publicación y el cotejo del contenido conservan sus comprobaciones.

Las dos nuevas regresiones simulan un fallo transitorio y uno persistente. Pasaron 100 rondas de ocho importaciones concurrentes sobre cartuchos sintéticos, además de `python -m pip check`, `python -m pytest -q` (363 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`. Falta el resultado de la nueva ejecución del supervisor.

El recuento privado `phase2-tyjrxpja` confirmó 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. El nuevo intento de los controles de los carteles devolvió `PermissionError`. La revisión automática rechazó el reintento de lectura porque falló la solicitud de aprobación. Al recuperar el acceso, comparar A con una espera para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`. La fase 2 sigue abierta.


### 22 de diciembre de 2026 · Referencia de ventana en la configuración visual

El supervisor verificó el cambio del importador concurrente. Su suite superó 363 pruebas y el avance quedó registrado en `8f6d9b1`. La fase 2 sigue abierta.

El recuento privado `phase2-0k5g84cf` indicó que la configuración de desarrollo carece de la referencia `window` que necesita el lector para detectar ventanas. El recuento puede ejecutarse con una configuración parcial. Si se intenta evaluar con esa carencia, el lector identifica la referencia de entrenamiento necesaria. Las regresiones cubren la ausencia de la clave y su valor nulo.

El conjunto de desarrollo tiene 182 de las 500 imágenes requeridas y ejemplos de las cinco escenas. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos repartidos en al menos dos secuencias. Las 154 referencias OCR cubren 14 campos y todos presentan carencias de glifos. Se revisaron los umbrales vigentes de escena, entidad y OCR. Pasaron `python -m pip check`, `python -m pytest -q` (365 pruebas y un aviso de SDL2), `python scripts/check_git.py` y `git diff --check`.

Los controles de los carteles, la calibración, el cotejo del PC y los controles direccionales volvieron a devolver `PermissionError`. La revisión automática rechazó el reintento de lectura para los carteles porque falló la solicitud de aprobación. Al recuperar el acceso de lectura, comparar A con una espera desde el mismo estado para cada cartel, repetir la calibración aislada, cotejar las 15 capturas del PC y ejecutar los dos controles direccionales. Incorporar una referencia de ventana de entrenamiento a la configuración del corpus definitivo antes de evaluarlo. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria de `validate_phase2.py --frozen`.


### 22 de diciembre de 2026 · Calibración de ventanas y entrada en combate

En el conjunto de desarrollo, las 17 muestras de entrenamiento son mapas. Al aplicar `assemble.w.locate` a cada una desde el directorio privado de desarrollo, el detector auxiliar devolvió cero ventanas. No se tomó ninguna referencia de prueba. Se necesita una captura de entrenamiento independiente con el marco completo.

El validador instancia `WindowGeometry` y `BattleIntroPattern` para las referencias declaradas antes del recuento y la congelación. Tres regresiones verifican el rechazo de ventanas de 15 × 16 y 16 × 15 y de una silueta uniforme. La utilidad privada de calibración falló inicialmente al comparar el informe con su versión archivada. Ahora exige que `missing_window_reference` sea verdadero en este conjunto antes de comparar el resto. El cotejo pasó en `phase2-_b5lf_9a`. La grabación posterior, los controles de carteles, el cotejo del PC y los controles direccionales siguen sin acceso de lectura.

El recuento `phase2-nmegy0hg` cubre las cinco escenas, con las transiciones sin ubicación conocida. Faltan 318 imágenes para 500. De las 14 entidades, elemento interactivo sigue pendiente de revisión exhaustiva y de 20 positivos en al menos dos secuencias. Los 14 campos OCR presentan carencias de glifos. Se mantienen los umbrales de escena, entidad y OCR. Pasaron 368 pruebas con un aviso de SDL2 y `pip check`.

La fase 2 sigue abierta. Al recuperar el acceso, grabar la calibración aislada, cotejar las 15 capturas del PC y repetir los controles de carteles y dirección. Quedan pendientes el corpus definitivo nuevo, su configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Falsas ventanas en pantallas uniformes

Con un fotograma blanco de 160 × 144 como referencia y entrada, `WindowGeometry` calibrado en `Box(0, 96, 160, 48)` devolvía 29 070 cajas. Tras el cambio devuelve cero. Si las cuatro máscaras de esquina juntas contienen un único valor binario, el localizador se abstiene y el validador rechaza la referencia antes de congelar. Las regresiones cubren fondos blanco y negro, contenido interior sin marco y una ventana sintética con esquinas distinguibles.

En desarrollo, la referencia auxiliar `assemble.w` conserva contraste. `StructuralSceneRecognizer(assemble.w)` acertó la escena de 165 de 165 muestras de prueba de `assemble.samples`. Esta comprobación auxiliar no acredita la independencia de la referencia. El recuento privado `phase2-rzzdb9yi` sigue indicando que falta `window`. Hay 182 de 500 imágenes y están representadas las cinco escenas exigidas. Entre las 14 entidades, elemento interactivo tiene 85 negativos, 80 revisiones pendientes y cero de los 20 positivos necesarios en dos secuencias como mínimo. Los 14 campos OCR presentan carencias de glifos. Los umbrales originales se mantienen.

Pasaron 371 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`. El acceso de lectura sigue impidiendo grabar la calibración, cotejar las 15 capturas del PC y repetir los controles de carteles y dirección. Al recuperar el acceso, capturar un marco completo en una secuencia independiente de entrenamiento y repetir esos controles. La fase 2 sigue abierta, pendiente del corpus definitivo nuevo, configuración, congelación y validación satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Procedencia de la ventana auxiliar

La auditoría privada `vision/window-source-bjv2t0n9/audit.py` reprodujo dos veces el mismo `results.json` desde la raíz del proyecto. La referencia de `assemble.w` coincide byte a byte con un diálogo de prueba de desarrollo. Al reconstruir la geometría coincidieron las cuatro máscaras de esquina y los tres bordes utilizados. El resultado previo de 165/165 incluye la propia referencia. Se mantiene fuera del entrenamiento y se conservan las particiones originales.

Al excluir cuatro secuencias completas por compartir sesión o ubicación con la referencia, quedaron cinco. El cotejo por distancia perceptual de hasta seis bits con las 16 imágenes de la secuencia de origen no descartó ninguna más. El clasificador estructural acertó 64/64 (30 mapas, 13 diálogos, 10 menús, 9 combates y 2 transiciones). Al excluir también toda secuencia con alguna ubicación desconocida, quedaron 14 mapas y 7 menús, todos acertados. Este diagnóstico de desarrollo revela que una sola secuencia aporta todos los diálogos, combates y transiciones del subconjunto de 64. No acredita independencia definitiva.

El recuento privado `phase2-hcf8xquy` mantiene las cinco escenas, 318 imágenes pendientes para 500 y carencias de glifos en los 14 campos OCR. De las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Se mantienen los umbrales originales. Pasaron 371 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`.

La fase 2 sigue abierta. Los intentos de calibración, cotejo del PC y controles de carteles y dirección devolvieron errores de permisos. Cuando haya acceso de lectura, grabar una ventana completa en entrenamiento independiente, repetir los controles y capturar diálogos, combates y transiciones en varias secuencias con ubicación conocida. Siguen pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Diversidad de secuencias por escena

El informe de cobertura incorpora `scene_diversity`. La prueba de regresión comprueba que una ubicación desconocida afecta a toda la secuencia, incluso entre escenas, y que dos sesiones con el mismo identificador de secuencia se cuentan por separado. El diagnóstico conserva los umbrales de aceptación.

Cotejé el informe privado `phase2-wfrp4x90` agrupando directamente el manifiesto por sesión y secuencia de prueba. Seis de las nueve secuencias tienen ubicación conocida en todas sus muestras. Aportan 49 de los 165 fotogramas, distribuidos en 28 de mapa, 2 de diálogo, 9 de menú, 10 de combate y ninguna transición. El conjunto completo contiene las cinco escenas y 182 de las 500 imágenes necesarias. De las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos repartidos entre al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR.

La comprobación privada de calibración verifica el nuevo desglose antes de comparar el resto con el informe archivado. Pasó el cotejo previo. La grabación, las 15 capturas del PC y los controles de carteles y dirección siguen pendientes por errores de permisos. Pasaron 372 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, grabar una ventana independiente para entrenamiento y secuencias de transición a combate con ubicación conocida en todas sus muestras. Repetir los controles privados. Faltan el corpus definitivo nuevo, la configuración, la congelación y la validación satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Cobertura al excluir secuencias con ubicaciones pendientes

Ejecuté dos veces la auditoría privada `vision/location-support-nshp5nx3/audit.py` desde la raíz del proyecto. Ambas ejecuciones produjeron el mismo `results.json`. Se conservaron las seis secuencias de prueba con ubicación conocida en todas sus muestras y se probaron las ocho combinaciones de las otras tres, sin cambiar las particiones ni las etiquetas. Con las nueve secuencias, el resultado de cobertura coincide íntegramente con `phase2-14t8h_di`.

Los 49 fotogramas de las seis secuencias conservan 52 de las 154 referencias OCR y los 14 campos. Cubren cuatro escenas y faltan las transiciones. Sólo personaje, NPC, obstáculo y camino alcanzan los mínimos de 20 positivos repartidos entre al menos dos secuencias y algún negativo. Puertas y elementos interactivos carecen de positivos en este subconjunto.

La secuencia de 43 fotogramas con 11 muestras sin ubicación identificada aporta las dos transiciones. Al incluirla sola junto a las seis iniciales, se alcanzan 100 referencias OCR y diez entidades con suficientes ejemplos. Faltan puertas, elementos de combate, estados alterados y elementos interactivos. Ninguna pareja de las tres secuencias recupera las 13 entidades con suficientes ejemplos del conjunto completo. Estos resultados describen cobertura de desarrollo. No se midió precisión ni se modificaron umbrales.

El corpus sigue en 182 de 500 imágenes. Faltan 80 revisiones y 20 positivos de elementos interactivos, la referencia de ventana y glifos en los 14 campos. Pasaron 372 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`. Los controles privados, la calibración y el cotejo del PC devolvieron errores de permisos.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, grabar una ventana independiente para entrenamiento y secuencias con ubicación conocida que incluyan transiciones a combate, estados alterados y puertas. Repetir la calibración, los controles de carteles y dirección y el cotejo de las 15 capturas del PC. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Procedencia de las transiciones y los combates

La auditoría privada `vision/transition-origin-jj2xadx9/audit.py` reprodujo el mismo `results.json` en dos ejecuciones desde la raíz del proyecto. Comparé las huellas RGB con los tiempos calculados por `capture_schedule` para el plan archivado. Un único desfase explica 40 de las 43 muestras de la secuencia, incluidas las dos transiciones. Ningún otro desfase explica más de dos. Es un cotejo de archivos, sin reproducción en el emulador.

Cuatro de las once muestras sin ubicación tienen propuestas de laboratorio para el mapa 12 que coinciden en sesión, número de fotograma y huella RGB, además de coincidir con la cronología del plan. Las cuatro son combates. En otro combate ya etiquetado, la misma imagen aparece en propuestas de sesiones distintas para los mapas 12 y 33. La huella por sí sola resulta ambigua. Las dos transiciones carecen de propuesta directa. La primera referencia coincidente al mapa 12 llega 128 fotogramas después de la segunda transición. Se conservan las etiquetas originales y las propuestas quedan reservadas para revisión de laboratorio.

El recuento privado `phase2-_svbip84` mantiene 182 de 500 imágenes, las cinco escenas y 42 fotogramas sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos para los 14 campos OCR. Los umbrales permanecen intactos. Pasaron 372 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`.

La fase 2 sigue abierta. Los controles de carteles y dirección, la calibración y el cotejo del PC devolvieron errores de permisos. Al recuperar el acceso de lectura, reproducir la secuencia en laboratorio y verificar la ubicación en los dos instantes de transición y los cuatro combates candidatos. Grabar una ventana independiente para entrenamiento y secuencias nuevas con ubicación conocida. Quedan pendientes el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Punto de partida de la reproducción de las transiciones

Preparé la utilidad privada `vision/transition-replay-_bdthjgx/replay.py`. Desde la raíz del proyecto, `--test` comprobó que la huella del checkpoint inicial coincide con la de las propuestas de los cuatro combates candidatos. Su número de fotograma confirma el desfase inferido en el cotejo anterior. El plan hasta el último objetivo contiene 207 acciones y 182 huellas previstas. Las dos transiciones y los cuatro combates coinciden con sus tiempos y huellas. La prueba rechazó doce alteraciones, una huella incorrecta y un desplazamiento de un fotograma por objetivo.

El checkpoint archivado en la primera transición tiene el mismo identificador de ROM, emulador y versión que el inicial. Su imagen PNG adjunta coincide byte a byte con la generada mediante el codificador del proyecto a partir de la muestra RGB. No se ha comprobado el estado interno por reproducción. La opción `--run` se detuvo con `PermissionError` al acceder a la ROM. Se conservan las etiquetas.

El recuento privado `phase2-0jg5hl6g` mantiene 182 de 500 imágenes, las cinco escenas y 42 muestras sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones y 20 positivos de elementos interactivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se mantienen los umbrales originales. Pasaron 372 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `--run` para repetir dos veces el tramo en laboratorio, revisar las ubicaciones y conservar como pendientes las muestras sin reconstrucción RGB. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Cotejo de estados en la reproducción de las transiciones

Amplié la utilidad privada `vision/transition-replay-_bdthjgx/replay.py`. En laboratorio compara el checkpoint completo de la primera transición con el archivado y los estados finales de dos reproducciones independientes entre sí. Distingue coincidencia con una propuesta previa, discrepancia, ausencia de propuesta y ubicación pendiente por falta de reconstrucción RGB. Conserva las etiquetas originales.

Desde la raíz del proyecto, `--test --synthetic` rechazó las doce alteraciones de tiempo o huella y ejecutó la reproducción doble con PyBoy y el cartucho sintético de las pruebas. Detectó un estado intermedio sustituido por el inicial, distinguió las propuestas coincidentes y discrepantes y dejó pendientes las ubicaciones al simular una reconstrucción fallida incluso con un valor de mapa presente. La ejecución privada con `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Las seis ubicaciones siguen sin verificar.

El recuento privado `phase2-5e2_l1o6` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales. Pasaron 372 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `--run` y revisar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Procedencia de las propuestas de laboratorio

Reproduje con una captura sintética un fallo de `propose_lab_annotations.py`. El cargador sustituía la huella de un checkpoint ajeno por la de la sesión y aceptaba la captura. Ahora rechaza la discrepancia, las claves JSON repetidas y los fotogramas duplicados, incluso si uno figura como contexto. Las sesiones con `context_step` deben identificar su directorio y checkpoint en cada captura. Los registros antiguos sin ese campo de cadencia pueden heredar el checkpoint si falta la huella.

Las regresiones cubren ambos formatos. Pasaron 374 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad privada de reproducción superó `--test --synthetic` y rechazó doce alteraciones de tiempo o huella. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Las seis ubicaciones siguen sin verificar.

El recuento privado `phase2-u1p3f71_` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se mantienen los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` y cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Confirmación de reconstrucción RGB en propuestas

Reproduje con una captura sintética que `propose_lab_annotations.py` aceptaba la cadena `"false"` como confirmación de reconstrucción RGB. El cargador exige valores booleanos para `context_only` y para `reconstruccion_rgb` cuando se aporta evidencia en una captura puntuable. La versión de la evidencia aceptada debe ser un entero. Los errores identifican la línea. Las capturas de contexto, las que carecen de evidencia y las que indican una reconstrucción fallida con el booleano `false` se omiten antes de abrir el archivo RGB.

Pasaron siete casos nuevos y la suite completa de 381 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic` y rechazó doce alteraciones de tiempo o huella. La ejecución con `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Las seis ubicaciones siguen sin verificar.

El recuento privado `phase2-dk0qziha` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se mantienen los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Correspondencia temporal de las referencias de laboratorio

Con PyBoy y el cartucho sintético reproduje dos fotogramas consecutivos con los mismos píxeles. Antes del cambio, `verified_references` aceptaba la captura anterior y le asignaba el mapa del instante actual. Ahora comprueba el número de fotograma antes de leer la memoria y después de consultar el mapa. La regresión confirma que se acepta la captura actual y se rechazan tanto la anterior como un avance simulado durante la lectura.

Pasaron las 13 pruebas de visibilidad y la suite de 382 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic` y rechazó doce alteraciones de tiempo o huella. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Las seis ubicaciones siguen sin verificar.

El recuento privado `phase2-wi3rs7ie` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Cotejo de celdas visibles con la captura archivada

Reproduje un caso en el que el cargador de propuestas aceptaba una huella falsa para una celda aunque la captura completa tuviera su huella correcta. Ahora compara cada huella declarada con los 64 píxeles de la celda de 8 × 8, comprueba que los tres canales coinciden y rechaza posiciones duplicadas, desalineadas o fuera de pantalla. El cotejo verifica los píxeles de las celdas declaradas. La atribución a las capas del juego sigue dependiendo de la reconstrucción de laboratorio.

La regresión con PyBoy y el cartucho sintético aceptó las celdas generadas por el verificador y rechazó una huella alterada, una repetición y tres posiciones inválidas. Pasaron las 14 pruebas de visibilidad y la suite de 383 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic`. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El recuento privado `phase2-cht97cb8` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Visibilidad de los personajes propuestos en laboratorio

Reproduje con datos sintéticos una propuesta de NPC basada en cuatro máscaras vacías. El grabador y el generador de propuestas comparten ahora la agrupación de piezas de 8 × 8 por posición en OAM. Para proponer el personaje tras la interacción se exigen cuatro piezas del mismo grupo que cubran su caja de 16 × 16 y una máscara binaria de 64 píxeles con al menos uno visible por pieza. Las propuestas siguen sujetas a revisión.

Seis regresiones comprobaron el caso válido y la abstención ante una máscara vacía, nula, truncada o no binaria, una pieza de otro grupo y una pieza recortada. Pasaron las 20 pruebas de visibilidad y la suite de 389 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic`. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El recuento privado `phase2-dlzthljd` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Captura previa de las interacciones con personajes

La regresión sintética `test_npc_session_rechecks_interaction_against_previous_non_context_frame` falló inicialmente porque el cargador aceptaba una propuesta de NPC sin captura anterior. Ahora coteja la huella y el archivo RGB de la captura previa, omite el contexto intermedio y recalcula la caja a partir de las dos imágenes y sus referencias OAM de laboratorio. La captura anterior puede servir para este contraste visual aunque haya fallado su reconstrucción de capas.

La prueba pasó tras el cambio. Rechaza una propuesta huérfana, la huella de un fotograma de contexto, una caja desplazada y un cambio adicional fuera del personaje. Pasaron las 21 pruebas de visibilidad y la suite de 390 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic`. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El recuento privado `phase2-b3_7q10f` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Correspondencia de las interacciones con el plan de botones

La regresión `test_npc_session_rechecks_interaction_against_previous_non_context_frame` reprodujo una propuesta de NPC aceptada aunque el plan indicara B. Cuando la sesión contiene un plan, el cargador comprueba que la captura corresponde a una pulsación de A, coteja las huellas previa y posterior y compara el tiempo entre capturas. Incluye la duración de los pasos sin captura y excluye las imágenes de contexto del índice de capturas principales. Las sesiones sin plan conservan el cotejo visual, sin acreditar el botón pulsado.

La prueba ampliada rechazó seis alteraciones del plan, incluidas una espera desplazada un fotograma y una huella opcional incorrecta en el paso de captura anterior. Pasaron 390 pruebas con un aviso de SDL2, `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic`. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El recuento privado `phase2-86ylwbmx` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Opacidad y visibilidad de personajes en laboratorio

Seis casos sintéticos reprodujeron propuestas de NPC aceptadas pese a que la referencia OAM indicaba un píxel transparente marcado como visible, una máscara truncada, no binaria o nula, una posición OAM distinta o una caja diferente. Ahora cada pieza se coteja con la referencia de la misma posición y caja. Todos los píxeles visibles deben ser opacos en la pieza original. La prueba admite la oclusión parcial y comprueba la abstención ante referencias ausentes o posiciones OAM duplicadas. El cambio sólo afecta a las propuestas de laboratorio.

Pasaron las 27 pruebas de visibilidad y la suite de 396 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic`. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Las seis ubicaciones siguen sin verificar.

El recuento privado `phase2-q69op9cj` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Personajes superpuestos durante un diálogo

La regresión `test_npc_session_rechecks_interaction_against_previous_non_context_frame` reprodujo un falso positivo cuando otro grupo OAM aparecía en la misma caja al abrirse el diálogo. El cargador de laboratorio calcula el grupo común a ambas capturas y conserva su índice en memoria. El generador exige que las cuatro piezas visibles pertenezcan a ese grupo. La prueba confirma que un índice erróneo en el manifiesto no sustituye al calculado, que se descarta la propuesta si sólo se ve el segundo grupo y que se conserva cuando se ve el original.

Pasaron las 27 pruebas de visibilidad y la suite de 396 pruebas con un aviso de SDL2, además de `pip check`, `scripts/check_git.py` y `git diff --check`. La utilidad de reproducción superó `--test --synthetic`. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Las seis ubicaciones siguen sin verificar.

El recuento privado `phase2-_bllqvg1` mantiene 182 de 500 imágenes y las cinco escenas, con las transiciones sin ubicación. Entre las 14 entidades siguen pendientes 80 revisiones de elementos interactivos y 20 positivos en al menos dos secuencias. Faltan la referencia de ventana y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Al recuperar el acceso de lectura, ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para cotejar las dos transiciones y los cuatro combates. Grabar una ventana independiente para entrenamiento y repetir los controles privados pendientes. Faltan el corpus definitivo nuevo, la configuración, la congelación y una ejecución satisfactoria con `--frozen`.


### 22 de diciembre de 2026 · Cambios en el fondo transparente de un personaje

La regresión `test_npc_session_rechecks_interaction_against_previous_non_context_frame` reprodujo un falso positivo con ocho píxeles cambiados dentro de la caja del personaje. Uno era transparente en ambas capturas. El grabador y el cargador de laboratorio comprueban ahora que cada cambio sobre el diálogo corresponde a un píxel opaco del mismo grupo OAM en al menos una captura. La prueba admite que el personaje cubra o descubra el fondo al girarse. Las propuestas antiguas sin máscaras completas en ambos fotogramas ya no se aceptan.

Pasaron 396 pruebas con un aviso de SDL2 y `pip check`. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La ejecución real con `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento al fallar la solicitud de aprobación.

El recuento de desarrollo `phase2-d54oi2iy` mantiene 182 de 500 imágenes y las cinco escenas. Faltan 42 ubicaciones de fotograma, incluidas ambas transiciones. De las 14 entidades, elemento interactivo sigue pendiente de 80 revisiones y de 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Los umbrales originales siguen vigentes.

La fase 2 permanece abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, su configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Píxeles visibles atribuidos a dos piezas

La prueba `test_visible_npc_requires_unique_pixel_ownership` reprodujo una propuesta de personaje con un píxel visible atribuido a dos piezas. El generador de laboratorio comprueba las máscaras en coordenadas de pantalla y descarta la propuesta si cualquier pieza visible de la captura tiene una referencia incoherente, repite índice o comparte un píxel visible con otra. Se admite el solapamiento de cajas con píxeles visibles disjuntos, incluidas piezas recortadas en el borde. La prueba cubre ambos órdenes de lectura.

Pasaron 28 pruebas de visibilidad, la suite de 397 pruebas con un aviso de SDL2 y `pip check`. La reproducción privada superó `--test --synthetic` con doce alteraciones rechazadas. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El informe de desarrollo `phase2-hof8rwgm` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos repartidos entre al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. No se modificaron los umbrales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Separación de píxeles de fondo y personajes

La regresión `test_background_cell_excludes_visible_sprite_pixels` reprodujo la aceptación de una celda de fondo cuya huella RGB coincidía aunque un píxel perteneciera a un sprite visible. El cargador de laboratorio comparte ahora el cálculo de ocupación con las propuestas de personajes. La prueba acepta una caja que cruza el borde con el único píxel visible fuera de la celda y rechaza el desplazamiento de ese píxel al interior y la máscara truncada. Las capturas con celdas requieren una lista explícita de sprites, que puede estar vacía.

Pasaron `pip check` y 398 pruebas con un aviso de SDL2. La reproducción privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El informe de desarrollo `phase2-cbe79bkw` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo requiere 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se mantienen los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Contraste de las referencias de fondo

La regresión `test_background_cell_requires_dmg_contrast_even_with_matching_digest` reprodujo cinco aceptaciones incorrectas en el cargador de laboratorio. Cuatro celdas eran uniformes y otra contenía un gris ajeno a la paleta DMG del grabador. Todas tenían huellas correctas. El cargador ahora comparte con el grabador la comprobación de contraste y verifica la paleta. La prueba conserva una celda válida con un solo píxel distinto en la esquina inferior derecha.

Pasaron las 34 pruebas de visibilidad, las 403 de la suite con un aviso de SDL2 y `pip check`. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El informe de desarrollo `phase2-h_5qu9tp` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo requiere 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se mantienen los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Contraste dentro de las esquinas de una ventana

Antes del cambio, usar como referencia una pantalla sintética de 160 × 144 con las primeras 72 filas negras y las restantes blancas producía 15.390 ventanas en esa misma imagen. Cada esquina era uniforme. El lector y el validador requieren ahora que al menos una esquina contenga tinta y fondo. La protección se aplica también a los diálogos desplazados y paneles de órdenes parciales. La regresión `test_solid_bands_are_not_window_corners` obtuvo cero ventanas con franjas horizontales y verticales. El recuento rechaza la referencia de franjas antes de iniciar la emulación.

Pasaron `pip check` y las 406 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El informe de desarrollo `phase2-emyeo3l9` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Las 17 imágenes de entrenamiento son mapas. Falta una referencia independiente de ventana. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo requiere 80 revisiones y 20 positivos en al menos dos secuencias. Faltan glifos en los 14 campos OCR. Se mantienen los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Texturas repetidas en la calibración de ventanas

Una diagonal blanca de 8 × 8 repetida sobre fondo negro en toda la pantalla produjo 29.070 ventanas falsas al calibrar con las últimas 48 filas. La prueba `test_repeated_texture_is_not_a_window_but_identical_corners_can_be` obtiene ahora cero y conserva un panel con cuatro esquinas iguales e interior distinto. El lector y el validador descartan referencias de celdas completas cuando todas repiten el mismo interior de 6 × 6. El lector también descarta la pantalla si cada celda coincide con las cuatro esquinas.

Pasaron `pip check` y 408 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El informe de desarrollo `phase2-oorp5t5e` de `--coverage-only` mantiene 182 de 500 imágenes y las cinco escenas, con 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo requiere 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Localización de la ventana de entrenamiento

El validador comprueba que el detector localiza la caja exacta de la referencia `window` en la captura de entrenamiento de la que se extrajo. La regresión `test_window_reference_must_recover_its_training_box` reprodujo cuatro aceptaciones incorrectas al aumentar un píxel por separado en la posición horizontal, la vertical, el ancho y el alto. Las cuatro variantes conservaban contraste. Ahora se rechazan y la caja original se acepta. Esta comprobación sólo acredita la coherencia de la calibración.

Pasaron `pip check` y 412 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación.

El informe de desarrollo `phase2-wb3950nv` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Duración del indicio de combate tras un barrido

El lector temporal actualizaba el instante del último barrido al recibir imágenes idénticas. La regresión sintética `test_static_frames_do_not_extend_battle_entry_after_wipe` reprodujo un diálogo clasificado como combate 121 fotogramas después del último movimiento. Ahora sólo se actualiza ese instante cuando el barrido avanza. Tras tres repeticiones estáticas, el mismo diálogo aún se clasifica como combate a los 120 fotogramas y como diálogo a los 121. Se conserva el límite original.

Pasaron `pip check` y 414 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Falta comprobar el comportamiento con transiciones reales.

El informe de desarrollo `phase2-db_6usxz` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Fin del barrido en un mapa estático

La regresión `test_static_map_expires_wipe_motion_without_joining_distant_steps` reprodujo un mapa que seguía clasificado como transición mientras se repetía la misma imagen. El lector temporal mide ahora el tiempo desde el último cambio de la máscara negra. Con intervalos de 12 y 32 fotogramas conserva la transición en el límite y vuelve a mapa un fotograma después. Dos movimientos separados por una pausa superior al intervalo ya no forman un barrido. Se mantiene el plazo independiente de 120 fotogramas para la entrada en combate.

Pasaron `pip check` y 416 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. La corrección sigue pendiente de contraste con transiciones reales.

El informe de desarrollo `phase2-a7r219ll` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Fin del fundido al reconocer un panel

La regresión sintética `test_fade_cannot_resume_after_a_recognized_panel` reprodujo dos falsas transiciones al volver al mapa tras cerrar un menú o un diálogo. El lector temporal descarta el fundido anterior al reconocer esos paneles o un combate. Sin panel intermedio, la transición se conserva a los 12 fotogramas y termina a los 13. Los tres casos detectan un fundido nuevo.

Pasaron `pip check` y 419 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Falta contrastar la corrección con secuencias reales.

El informe de desarrollo `phase2-bnog7wu2` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Cierre de un menú grande sobre el mapa

La regresión sintética `test_large_menu_closure_requires_fade_evidence_outside_panel` reprodujo una falsa transición al cerrar un menú claro de 80 × 112 píxeles. Al volver al mapa, si queda terreno visible fuera de las ventanas anteriores, el lector descarta el fundido cuando todos los cambios de brillo de al menos 30 niveles se limitan a esas ventanas. La prueba conserva la transición cuando el terreno también se oscurece 40 niveles y comprueba la siguiente captura en ambos casos. Sin terreno expuesto se mantiene la regla anterior.

Pasaron `pip check` y 421 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Falta contrastar la corrección con secuencias reales.

El informe de desarrollo `phase2-726i33vv` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales originales.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Cambios locales al cerrar un menú

La prueba sintética `test_large_menu_closure_requires_fade_evidence_outside_panel` reprodujo tres falsas transiciones, una con sólo 64 píxeles cambiados fuera del menú. El lector aplica ahora los criterios de fundido a la pantalla completa y, al regresar al mapa, también al terreno que quedaba visible. Se cuentan con enteros los cambios de al menos 30 niveles. Deben afectar como mínimo al 35 % de los píxeles y el 92 % de esos cambios deben tener la misma dirección. Sin terreno expuesto se conserva la comprobación global.

Pasaron los siete casos, incluidos 4.927 frente a 4.928 cambios sobre 14.080 píxeles y 400 frente a 401 cambios en sentido contrario sobre 5.000. Pasaron `pip check` y 426 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Falta contrastar la corrección con secuencias reales.

El informe de desarrollo `phase2-vmxsa5cy` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales de aceptación.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.


### 22 de diciembre de 2026 · Cambios locales al cerrar un diálogo

La regresión sintética `test_dialogue_closure_requires_fade_evidence_outside_panel` reprodujo tres falsas transiciones al regresar al mapa. El lector aplica ahora la misma comprobación de fundido al terreno visible durante un diálogo que durante un menú. De los 15.360 píxeles expuestos deben cambiar al menos 5.376. Si cambian 6.000, se admiten hasta 480 en sentido contrario. Los seis casos de diálogo y los siete de menú comprueban también la captura siguiente.

Pasaron `pip check` y 432 pruebas con un aviso de SDL2. La utilidad privada superó `--test --synthetic` y rechazó doce alteraciones. La opción `--run` devolvió `PermissionError` al acceder a la ROM. La revisión automática rechazó el reintento porque falló la solicitud de aprobación. Falta contrastar la corrección con secuencias reales.

El informe de desarrollo `phase2-8_7b1h9q` de `--coverage-only` mantiene 182 de 500 imágenes y cinco escenas. Hay 42 fotogramas sin ubicación, incluidas las transiciones. De las 14 entidades, elemento interactivo necesita 80 revisiones y 20 positivos en al menos dos secuencias. Faltan la ventana de entrenamiento y glifos en los 14 campos OCR. Se conservaron los umbrales de aceptación.

La fase 2 sigue abierta. Recuperar la lectura de la ROM y ejecutar `vision/transition-replay-_bdthjgx/replay.py --run` para comprobar dos transiciones y cuatro combates. Grabar una ventana independiente y repetir los controles privados. Pendientes el corpus definitivo nuevo, la configuración, la congelación y la validación con `--frozen`.
