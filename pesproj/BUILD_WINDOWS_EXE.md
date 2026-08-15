# PES Immersion Manager v0.3 — Build de EXE para Windows

## 1. Requisitos

- Windows 10/11 de 64 bits recomendado.
- Python 3.10 o superior instalado desde python.org.
- Acceso a Internet durante la primera compilación para instalar PyInstaller.

PyInstaller debe ejecutarse en el sistema operativo de destino: para obtener un `.exe` de Windows, realiza la compilación en Windows.

## 2. Estructura

Mantén estos archivos en la misma carpeta:

```text
pesproj/
├─ pes_immersion_manager_v0_3.py
├─ pes_immersion_analyzer.py
├─ PES_Immersion_Manager_v0_3.spec
├─ Compilar_EXE_Windows.bat
├─ Abrir_PES_Immersion.bat
├─ Abrir_Analizador.bat
└─ README_v0_3.txt
```

El programa v0.3 no necesita actualmente copiar `README`, iconos ni DLL externas dentro del EXE: la interfaz usa Tkinter y las demás dependencias son de la biblioteca estándar de Python.

## 3. Compilación automática

La opción más sencilla es hacer doble clic en:

```text
Compilar_EXE_Windows.bat
```

El script:

1. Comprueba el Python Launcher (`py`).
2. Actualiza `pip`.
3. Instala/actualiza PyInstaller.
4. Elimina `build/` y `dist/` anteriores.
5. Ejecuta el archivo `PES_Immersion_Manager_v0_3.spec`.
6. Comprueba que exista `dist/PES_Immersion_Manager.exe`.

## 4. Compilación manual

Abre CMD o PowerShell en la carpeta del proyecto:

```bat
py -3 -m pip install --upgrade pyinstaller
py -3 -m PyInstaller --clean --noconfirm PES_Immersion_Manager_v0_3.spec
```

Resultado esperado:

```text
dist\PES_Immersion_Manager.exe
```

## 5. Prueba del EXE

Ejecuta:

```text
dist\PES_Immersion_Manager.exe
```

La aplicación se construye como `windowed` (`console=False`), por lo que no abre una consola negra junto a la interfaz.

Prueba en este orden:

1. Botón **Demo**.
2. Botón **Abrir Save** con un save ML real.
3. Botón **Abrir Save** con un save BL real.
4. Pestaña **Save Info**.
5. Pestaña **Data.dat**.
6. **Exportar JSON**.
7. **Extraer save descifrado**.

## 6. Si el EXE falla al abrir

Como el build usa `console=False`, para depurar conviene generar temporalmente una versión con consola.

En el `.spec`, cambia:

```python
console=False,
```

por:

```python
console=True,
```

y vuelve a ejecutar:

```bat
py -3 -m PyInstaller --clean --noconfirm PES_Immersion_Manager_v0_3.spec
```

La ventana de consola mostrará el traceback real.

Otra opción rápida para comprobar imports es ejecutar primero el `.py` directamente:

```bat
py -3 pes_immersion_manager_v0_3.py
```

## 7. Por qué usamos `.spec`

El archivo `.spec` deja fijada la configuración del empaquetado y permite incorporar posteriormente iconos, archivos de datos, DLLs o imports dinámicos sin mantener un comando enorme. PyInstaller ejecuta el `.spec` como configuración Python y, en modo one-file, integra los componentes dentro de un único ejecutable.

Documentación oficial:

https://pyinstaller.org/en/stable/spec-files.html
https://pyinstaller.org/en/stable/usage.html

## 8. Importante sobre `--onefile`

Este prototipo usa un EXE único. PyInstaller comprime sus componentes dentro del ejecutable y los extrae temporalmente al arrancar. Por eso, cualquier archivo de datos que en el futuro queramos modificar durante la ejecución no debería tratarse como un archivo persistente embebido; para configuración editable convendrá utilizar `%APPDATA%` o una carpeta externa.

## 9. Próximo empaquetado recomendado

Cuando la aplicación pase de prototipo a beta:

- añadir `icon.ico`;
- añadir información de versión de Windows;
- firmar digitalmente el EXE si se va a distribuir;
- crear un instalador (`Inno Setup` o similar);
- separar datos de usuario de los recursos empaquetados;
- probar el EXE en un Windows limpio sin Python instalado.
