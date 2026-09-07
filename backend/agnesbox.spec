# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

block_cipher = None

ROOT_DIR = Path(SPECPATH).parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = BACKEND_DIR / "frontend"
VENV_DIR = BACKEND_DIR / "venv"
SITE_PACKAGES = VENV_DIR / "Lib" / "site-packages"

a = Analysis(
    [str(BACKEND_DIR / "run.py")],
    pathex=[str(BACKEND_DIR), str(SITE_PACKAGES)],
    binaries=[],
    datas=[
        (str(FRONTEND_DIR), "frontend"),
        (str(ROOT_DIR / "config"), "config"),
    ],
    hiddenimports=[
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "uvicorn.lifespan.off",
        "uvicorn.lifespan.onoff",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.http.httptools_impl",
        "uvicorn.protocols.websockets.wsproto_impl",
        "uvicorn.protocols.websockets.websockets_impl",
        "uvicorn.websockets",
        "fastapi",
        "fastapi.exceptions",
        "fastapi.middleware",
        "fastapi.middleware.cors",
        "fastapi.staticfiles",
        "fastapi.responses",
        "starlette",
        "starlette.exceptions",
        "starlette.middleware",
        "starlette.middleware.cors",
        "starlette.staticfiles",
        "starlette.responses",
        "pydantic",
        "pydantic_settings",
        "sqlalchemy",
        "sqlalchemy.ext.asyncio",
        "sqlalchemy.ext.asyncio.engine",
        "sqlalchemy.ext.asyncio.session",
        "sqlalchemy.dialects.sqlite",
        "sqlalchemy.dialects.sqlite.pysqlite",
        "sqlalchemy.orm",
        "aiosqlite",
        "httpx",
        "httpx._transports",
        "httpx._transports.default",
        "dotenv",
        "multipart",
        "aiofiles",
        "aiofiles.os",
        "aiofiles.tempfile",
        "app",
        "app.api",
        "app.api.image",
        "app.api.video",
        "app.api.history",
        "app.core",
        "app.core.config",
        "app.core.database",
        "app.core.paths",
        "app.core.utils",
        "app.models",
        "app.models.database",
        "app.services",
        "app.services.agnes_api",
        "app.services.generation",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
        "PIL",
        "pytest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="agnesbox",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=str(Path(SPECPATH) / "agnesbox.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="agnesbox",
)
