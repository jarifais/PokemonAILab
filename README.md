# PokemonAILab

Banco de experimentación local para desarrollar una IA que aprenda a jugar e investigar los juegos de Pokémon de Game Boy, Game Boy Color y Game Boy Advance. La versión `0.1.0` permite diagnosticar el equipo, importar copias de cartuchos y comprobar el control y la restauración de PyBoy.

Consulta el [estado y el informe de validación](PROJECT_STATE.md), la [arquitectura](ARCHITECTURE.md) y la [hoja de ruta](ROADMAP.md).

Especificaciones de objetivos futuros: [investigación de primera generación](docs/GEN1_README.md) y [objetivos transversales de las once ediciones](docs/OBJETIVOS_TRANSVERSALES.md), incluidos colección genética, estrategia y descubrimiento ciego de glitches. Son requisitos documentados, no funcionalidades ya implementadas.

## Instalación en Windows

Ejecuta estos comandos desde el repositorio. Usa Python 3.12, 3.13 o 3.14. El entorno queda en el perfil local de Windows, fuera de la carpeta sincronizada.

```powershell
$labVenv = Join-Path $env:LOCALAPPDATA 'PokemonAILab\venv'
py -3.14 -m venv $labVenv
$labPython = Join-Path $labVenv 'Scripts\python.exe'
& $labPython -m pip install -e '.[test]'
& $labPython -m pokemonailab hardware
```

En otros sistemas, crea un entorno con `python3 -m venv .venv` y usa su intérprete con `-m pip install -e '.[test]'` y `-m pokemonailab hardware`. El informe distingue el controlador gráfico detectado de la aceleración que puede confirmar PyTorch. Si PyTorch no está instalado, sus capacidades salen como `null`.

## Importar y validar Pokémon Rojo

