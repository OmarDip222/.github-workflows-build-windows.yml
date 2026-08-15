PES Immersion Manager — Save Analyzer v0.2

Esta es la siguiente prueba del proyecto.

Qué hace:
1. Abre BL00000000 o ML00000000.
2. Descifra el contenedor PES 2021 / Football Life 2026.
3. Detecta automáticamente BL o ML.
4. Lee la versión del juego.
5. Lee la descripción del save.
6. Extrae data.dat, header, logo, descripción y serial.
7. Exporta un informe JSON.

Probado conceptualmente con los dos saves proporcionados en esta conversación:
- ML00000000 -> ML / SP Football Life 2026 / "Liga Máster 01"
- BL00000001(1) -> BL / SP Football Life 2026 / "Ser una Leyenda 02"

IMPORTANTE:
Esta versión todavía no interpreta todos los campos internos de data.dat.
El siguiente desarrollo será mapear las estructuras de ML y BL para obtener
jugador, club, calendario, resultados, estadísticas y demás datos útiles.

REQUISITO:
Windows + Python 3.10+.
Ejecutar:
python pes_immersion_analyzer.py

La clave y el algoritmo de descifrado se basan en el proyecto público pesXdecrypter,
que documenta soporte para saves de PES 2021.
