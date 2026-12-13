"""Diteggiatura: quale dito preme cosa, e dove riposa (FASE-2 §7, Fase 3).

Logica pura (nessun import pygame). Dato un carattere sa dire quale TASTO va
premuto, con quale modificatore, con quali dita e come si chiamano (per la clip
vocale e l'etichetta a schermo, es. "effe - indice sinistro").

Dalla Fase 3 la fonte dei dati non e' piu' `dati/dita.json` (mappa
carattere -> dito) ma i `dati/tastiera_*.json` via core/tastiera.py: li' ogni
tasto porta gia' il proprio dito, le serigrafie di MAIUSC e Alt Gr e la propria
posizione, quindi diteggiatura e geometria non possono piu' divergere. Le cinque
combinazioni con Alt Gr stanno in `dati/dita_altgr.json`.

`ui/mani.py` ancora le nocche a TASTO_RIPOSO: cambiarlo sposta le mani.
"""
from __future__ import annotations

from core import tastiera as _tastiera

# Nomi leggibili dei diti, per etichette a schermo e clip vocali.
NOMI_DITA: dict[str, str] = {
    "mignolo_sx": "mignolo sinistro",
    "anulare_sx": "anulare sinistro",
    "medio_sx": "medio sinistro",
    "indice_sx": "indice sinistro",
    "pollice_sx": "pollice sinistro",
    "pollice_dx": "pollice destro",
    "indice_dx": "indice destro",
    "medio_dx": "medio destro",
    "anulare_dx": "anulare destro",
    "mignolo_dx": "mignolo destro",
}

# Tasto su cui ogni dito riposa. E' la posizione da cui il dito parte e a cui
# torna: ui/mani.py ci ancora le nocche. I codici sono quelli dei dati della
# tastiera, e sono gli STESSI su tutte e tre le geometrie: la fila di riposo non
# si sposta mai, ed e' la ragione per cui le mani non hanno avuto bisogno di una
# riga quando le tastiere sono diventate tre.
TASTO_RIPOSO: dict[str, str] = {
    "mignolo_sx": "lett_a",
    "anulare_sx": "lett_s",
    "medio_sx": "lett_d",
    "indice_sx": "lett_f",
    "indice_dx": "lett_j",
    "medio_dx": "lett_k",
    "anulare_dx": "lett_l",
    "mignolo_dx": "o_grave",
    # I due pollici riposano tutti e due sulla BARRA SPAZIATRICE: e' il tasto che
    # battono, ed e' il piu' frequente di tutti. Dove esattamente lo dice
    # RIPOSO_POLLICE_FRAZIONE, perche' la barra e' larga 6.25u e il suo
    # centro non e' il punto giusto per nessuno dei due.
    "pollice_sx": "spazio",
    "pollice_dx": "spazio",
}

# Dove riposano i pollici LUNGO la barra spaziatrice, da 0 a 1: circa un terzo e
# due terzi. Non al centro, perche' la barra e' larga 6.25 lati di tasto e col
# centro un pollice usciva lungo e sbieco e l'altro corto.
#
# E' una FRAZIONE e non l'ascissa assoluta che era fino al 25 agosto 2026 (5.625
# e 8.125): quei due numeri valevano solo finche' la barra stava a x=3.75 larga
# 6.25, cioe' finche' la tastiera era una sola. Espressi cosi' seguono la barra
# di qualunque geometria, e non c'e' un dato in piu' da tenere in ogni file.
RIPOSO_POLLICE_FRAZIONE: dict[str, float] = {
    "pollice_sx": 0.30,
    "pollice_dx": 0.70,
}

# Dita della mano sinistra: serve per sapere quale mignolo tiene MAIUSC (sempre
# quello della mano OPPOSTA alla lettera, altrimenti la mano si contorce).
_DITA_SX = {"mignolo_sx", "anulare_sx", "medio_sx", "indice_sx", "pollice_sx"}

# Nomi dei tasti non-carattere usati per nome dal resto del programma.
TASTO_MAIUSC_SX = _tastiera.CODICE_MAIUSC_SX
TASTO_MAIUSC_DX = _tastiera.CODICE_MAIUSC_DX
TASTO_ALTGR = _tastiera.CODICE_ALTGR
TASTO_SPAZIO = _tastiera.CODICE_SPAZIO


def tasto_invio() -> str:
    """Il tasto INVIO che fa da bersaglio, cioe' dove il mignolo arriva.

    E' una funzione e non una costante perche' l'INVIO cambia forma con la
    geometria: sulla ISO e' a L e nei dati sta come due tasti, sulle altre due
    e' un rettangolo su una fila sola. Una costante letta all'import
    resterebbe quella della tastiera caricata per prima.
    """
    return _tastiera.carica().codice_invio


def tasti_invio() -> tuple[str, ...]:
    """TUTTI i pezzi dell'INVIO, da accendere insieme.

    Due sulla ISO (accenderne uno solo illumina mezzo tasto), uno sulle altre.
    """
    return _tastiera.carica().codici_invio


# I tasti che si TENGONO premuti mentre se ne batte un altro. ui/mani.py li usa
# per sapere quale delle due dita accese parte per prima: il modificatore va
# sempre davanti alla lettera, ed e' la sequenza da insegnare.
TASTI_MODIFICATORI = frozenset({TASTO_MAIUSC_SX, TASTO_MAIUSC_DX, TASTO_ALTGR})


