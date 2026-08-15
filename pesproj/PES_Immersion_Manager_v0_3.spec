# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for PES Immersion Manager Prototype v0.3
# Build on Windows with:
#   pyinstaller --clean --noconfirm PES_Immersion_Manager_v0_3.spec

from PyInstaller.utils.hooks import collect_submodules

APP_NAME = 'PES_Immersion_Manager'
ENTRY_POINT = 'pes_immersion_manager_v0_3.py'

# Tkinter is part of the standard Python installation on normal Windows builds.
# The application currently has no external runtime data files.

hiddenimports = []

# If a future version introduces dynamically imported modules, add them here.
# Example:
# hiddenimports += collect_submodules('some_package')

analysis = Analysis(
    [ENTRY_POINT],
    pathex=['.'],
    binaries=[],
    datas=[],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
