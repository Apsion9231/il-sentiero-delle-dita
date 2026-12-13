"""Genera le geometrie di tastiera derivate da `dati/tastiera_iso.json`.

Le tastiere in commercio in Italia con serigrafia italiana si dividono in TRE
geometrie, che differiscono in due punti soli -- e i due punti sono indipendenti
fra loro, tanto che esiste in natura anche la combinazione mista:

    | id       | Invio                  | tasto < >              |
    |----------|------------------------|------------------------|
    | iso      | a L, due file          | accanto alla Z         |
    | mista    | rettangolare, una fila | accanto alla Z         |
    | ansi_it  | rettangolare, una fila | in basso, dopo ALT GR  |

Esemplari veri fotografati il 25 agosto 2026 (9 tastiere, desktop e portatili):
sette ISO, una mista (ASUS VivoBook 15) e una ANSI italianizzata (HP 15,6",
quella dell'educatrice). Tutti e cinque i desktop erano ISO: le due eccezioni
sono portatili col tastierino numerico, dove il costruttore taglia proprio dal
bordo destro.

**Nessun carattere cambia fra le tre**: `ù`, `<`, `>`, le accentate, il `@` ci
sono su tutte. Cambia dove sta il tasto e -- per il solo `<>` dell'ANSI -- quale
dito lo preme. Per questo `dati/lezioni.json`, le frasi e le clip vocali non si
toccano: la differenza vive tutta qui dentro.

Le due geometrie si DERIVANO dall'ISO invece di scriverle a mano cosi' un domani
una serigrafia corretta sull'ISO si propaga da sola a tutte e tre.

    python scripts/genera_tastiere.py
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CARTELLA_DATI = RADICE / "dati"
SORGENTE = CARTELLA_DATI / "tastiera_iso.json"


def _tasto(tasti: list[dict], codice: str) -> dict:
    for t in tasti:
        if t["codice"] == codice:
            return t
    raise KeyError(f"tasto '{codice}' assente dalla tastiera sorgente")


def _togli(tasti: list[dict], *codici: str) -> None:
    da_togliere = set(codici)
    tasti[:] = [t for t in tasti if t["codice"] not in da_togliere]


def _invio_rettangolare(dati: dict) -> None:
    """Invio su UNA fila (quella di A S D F) e `ù` salita nella fila del QWERTY.

    Sono la stessa modifica vista da due lati: la casella che sull'ISO ospita la
    gamba bassa dell'Invio a L e' esattamente quella dove sta la `ù`. Dove
    l'Invio si schiaccia su una fila, la `ù` deve andare da qualche parte, e va
    in alto a prendere il posto della gamba alta.
    """
    tasti = dati["tasti"]
    alto = _tasto(tasti, "invio_alto")
    basso = _tasto(tasti, "invio_basso")
    u_grave = _tasto(tasti, "u_grave")
    casella_liberata = (u_grave["x"], u_grave["larghezza"])

    # La `ù` sale nella fila del QWERTY e si prende tutto lo spazio che li'
    # lasciava la gamba alta dell'Invio: sulle tastiere vere quel tasto e' largo
    # una volta e mezza gli altri.
    u_grave["riga"] = alto["riga"]
    u_grave["x"] = alto["x"]
    u_grave["larghezza"] = alto["larghezza"]

    # Un Invio solo, largo quanto la `ù` piu' la gamba bassa messe insieme, e che
    # comincia dove cominciava la `ù`.
    invio = copy.deepcopy(basso)
    invio["codice"] = "invio"
    invio["x"] = casella_liberata[0]
    invio["larghezza"] = casella_liberata[1] + basso["larghezza"]
    _togli(tasti, "invio_alto", "invio_basso")
    tasti.append(invio)

    dati["invio"] = {"bersaglio": "invio", "insieme": []}


def _minore_in_basso(dati: dict) -> None:
    """Il `< >` traslocato accanto ad ALT GR, col Maiusc sinistro lungo.

    Cambia il DITO, non solo la casella: sull'ISO e' del mignolo sinistro, qui
    finisce in fondo alla riga bassa e non esiste nessuna diteggiatura
    dattilografica convenzionale per un tasto messo li'. Si assegna al pollice
    destro, che e' il dito che gli sta accanto ed e' quello che tiene ALT GR.
    Il pollice non ci arriva (e' corto e tozzo, e ANGOLO_MAX_POLLICE lo ferma
    prima): resta a riposo e si accende il solo tasto, esattamente come fa gia'
    oggi con ALT GR. Decisione di Riccardo, 25 agosto 2026.
    """
    tasti = dati["tasti"]
    minore = _tasto(tasti, "minore")
    maiusc_sx = _tasto(tasti, "maiusc_sx")
    win_dx = _tasto(tasti, "win_dx")

    # Il Maiusc sinistro si mangia la casella lasciata libera dal `<>`, quindi la
    # Z resta esattamente dov'era: le lettere non si spostano di un pixel fra le
    # tre geometrie, ed e' la ragione per cui le mani non vanno ritoccate.
    maiusc_sx["larghezza"] = maiusc_sx["larghezza"] + minore["larghezza"]

    # Il `<>` prende il posto del secondo tasto Windows, subito a destra di
    # ALT GR: e' dove sta sulla HP dell'educatrice, e quel Windows li' non c'e'.
    minore["riga"] = win_dx["riga"]
    minore["x"] = win_dx["x"]
    minore["larghezza"] = win_dx["larghezza"]
    minore["dito"] = "pollice_dx"
    _togli(tasti, "win_dx")


def _ordina(dati: dict) -> None:
    dati["tasti"].sort(key=lambda t: (t["riga"], t["x"]))


def _verifica(dati: dict, nome: str) -> None:
    """Ogni fila deve riempire esattamente la larghezza del blocco, senza buchi.

    E' il collaudo che conta: un tasto largo mezza unita' di troppo non fa
    cadere niente, disegna solo una tastiera storta -- e la si scoprirebbe
    guardando una resa, cioe' tardi.
    """
    larghezza = dati["larghezza_totale_u"]
    righe: dict[int, list[dict]] = {}
    for t in dati["tasti"]:
        righe.setdefault(t["riga"], []).append(t)

    for riga in sorted(righe):
        fila = sorted(righe[riga], key=lambda t: t["x"])
        cursore = 0.0
        for t in fila:
            if abs(t["x"] - cursore) > 1e-9:
                raise SystemExit(
                    f"{nome}: riga {riga}, '{t['codice']}' comincia a {t['x']}u "
                    f"invece che a {cursore}u (buco o sovrapposizione)"
                )
            cursore += t["larghezza"]
        if abs(cursore - larghezza) > 1e-9:
            raise SystemExit(
                f"{nome}: riga {riga} lunga {cursore}u invece di {larghezza}u"
            )

    # I caratteri devono essere gli stessi dell'ISO: se una geometria ne perdesse
    # uno, le lezioni che lo insegnano resterebbero senza tasto da accendere.
    dati["_caratteri"] = sorted(
        {c for t in dati["tasti"] for c in (t["base"], t["maiusc"], t["altgr"]) if c}
    )


def genera() -> list[Path]:
    with SORGENTE.open(encoding="utf-8") as f:
        iso = json.load(f)

    # L'ISO dichiara esplicitamente il proprio Invio a due meta': prima non
    # serviva perche' la tastiera era una sola e i due codici stavano scritti a
    # mano in core/tastiera.py.
    iso["invio"] = {"bersaglio": "invio_alto", "insieme": ["invio_basso"]}

    mista = copy.deepcopy(iso)
    mista["descrizione"] = (
        "Geometria mista per Il sentiero delle dita: serigrafia italiana, Invio rettangolare "
        "su una fila sola (la 'u con accento' sale nella fila del QWERTY) ma "
        "tasto < > accanto alla Z come sulla ISO. Esemplare: ASUS VivoBook 15. "
        "Generata da scripts/genera_tastiere.py: non modificare a mano."
    )
    _invio_rettangolare(mista)
    _ordina(mista)

    ansi = copy.deepcopy(mista)
    ansi["descrizione"] = (
        "Geometria ANSI italianizzata per Il sentiero delle dita: serigrafia italiana "
        "completa, Invio rettangolare su una fila sola e tasto < > traslocato "
        "in basso accanto ad ALT GR, col Maiusc sinistro lungo. Non manca "
        "nessun carattere italiano. Esemplare: HP 15,6\". "
        "Generata da scripts/genera_tastiere.py: non modificare a mano."
    )
    _minore_in_basso(ansi)
    _ordina(ansi)

    scritti = []
    caratteri_iso = None
    for nome_file, dati, nome in (
        ("tastiera_mista.json", mista, "mista"),
        ("tastiera_ansi_it.json", ansi, "ansi_it"),
    ):
        _verifica(dati, nome)
        caratteri = dati.pop("_caratteri")
        if caratteri_iso is None:
            _verifica(iso, "iso")
            caratteri_iso = iso.pop("_caratteri")
        if caratteri != caratteri_iso:
            mancanti = sorted(set(caratteri_iso) - set(caratteri))
            raise SystemExit(f"{nome}: caratteri persi rispetto all'ISO: {mancanti}")

        percorso = CARTELLA_DATI / nome_file
        with percorso.open("w", encoding="utf-8") as f:
            json.dump(dati, f, ensure_ascii=False, indent=1)
            f.write("\n")
        scritti.append(percorso)
        print(f"{nome_file}: {len(dati['tasti'])} tasti")

    # L'ISO va riscritto perche' ora dichiara anche il proprio blocco "invio".
    with SORGENTE.open("w", encoding="utf-8") as f:
        json.dump(iso, f, ensure_ascii=False, indent=1)
        f.write("\n")
    scritti.append(SORGENTE)
    print(f"tastiera_iso.json: {len(iso['tasti'])} tasti (aggiunto il blocco 'invio')")
    return scritti


if __name__ == "__main__":
    genera()
    sys.exit(0)
