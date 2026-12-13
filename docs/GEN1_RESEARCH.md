# Investigación técnica — Pokémon de primera generación

Fecha: 2026-12-13. Ámbito: R/A/A = Rojo, Azul, Amarillo; Gen II = Oro, Plata, Cristal. Fuentes identificadas por Sxx en [GEN1_SOURCES.md](GEN1_SOURCES.md). No confundir documentación externa con validación en los cartuchos del proyecto.

## 1. Genética: DV, no seis IV modernos

En Gen I se almacenan cuatro valores individuales (DV, pronunciado «de-uve»): ataque A, defensa D, velocidad V, especial E. Cada uno tiene 4 bits y va de 0 a 15. Especial es una sola estadística ofensiva y defensiva. El DV de PS es derivado:

```text
HP_DV = 8*(A & 1) + 4*(D & 1) + 2*(V & 1) + (E & 1)
byte_AD = 16*A + D
byte_VE = 16*V + E
A = byte_AD >> 4; D = byte_AD & 15
V = byte_VE >> 4; E = byte_VE & 15
```

Dos bytes almacenan las 16^4 = 65.536 combinaciones posibles (2^16). Esto es capacidad de representación, no garantía de que un encuentro concreto pueda generar todas. Un perfecto tiene A=D=V=E=15, PS=15, bytes FF FF. Los DV no cambian por nivel, combate, vitaminas, evolución normal o intercambio ordinario Gen I–II. Glitches pueden ser excepciones y deben etiquetarse. [S01–S03]

Gen II divide especial en ataque y defensa especiales, pero ambos comparten DV. Gen III introduce seis IV de 0 a 31, naturalezas y EV distintos. No aplicar mecánicas modernas a R/A/A.

## 2. Cálculo de estadísticas y deducción por pantalla

La estadística base B está almacenada en el juego y es común a la especie; no es una estadística individual ni un valor ficticio. En Gen I se combina con DV, nivel L y experiencia de estadísticas S correspondiente. Fórmula en aritmética entera para niveles normales 1–100 y datos válidos:

```text
q(S) = min(255, ceil(sqrt(S))) // 4
core(B, DV, S, L) = ((2*(B + DV) + q(S))*L) // 100
PS máximos = core(B_PS, DV_PS, S_PS, L) + L + 10
Otra estadística = core(B, DV, S, L) + 5
```

`//` representa división entera hacia abajo. Implementar la raíz superior con aritmética entera, no flotantes. La saturación en 255 refleja el término máximo de 63. Contrastar el algoritmo exacto con código y ROM antes de certificar el módulo. No utilizar estos cálculos para valores glitch fuera de dominio sin perfil específico. [S01, S03, S04]

Ejemplo Pikachu Gen I, bases PS=35, A=55, D=30, V=90, E=50 [S05]. Al nivel 50 y sin entrenamiento:

```text
ataque visible = 55 + DV_ataque + 5
si ataque visible = 72: DV_ataque = 72 - 55 - 5 = 12
si ataque visible = 75: DV_ataque = 15 (perfecto en ataque)
PS máximos = 35 + DV_PS + 60
```

Esto **solo se simplifica así a nivel 50, S=0**. Para otros niveles, aplicar la fórmula general. Para un ejemplar recién obtenido y S=0, las estadísticas máximas de resumen permiten deducir exactamente los cuatro DV a partir del nivel 50 (cada incremento de DV aumenta el término previo al redondeo en al menos una unidad). Niveles inferiores pueden ser ambiguos; verificar PS como restricción adicional. No usar PS actuales, estadísticas modificadas durante batalla ni valores cacheados tras entrenamiento sin recalcular.

### Método sin leer RAM ni guardado

