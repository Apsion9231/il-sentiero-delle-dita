"""Percorsi di sistema per i dati scrivibili dell'utente (FASE-2 §4.3, §8).

Logica pura (nessun import pygame). Niente dipendenze esterne: risolviamo a mano
la cartella dati (`%APPDATA%/Il sentiero delle dita/`) e il Desktop, come consente la
specifica (§4.3: "platformdirs o equivalente minimale scritto a mano").

Override per test/sviluppo: la variabile d'ambiente SENTIERO_DATI, se presente,
rimpiazza la cartella dati radice (cosi' i test non scrivono in %APPDATA% reale).
"""
from __future__ import annotations

import os
import time
from pathlib import Path

NOME_APP = "Il sentiero delle dita"

# Il file su cui la copia aperta tiene il lucchetto (vedi `prendi_lucchetto`), e
# l'aggancio che lo tiene vivo finche' il processo vive.
NOME_LUCCHETTO = "in_uso.lock"
_lucchetto = None

# Salvataggio rifiutato (R6): quante volte si prova in tutto e quanto si aspetta
# fra una prova e l'altra. Un antivirus tiene il file per qualche decina di
# millesimi; 5 prove in 0,4 s lo coprono, e l'attesa peggiore cade a fine
# partita o al clic su una velocita', mai mentre si gioca.
TENTATIVI_SALVATAGGIO = 5
PAUSA_FRA_TENTATIVI_S = 0.1


