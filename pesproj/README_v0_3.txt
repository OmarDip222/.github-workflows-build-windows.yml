PES IMMERSION MANAGER — PROTOTIPO v0.3

QUE HAY EN ESTA VERSION
- Interfaz de escritorio renovada.
- Boton DEMO para probar la UI sin tener un save a mano.
- Apertura y descifrado real de ML/BL de PES 2021 / Football Life 2026.
- Deteccion ML / BL, version, descripcion y tamanos internos.
- Extraccion de encryptHeader.dat, header.dat, description.dat, logo.png, data.dat y version.txt.
- Exportacion del informe JSON.
- Pestaña Data.dat con busqueda heuristica de cadenas ASCII y UTF-16LE.
- Registro de operaciones en la pestaña Logs.

COMO PROBAR EN WINDOWS
1. Instala Python 3.10 o superior.
2. Coloca todos los archivos de esta carpeta juntos.
3. Ejecuta Abrir_PES_Immersion.bat.
4. Pulsa DEMO para comprobar la interfaz.
5. Pulsa Abrir Save y selecciona ML00000000 o BL00000000 para probar el descifrado real.

ESTADO DEL PROYECTO
La capa de contenedor ya esta implementada. La heuristica de strings es solamente exploratoria.
NO debe interpretarse como un mapeo definitivo de jugadores, clubes, calendario, resultados o estadisticas.

SIGUIENTE FASE
Mapear la estructura binaria de data.dat por tipo de save:
- ML: jugador/manager, club, temporada, calendario, resultados, plantilla, estadisticas, mercado, etc.
- BL: jugador, club, temporada, atributos, partidos, historial, etc.

CREAR UN EXE DE WINDOWS
En un Windows con Python instalado:
    py -m pip install pyinstaller
    pyinstaller --noconsole --onefile --name PES_Immersion_Manager pes_immersion_manager_v0_3.py
El EXE aparecera en la carpeta dist.

NOTA
Este entorno no dispone de un toolchain Windows/PyInstaller, por lo que no se incluye un .exe nativo de Windows generado aqui. El prototipo esta preparado para empaquetarlo con el comando anterior.
