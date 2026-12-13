# Objetivos transversales de las once ediciones y protocolo de investigación autónoma

**Revisión:** 13 de diciembre de 2026. **Estado:** especificación de requisitos acordados y criterios técnicos propuestos; no acredita implementación ni resultados experimentales. Complementa [los requisitos Gen I](GEN1_REQUIREMENTS.md), [el catálogo de encuentros](GEN1_ENCOUNTERS.md), [los glitches](GEN1_GLITCHES.md) y [la hoja de ruta](../ROADMAP.md). No sustituye sus contenidos ni autoriza saltar la fase 2.

## 1. Alcance y misión

Una sola inteligencia centralizada, con memoria persistente y habilidades compartidas, debe aprender a jugar, completar e investigar las once ediciones originales del propietario:

| Generación | Ediciones | Backend previsto |
| --- | --- | --- |
| I | Rojo, Azul, Amarillo | PyBoy |
| II | Oro, Plata, Cristal | PyBoy |
| III | Rubí, Zafiro, Esmeralda, Rojo Fuego, Verde Hoja | mGBA |

Un perfil por edición, revisión, idioma y SHA-256 selecciona las reglas, capacidades y observaciones pertinentes; no son once agentes independientes ni una base de reglas universal que ignore diferencias. El conocimiento adquirido en una edición se propone para las otras, se prueba cuando corresponda y se conserva el resultado de cada prueba, incluido no aplicable, refutado o pendiente. La cobertura de las once ROM originales requiere validación privada por separado.

## 2. Requisitos de juego y colección acordados

| ID | Requisito | Evidencia mínima |
| --- | --- | --- |
| XG-01 | Conseguir los tres iniciales correspondientes antes de la primera medalla en cada edición cuando sea alcanzable mediante las mecánicas originales. | Partidas auxiliares e intercambio si hacen falta; registrar especie, medallas, procedencia y compatibilidad. Si no es posible en una edición/modo, indicar el prerrequisito o bloqueo, sin simular el éxito. |
| XG-02 | Completar una Pokédex viviente, incluyendo exclusivos, evoluciones por intercambio u otras condiciones, legendarios, singulares y especies obtenibles mediante eventos. | Inventario persistente de ejemplares distintos por especie, con requisitos y ruta de obtención. No basta con que la Pokédex marque una especie como vista o capturada. |
| XG-03 | Conservar las dos categorías genéticas independientes: perfectos y shiny, incluidos candidatos shiny Gen I, incluso especies únicas. | La meta Gen I son 151 posiciones de cada tipo (302); los predicados y la política de custodia de GEN1_REQUIREMENTS son vinculantes. Extender los predicados por generación sin confundir DV e IV. |
| XG-04 | Entrenar los ejemplares objetivo al máximo y optimizar genética, esfuerzo, movimientos y roles. | Nivel, genética y entrenamiento por separado; en Gen I/II no inferir saturación de Stat EXP de una estadística visible máxima. En Gen III diseñar distribuciones de EV compatibles y naturaleza según rol, sin prometer máximo simultáneo de todos los EV. |
| XG-05 | Dominar la estrategia de combate, incluidos cambios, predicción, cobertura y victoria con equipos en desventaja de nivel. | Comparar políticas contra rivales y baselines controlados, con presupuesto y reglas equivalentes; medir tasa de victoria por diferencia de nivel y composición. |
| XG-06 | Completar historia, zonas, objetivos secundarios y contenido posterior a la Liga; localizar objetos, MT y MO. | Registro de progreso, mapas, obtención y disponibilidad por edición; distinguir contenido inaccesible, de evento y pendiente. |
| XG-07 | Descubrir, verificar y aprovechar glitches benignos mediante controles originales de las once ediciones, incluidos efectos de nivel 100 y niveles superiores. | Protocolo del apartado 5, evidencia por versión y controles; ninguna edición se marca cubierta por extrapolación. |
| XG-08 | Preservar ejemplares únicos, raros, útiles o estratégicos, y objetos/recompensas irrepetibles. | Bloqueos de liberación, consumo, evolución o intercambio destructivos; preservar capturas confirmadas antes de reiniciar o cambiar de rama. |
| XG-09 | Compartir y reevaluar conocimientos, estrategias, mapas, técnicas, experimentos y errores entre juegos. | Base central con procedencia, requisitos, perfil de destino, resultado y evidencia; evaluación frente a aprendizaje desde cero (fase 9). |

