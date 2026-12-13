"""Supporto mouse condiviso per le scene a elenco di voci (FASE-2: mouse).

L'educatrice ha indicato il mouse come input fondamentale. Questo mixin dà a una
scena "a pulsanti" il comportamento standard, senza duplicare codice:
  - passaggio del mouse su una voce  -> quella voce prende il focus (+ suono);
  - clic sinistro su una voce         -> la seleziona e la attiva.

La scena che lo usa deve:
  - avere un attributo intero `self.selezione`;
  - implementare `_zone(size) -> list[(pygame.Rect, indice)]` (i rettangoli
    cliccabili, nello stesso ordine della selezione da tastiera);
  - implementare `_attiva()` (esegue la voce corrente);
  - opzionalmente ridefinire `SUONO_FOCUS`.
Nel suo `gestisci_evento` deve chiamare `if self.gestisci_mouse(evento): return`.
"""
from __future__ import annotations

import pygame

import config


class MenuMouseMixin:
    SUONO_FOCUS = "cambio_schermata"

    def _zone(self, size):  # pragma: no cover - ridefinito dalle scene
        return []

    def _attiva(self) -> None:  # pragma: no cover - ridefinito dalle scene
        ...

    def _etichetta_vocale(self, indice) -> str | tuple | None:
        """Slug della clip vocale della voce `indice` (None = solo suono focus)."""
        return None

    def annuncia_focus(self) -> None:
        """Feedback del focus: clip vocale dell'etichetta se esiste, altrimenti
        il suono di spostamento. Usato sia dal mouse sia dalla tastiera.

        Con antirimbalzo: la stessa voce non riparte se e' appena stata detta
        (col mouse sul bordo di un pulsante il focus rimbalza, e la clip
        ricominciava a ogni rientro).

        Cede alla clip d'ingresso: all'apertura il puntatore sta gia' da qualche
        parte e il focus non l'ha scelto nessuno, quindi l'etichetta aspetta il
        proprio turno invece di coprire il nome del software e i campanacci.
        """
        etichetta = self._etichetta_vocale(self.selezione)
        if etichetta is None:
            self.app.suoni.annuncia(fallback=self.SUONO_FOCUS,
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                    cede=True)
            return
        slugs = etichetta if isinstance(etichetta, tuple) else (etichetta,)
        self.app.suoni.annuncia(*slugs, fallback=self.SUONO_FOCUS,
                                antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                cede=True)

    def _indice_sotto(self, pos):
        for rect, indice in self._zone(self.app.schermo.get_size()):
            if rect.collidepoint(pos):
                return indice
        return None

    def gestisci_mouse(self, evento: pygame.event.Event) -> bool:
        """True se l'evento era del mouse ed è stato gestito."""
        if evento.type == pygame.MOUSEMOTION:
            indice = self._indice_sotto(evento.pos)
            if indice is not None and indice != self.selezione:
                self.selezione = indice
                self.annuncia_focus()
            return True
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            indice = self._indice_sotto(evento.pos)
            if indice is not None:
                self.selezione = indice
                self._attiva()
            return True
        return False

    # --- aggancio col pulsante "Indietro" globale (main.py) -------------------
    # Implementazione generica per QUALUNQUE scena col mixin: usa gli stessi
    # `_zone(size)` e `self.selezione` gia' richiesti sopra, quindi non serve
    # ridefinire nulla scena per scena.
    def al_confine(self) -> bool:
        n = len(self._zone(self.app.schermo.get_size()))
        return n > 0 and self.selezione == n - 1

    def assumi_focus(self) -> None:
        if self._zone(self.app.schermo.get_size()):
            self.selezione = 0
            self.annuncia_focus()
