# -*- mode: python ; coding: utf-8 -*-
# PyInstaller ayarı. Tek dosyalık .exe üretmek için:
#     pip install pyinstaller
#     pyinstaller lig_simulatoru.spec
# Çıktı: dist/Lig_Simulatoru.exe

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

a = Analysis(
    ["main.py"],
    pathex=[],
    datas=[("veri", "veri")] + collect_data_files("sv_ttk"),
    hiddenimports=collect_submodules("arayuz") + collect_submodules("oyun"),
    excludes=["pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Lig_Simulatoru",
    icon="veri/logo.ico",
    console=False,
    upx=True,
)