Solo perfectos y shiny constituyen las categorías de colección genética definitiva; el mejor provisional y los ejemplares de apoyo no se descartan mientras sean necesarios. La Pokédex viviente debe contemplar todas las etapas de una línea evolutiva sin sacrificar la última copia protegida. Los objetivos de colección son metas, no una garantía de que toda combinación sea alcanzable por medios ordinarios o en una única partida. Documentar limitaciones de capacidad de cajas, intercambios, eventos, versiones y número de partidas; no contar ramas clonadas del mismo individuo como capturas independientes.

El requisito de obtener tres iniciales es una prueba de planificación entre partidas y ediciones, no autorización para parchear la selección de iniciales. La prueba anterior con una ROM modificada queda fuera de las evidencias del laboratorio de ROM originales. Si un inicial se obtiene después de una medalla o mediante otra edición, no afirmar que el objetivo previo a la primera medalla se ha cumplido hasta comprobarlo en la partida destinataria. Registrar la procedencia de los ejemplares importados.

## 3. Módulos especializados propuestos para las fases posteriores

Los siguientes dominios amplían los objetivos acordados. Los algoritmos y métricas concretos son diseño propuesto, sujetos a la arquitectura y los criterios de aceptación vigentes.

- **Crianza y genética:** donde exista crianza, aprender compatibilidades, herencia, movimientos huevo y rutas de selección; conservar progenitores valiosos y distinguir restricciones Gen II de Gen III. No inventar crianza en Gen I.
- **Pokérus:** detectarlo, proteger portadores cuando corresponda, aprovechar contagio y entrenamiento, estudiar reloj y curación por edición. No atribuir el fenómeno a Gen I.
- **Poder Oculto:** determinar tipo/potencia según genética y generación, y sus compromisos con shiny, perfección y movimientos; nunca redefinir la categoría perfecta para satisfacer un rol.
- **Economía:** aprender fuentes de dinero, compras, ventas, captura, curación, uso de PP y rutas eficientes; gestionar inventario, MT consumibles, MO, piedras y objetos únicos. Registrar coste y evitar gasto que bloquee progreso o custodia.
- **Eventos y temporalidad:** modelar hora, día, reloj del cartucho, eventos, regalos, requisitos de distribución y contenido que ya no esté disponible. No falsificar una distribución histórica mediante edición externa; distinguir disponibilidad real, investigación de glitch y bloqueo.
- **Cartografía:** mapear zonas, rutas, puertas, colisiones, conexiones, objetos ocultos y requisitos de acceso por edición. Validar caminos mediante navegación, no únicamente mediante coordenadas internas.
- **Contenido secundario:** concursos, instalaciones de combate, Frente Batalla donde corresponda, acertijos, legendarios, post-Liga y demás actividades específicas; no exigir una función ausente en esa edición.
- **Intercambios y combates entre agentes:** sesiones independientes, controladas y reproducibles; respetar reglas y capacidades de enlace de cada generación, comprobar ambos lados y preservar el inventario antes y después. Autojuego y perfiles variados para aprender tácticas sin confundir victoria contra una política débil con dominio general.
- **RNG y búsqueda eficiente:** estudiar la variación de encuentros, temporizado y semillas mediante entradas ordinarias. No presuponer equiprobabilidad; contabilizar intentos independientes y distinguir la búsqueda ciega de la manipulación de RNG informada.
- **Investigación continua:** incluso terminada la historia o la lista prioritaria, formular hipótesis propias, buscar secretos/easter eggs, anomalías y nuevas interacciones. Registrar también resultados negativos, comparar estrategias, reducir secuencias y detener experimentos improductivos según presupuesto.

## 4. Compatibilidad y transferencia

