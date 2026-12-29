# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the offline SCIG desktop shell."""

from pathlib import Path


project_root = Path(SPECPATH).parent
icon_path = project_root / "desktop" / "assets" / "app.ico"
readme_path = project_root / "desktop" / "README.txt"

a = Analysis(
    [str(project_root / "desktop" / "main.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / "static"), "static"),
        (str(project_root / "desktop" / "assets" / "app.ico"), "desktop/assets"),
        (str(readme_path), "."),
    ],
    hiddenimports=[
        "uvicorn.logging",
        "uvicorn.loops.auto",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan.on",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "psycopg", "pg0"],
    noarchive=False,
    optimize=0,
)

# QtWebEngine ships a ~72 MB debug DevTools archive that is not needed for the
# workbench window.  Keep the regular resources and all runtime binaries.
a.datas = [
    item
    for item in a.datas
    if "qtwebengine_devtools_resources.debug.pak" not in str(item[0]).replace("\\", "/")
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SCIG",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(icon_path)],
    version=str(project_root / "desktop" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="SCIG",
)
