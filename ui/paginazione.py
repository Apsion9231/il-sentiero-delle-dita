"""Tessere a pagine: tre per volta, con le due frecce ai lati (Fase 3).

Nato in `ui/scena_profili_salvati.py` il 29 agosto 2026, quando i profili salvati
hanno smesso di avere un limite di sei; estratto qui il 10 settembre 2026, quando
anche l'hub delle Impostazioni e' arrivato a quattro tessere. Le due schermate
sfogliano allo stesso modo, e la seconda non doveva riscriverne una versione sua:
e' la stessa trappola gia' costata cara col confronto dell'input dei giochi.

Cosa mette la scena che lo usa:

  - `self.pagina` (intero) e `self.voci`, lista di coppie `(tipo, dato)` in cui le
    frecce sono i tipi `"sx"` e `"dx"`;
  - `_totale()`, quante tessere ci sono **in tutto** (non in questa pagina);
  - `_costruisci_voci()`, che rifa' `self.voci` -- il mixin la richiama dopo aver
    girato pagina;
  - `annuncia_focus()`, che arriva gia' da `MenuMouseMixin`.

**La misura della tessera non cambia da una pagina all'altra**, ed e' il motivo per
cui il conto parte sempre dal totale: la banda si stringe quando le pagine sono piu'
d'una, cosi' resta identica su tutte, e chi sfoglia non vede le tessere respirare.
"""
from __future__ import annotations

import pygame

from ui import tema, widget

PER_PAGINA = 3

# Le due frecce stanno nello STRETTO margine rimasto ai lati della banda: una zona
# sottile e vicina al bordo dello schermo, che lascia tutto il resto alla tessera.
# Le misure sono verificate a tavolino (non a occhio) perche' il margine libero
# regga anche la cornice di focus di chiunque delle due sia selezionata:
# `tests/test_scena_profili_salvati.py`.
_FRECCIA_LARGHEZZA = 0.03
_FRECCIA_ALTEZZA = 0.12
_FRECCIA_X = {"sx": 0.045, "dx": 0.955}



class PaginaMixin:
    PER_PAGINA = PER_PAGINA
    # La banda delle tessere si stringe quando le pagine sono piu' d'una: senza
    # margine dedicato la freccia e l'ultima tessera si sovrapponevano (segnalato da
    # Riccardo su uno screenshot). 0.86 e non di meno: con tre tessere per pagina
    # (mai piu' di tre) c'e' margine per tenerle vicine alla misura dell'hub
    # Impostazioni, che e' 0.9 -- la stessa banda di quando stanno tutte in una
    # pagina. Una scena che tiene la propria banda piena in config.py ridefinisce
    # BANDA_PIENA (lo fa l'hub delle Impostazioni).
    BANDA_PIENA = 0.9
    BANDA_A_PAGINE = 0.86

    def _totale(self) -> int:  # pragma: no cover - ridefinito dalle scene
        return 0

    def _costruisci_voci(self) -> None:  # pragma: no cover - ridefinito dalle scene
        ...

    # --- conti ---------------------------------------------------------------
    def _pagine(self) -> int:
        return max(1, (self._totale() + self.PER_PAGINA - 1) // self.PER_PAGINA)

    def _fetta(self, elementi: list) -> list:
        """Gli elementi di questa pagina, riportando la pagina dentro i limiti.

        Serve la riga di riporto: eliminando un sentiero l'ultima pagina puo'
        sparire sotto i piedi di chi ci sta sopra.
        """
        self.pagina = min(self.pagina, self._pagine() - 1)
        inizio = self.pagina * self.PER_PAGINA
        return elementi[inizio:inizio + self.PER_PAGINA]

    def _con_frecce(self, voci: list) -> list:
        """Le voci della pagina fra le due frecce, quelle che servono."""
        prima = [("sx", None)] if self.pagina > 0 else []
        dopo = [("dx", None)] if self.pagina < self._pagine() - 1 else []
        return prima + list(voci) + dopo

    def _banda(self) -> float:
        return self.BANDA_PIENA if self._totale() <= self.PER_PAGINA else self.BANDA_A_PAGINE

    def _colonne(self) -> int:
        """Quante celle larga e' la banda: il TOTALE fino a tre, non quante ne
        stanno su questa pagina. E' questo che tiene ferma la misura della
        tessera da una pagina all'altra."""
        return max(1, min(self.PER_PAGINA, self._totale()))

    # --- girare pagina -------------------------------------------------------
    def _prima_tessera(self) -> int:
        """L'indice della prima voce che NON e' una freccia, 0 se non ce n'e'.

        Serve a `_gira`: le frecce stanno in testa e in coda alla lista, quindi
        l'indice 0 di una pagina che non sia la prima e' la freccia "sx". Chi
        preme "avanti" si ritrovava il focus proprio sulla freccia che riporta
        indietro, e la voce diceva "indietro" subito dopo aver detto "avanti".
        """
        return next((i for i, (tipo, _) in enumerate(self.voci)
                     if tipo not in ("sx", "dx")), 0)

    def _gira(self, verso: int) -> None:
        nuova = self.pagina + verso
        if not 0 <= nuova < self._pagine():
            self.app.suoni.riproduci("elemento_bloccato")
            return
        self.pagina = nuova
        # Prima la lista nuova, poi il focus: `_prima_tessera` legge `self.voci`,
        # che fino a questa riga sono ancora quelle della pagina che si lascia.
        self.selezione = 0
        self._costruisci_voci()
        self.selezione = self._prima_tessera()
        self.app.suoni.riproduci("cambio_schermata")
        self.annuncia_focus()

    # --- frecce: zone e disegno ----------------------------------------------
    def _zone_frecce(self, size, cy: int) -> list:
        """I rettangoli cliccabili delle frecce presenti, col loro indice."""
        larghezza, altezza = size
        zone = []
        for tipo, x in _FRECCIA_X.items():
            indice = next((i for i, (t, _) in enumerate(self.voci) if t == tipo), None)
            if indice is None:
                continue
            rect = pygame.Rect(0, 0, int(larghezza * _FRECCIA_LARGHEZZA),
                               int(altezza * _FRECCIA_ALTEZZA))
            rect.center = (int(larghezza * x), cy)
            zone.append((rect, indice))
        return zone

    def _disegna_freccia(self, superficie, rect, verso: str, selezionato: bool) -> None:
        widget.disegna_freccia(superficie, rect.center, verso,
                               int(rect.height * 0.9), tema.COLORE_PRIMARIO)
        if selezionato:
            widget.disegna_focus(superficie, rect)
