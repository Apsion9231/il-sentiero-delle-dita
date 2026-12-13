# -*- mode: python ; coding: utf-8 -*-
"""Build ONEFILE per la consegna: un unico "Il sentiero delle dita.exe".

Pensato per l'invio via WeTransfer e il doppio clic da parte dell'educatrice:
un solo file, 100% offline (il Firewall di Windows non chiede nulla), i dati
scrivibili vanno in %APPDATA%/Il sentiero delle dita. Asset (font, audio incl. clip vocali,
dati lezioni) inclusi dentro l'eseguibile.

Nota: all'avvio l'exe si "spacchetta" in una cartella temporanea, quindi la
prima schermata compare dopo qualche secondo. E' normale.

Uso:
    .venv\\Scripts\\python.exe -m PyInstaller sentiero-onefile.spec --noconfirm
"""

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("assets", "assets"),
        ("dati", "dati"),
        # Le licenze NON entrano nell'exe (decisione di Riccardo, 10 ottobre 2026
        # notte): stanno nel sorgente e sul repo. Vedi CLAUDE.md "Licenza".
    ],
    hiddenimports=["giochi.marmotte", "giochi.orso"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "tkinter", "numpy"],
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
    name="Il sentiero delle dita",
    icon="assets/icona.ico",  # E1: la rifa' scripts/genera_icona.py
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,                  # niente UPX: meno probabile un falso positivo antivirus
    runtime_tmpdir=None,
    console=False,              # nessuna finestra nera
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
