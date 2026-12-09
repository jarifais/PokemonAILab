# Arquitectura de PokemonAILab

PokemonAILab es un laboratorio local para estudiar agentes que juegan a las ediciones de Pokémon de las generaciones I, II y III. El programa utiliza copias privadas exportadas por el usuario mediante Playback. El primer hito permite manejar el emulador y comprobar que las observaciones, las acciones y la restauración de estados son reproducibles.

## Fases 0 y 1

```mermaid
flowchart LR
    P["Playback · Backup Game"] --> F["Copia local del cartucho"]
    F --> I["Importador · SHA-256"]
    I --> R["Biblioteca privada de ROM"]
    R --> V["Validación de fase 1"]
    V --> E["Contrato de emulación"]
    E --> B["PyBoy · GB y GBC"]
    V --> A["Informe y artefactos privados"]
    H["Diagnóstico del equipo"] --> C["CLI local"]
    C --> I
    C --> V
```

| Componente | Responsabilidad |
| --- | --- |
| CLI | Punto de entrada para diagnóstico (`hardware`), importación local (`import-rom`) y validación de la fase 1 (`validate-red`). |
| Diagnóstico | Inventario de sistema, CPU, GPU, RAM, almacenamiento y aceleración. Una capacidad anunciada por un controlador requiere una prueba del motor de cómputo antes de asignarle trabajo. |
| Biblioteca privada | Comprueba la suma de la cabecera y el tamaño de las copias de GB, GBC y GBA. En Windows, la raíz predeterminada es `%LOCALAPPDATA%\PokemonAILab\data`, con las copias identificadas por SHA-256 en `roms/` y las ejecuciones en `runs/`. |
| Contrato de emulación | Expone observación de pantalla, botones y avance por fotogramas. Las capacidades de laboratorio incluyen gestión de estados y lectura de memoria. El contrato carece de una operación para modificar memoria. |
| Adaptador PyBoy | Traduce el contrato a la API de PyBoy para GB y GBC. La validación comercial de la fase 1 se centra en Pokémon Rojo. El adaptador de GBA se incorporará en la fase 8. |
| Validación | Arranca el emulador, captura la pantalla, aplica botones, avanza fotogramas y comprueba la restauración y repetición desde un checkpoint. Registra el tipo de ROM utilizado y el resultado. |

Cada acción identifica un botón y su duración en fotogramas. PyBoy avanza un fotograma adicional al soltarlo. La percepción recibe una copia RGB888 de la pantalla con sus dimensiones y número de fotograma. Un checkpoint conserva el estado del emulador y queda vinculado al hash de la ROM, al adaptador y a su versión. El ensayo compara hashes de pantalla en puntos de control y comprueba la igualdad de los estados completos. La garantía se limita a la combinación probada y depende de la gestión del reloj y de otras fuentes de variación del emulador.

La importación recibe archivos del sistema local. La interacción con el cartucho y los comandos de Playback permanecen en manos del usuario. La prueba pasa una copia de la ROM en memoria a PyBoy y ejecuta un número fijo de fotogramas de arranque. Así evita abrir los archivos de guardado de batería y reloj que puedan acompañar a la ROM. Los archivos de estado, las capturas, los informes detallados y los registros de ejecución pertenecen al almacenamiento privado. El repositorio público contiene código y documentación, y CI usa una ROM de prueba sintética original.

## Modos y procedencia

| Modo | Entradas del agente | Capacidades de ejecución |
| --- | --- | --- |
| Humano | Fotogramas y observaciones derivadas de la pantalla. | Botones virtuales y avance temporal. |
| Laboratorio | Observaciones visuales, estados y lecturas acotadas de memoria. | Botones, restauración de checkpoints, ramificación y trabajadores cuando estén disponibles. |
| Asistido | El modo base de la ejecución y las fuentes externas autorizadas. | Las del modo base y acceso a las fuentes aprobadas para esa ejecución. |

Cada episodio, evidencia y métrica llevará el modo y sus capacidades efectivas. Para afirmar un resultado en modo humano, las observaciones, la política y el punto inicial del ensayo deben respetar ese modo. Una ruta obtenida con lecturas de memoria conserva su procedencia aunque después se reproduzca con botones. Los modos aplican una prohibición común sobre modificaciones directas de la memoria del juego. En fases 0 y 1, la prueba de restauración pertenece al modo laboratorio y el uso de fuentes externas se deja para fases posteriores.

## Arquitectura prevista para las fases 2 a 9

El supervisor ejecutará un ciclo local de observación, decisión, acción y comprobación. Los módulos intercambiarán registros tipados. Las decisiones frecuentes se tomarán con percepción, políticas y reglas locales. Los modelos multimodales podrán intervenir en pasos concretos, como interpretar un objetivo ambiguo o clasificar una escena incierta. El supervisor podrá reutilizar resultados por versión de modelo, modo y huella de entrada, registrar su coste y detener la ejecución al agotar el presupuesto.

