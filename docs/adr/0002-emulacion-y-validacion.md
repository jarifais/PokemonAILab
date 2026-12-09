# ADR 0002 · Contrato de emulación y prueba reproducible

Aceptado para la fase 1 el 9 de diciembre de 2026.

## Contexto

La plataforma necesita enviar los mismos controles a diferentes ediciones y atribuir diferencias de resultados a condiciones observables. PyBoy ofrece avance por fotogramas, captura de pantalla, entradas de botones y lectura y escritura de archivos de estado mediante su API pública. [Documentación de PyBoy](https://docs.pyboy.dk/index.html)

## Decisión

El contrato de emulación define una superficie de pantalla y botones y una capacidad de laboratorio para estados y lecturas acotadas. El emulador consume pulsaciones y liberaciones junto con el número de fotogramas que debe avanzar. El contrato de aplicación carece de entradas para modificar memoria. El checkpoint lleva identidad de ROM y backend, y su restauración se valida dentro de la combinación ensayada.

La prueba sintética usa un pequeño programa original que muestra patrones de píxeles y reacciona a los botones. El ensayo comercial ejecuta un arranque aislado de Pokémon Rojo, comprueba la respuesta a los controles y compara secuencias desde el mismo estado. El informe indica la entrada usada, las condiciones iniciales, la secuencia de botones, el backend y los resultados de la repetición.

## Consecuencias

Una diferencia entre secuencias con el mismo punto de partida indica un problema de reproducción que debe investigarse. En fases posteriores se registrarán también reloj, semillas y configuración que afecten a los resultados. El adaptador de GBA implementará el mismo contrato con sus dimensiones y capacidades.