1. Identificar especie, edición, nivel y estadísticas visibles (PS máximos, no actuales).
2. Establecer S por procedencia: cero en captura salvaje nueva sin entrenamiento; verificar otras procedencias, no asumirlo tras intercambio de un ejemplar entrenado.
3. Enumerar DV 0–15 para cada atributo; conservar candidatos que produzcan el valor observado. Cruzar las combinaciones con el PS derivado.
4. Si hay una sola combinación, clasificar exactamente. Si todas las compatibles cumplen un predicado (shiny o perfecto), puede certificarse ese predicado aun sin conocer todos los DV. Si ninguna lo cumple, descartar ese objetivo concreto. En cualquier otro caso, estado `AMBIGUOUS`.
5. En una rama de ensayo reversible, aumentar niveles con caramelos raros sin combatir y volver a observar. Intersectar candidatos. No gastar un objeto irreversible sin política de recursos; no confundir una rama de ensayo con la línea canónica de captura.
6. Si S es desconocida, mantener intervalos/candidatos y declarar incertidumbre. No deducir DV exacto a partir de fuerza actual sin controlar S.

El lector RAM/SAV puede ser un **oráculo de evaluación separado**, opcional y de solo lectura; no alimentar al agente del experimento ciego. La observación visual y las acciones de mando son el modo base de investigación. Mantener separados descubrimiento sin acceso al código, estudio de código de referencia y validación instrumentada.

## 3. EXP de nivel frente a experiencia de estadísticas

- EXP de nivel: acumulada para alcanzar el siguiente nivel, visible en el menú, curva dependiente de especie. Un caramelo raro incrementa el nivel y ajusta EXP; no otorga Stat EXP.
- Stat EXP: cinco acumuladores ocultos independientes de 16 bits (PS, ataque, defensa, velocidad, especial), de 0 a 65.535 cada uno. Empiezan a cero en una captura salvaje normal. No hay un límite global de 510 ni de 252 por atributo como en generaciones modernas. [S03, S04]

Derrotar Pokémon elegibles aporta EXP y Stat EXP basada en las estadísticas base del adversario; aplicar reparto, participación, Repartir EXP y casos propios de la edición conforme a pruebas. Las vitaminas aportan 2.560 al atributo correspondiente si se cumplen sus restricciones; umbral de uso 25.600, no equivalen a entrenamiento completo. Caramelos sí elevan estadísticas al aumentar L y recalcular la fórmula, pero no suman S.

Nivel 100 no bloquea la acumulación de Stat EXP en Gen I. Para actualizar estadísticas tras combates sin subida de nivel, depositar en PC y retirar (box trick). También se recalculan en otros eventos como subida de nivel/evolución, no extrapolar a todos los eventos. [S04, S06]

### Ejemplo cuantitativo de Pikachu perfecto

| Atributo | Base | Nivel 50 S=0 | Nivel 50 S máx. | Nivel 100 S=0 | Nivel 100 S máx. |
|---|---:|---:|---:|---:|---:|
| PS | 35 | 110 | 141 | 210 | 273 |
| Ataque | 55 | 75 | 106 | 145 | 208 |
| Defensa | 30 | 50 | 81 | 95 | 158 |
| Velocidad | 90 | 110 | 141 | 215 | 278 |
| Especial | 50 | 70 | 101 | 135 | 198 |

Ejemplo: dos Pikachu con DV idénticos, uno capturado al nivel 5 y entrenado hasta 50, otro capturado al 50, pueden diferir en sus estadísticas porque el primero acumuló S. Los dos tienen el mismo techo final. Llegar a nivel 100 desde un nivel bajo puede dar más oportunidades de combatir, pero el número de niveles no determina S: importan adversarios, reparto y número de combates. Capturar alto facilita diagnóstico y ahorra EXP; capturar bajo no aumenta el potencial genético.

**Distinción importante:** una estadística máxima visible no demuestra necesariamente S=65.535. Con esta fórmula, q=63 ya desde S=63.002; y los redondeos a niveles menores pueden ocultar más diferencias. Registrar por separado `max_visible_stats` y `stat_exp_saturated`. Al nivel 100, Pikachu perfecto con 208 en ataque ha alcanzado el techo visible de ese atributo, no necesariamente 65.535 de S. 

## 4. Shiny de segunda generación latente en primera

En Gen I no hay indicador nativo ni sprites shiny diferenciados. Gen II decide el color por DV. Al transferir un Pokémon de Kanto a Oro/Plata/Cristal con los DV correctos, mostrará la variante shiny. [S01, S07]

