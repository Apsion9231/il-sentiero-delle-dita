"""L'icona del programma sul desktop, per chi l'ha installato dal Microsoft Store.

Lo Store mette il programma nel menu Start ma non sul desktop, e per un genitore o
un bambino ipovedente il desktop e' piu' semplice (Riccardo, 15 dicembre 2026). Il
collegamento lo crea il programma, MAI senza un si': la domanda sta in
`ui/scena_icona.py`.

**Solo nella versione dello Store.** L'exe portatile e il sorgente rispondono
`disponibile() == False` e non offrono niente: l'exe e' un file solo, che sul desktop
ci si mette da se', e un collegamento a un file scaricato smette di funzionare
appena lo si sposta.

**A chi punta.** Non al file dell'app in `C:\\Program Files\\WindowsApps`, il cui
percorso ha dentro il numero di versione e cambia a ogni aggiornamento, ma
all'app per IDENTIFICATIVO (`shell:AppsFolder\\<identificativo>`). L'icona la mette
Windows, presa dal pacchetto: indicarne una a mano vorrebbe dire indicare un
percorso che cambia, o un file in %APPDATA% che, scritto da dentro un pacchetto,
finisce in una cartella privata dove Esplora risorse non guarda.

Windows nel file scrive da se' anche il percorso della versione installata in quel
momento, come appunto: il bersaglio resta l'identificativo. Con un percorso di una
versione inesistente messo al suo posto, bersaglio e marmotta restano giusti
(provato dal verificatore il 15 dicembre 2026, fuori dal desktop).

Logica pura (nessun import pygame) e nessuna dipendenza: le funzioni di Windows si
chiamano con `ctypes`. Niente di questo modulo solleva: un'icona che non si riesce
a creare non deve fermare il programma.
"""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from core import percorsi_utente

# Il nome del pacchetto, da Partner Center -> Product identity. Lo legge anche
# `scripts/crea_pacchetto_store.py`, che lo scrive nel manifesto: e' un posto solo,
# cosi' il programma riconosce sempre il proprio pacchetto.
NOME_PACCHETTO = "RiccardoBeretta.Ilsentierodelledita"

# Gli esiti di `crea`.
CREATO = "creato"
GIA_PRESENTE = "gia_presente"
NON_RIUSCITO = "non_riuscito"

# Oltre, non e' un collegamento: quelli veri pesano uno o due kB.
_BYTE_MASSIMI = 65536


def identificativo() -> str | None:
    """L'identificativo con cui Windows conosce QUESTA app, o None fuori dallo Store.

    Lo si chiede a Windows invece di scriverlo qui: dentro un pacchetto risponde
    `<Package Family Name>!<Id dell'applicazione>`, fuori risponde con un errore.

    Il controllo sul nome serve perche' un programma avviato da un ALTRO programma
    impacchettato puo' ritrovarsi la sua identita': senza, l'exe portatile aperto
    da li' metterebbe sul desktop l'icona di qualcun altro.
    """
    try:
        import ctypes

        chiedi = ctypes.WinDLL("kernel32").GetCurrentApplicationUserModelId
        lunghezza = ctypes.c_uint32(512)
        testo = ctypes.create_unicode_buffer(lunghezza.value)
        if chiedi(ctypes.byref(lunghezza), testo) != 0:
            return None
    except (ImportError, AttributeError, OSError):
        return None
    return testo.value if testo.value.startswith(NOME_PACCHETTO + "_") else None


def disponibile() -> bool:
    """True se il programma puo' offrire l'icona (cioe' se viene dallo Store)."""
    return identificativo() is not None


def _porta_all_app(percorso: Path, id_app: str) -> bool:
    """Vero se il collegamento `percorso` apre l'app `id_app`.

    Dentro un file .lnk l'identificativo sta scritto per intero in UTF-16, sia che
    il collegamento l'abbia fatto il programma sia che l'abbia trascinato una
    persona dal menu Start. Cercarlo nei byte basta, e non sveglia Windows per
    risolvere uno per uno i collegamenti di tutto il desktop.
    """
    try:
        if percorso.stat().st_size > _BYTE_MASSIMI:
            return False
        return id_app.encode("utf-16-le") in percorso.read_bytes()
    except OSError:
        return False


def presente() -> bool:
    """True se sul desktop c'e' gia' un collegamento a quest'app, con qualunque nome."""
    id_app, desktop = identificativo(), percorsi_utente.desktop_vero()
    if id_app is None or desktop is None:
        return False
    try:
        return any(_porta_all_app(p, id_app) for p in desktop.glob("*.lnk"))
    except OSError:
        return False


