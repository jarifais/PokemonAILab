# Fuentes y trazabilidad — Gen I

Consulta: 13 de diciembre de 2026. Las referencias externas sirven para formular requisitos y pruebas; no certifican los binarios españoles. En la implementación, fijar revisión/commit de cada fuente de código y registrar el hash de la ROM ensayada. No copiar código ni datos con licencia incompatible sin revisión. Los enlaces son referencias de investigación, no dependencias de ejecución.

| ID | Fuente y alcance |
|---|---|
| S01 | [Bulbapedia: Individual values](https://bulbapedia.bulbagarden.net/wiki/Individual_values): cuatro DV, PS derivado, fórmulas, correlación RNG. |
| S02 | [Blue Moon Falls: Shiny basics](https://bluemoonfalls.com/pages/shinies/shiny-basics): criterio DV shiny y probabilidades de referencia. |
| S03 | [Bulbapedia: Pokémon data structure (Generation I)](https://bulbapedia.bulbagarden.net/wiki/Pokemon_data_structure_in_Generation_I): bytes, EXP, Stat EXP y estadísticas almacenadas. |
| S04 | [Bulbapedia: Effort values](https://bulbapedia.bulbagarden.net/wiki/Effort_values): Stat EXP, vitaminas, nivel 100, saturación. |
| S05 | [pret/pokered: Pikachu base stats](https://github.com/pret/pokered/blob/master/data/pokemon/base_stats/pikachu.asm): bases 35/55/30/90/50 en ROM de referencia. |
| S06 | [Bulbapedia: Box trick](https://bulbapedia.bulbagarden.net/wiki/Box_trick): recálculo de atributos al utilizar el PC. |
| S07 | [Bulbapedia: Shiny Pokémon](https://bulbapedia.bulbagarden.net/wiki/Shiny_Pok%C3%A9mon) y [List of unobtainable Shiny Pokémon](https://bulbapedia.bulbagarden.net/wiki/List_of_unobtainable_Shiny_Pok%C3%A9mon): shininess Gen II, métodos Gen I, excepción Torre. |
| S08 | [Bulbapedia: Time Capsule](https://bulbapedia.bulbagarden.net/wiki/Time_Capsule) y [Transfer](https://bulbapedia.bulbagarden.net/wiki/Transfer): compatibilidad y barrera Gen II–III original. |
| S09 | [Glitch City Wiki, archivo: RNG correlation (Generation I)](https://nintyconservation.github.io/glitchcity.wiki/glitchcity.wiki/RNG_correlation_(Generation_I).html): modelo de correlación, orden de llamadas, rangos y lag excepcional. |
| S10 | [pret/pokered: Random_](https://github.com/pret/pokered/blob/master/engine/math/random.asm): rDIV, suma/resta con acarreo. |
| S11 | [pret/pokered: wild encounters](https://github.com/pret/pokered/blob/master/engine/battle/wild_encounters.asm): filtro de aparición, Add/Sub y repelente. |
| S12 | [pret/pokered: Ruta 1](https://github.com/pret/pokered/blob/master/data/wild/maps/Route1.asm) y [probabilidades de ranuras](https://github.com/pret/pokered/blob/master/data/wild/probabilities.asm): tabla concreta y pesos. |
| S13 | [pret/pokered: battle core](https://github.com/pret/pokered/blob/master/engine/battle/core.asm): funciones de inicialización y generación DV del enemigo, tratamiento de fantasmas. [Repositorio](https://github.com/pret/pokered). |
| S14 | [Smogon: All About Stats, Training, and Breeding in RBY/GSC](https://www.smogon.com/ingame/guides/rby_gsc_stats): aproximación de cobertura RNG, entrenamiento. No usar la cifra aproximada como prueba absoluta; contrastar con S09. |
| S15 | [Blue Moon Falls: Generation 1 Shiny Hunting](https://bluemoonfalls.com/pages/shinies/gen-1-shiny-hunting), [Bulbapedia: In-game trade](https://bulbapedia.bulbagarden.net/wiki/In-game_trade): catálogo de métodos y DV aleatorios en intercambios NPC Gen I. La lista BMF incluye versiones japonesas que se han excluido del catálogo occidental de este paquete; complementar con S07/S16 para Torre. |
| S16 | [Porygondolier: We Were Wrong! Newly Discovered Shinies in Pokemon Red/Blue](https://www.youtube.com/watch?v=2s6QxW-3BcE), [Distant Arcade: hallazgo en copia original](https://distantarcade.co.uk/porygondolier-found-a-wild-shiny-pokemon-in-an-original-copy-of-pokemon-red/): Gastly, segunda tirada, 5.979 encuentros. Se ha consultado la información publicada; no se ha reproducido íntegramente el vídeo ni la captura. |
| S17 | [Bulbapedia: Mew glitch](https://bulbapedia.bulbagarden.net/wiki/Mew_glitch): Trainer-Fly, especie y nivel; no demuestra probabilidad uniforme de DV. |
| S18 | [Bulbapedia: European language event distributions Gen I](https://bulbapedia.bulbagarden.net/wiki/List_of_European_language_event_Pokemon_distributions_in_Generation_I): Madrid 2000, combinaciones históricas, Mew de Consola Virtual 2016. |
| S19 | [Project Pokémon: Nintendo Power MARIO Mew](https://projectpokemon.org/home/forums/topic/48662-1998-nintendo-power-mario-mew-distribution/) y [WikiDex: eventos Gen I](https://www.wikidex.net/wiki/Lista_de_eventos_de_la_primera_generaci%C3%B3n): evidencia histórica y procedencia. |
| S20 | [Bulbapedia: game-based distributions Gen I](https://bulbapedia.bulbagarden.net/wiki/List_of_game-based_Pokemon_distributions_in_Generation_I) y [Serebii: Stadium prizes](https://www.serebii.net/stadium/prizes.shtml): premios y movimientos especiales. |
| S21 | [Smogon: RBY Mechanics Guide](https://www.smogon.com/rb/articles/rby_mechanics_guide), [Critical Hits](https://www.smogon.com/rb/articles/critical_hits), [Understanding RBY mechanics](https://www.smogon.com/articles/understanding-rby-mechanics): diferencias de combate y perfiles competitivos. No confundir simulación con cartucho ES. |
| S22 | [Blue Moon Falls: Generation 1 Shiny Tool](https://bluemoonfalls.com/pages/tools/gen-1-shiny-tool): inferencia por estadísticas y Fossil Conversion occidental con ACE, limitaciones de Amarillo. |
| S23 | [Glitch City Wiki, archivo: Fossil conversion (Japanese)](https://nintyconservation.github.io/glitchcity.wiki/glitchcity.wiki/Fossil_conversion_glitch_(Japanese).html), [Bulbapedia: Select glitches](https://bulbapedia.bulbagarden.net/wiki/Select_glitch): método japonés, no extrapolar. |
| S24 | [Bulbapedia: List of Transform glitches](https://bulbapedia.bulbagarden.net/wiki/List_of_Transform_glitches): doble Transformación. |
| S25 | [Bulbapedia: List of glitches in Generation I](https://bulbapedia.bulbagarden.net/wiki/List_of_glitches_(Generation_I)), [Experience](https://bulbapedia.bulbagarden.net/wiki/Experience): niveles anómalos y underflow. |
| S26 | [einstein95/pokered-es](https://github.com/einstein95/pokered-es): candidato de desensamblado español Rojo/Azul; comprobar que coincida con ROM local antes de usar direcciones. No se ha inspeccionado su código en detalle. |
| S27 | [OpenAI: Iterating Development Workflows with Codex](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex): uso de AGENTS.md y documentación persistente. |

## Grados de evidencia

- **Requisito confirmado:** decisión del propietario, no evidencia científica por sí sola.
- **Documentado externamente:** fuente de referencia consultada; contrastar con binario local.
- **Derivado:** resultado matemático de fórmulas/condiciones explícitas; probar aritmética e hipótesis.
- **Hipótesis:** resultado posible que necesita experimento o análisis exhaustivo.
- **Verificado ES:** reservado a un ensayo reproducible, con hash exacto de ROM española y trazas. No se asigna a ninguna prueba de emulador en este paquete.

La cobertura del catálogo se ha deduplicado aritméticamente a partir de las listas documentadas; no se han enumerado estados del RNG real ni ejecutado partidas. Los recuentos por especie son del catálogo y no una prueba exhaustiva de imposibilidad para el resto.