```text
is_perfect = A == D == V == E == 15
is_shiny_gen2 = D == V == E == 10 and A in {2,3,6,7,10,11,14,15}
```

Los ocho shinies posibles son bytes AD = 2A, 3A, 6A, 7A, AA, BA, EA, FA y VE = AA (hexadecimal). DV_PS = 0 u 8 según paridad de A. Nunca coincide con perfecto. El Gyarados rojo del Lago de la Furia de Gen II puede pasar a Gen I si cumple restricciones de Cápsula del Tiempo y recuperar su apariencia roja al volver. También Pokémon Stadium 2 puede mostrar shininess de cartuchos Gen I con equipo compatible; no es obligatorio para el laboratorio. [S07, S08]

### Probabilidades de referencia (uniformidad e independencia)

| Objetivo | Combinaciones | Probabilidad | Esperanza geométrica |
|---|---:|---:|---:|
| Perfecto | 1 | 1/65.536 = 0,0015258789 % | 65.536 intentos |
| Shiny | 8 | 1/8.192 = 0,01220703125 % | 8.192 intentos |
| Uno de los dos | 9 | 9/65.536 ≈ 0,0137329 % | ≈ 7.282 intentos |

Probabilidad acumulada tras n intentos independientes: `1-(1-p)^n`. La esperanza no es garantía; los intentos restaurados desde un estado idéntico con entradas idénticas no son independientes. Medir diversidad, tasa por método y coste de generación, captura, verificación. Mewtwo, aves y Snorlax tienen probabilidades teóricas de referencia, no un número garantizado de reinicios. Para tener ambas variantes de una especie única, usar partidas independientes o intercambios sin perder la primera. No contabilizar clones como segunda variante.

## 5. RNG y genética restringida de encuentros salvajes

Fuentes directas de referencia: `pret/pokered/engine/math/random.asm`, `engine/battle/wild_encounters.asm`, `data/wild/probabilities.asm`, `data/wild/maps/Route1.asm`, `engine/battle/core.asm`; descripción matemática en S09. [S09–S13]

El RNG utiliza dos bytes de estado (`hRandomAdd`, `hRandomSub`), un registro hardware divisor `rDIV` (incrementa a 16.384 Hz en GB normal) y el acarreo del procesador. La actualización incluye una suma con acarreo al primero y una resta con préstamo al segundo, módulo 256; las dos lecturas del divisor pueden ocurrir en instantes distintos. No es una máquina que toma cuatro números independientes ni se limita a sumar una constante fija.

En pasos válidos de encuentros normales:

1. El motor lee `hRandomAdd` y lo compara con la tasa de la zona. Si es menor, admite el encuentro (salvo otras restricciones, repelente, movimiento, etc.). En Ruta 1 de Rojo/Azul de referencia, tasa 25, valores 0–24, 25/256 ≈ 9,77 % teórico por paso elegible. No es probabilidad por fotograma.
2. Lee el **otro byte de estado**, `hRandomSub`, para seleccionar una de diez ranuras de especie y nivel. No confundirlo con una nueva extracción consecutiva del mismo flujo de `hRandomAdd`.
3. Para el flujo usual de números de suma, hay una actualización intermedia debida a temporizado/lag y luego dos llamadas para los DV: primero VE, después AD; se almacenan como AD, VE.
4. Las tres observaciones relevantes están correlacionadas porque el divisor y el estado evolucionan con un temporizado estrecho. El requisito del paso 1 recorta el conjunto de estados que pueden alcanzar el paso 3. De ahí que muchas parejas de bytes no se produzcan en la ruta normal.

### Tabla de ranuras de Ruta 1 (Rojo/Azul de referencia)

| hRandomSub | Especie | Nivel |
|---|---|---:|
| 0–50 | Pidgey | 3 |
| 51–101 | Rattata | 3 |
| 102–140 | Rattata | 3 |
| 141–165 | Rattata | 2 |
| 166–190 | Pidgey | 2 |
| 191–215 | Pidgey | 3 |
| 216–228 | Pidgey | 3 |
| 229–241 | Rattata | 4 |
| 242–252 | Pidgey | 4 |
| 253–255 | Pidgey | 5 |

