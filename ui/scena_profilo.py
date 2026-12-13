"""Scena PROFILO: menu del singolo bambino (FASE-2 §3).

Avatar + nome in alto, i pulsanti delle attivita' (ESERCIZI, RECORD GIOCHI) e una
barra di avanzamento sulle lezioni. Navigabile da tastiera e da mouse.

Il nome della voce "record_giochi" e' anche lo SLUG della sua clip vocale
(`_etichetta_vocale` restituisce il nome della voce): i due non possono divergere.
"""
from __future__ import annotations

import pygame

from ui import avatar, tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena

_ETICHETTE = {"esercizi": "ESERCIZI", "record_giochi": "RECORD GIOCHI"}


class ScenaProfilo(MenuMouseMixin, Scena):
    def __init__(self, app):
        super().__init__(app)
        self.voci = ["esercizi", "record_giochi"]
        self.selezione = 0

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.gestisci_mouse(evento):
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % len(self.voci)
            self.annuncia_focus()
        elif evento.key == pygame.K_UP:
            self.selezione = (self.selezione - 1) % len(self.voci)
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _etichetta_vocale(self, indice):
        return self.voci[indice]  # "esercizi" / "record_giochi"

    def _attiva(self) -> None:
        voce = self.voci[self.selezione]
        if voce == "esercizi":
            from ui.scena_percorso import ScenaPercorso

            corrente = self.app.profilo_attivo.ultima_lezione
            self.app.push(ScenaPercorso(self.app, corrente))
        elif voce == "record_giochi":
            from ui.scena_record import ScenaRecord

            self.app.push(ScenaRecord(self.app))

    # --- layout condiviso ----------------------------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        larg_puls = int(larghezza * 0.5)
        alt_puls = int(altezza * 0.13)
        gap = int(altezza * 0.04)
        y0 = int(altezza * 0.46)
        zone = []
        for i in range(len(self.voci)):
            rect = pygame.Rect(0, 0, larg_puls, alt_puls)
            rect.center = (larghezza // 2, y0 + i * (alt_puls + gap) + alt_puls // 2)
            zone.append((rect, i))
        return zone

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        profilo = self.app.profilo_attivo

        lato = int(min(larghezza, altezza) * 0.18)
        reg = pygame.Rect(0, 0, lato, lato)
        reg.center = (larghezza // 2, int(altezza * 0.16))
        avatar.disegna_avatar(superficie, profilo.avatar, reg)
        widget.disegna_testo_centrato(
            superficie, profilo.nome, self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.33)),
        )

        for rect, i in self._zone((larghezza, altezza)):
            widget.disegna_pulsante(
                superficie, rect, _ETICHETTE[self.voci[i]], self.app.font_corpo,
                selezionato=(i == self.selezione),
            )

        self._disegna_avanzamento(superficie)

    def _disegna_avanzamento(self, superficie: pygame.Surface) -> None:
        larghezza, altezza = superficie.get_size()
        # Si contano solo le lezioni che esistono davvero: un profilo puo'
        # portarsi dietro chiavi di un percorso precedente, e senza il filtro
        # "completate" superava "totale" e la barra sfondava il proprio bordo.
        numeri = self.app.lezioni.numeri
        totale = len(numeri)
        stati = self.app.profilo_attivo.lezioni
        completate = sum(1 for n in numeri if n in stati and stati[n].completata)

        barra = pygame.Rect(0, 0, int(larghezza * 0.7), int(altezza * 0.05))
        barra.center = (larghezza // 2, int(altezza * 0.85))
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, barra, width=3, border_radius=6)
        if totale > 0 and completate > 0:
            pieno = barra.copy()
            pieno.width = int(barra.width * completate / totale)
            pygame.draw.rect(superficie, tema.COLORE_FATTO, pieno, border_radius=6)
        widget.disegna_testo_centrato(
            superficie, f"Lezioni completate: {completate} su {totale}",
            self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * 0.92)),
        )
