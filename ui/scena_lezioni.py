"""Selezione della lezione: stato e navigazione, senza rendering (FASE-1 §4.3).

La logica di selezione e' sempre stata separata dalla scena che la disegnava, ed
e' quella che e' sopravvissuta: la usa `ui/scena_percorso.py`. La scena di Fase 1
che le stava intorno ("Scegli lezione", a fuoco singolo) e' finita in
`archivio/scena_lezioni.py` il 9 settembre 2026, insieme alla schermata di scelta
dell'esercizio che apriva: non era piu' raggiungibile da nessuna parte.

Niente pygame qui dentro, quindi: e' logica pura.
"""
from __future__ import annotations


class SelettoreLezioni:
    """Stato e navigazione della selezione lezione. Logica pura (no pygame)."""

    def __init__(self, lezioni, corrente: int = 1):
        self._numeri: list[int] = lezioni.numeri
        self._mappa: dict[str, int] = lezioni.mappa_carattere_lezione
        if corrente not in self._numeri:
            corrente = self._numeri[0]
        self.corrente = corrente

    @property
    def indice(self) -> int:
        return self._numeri.index(self.corrente)

    @property
    def totale(self) -> int:
        return len(self._numeri)

    def avanti(self) -> bool:
        i = self.indice
        if i < len(self._numeri) - 1:
            self.corrente = self._numeri[i + 1]
            return True
        return False

    def indietro(self) -> bool:
        i = self.indice
        if i > 0:
            self.corrente = self._numeri[i - 1]
            return True
        return False

    def salta_a_carattere(self, carattere: str) -> bool:
        """Salta alla lezione che introduce `carattere`. False se non esiste."""
        numero = self._mappa.get(carattere)
        if numero is None:
            return False
        self.corrente = numero
        return True