Ejemplo de selección: Add=17 (encuentro admitido); Sub=30 (Pidgey nivel 3). Son dos estados distintos. Un ejemplo **puramente de decodificación**, no una traza ejecutada: si posteriormente VE=236 (EC hex) y AD=118 (76 hex), se obtendría A=7, D=6, V=14, E=12, PS_DV=8. No se afirma que 17/30 produzcan esa pareja en el hardware. Los ejemplos previos de sumas 100/119/138 y del número 51 no eran trazas verificadas y no deben convertirse en fixtures de integración.

Ejemplo de restricción real documentada para tasa 25 y temporizado habitual: si VE=0, el byte AD queda en dos rangos estrechos, 13–26 o 141–154; no vale cualquier AD. El trabajo técnico de S09 documenta el patrón de correlación y la posibilidad de cuadros adicionales de lag que alteran el conjunto alcanzable. La estimación de 6.400 (25*256) combinaciones para tasa 25 es un modelo aproximado de cobertura, no un censo exacto por edición/especie ni un máximo probado. La afirmación «ningún encuentro de hierba/cueva/surf puede ser perfecto o shiny en cualquier circunstancia» es demasiado fuerte: tratar la restricción como normal/documentada, conservar evidencia de excepciones y no declarar imposibilidad universal sin análisis exhaustivo de temporizado. [S09, S14]

### Por qué otros métodos son mejores

Los estáticos, regalos, premios, intercambios NPC y pesca no tienen la misma secuencia condicionada de encuentros por paso. La literatura documenta posibilidad de cualquier combinación en estos métodos ordinarios; no se deduce únicamente de que el Pokémon esté garantizado (la pesca puede fallar). Las probabilidades uniformes son un modelo de trabajo, sujeto a verificación por método y ROM. [S01, S07, S15]

### Excepción: Torre Pokémon

Los encuentros de la Torre Pokémon tienen una peculiaridad de doble generación de DV en el flujo de identificación del fantasma, asociada al Scope Silph. Con el objeto necesario para identificar/capturar, la segunda tirada permite combinaciones antes excluidas. Gastly, Haunter y Cubone son objetivos; Gengar y Marowak por evolución. No afirmar que se trata de una función intencionada ni que el objeto por sí solo cambia la genética de cualquier Pokémon. Registrar tiradas intermedia y final y verificar el camino exacto en cada edición. [S07, S16]

Caso externo: Porygondolier documentó un Gastly en un cartucho de Pokémon Rojo tras 5.979 encuentros, reportado en 2026. Vídeo del autor: https://www.youtube.com/watch?v=2s6QxW-3BcE . Confirmación secundaria en S16. El Gastly se identifica por sus DV o al pasarlo a Gen II, no por el color en Rojo. El enlace anterior de la conversación no se utiliza como prueba verificada. No se ha reproducido el hallazgo en la ROM española.

## 6. Eventos especiales, Mew y transferencias

Distinguir distribución oficial, regalo interno, encuentro estático, premio del casino, intercambio NPC, intercambio entre jugadores, origen Gen II, glitch y edición externa. No falsificar procedencia ni OT/ID.