| Componente | Entrada y resultado |
| --- | --- |
| Supervisor y coordinador | Prioriza objetivos, asigna recursos, emite órdenes y registra sus resultados. |
| Percepción visual | Traduce fotogramas en escenas, entidades, texto e indicadores de confianza. |
| Planificación estratégica | Convierte objetivos en pasos verificables con prerrequisitos, prioridades y límites. |
| Navegación y exploración | Mantiene rutas y mapas por edición, busca zonas desconocidas y ejecuta habilidades de movimiento. |
| Combate | Elige acciones con la información disponible en el modo y registra combate, resultado y coste. |
| Aprendizaje | Reúne transiciones, entrena habilidades y evalúa políticas frente a controles. |
| Investigación de secretos | Selecciona anomalías, zonas o interacciones que merecen investigación. |
| Formulación de hipótesis | Define una intervención, un control, las condiciones iniciales y el resultado esperado. |
| Experimentación | Programa ensayos, registra secuencias exactas y guarda evidencias según el presupuesto. |
| Memoria y consolidación | Persiste episodios, propone conocimientos semánticos y conserva su procedencia. |
| Verificación de descubrimientos | Reproduce o refuta candidatos con un ensayo separado y actualiza su estado. |
| Transferencia entre ediciones | Propone habilidades o conocimientos transferibles y exige pruebas en la edición de destino. |
| Diagnóstico y recuperación | Detecta fallos, bloqueos y falta de progreso, reintenta tareas y recupera checkpoints. |

### Objetivos y aprendizaje

El planificador generará un grafo de tareas a partir de cada instrucción en español. Cada tarea tendrá un criterio de éxito observable, un presupuesto y condiciones de fallo. Por ejemplo, completar una lista de capturas exige identificar las especies disponibles en la edición y registrar las limitaciones de intercambio o eventos. El supervisor conservará la cola entre ejecuciones y, cuando se agoten las prioridades del usuario, podrá proponer objetivos de investigación dentro de los límites autorizados, incluso tras completar la historia principal.

Los episodios de Gymnasium ofrecerán acciones compatibles con el contrato de emulación. Las recompensas extrínsecas medirán el objetivo y las intrínsecas podrán usar novedad o curiosidad. Una política jerárquica seleccionará habilidades de navegación o combate. El evaluador vigilará la caída de rendimiento en tareas anteriores al actualizar una política y conservará versiones de parámetros y conjuntos de evaluación. Un detector de ciclos o falta de progreso podrá abandonar un plan improductivo.

Los informes distinguirán tres resultados. La **memoria persistente** guarda observaciones y hechos recuperables. La **adquisición de habilidades** requiere superar una evaluación con episodios reservados. La **actualización de parámetros** exige un artefacto de modelo versionado y métricas de evaluación antes y después del entrenamiento. La comparación entre políticas incluirá una política aleatoria, una heurística básica y ejecuciones con el aprendizaje desactivado.

### Memoria y experimentos

SQLite almacenará objetivos, tareas, mapas, personajes, objetos, mecánicas, estrategias, hipótesis, experimentos, descubrimientos, decisiones, errores y referencias a evidencias. Se prevén claves externas, migraciones versionadas, transacciones acotadas, copias consistentes y restauraciones ensayadas. Los datos voluminosos permanecerán en archivos privados referenciados por su hash. La memoria episódica conservará los eventos de cada ejecución y la memoria semántica enlazará cada afirmación a los episodios o fuentes que la respaldan.

La exploración inspirada en Go-Explore archivará estados novedosos y elegirá puntos desde los que investigar rutas alternativas. En modo laboratorio podrá restaurar checkpoints. En modo humano, la vuelta se basará en acciones reproducibles o en una política condicionada al objetivo. Se podrán investigar objetos ocultos, zonas secretas, eventos especiales, legendarios, acertijos, easter eggs, mecánicas, glitches del juego e interacciones infrecuentes.

| Estado | Requisito |
| --- | --- |
| Hipótesis | Proposición, condición inicial, acción y predicción observables. |
| Candidato | Primera observación acorde con la hipótesis, con evidencia y sus limitaciones. |
| Pendiente de reproducción | Ensayo separado definido, con su control y criterio de éxito. |
| Verificado | La reproducción satisface los criterios declarados para ese juego, versión y modo. |
| Refutado | El ensayo observado contradice la hipótesis dentro de sus condiciones declaradas. |

Cada expediente contendrá edición y región si se conocen, hash de ROM, emulador y versión, configuración, modo, semilla si procede, checkpoint o secuencia de arranque, acciones y fotogramas, control, referencias a evidencias y resultado de cada repetición. Se etiquetará el conocimiento previo del modelo, la información de fuentes externas y los resultados de experimentos. La etiqueta de descubrimiento original exigirá evidencia experimental reproducible y una evaluación explícita de la procedencia.

### Trabajadores, recuperación y panel

Los trabajadores utilizarán instancias aisladas y checkpoints de partida clonados para comparar ramificaciones. El supervisor ajustará su número según tareas y presupuestos de CPU, GPU, memoria y almacenamiento, medirá el uso efectivo y conservará la partida principal. Se anotarán semillas, fuentes de tiempo y diferencias observadas en cada backend. Los checkpoints periódicos enlazarán estado, datos y tareas para que la reanudación recupere un episodio coherente. Los errores estructurados conservarán contexto, reintentos y motivo de detención.

El panel local en español de España incluirá vídeo en directo, selección de edición, objetivos, progreso, decisiones, conocimientos, experimentos, descubrimientos, control de trabajadores, pausa y reanudación, costes y uso de recursos, y exportación de informes. Consumirá las interfaces del supervisor y de la memoria con las mismas restricciones de modo y privacidad.

[Roadmap y criterios de aceptación](ROADMAP.md) · [Estado y resultados de validación](PROJECT_STATE.md) · [Decisiones de arquitectura](docs/adr/)
