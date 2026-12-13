"""L'indice in testa a `config.py` deve dire la verita'.

`config.py` e' il file piu' grosso del progetto (~2600 righe, ~44k token) e non
si legge intero: si legge l'indice in testa, poi si estrae la sezione che serve.
Un indice che mente costa piu' di un indice che manca -- manda a leggere una
sezione che non c'e', o nasconde quella che serve -- e non fa cadere niente da
solo. Questo test e' l'unica cosa che lo tiene allineato.

Se cade: hai aggiunto, tolto o rinominato una sezione `# --- ...` senza
aggiornare l'indice fra i marcatori `# --8<-- INDICE` e `# --8<-- FINE INDICE`.
"""
from __future__ import annotations

import re
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config.py"

APERTURA = "# --8<-- INDICE"
CHIUSURA = "# --8<-- FINE INDICE"


def _righe() -> list[str]:
    return CONFIG.read_text(encoding="utf-8").split("\n")


def _sezioni_del_file() -> list[str]:
    """I nomi delle intestazioni `# --- Nome ---`, nell'ordine del file."""
    nomi = []
    for riga in _righe():
        if riga.startswith("# --- "):
            nomi.append(re.sub(r"\s*-+\s*$", "", riga[6:]).strip())
    return nomi


def _sezioni_dell_indice() -> list[str]:
    """I nomi elencati fra i due marcatori, nell'ordine dell'indice."""
    righe = _righe()
    inizio = righe.index(APERTURA)
    fine = righe.index(CHIUSURA)
    return [r[1:].strip() for r in righe[inizio + 1:fine]]


def test_i_marcatori_dell_indice_esistono():
    righe = _righe()
    assert righe.count(APERTURA) == 1, f"manca (o e' doppio) {APERTURA}"
    assert righe.count(CHIUSURA) == 1, f"manca (o e' doppio) {CHIUSURA}"
    assert righe.index(APERTURA) < righe.index(CHIUSURA)


def test_l_indice_elenca_le_sezioni_vere_nell_ordine_vero():
    indice = _sezioni_dell_indice()
    file_ = _sezioni_del_file()
    # Il confronto e' sulla SEQUENZA e non sull'insieme: nomi come "Layout" o
    # "Tre preset regolabili dall'educatrice" compaiono piu' volte, uno per
    # gioco, e un insieme non se ne accorgerebbe.
    mancanti = [n for n in file_ if n not in indice]
    di_troppo = [n for n in indice if n not in file_]
    assert not mancanti, f"sezioni del file non elencate nell'indice: {mancanti}"
    assert not di_troppo, f"voci dell'indice che nel file non esistono: {di_troppo}"
    assert indice == file_, (
        "l'indice elenca le sezioni giuste ma in un ordine diverso dal file"
    )


def test_l_indice_non_e_scambiabile_per_una_sezione():
    """Le voci dell'indice non devono somigliare a intestazioni vere.

    Se una riga dell'indice cominciasse per `# --- `, `grep -n "^# --- "` --
    che e' il comando che l'indice stesso raccomanda -- restituirebbe il doppio
    delle righe, meta' delle quali senza codice sotto.
    """
    righe = _righe()
    inizio, fine = righe.index(APERTURA), righe.index(CHIUSURA)
    intruse = [r for r in righe[inizio + 1:fine] if r.startswith("# --- ")]
    assert not intruse, f"voci dell'indice scambiabili per intestazioni: {intruse}"