def _percorso_libero(desktop: Path) -> Path:
    """Un nome che non c'e' ancora: un file di qualcun altro non si sovrascrive mai."""
    nome, n = percorsi_utente.NOME_APP, 1
    percorso = desktop / f"{nome}.lnk"
    while percorso.exists():
        n += 1
        percorso = desktop / f"{nome} ({n}).lnk"
    return percorso


def crea() -> str:
    """Mette l'icona sul desktop. Ritorna CREATO, GIA_PRESENTE o NON_RIUSCITO.

    Da chiamare SOLO dopo un si' di chi usa il programma. "Creato" si dice dopo
    aver riletto il file: una cartella protetta da Windows (la protezione contro i
    programmi che chiedono un riscatto) puo' rifiutare la scrittura.
    """
    id_app, desktop = identificativo(), percorsi_utente.desktop_vero()
    if id_app is None or desktop is None:
        return NON_RIUSCITO
    if presente():
        return GIA_PRESENTE
    try:
        percorso = _percorso_libero(desktop)
        _scrivi_collegamento(percorso, id_app)
    except (ImportError, AttributeError, OSError):
        return NON_RIUSCITO
    return CREATO if _porta_all_app(percorso, id_app) else NON_RIUSCITO


def _scrivi_collegamento(percorso: Path, id_app: str) -> None:
    """Scrive il file .lnk con le funzioni di Windows. Solleva OSError se non va.

    E' cio' che fa Windows quando si trascina un'app dal menu Start: il bersaglio
    non e' un percorso ma l'oggetto dell'app dentro la cartella virtuale AppsFolder
    (`SetIDList`). Un'app che non esiste si ferma gia' a `SHParseDisplayName`.
    """
    if os.name != "nt":
        raise OSError("i collegamenti esistono solo su Windows")
    import ctypes
    from ctypes import wintypes

    puntatore = ctypes.c_void_p
    ole32, shell32 = ctypes.OleDLL("ole32"), ctypes.OleDLL("shell32")

    def guid(testo: str):
        return ctypes.create_string_buffer(uuid.UUID(testo).bytes_le, 16)

    def metodo(oggetto, posto: int, *tipi):
        # Un oggetto COM comincia col puntatore alla tabella dei suoi metodi.
        tabella = ctypes.cast(oggetto, ctypes.POINTER(ctypes.POINTER(puntatore)))[0]
        funzione = ctypes.WINFUNCTYPE(ctypes.HRESULT, puntatore, *tipi)(tabella[posto])
        return lambda *argomenti: funzione(oggetto, *argomenti)

    def rilascia(oggetto) -> None:
        if oggetto:
            tabella = ctypes.cast(oggetto, ctypes.POINTER(ctypes.POINTER(puntatore)))[0]
            ctypes.WINFUNCTYPE(ctypes.c_ulong, puntatore)(tabella[2])(oggetto)

    ole32.CoCreateInstance.argtypes = [puntatore, puntatore, wintypes.DWORD, puntatore,
                                       ctypes.POINTER(puntatore)]
    shell32.SHParseDisplayName.argtypes = [wintypes.LPCWSTR, puntatore,
                                           ctypes.POINTER(puntatore), wintypes.ULONG, puntatore]
    libera = ctypes.WinDLL("ole32").CoTaskMemFree
    libera.argtypes, libera.restype = [puntatore], None

    # 0 e 1 = COM acceso da noi (o gia' acceso allo stesso modo): va richiuso. Un
    # errore vuol dire che l'ha gia' acceso qualcun altro (SDL) in un altro modo, e
    # qui va bene lo stesso.
    acceso = ctypes.WinDLL("ole32").CoInitializeEx(None, 2) in (0, 1)
    oggetto, file_, lista = puntatore(), puntatore(), puntatore()
    try:
        shell32.SHParseDisplayName("shell:AppsFolder\\" + id_app, None,
                                   ctypes.byref(lista), 0, None)
        ole32.CoCreateInstance(guid("00021401-0000-0000-C000-000000000046"), None, 1,
                               guid("000214F9-0000-0000-C000-000000000046"),
                               ctypes.byref(oggetto))
        metodo(oggetto, 5, puntatore)(lista)                       # IShellLinkW::SetIDList
        metodo(oggetto, 0, puntatore, ctypes.POINTER(puntatore))(  # -> IPersistFile
            ctypes.cast(guid("0000010B-0000-0000-C000-000000000046"), puntatore),
            ctypes.byref(file_))
        metodo(file_, 6, wintypes.LPCWSTR, wintypes.BOOL)(str(percorso), True)  # Save
    finally:
        rilascia(file_)
        rilascia(oggetto)
        libera(lista)
        if acceso:
            ctypes.WinDLL("ole32").CoUninitialize()