1. Con el cartucho de Pokémon Rojo en el GB Operator, abre **Data → Backup Game** en Playback. Guarda el `.gb` en una carpeta local fuera del repositorio y de la sincronización. [Documentación de Playback](https://www.epilogue.co/support/playing-games/data-tab)
2. Importa el archivo. El comando devuelve el SHA-256, el título de la cabecera, la plataforma, el tamaño y la ubicación privada de la copia.
3. Usa el SHA-256 devuelto para lanzar la validación.

```powershell
$importacion = & $labPython -m pokemonailab import-rom 'C:\ruta\Pokemon Rojo.gb' | ConvertFrom-Json
if ($LASTEXITCODE -eq 0) {
    & $labPython -m pokemonailab validate-red $importacion.sha256
}
```

El importador acepta `.gb`, `.gbc` y `.gba`. Comprueba la cabecera y el tamaño dentro de los límites del formato. El SHA-256 identifica la copia local. `validate-red` solicita una copia de GB con el título interno `POKEMON RED`. Calienta el emulador durante 480 fotogramas, compara una secuencia de botones con una ejecución de control de la misma duración y comprueba la restauración y repetición desde un checkpoint. Puedes indicar otro número de fotogramas iniciales con `--boot-frames`.

La validación devuelve código `0` y `passed: true` si supera las comprobaciones, código `1` si falla durante la ejecución y código `2` para errores de preparación. Cada ejecución iniciada conserva un `report.json` y, si llega a generarlos, `screen.png` y `checkpoint.palstate`. El informe incluye versión del emulador, SHA-256 de la ROM, modo, acciones, fotogramas y huellas de comparación. Las comprobaciones de esta fase se ejecutan en modo laboratorio.

## Datos y pruebas

En Windows, los datos quedan en `%LOCALAPPDATA%\PokemonAILab\data`. En Linux y macOS se usa `$XDG_DATA_HOME/pokemonailab` o `~/.local/share/pokemonailab`. Usa `POKEMONAILAB_HOME` o `--data-dir` antes del comando para elegir otra carpeta privada fuera de Git.

Playback se encarga de exportar la ROM. El laboratorio abre el archivo y ejecuta la copia en memoria. PyBoy arranca una sesión nueva sin partidas ni archivos RTC del cartucho. Mantén fuera de Git las ROM, BIOS, partidas, estados, capturas de juegos, evidencias privadas y credenciales.

```powershell
& $labPython -m pytest -q
& $labPython -m pytest -q -m integration
& $labPython scripts/check_git.py
```

Las pruebas públicas generan las ROM sintéticas en carpetas temporales. Antes de publicar, comprueba el índice con `scripts/check_git.py` y revisa `git diff --cached` para detectar recursos o datos privados que requieran revisión manual.

## Percepción visual

`SceneRecognizer.observe(frame)` devuelve una escena, una puntuación heurística de confianza y la huella y número del fotograma. Consume el `ScreenFrame` de `capture_screen()` y puede usarse con el emulador en modo humano. Devuelve `desconocido` cuando las referencias son distantes o ambiguas.

Conserva las referencias y las imágenes reservadas fuera de Git. Guarda cada fotograma en RGB888 de 160 × 144 con extensión `.rgb` y organiza ambas carpetas con las etiquetas `mapa`, `dialogo`, `menu` y `combate`. Etiqueta los fotogramas antes de medirlos. El evaluador rechaza imágenes idénticas entre conjuntos y emite una matriz de confusión, sensibilidad por escena y exactitud de la regla mayoritaria.

```powershell
& $labPython scripts/evaluate_perception.py 'C:\ruta\referencias' 'C:\ruta\reservadas'
```

### Captura y benchmark con particiones independientes

`scripts/record_vision.py` ejecuta un plan JSON sobre la ROM importada, en modo humano. Por ejemplo, `[{"espera":480,"captura":true},{"boton":"start","pulsacion":8,"espera":90,"captura":true}]` conserva dos fotogramas junto con sus números y el identificador de sesión. El resultado queda en `data/vision/session-*`.

Para incorporar capturas, copia los RGB seleccionados a un corpus privado y crea `manifest.jsonl`. Cada línea añade `escena`, `ubicacion` y `split` a los campos de captura `archivo`, `fotograma` y `sesion`. Usa `entrenamiento`, `validacion` o `prueba` como partición. Asigna cada sesión y ubicación a una sola partición antes de entrenar. Conserva una prueba independiente cuando cambies modelos o umbrales.

```powershell
& $labPython scripts/record_vision.py $sha256 'C:\ruta\plan.json'
& $visionPython scripts/benchmark_vision.py --probe
& $visionPython scripts/benchmark_vision.py 'C:\ruta\corpus'
```

En los dos últimos comandos, `$visionPython` apunta al intérprete con PyTorch. Para la GTX 1060 se verificó Python 3.12 con `torch==2.7.1` del índice oficial `https://download.pytorch.org/whl/cu126`. Los pesos y métricas se guardan en una nueva carpeta bajo el corpus. Las referencias de OCR y detección de entidades se construyen localmente a partir de recuadros etiquetados. [Decisión técnica](docs/adr/0004-percepcion-visual.md)

`scripts/explore_vision.py` acepta un plan inicial privado y explora ramas reproducibles con `--seed`, `--branches` y `--steps`. Se limita a la ROM española verificada. Las acciones se eligen con la semilla. Las lecturas de laboratorio se guardan como referencia para las etiquetas y se omiten de la entrada de los modelos.

`scripts/label_vision.py` acepta un fotograma RGB de calibración con un cuadro de diálogo completo y los directorios de las sesiones exploradas. Genera propuestas de escena sin aprobar en una carpeta privada. Revisa las etiquetas de prueba a partir del juego, conserva la procedencia y asigna cada sesión, ubicación y secuencia a una sola partición. Usa `--development` en el benchmark para medir diferencias entre modelos durante el desarrollo sin puntuar la prueba reservada.

El explorador admite `--navigation` para priorizar acciones aún no probadas en una vista. El benchmark puede reanudar la CNN con `--resume C:\ruta\training.pt --epochs 20`, usando el mismo corpus y un total de épocas superior al del checkpoint.

`scripts/direct_vision.py` explora una frontera de vistas nuevas, estima desplazamientos de cámara comparando píxeles y conserva checkpoints privados. Acepta un plan de botones o `--checkpoint` con `--direction up|down|left|right`. Los datos internos se añaden después de capturar el fotograma y sirven para verificar su ubicación. Las continuaciones de un mismo checkpoint deben mantenerse en la misma partición.

`scripts/calibrate_glyphs.py` recibe un directorio privado y un JSON con regiones etiquetadas. Cada entrada indica `archivo`, `x`, `y`, `texto` y un `paso` opcional en píxeles. El catálogo conserva variantes y advierte si dos caracteres comparten firma.

`python scripts/validate_phase2.py CORPUS CONFIG.json` ejecuta la comprobación integral y devuelve código 1 si falta evidencia o falla un criterio. La configuración privada contiene `window` y opcionalmente `battle_intro`, `templates` y `glyphs`. Las referencias llevan `sha256` de un fotograma de entrenamiento y `box` con coordenadas `[x,y,ancho,alto]`. Las plantillas indican `entity` y los glifos `character`. Las anotaciones de prueba van en `annotations`, indexadas por SHA-256, con listas `entities`, `numeric` y `text`. Marca `exhaustive_entities` sólo si se anotó exhaustivamente la imagen. Un campo OCR indica `field`, `box` y `expected`, además de `min` y `max` para campos numéricos. Usa `definitive: true` sólo para una evaluación predefinida que no se haya empleado en el ajuste.

Añade `--coverage-only` para obtener los positivos, negativos y secuencias pendientes por entidad y el soporte por campo OCR sin ejecutar inferencia. `exhaustive_entities` también acepta una lista de categorías revisadas exhaustivamente. El resto de categorías queda fuera de las métricas de ese fotograma.

Para repetir una captura concreta, `record_vision.py` acepta `--checkpoint` en modo laboratorio y `--max-frames` como presupuesto. Una entrada del plan puede incluir `sha256` para detener la reproducción en caso de divergencia visual. Conserva las continuaciones de un mismo checkpoint en la misma partición y usa capturas nuevas tras cualquier ajuste.

Para evaluar secuencias sin puntuar imágenes casi idénticas, conserva los fotogramas intermedios en `context/` bajo el corpus privado. `context/manifest.jsonl` identifica cada imagen mediante `sesion`, `secuencia`, `fotograma`, `archivo` y `sha256`. El validador intercala el contexto por orden cronológico, reinicia entre secuencias y sólo puntúa el manifiesto principal. `record_vision.py --context-step 4` conserva muestras intermedias. `--reference-oam` añade propuestas de cajas y máscaras para revisión en laboratorio. El catálogo de OCR cuenta una lectura por valor y campo en una secuencia y admite `instance` para identificar un campo que cambia de posición.

`VisualStateReader` combina el modelo de escena con recuadros, entidades y OCR. Los campos numéricos exigen coincidencia exacta de cada glifo y devuelven un valor desconocido si hay ambigüedad o se incumple el rango. Para procesar vídeo, usa una instancia de `TemporalSceneRecognizer` por secuencia o llama a `reset()` entre sesiones. El reconocimiento temporal consulta únicamente el fotograma actual y observaciones anteriores.