def nome_dito(id_dito: str) -> str:
    """Nome leggibile del dito (fallback: l'id stesso)."""
    return NOMI_DITA.get(id_dito, id_dito)


def tasto_riposo(id_dito: str) -> str | None:
    """Tasto su cui `id_dito` riposa, o None se il dito e' ignoto."""
    return TASTO_RIPOSO.get(id_dito)


def frazione_riposo(id_dito: str) -> float:
    """Dove il dito riposa lungo il proprio tasto, da 0 a 1.

    Mezzo per tutte le dita, che stanno al centro del proprio tasto; per i due
    pollici il punto preciso sulla barra spaziatrice, che e' larga 6.25u.
    """
    return RIPOSO_POLLICE_FRAZIONE.get(id_dito, 0.5)


def tasto_e_modificatore(carattere: str) -> tuple[str | None, str | None]:
    """Tasto da premere e modificatore per ottenere `carattere`.

    'f' -> ('lett_f', None); 'A' -> ('lett_a', 'maiusc'); '@' -> ('o_grave', 'altgr').
    (None, None) se il carattere non sta su nessun tasto.
    """
    return _tastiera.carica().cerca(carattere)


def dito_di(carattere: str) -> str | None:
    """Id del dito che preme `carattere`, o None se il carattere e' ignoto."""
    codice, _ = tasto_e_modificatore(carattere)
    if codice is None:
        return None
    tasto = _tastiera.carica().tasto(codice)
    return tasto.dito if tasto else None


def dito_maiusc(id_dito: str) -> str:
    """Mignolo che tiene MAIUSC: quello della mano opposta a chi preme la lettera."""
    return "mignolo_dx" if id_dito in _DITA_SX else "mignolo_sx"


def tasto_maiusc(mignolo: str) -> str:
    """Il tasto MAIUSC che `mignolo` deve raggiungere, cioe' quello della SUA mano.

    ATTENZIONE: il parametro e' il MIGNOLO che tiene MAIUSC -- quello che torna da
    `dito_maiusc` -- e non il dito che preme la lettera. Le due funzioni hanno la
    stessa firma e lo stesso test interno ma il parametro significa l'opposto:
    passare qui il dito della lettera restituisce il MAIUSC della mano sbagliata
    senza che cada niente, e il bambino imparerebbe la diteggiatura al contrario.
    La catena giusta e' `dito_di` -> `dito_maiusc` -> `tasto_maiusc`, ed e' fissata
    da tests/test_dita.py.
    """
    return TASTO_MAIUSC_SX if mignolo in _DITA_SX else TASTO_MAIUSC_DX


def dita_per(carattere: str) -> dict[str, str]:
    """Dita coinvolte da `carattere`: id dito -> tasto che deve raggiungere.

    Una voce sola di norma; due quando serve un modificatore:

    - **MAIUSC** (lezioni 26+): il mignolo della mano OPPOSTA punta al proprio
      tasto MAIUSC;
    - **Alt Gr** (lezioni 55-62): il pollice destro punta ad Alt Gr. Per @ # [ ]
      il carattere e' del mignolo destro, quindi si muovono due dita della
      STESSA mano (`stessa_mano` in dati/dita_altgr.json): e' scomodo ed e' la
      diteggiatura corretta. Solo € impegna due mani diverse.

    Vuoto se il carattere non ha un tasto o un dito noti.
    """
    codice, modificatore = tasto_e_modificatore(carattere)
    if codice is None:
        return {}
    tasto = _tastiera.carica().tasto(codice)
    id_dito = tasto.dito if tasto else None
    if id_dito is None:
        return {}

    dita = {id_dito: codice}
    if modificatore == _tastiera.MOD_MAIUSC:
        altro = dito_maiusc(id_dito)
        dita.setdefault(altro, tasto_maiusc(altro))
    elif modificatore == _tastiera.MOD_ALTGR:
        voce = _tastiera.combinazioni_altgr().get(carattere)
        dito_mod = voce["dito_modificatore"] if voce else "pollice_dx"
        dita.setdefault(dito_mod, TASTO_ALTGR)
    return dita


def dita_per_tasto(codice: str) -> dict[str, str]:
    """Come `dita_per`, ma partendo dal CODICE del tasto invece che dal carattere.

    Serve per i tasti che un carattere non lo producono affatto -- INVIO, i due
    MAIUSC, Alt Gr -- che il Tutorial deve poter mostrare come bersaglio quando
    sono il tasto nuovo della lezione.
    """
    tasto = _tastiera.carica().tasto(codice)
    if tasto is None or tasto.dito is None:
        return {}
    return {tasto.dito: codice}


def modificatore_di(carattere: str) -> str | None:
    """'maiusc', 'altgr' o None: quale modificatore serve per `carattere`."""
    return tasto_e_modificatore(carattere)[1]


def stessa_mano(carattere: str) -> bool:
    """True se le due dita coinvolte appartengono alla stessa mano (Alt Gr)."""
    voce = _tastiera.combinazioni_altgr().get(carattere)
    return bool(voce and voce.get("stessa_mano"))
