# -*- mode: python ; coding: utf-8 -*-
# Build: pyinstaller InfoRemidiMase.spec
import os
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []

# customtkinter butuh file tema (json) dan font agar tidak crash di laptop lain
for paket in ("customtkinter",):
    d, b, h = collect_all(paket)
    datas += d; binaries += b; hiddenimports += h

# File pendukung aplikasi, dibundel ke dalam exe
for nama in ("bank_soal.json", "logo.png", ".env"):
    if os.path.exists(nama):
        datas.append((nama, "."))
if os.path.isdir("migrations"):
    datas.append(("migrations", "migrations"))

hiddenimports += [
    "psycopg2", "psycopg2._psycopg", "psycopg2.extras",
    "bcrypt", "dotenv", "PIL._tkinter_finder",
    "auth", "config", "db", "hasil", "soal", "diagnosis",
]

a = Analysis(
    ["strukturdata.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="InfoRemidiMase",
    icon="logo.ico" if os.path.exists("logo.ico") else None,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,          # upx dimatikan: sering bikin exe dianggap virus
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,      # ganti True sementara kalau mau melihat pesan error
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
