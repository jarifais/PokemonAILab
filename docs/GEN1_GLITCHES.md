# Glitches y experimentos especiales — Gen I

Este catálogo es un inventario de investigación, no una colección de éxitos propios ni instrucciones para escribir en el cartucho original. Referencias en [GEN1_SOURCES.md](GEN1_SOURCES.md). `documentado` = fuentes externas; `pendiente ES` = sin ejecución verificada sobre ROM original española. Todos los experimentos empiezan en una copia aislada.

| ID | Técnica | Aplicación | Estado y límites |
|---|---|---|---|
| GL-01 | Box trick | Recalcular estadísticas al nivel 100 | Mecánica documentada; bajo riesgo, pendiente ensayo ES. No altera DV. |
| GL-02 | Trainer-Fly / Mew glitch | Generar Mew u otras especies usando estado residual del combate | Documentado R/A/A; no demuestra automáticamente que su distribución DV sea completa. Puede alterar progreso o bloquear scripts. |
| GL-03 | Nivel 1 y underflow de EXP | Alcanzar nivel 100 con poca EXP en especies de curva medio-lenta | Documentado; no funciona igual con todas las curvas ni con cualquier cantidad de EXP. Verificar separado de maximización Stat EXP. |
| GL-04 | Encuentros superiores a 100 / caramelos hasta 255 | Explorar límite real de nivel y desbordamientos | Documentado para casos glitch; no es entrenamiento normal. Combatir puede devolver a 100; comprobar estabilidad y efectos antes de conservar. |
| GL-05 | MissingNo. y duplicación de objetos | Estudiar rarezas de costa y duplicación de objetos, p. ej. caramelos | Dependiente de edición, idioma, nombre y método; no asumir que el método del anciano funciona en Amarillo. Riesgo de datos del Hall de la Fama y otros estados. |
| GL-06 | Transformación doble de Ditto | Copiar DV de un objetivo, p. ej. Gyarados rojo compatible | Documentado; el Ditto salvaje debe usar Transformación dos veces; no basta con ver una transformación. Probar copia de DV perfectos como hipótesis separada, no asumir todo procedimiento. |
| GL-07 | Fossil Conversion Glitch | Generar una especie mediante el científico de Isla Canela, con ruta de regalo | Documentado en métodos distintos según ROM. Guía occidental usa ACE; versión Select japonesa no es directamente aplicable. Validación ES pendiente y riesgo elevado. |
| GL-08 | Doble tirada Torre Pokémon | Buscar Gastly/Haunter/Cubone shiny/perfectos | Peculiaridad natural, no requiere manipulación del guardado. Caso shiny externo documentado en 2026. Validar segunda tirada. |
| GL-09 | Variación RNG/lag y temporizado | Explorar combinaciones raras fuera de conjunto habitual | Documentado que cuadros extra pueden cambiar alcanzabilidad; no asegurar que todo shiny o perfecto sea obtenible así. |
| GL-10 | Cápsula del Tiempo y especies glitch | Investigar identificadores compatibles con especies Johto | Solo modo experimental; no introducir datos inválidos en colección canónica. No confundir con transferencia normal. |

## Fossil Conversion: objetivo y mecanismo

El laboratorio de Isla Canela almacena el identificador de especie del fósil pendiente. Cambiar ese identificador mediante un fallo in-game permite que el científico entregue otra especie. El Pokémon resultante pasa por un método de generación tipo regalo, que es interesante por sus DV. Ejemplo conceptual: preparar un fósil de Kabuto, alterar internamente el identificador de especie a Tauros mediante un glitch y recibir Tauros en lugar de Kabuto. No se afirma que se haya realizado en el proyecto.

Variantes:

- En Rojo/Verde/Azul **japoneses**, existe un método Select que desborda índices de inventario/equipo y utiliza datos del Pokémon para afectar al identificador de fósil. No extrapolar ese fallo de interfaz a versiones occidentales.
- Para Rojo/Azul occidentales existe documentación que usa ejecución arbitraria de código dentro del juego (ACE) para modificar el identificador. Blue Moon Falls incluye herramienta para parametrizar el método por especie en versiones soportadas. No asumir que sus direcciones, ítems o secuencias son válidos en ROM española. La misma guía advierte limitaciones de Amarillo. [S22, S23]
- La literatura plantea la obtención de cualquier especie Kanto y ciertas especies Johto vía identificadores glitch/intercambio. El objetivo de 151 especies con ambas variantes es una meta a validar, no una garantía de cobertura para cada ROM ni de legalidad oficial. Celebi y otras especies fuera de Kanto no forman parte del objetivo Gen I.

No importar un guardado inglés de ejemplo al cartucho español ni inyectar bytes directamente y contabilizarlo como glitch descubierto. Si se estudia ACE, documentar exactamente el origen del programa interno y cada entrada; obtener consentimiento del propietario antes de usarlo en una colección considerada canónica. Etiquetar la procedencia `in_game_ace` y mantenerla separada de `ordinary`.

## Protocolo común de seguridad

1. Hash de ROM y guardado originales; mantenerlos inmutables y respaldados. No publicar ROM, guardados ni datos personales de OT sin autorización.
2. Clonar a entorno temporal sin acceso de escritura al cartucho ni al guardado canónico.
3. Guardar checkpoint previo y ruta de recuperación; limitar acciones, duración y almacenamiento. Registrar vídeo opcional y secuencia de entradas completa.
4. Comprobar objetivo y efectos secundarios: inventario, equipo, cajas, mapas, progreso, estabilidad, checksum del guardado, persistencia tras reiniciar. Probar intercambio solo con copia de la partida receptora.
5. Reproducir desde estado independiente; si no reproduce, conservar como observación no confirmada. Clasificar riesgo bajo/medio/alto y procedencia. No promocionar un resultado a colección canónica automáticamente. Un glitch con efectos colaterales no es benigno por conseguir el Pokémon deseado.

## Criterio de descubrimiento autónomo

Separar experimentos guiados por conocimiento previo (la lista anterior) de exploración ciega. Un hallazgo es nuevo para el agente si no estaba disponible en sus datos; es nuevo para la comunidad solo tras revisión externa suficiente. Registrar hipótesis, control negativo, condición de reproducción, límites de versiones y evidencia. Evitar premiar corrupción, cuelgues o lectura privilegiada como logros de juego.