- Mew #151 no se obtiene por desarrollo normal de R/A/A; se distribuyó oficialmente o puede obtenerse por errores del juego. El glitch Trainer-Fly/Mew utiliza el estado residual de una batalla y la estadística Especial para determinar especie; no asumir que por sí mismo garantiza diversidad genética total. [S17]
- Madrid, 14-07-2000: distribución documentada; DV A=6, D=4, V=3, E=8 y PS=2. En registros de otras distribuciones históricas, A=10, D=1, V=12, E=5, PS=5. Ninguna de ambas es shiny o perfecta. El concurso de Nintendo Power tuvo 151 ganadores; se anunció a finales de 1998, con distribución histórica 1998–1999 según registros. No confundir la cantidad de ganadores con el tamaño total de todas las distribuciones. [S18, S19]
- Los Mew de Consola Virtual de 2016 con todos los DV=15 son una excepción documentada; no confundir con cartuchos físicos españoles de 2000. No afirmar que todos los Mew oficiales de todo tiempo son no perfectos, ni que ningún otro evento español pudo existir. Madrid es el evento español de cartucho identificado en los registros revisados. Una distribución histórica no es un método repetible hoy ni genera automáticamente acceso a Mew.
- Un Mew obtenido por glitch tiene procedencia distinta de uno de evento; no obtiene legitimidad oficial por compartir especie, movimientos o DV. Buscar las dos variantes mediante fósiles u otros procedimientos in-game solo cuando se valide. No falsificar entrenador original/ID para aparentar un evento.
- Cápsula del Tiempo: intercambio bidireccional Gen I–II de especies y movimientos compatibles (sin movimientos Gen II hacia Gen I). Los DV se conservan; comprobar compatibilidad de idiomas, evolución por intercambio y restricciones. No hay transferencia oficial directa de cartuchos originales Gen II a Gen III. Transferencia de conocimiento del agente no equivale a transferencia de individuos. [S08]
- Pokémon Stadium: regalos de iniciales, Eevee, fósiles, Hitmonlee/Hitmonchan y Psyduck con Amnesia, además de posibilidad de enseñar Surf a Pikachu. No presupone disponibilidad de hardware o emulador N64. [S20]

## 7. Combate en Gen I: diferencias importantes

Especial unificado; clase física/especial por tipo (no por movimiento individual); sin habilidades, naturalezas ni objetos equipados; hay objetos de bolsa en aventura, no confundir con reglas competitivas. Golpe crítico normal depende de velocidad base (aprox. `floor(BaseSpeed/2)/256`, no velocidad actual ni nivel). Foco Energía en cartuchos de referencia reduce críticos por un bug; movimientos con alto índice crítico requieren tratamiento especial. Hiperrayo evita recarga tras KO y tiene otras excepciones de RBY (p. ej. romper Sustituto o fallar, según perfil documentado). Sueño consume el turno de despertar; congelación generalmente no se cura espontáneamente; parálisis altera velocidad y puede impedir acción; atrapamiento parcial impide acciones bajo determinadas condiciones. Precisión nominal 100 % puede fallar 1/256 en muchos movimientos; no universalizar a Swift/otros casos especiales. Explosión y Autodestrucción requieren fórmula propia. Diferenciar reglas y errores reales de cartucho de las cláusulas competitivas (Sleep Clause, Freeze Clause, prohibición de evasión, OHKO, combate infinito, etc.). [S21]

## 8. Correcciones de la conversación que no deben perderse

| Afirmación inicial/imprecisa | Formulación válida |
|---|---|
| Gen I carece de shiny y no se puede detectar | No lo muestra; sí se identifica genética compatible con Gen II |
| Hay que llegar a 100 para conocer DV | A partir de 50, con S=0, es posible; niveles bajos requieren candidatos |
| Base de ataque «teórica» | Dato real de especie en ROM |
| Los caramelos no suben atributos | Sí por nivel/recalculo; no aportan Stat EXP |
| Al 100 ya no mejora | Stat EXP sigue acumulándose; PC recalcula |
| Capturar bajo garantiza más potencial | Solo cambia trayectoria de entrenamiento, no el techo genético |
| 208 de ataque en Pikachu prueba S=65535 | Prueba techo visible bajo condiciones dadas, no saturación exacta |
| Genética siempre independiente y uniforme | Capacidad de 65.536 no garantiza distribución ni alcanzabilidad |
| Segundo número de especie es otra extracción de Add | Se usa el byte de estado Sub |
| Todos los encuentros salvajes están bloqueados | Restricción habitual de encuentros por paso; pesca y Torre son excepciones; temporizado inusual pendiente |
| Mew glitch asegura perfecto/shiny | La especie puede forzarse; genética y método necesitan demostración |
| Fósil japonés es igual al español | Select glitch japonés distinto; ACE occidental depende de versión e idioma |
| No hubo nunca Mew oficial perfecto | Existen Mew perfectos de Consola Virtual en 2016; no aplicables a cartucho original |
| 87 especies comprobadas individualmente | Catálogo bibliográfico de 62 directas + 25 evoluciones; no experimentos propios |