def _cartella_con_nome(nome: str) -> Path:
    """%APPDATA%/<nome> su Windows, ~/.<nome-in-minuscolo-coi-trattini> altrove."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / nome
    return Path.home() / ("." + nome.lower().replace(" ", "-"))


def cartella_dati_app() -> Path:
    """Cartella radice dei dati scrivibili dell'app.

    Windows: %APPDATA%/Il sentiero delle dita. Override: SENTIERO_DATI.
    Fallback: ~/.il-sentiero-delle-dita.
    """
    override = os.environ.get("SENTIERO_DATI")
    if override:
        return Path(override)
    return _cartella_con_nome(NOME_APP)


def prendi_lucchetto() -> bool:
    """True se questa e' l'unica copia dell'app aperta; False se ce n'e' gia' una.

    L'exe onefile ci mette diversi secondi ad aprirsi, e un doppio clic in piu'
    ne apriva due: ognuna teneva i profili in memoria e l'ultima che salvava
    cancellava i progressi dell'altra (revisore, R9). La prima copia blocca un
    byte di `in_uso.lock` nella cartella dati; la seconda trova il byte gia'
    bloccato e si ferma prima di aprire la finestra.

    Il lucchetto sta nella CARTELLA DATI, non in un nome di sistema, perche' e'
    quella che protegge: i test, che hanno una cartella dati tutta loro
    (SENTIERO_DATI), non vengono fermati da un'app aperta sullo stesso PC. Il
    file resta sul disco e non da' fastidio: a tenere il lucchetto e' il
    processo, e quando muore -- anche in un crash -- Windows lo toglie da solo.

    Se la cartella non si riesce nemmeno ad aprire si risponde True: un
    lucchetto che non funziona non deve impedire di usare l'app.
    """
    global _lucchetto
    if _lucchetto is not None:
        return True
    try:
        cartella = cartella_dati_app()
        cartella.mkdir(parents=True, exist_ok=True)
        f = open(cartella / NOME_LUCCHETTO, "a+b")
    except OSError:
        return True
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return False
    _lucchetto = f
    return True


def cartella_profili() -> Path:
    """Cartella dei file profilo (un JSON per bambino). Creata se assente."""
    cartella = cartella_dati_app() / "profili"
    cartella.mkdir(parents=True, exist_ok=True)
    return cartella


def _desktop_secondo_windows() -> Path | None:
    """Il Desktop come lo conosce Windows, o None se non lo sa dire.

    Va CHIESTO e non composto: quando OneDrive fa la copia di sicurezza del
    desktop, quello che si vede sta in `C:\\Users\\...\\OneDrive\\Desktop`, mentre
    `C:\\Users\\...\\Desktop` puo' esistere ancora, vuoto e invisibile.
    """
    if os.name != "nt":
        return None
    import ctypes
    import uuid

    cartella_desktop_id = uuid.UUID("B4BFCC3A-DB2C-424C-B029-7FE99A87C641").bytes_le
    testo = ctypes.c_wchar_p()
    try:
        ctypes.OleDLL("shell32").SHGetKnownFolderPath(
            cartella_desktop_id, 0, None, ctypes.byref(testo))
        return Path(testo.value) if testo.value else None
    except (AttributeError, OSError):
        return None
    finally:
        libera = ctypes.WinDLL("ole32").CoTaskMemFree
        libera.argtypes, libera.restype = [ctypes.c_wchar_p], None
        libera(testo)


def desktop_vero() -> Path | None:
    """La cartella del Desktop che l'utente VEDE, o None se non si trova.

    Con l'override dei test risponde la cartella finta: cosi' nessun test puo'
    mettere qualcosa sul desktop di chi lo lancia.
    """
    override = os.environ.get("SENTIERO_DATI")
    if override:
        return Path(override)
    desktop = _desktop_secondo_windows()
    if desktop is None:
        profilo_utente = os.environ.get("USERPROFILE")
        desktop = (Path(profilo_utente) if profilo_utente else Path.home()) / "Desktop"
    return desktop if desktop.is_dir() else None


def cartella_desktop() -> Path:
    """Desktop dell'utente per l'export CSV (FASE-2 §8), oggi in `archivio/`.

    Se il Desktop non si trova ripiega sulla cartella dati app, sempre
    scrivibile. Chi mette sul desktop qualcosa da VEDERE usa `desktop_vero`.
    """
    return desktop_vero() or cartella_dati_app()


def scrivi_atomico(percorso: Path, testo: str) -> Path | None:
    """Scrive `testo` in `percorso` senza poterlo lasciare a meta'.

    Si scrive su un temporaneo accanto alla destinazione, si forza il flush sul
    disco e si rinomina: `os.replace` e' atomico sullo stesso volume, quindi una
    chiusura brutale dell'app trova sempre il file vecchio intero o quello nuovo
    intero, mai mezzo JSON.

    Sta qui e non nei due moduli che salvano (core/profili.py e
    core/impostazioni.py) perche' la regola di progetto -- "scrittura file di
    persistenza sempre atomica" -- e' una cosa da chiamare, non da ricordarsi: il
    terzo modulo che salvera' su disco non deve ricopiarne la ricetta a memoria.

    **Non solleva mai** (revisore, R6): se Windows rifiuta la scrittura -- un
    antivirus o un programma di backup che tiene il file per un attimo, il disco
    pieno -- si riprova `TENTATIVI_SALVATAGGIO` volte e poi si rinuncia
    restituendo None, invece di chiudere l'app con un errore tecnico a meta'
    partita. Chi chiama non deve fare niente: i dati restano in memoria e il
    salvataggio successivo riscrive il file intero. Il prezzo, se il disco resta
    pieno fino alla chiusura, sono i progressi di quella sessione.
    """
    percorso = Path(percorso)
    temporaneo = percorso.with_suffix(percorso.suffix + ".tmp")
    for tentativo in range(TENTATIVI_SALVATAGGIO):
        if tentativo:
            time.sleep(PAUSA_FRA_TENTATIVI_S)
        try:
            percorso.parent.mkdir(parents=True, exist_ok=True)
            with temporaneo.open("w", encoding="utf-8") as f:
                f.write(testo)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporaneo, percorso)
            return percorso
        except OSError:
            continue
    try:
        temporaneo.unlink(missing_ok=True)
    except OSError:
        pass
    return None