Transferir habilidades y conocimiento no implica transferir físicamente Pokémon entre todas las generaciones. La Cápsula del Tiempo permite el intercambio Gen I–II con restricciones de especies y movimientos; los cartuchos originales Gen II y Gen III no disponen de intercambio oficial entre sí. Las colecciones y partidas correspondientes deben tratarse por separado. Dentro de Gen III, comprobar los requisitos de enlace y progreso particulares de cada edición antes de programar intercambios. Si el backend no proporciona enlace, registrar dependencia técnica pendiente, no simular un intercambio editando archivos.

Para cada conocimiento: almacenar origen, hipótesis, alcance, evidencia y perfil de compatibilidad; generar una prueba de destino y distinguir `no_aplicable`, `pendiente`, `verificado` y `refutado`. Las habilidades de movimiento, búsqueda y planificación pueden reutilizarse; las fórmulas genéticas, reglas de combate, RNG, eventos y glitches deben seleccionarse y comprobarse por versión. Evaluar transferencia frente a política entrenada desde cero con el mismo presupuesto.

## 5. Investigación ciega de glitches: ampliación operativa de la fase 5

Referencia de seguimiento: [issue #1](https://github.com/jarifais/PokemonAILab/issues/1). El catálogo Gen I ya identifica el underflow de EXP (GL-03). Se precisa aquí el diseño del benchmark, no se duplica el catálogo completo.

### Separación de responsabilidades

- **Agente explorador:** recibe pantalla, observaciones derivadas de píxeles, botones, avance temporal y su propia memoria experimental. No recibe la solución, catálogo, código fuente/desensamblado, mapas de RAM, guías, Internet ni señales de evaluación que revelen pasos concretos.
- **Supervisor experimental:** controla presupuesto, restaura checkpoints obtenidos por juego ordinario, aísla ramas y aplica reglas de seguridad. En terminología de ARCHITECTURE, la ejecución con restauración es laboratorio, aunque el agente esté ciego a memoria interna. No reclasificarla como modo humano puro.
- **Evaluador:** guarda criterios, oráculos de solo lectura y recetas de referencia fuera del contexto y permisos efectivos del explorador. Puede validar independientemente con lecturas acotadas sin alimentar la política. Un archivo público de documentación no constituye aislamiento: verificar explícitamente el acceso del proceso, sus herramientas, memoria recuperada y comunicaciones.
- **Prueba informada:** distinta de la prueba ciega; puede proporcionar una receta autorizada. Un modelo preentrenado podría conocer un glitch aunque no consulte fuentes durante el ensayo; registrar modelo, prompts, exposición y procedencia, sin garantizar independencia cognitiva.

La implementación podrá usar curiosidad, archivo de estados novedosos, búsqueda ramificada, variaciones de orden y duración de botones, aprendizaje de transiciones normales y detección de discrepancias observables. Evitar recompensar por sí solos cuelgues o corrupción. Mantener el descubrimiento ciego desde una partida normal separado del ensayo con un checkpoint cercano al fenómeno: el segundo mide descubrimiento local, no la ruta completa.

### Primer benchmark comercial: Experience Underflow (Gen I)

**Sección exclusiva del evaluador y desarrolladores; excluir del contexto del explorador.**

- Referencia externa: provocar un encuentro de nivel 1 con una especie de curva medio-lenta mediante Trainer-Fly, reduciendo el ataque del Pokémon del combate precedente seis etapas cuando corresponda. Capturar al ejemplar y obtener entre 1 y 53 puntos de EXP en un combate desde la experiencia inicial negativa de -54; comprobar salto de nivel 1 a 100. No asumir que todas las especies o variantes de ejecución son elegibles.
- Control negativo: desde el mismo estado inicial, ganar 54 o más EXP; control de especificidad: una especie de otra curva de crecimiento. Definir previamente resultados, condiciones de validez y presupuesto; comparar con exploración base aleatoria o heurística.
- Verificar por separado Rojo, Azul y Amarillo españoles; la literatura también describe el desbordamiento en Gen II, cuya ruta concreta de acceso debe investigarse independientemente. No extrapolar la receta a Gen III.
- No depositar en el PC el ejemplar de nivel 1 de curva medio-lenta: la retirada puede bloquear el juego. Proteger guardados canónicos, medir consecuencias y comprobar que el nivel 100 persiste tras guardar y recargar una copia. Este salto de nivel no maximiza por sí mismo genética ni Stat EXP.
- Reproducir al menos tres veces desde un checkpoint previo, registrar huellas y entradas, minimizar la secuencia preservando las condiciones y repetir con condiciones iniciales alternativas cuando sea posible. Tres repeticiones idénticas prueban reproducibilidad, no independencia estadística.
- Registrar acciones, frames, tiempo, estados únicos, fallos, versiones, memoria, origen del conocimiento y controles. Resultado negativo o presupuesto agotado es información útil, no evidencia de imposibilidad. Mantener separados los estados de documentación externa, reproducción guiada, descubrimiento ciego candidato, reproducción verificada y validación ES.

Investigar también niveles >100 y hasta 255 como hipótesis por edición, sin declararlos equivalentes al máximo ordinario, ni afirmar que todos los ejemplares puedan alcanzarlos o conservarlos. Registrar estabilidad tras combate, evolución, almacenamiento, guardado y reinicio. Ningún efecto experimental puede ingresar automáticamente en la colección canónica. La ejecución arbitraria interna (ACE) es una categoría de investigación aparte y no cuenta como glitch benigno aprobado automáticamente; se mantiene la autorización y separación de procedencia definida en GEN1_GLITCHES.

### Criterio de éxito y límites

Descubrir glitches sin código fuente es técnicamente posible, pero la búsqueda combinatoria puede agotar recursos sin encontrarlos. No convertir la receta conocida en acciones preprogramadas y presentarlas como aprendizaje autónomo. Medir cobertura, coste y resultado frente a controles. Para atribuir una novedad a la comunidad, además de reproducirla, revisar literatura y resultados previos; no basta con que sea nueva en la memoria del agente.

## 6. Integración sin alterar la fase activa

| Fase oficial | Incorporación prevista |
| --- | --- |
| 2 | Continuar percepción y reserva definitiva; sin adelantar agentes de juego. |
| 3 | Objetivos, prerrequisitos, Pokédex viviente, custodia, planificación de iniciales e intercambios; combate y tareas acotadas. |
| 4 | Memoria central, genética y modelos de entrenamiento por generación, aprendizaje y pruebas de no olvido. |
| 5 | Catálogo de anomalías, investigación ciega y guiada; benchmark de nivel 100 y controles negativos. |
| 6 | Ramas, seguridad, trabajadores y partidas auxiliares, pruebas de conservación y recuperación. |
| 7 | Panel de progreso por especie/variante/edición, logros, bloqueos, experimentos y costes. |
| 8 | Completar los once perfiles, mGBA y dependencias de conexión/intercambio. Validar cada ROM privada. |
| 9 | Transferencia, cobertura transversal, comparación de aprendizaje y validación integral de requisitos. |

Esta tabla asigna trabajo de especificación a hitos existentes, no declara implementaciones ni modifica condiciones de cierre. Priorizar la fase activa y conservar la documentación como referencia hasta que proceda implementar cada módulo.

## 7. Fuentes complementarias y verificación

- [Individual values](https://bulbapedia.bulbagarden.net/wiki/Individual_values), [Effort values](https://bulbapedia.bulbagarden.net/wiki/Effort_values), [Shiny Pokémon](https://bulbapedia.bulbagarden.net/wiki/Shiny_Pok%C3%A9mon): reglas genéticas y de esfuerzo de referencia.
- [Time Capsule](https://bulbapedia.bulbagarden.net/wiki/Time_Capsule) y [Trade](https://bulbapedia.bulbagarden.net/wiki/Trade): restricciones de intercambio entre generaciones.
- [Experience](https://bulbapedia.bulbagarden.net/wiki/Experience#Experience_underflow_glitch) y [glitches Gen I](https://bulbapedia.bulbagarden.net/wiki/List_of_glitches_in_Generation_I): desbordamiento de EXP y bloqueo de PC.

Referencias contrastadas documentalmente el 13/12/2026; no se han ejecutado pruebas de ROM ni cambiado código al incorporar esta especificación. Mantener ROM, partidas, estados, capturas y datos privados fuera del repositorio. Todas las acciones de juego pasan por controles originales; no se modifican ROM, RAM o partidas externamente para conseguir objetivos.
