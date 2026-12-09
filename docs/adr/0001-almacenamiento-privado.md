# ADR 0001 · Almacenamiento privado de ROM y ejecuciones

Aceptado para la fase 0 el 9 de diciembre de 2026.

## Contexto

El repositorio es público y la carpeta de trabajo se sincroniza. Las copias de cartuchos, BIOS, partidas, credenciales y recursos de terceros deben mantenerse fuera del material publicado. La operación habitual debe funcionar con una copia extraída por el usuario y sin conexión al GB Operator.

## Decisión

Playback exporta la copia con **Data → Backup Game**. El importador abre el archivo de origen para lectura, comprueba los datos básicos de cabecera y longitud y calcula SHA-256. La biblioteca se organiza por contenido para reconocer copias idénticas. La comprobación de cabecera identifica coincidencias de formato y tamaño. La procedencia del cartucho corresponde al usuario que aportó la copia. [Guía de datos de Playback](https://www.epilogue.co/support/playing-games/data-tab) · [Extensiones de juego y partida en Playback](https://www.epilogue.co/support/playing-games/transfer-saves)

Para GB y GBC se toma como referencia el tamaño declarado y la suma de cabecera. Para GBA se verifica la suma de cabecera y el rango admitido de tamaño de archivo. [Cabecera de cartucho en Pan Docs](https://github.com/gbdev/pandocs/blob/master/src/The_Cartridge_Header.md) · [Cabecera de cartucho en GBATEK](https://problemkaputt.de/gbatek.htm#gbacartridgeheader)

La raíz predeterminada en Windows es `%LOCALAPPDATA%\PokemonAILab\data`. Los datos gestionados se alojan en `roms/` y `runs/`. Cada validación comercial usa una copia de trabajo aislada de las partidas guardadas de origen. Se conserva el hash de la ROM para comprobar la identidad de la entrada y relacionarla con la evidencia.

## Consecuencias

El código puede revisarse y ejecutarse en CI con pruebas sintéticas. La validación comercial y sus artefactos se mantienen en el equipo del usuario. Antes de publicar un commit se inspeccionarán los archivos incluidos y los posibles secretos. Los futuros exportadores producirán informes con los campos que el usuario autorice.
