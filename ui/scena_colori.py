"""Scena COLORI (educatrice): scelta della palette colore (FASE-2 §13).

Ci si arriva da Impostazioni (ui/scena_impostazioni.py), che dalla Fase 3 e' un
hub a quadrati: prima questa schermata ERA le impostazioni.

Permette di adattare il contrasto al residuo visivo del bambino: colori vivaci
oppure modalita' monocromatiche ad altissimo contrasto (bianco/nero, giallo/nero,
ecc.). Ogni riga mostra un campione della palette; spostando il focus l'intera
schermata si ricolora dal vivo (anteprima). Invio/clic conferma e salva; uscire
senza confermare ripristina la palette salvata.
"""
from __future__ import annotations

import pygame

from ui import tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena


class ScenaColori(MenuMouseMixin, Scena):
    def __init__(self, app):
        super().__init__(app)
        self.ids = list(tema.PALETTE_IDS)
        try:
            self.selezione = self.ids.index(self.app.impostazioni.palette)
        except ValueError:
            self.selezione = 0

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")

    def esce(self) -> None:
        # Ripristina la palette salvata (annulla un'anteprima non confermata).
        tema.applica_palette(self.app.impostazioni.palette)

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        prima = self.selezione
        if self.gestisci_mouse(evento):
            if self.selezione != prima:
                self._anteprima()
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % len(self.ids)
            self._dopo_spostamento()
        elif evento.key == pygame.K_UP:
            self.selezione = (self.selezione - 1) % len(self.ids)
            self._dopo_spostamento()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _dopo_spostamento(self) -> None:
        self.annuncia_focus()
        self._anteprima()

    _CLIP_PALETTE = {
        "colori": "rosso_su_nero",
        "giallo_nero": "monocromatica_giallo_su_nero",
        "bianco_nero": "bianco_su_nero",
        "nero_bianco": "nero_su_bianco",
        "bianco_blu": "bianco_su_blu",
    }

    def _etichetta_vocale(self, indice):
        return self._CLIP_PALETTE.get(self.ids[indice])

    def _anteprima(self) -> None:
        tema.applica_palette(self.ids[self.selezione])

    def _attiva(self) -> None:
        self.app.imposta_palette(self.ids[self.selezione])
        self.app.suoni.riproduci("profilo_creato")
        self.app.pop()

    # --- layout condiviso ----------------------------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        larg = int(larghezza * 0.62)
        alt = int(altezza * 0.115)
        gap = int(altezza * 0.02)
        y0 = int(altezza * 0.26)
        zone = []
        for i in range(len(self.ids)):
            rect = pygame.Rect(0, 0, larg, alt)
            rect.center = (larghezza // 2, y0 + i * (alt + gap) + alt // 2)
            zone.append((rect, i))
        return zone

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        widget.disegna_testo_centrato(
            superficie, "Colori", self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.12)),
        )
        for rect, i in self._zone((larghezza, altezza)):
            self._disegna_riga(superficie, rect, self.ids[i], i == self.selezione)

    def _disegna_riga(self, superficie, rect, id_palette, selezionato) -> None:
        pal = tema.PALETTE[id_palette]
        # Campione: riquadro pieno col fondo della palette.
        campione = pygame.Rect(0, 0, int(rect.height * 0.9), int(rect.height * 0.9))
        campione.midleft = (rect.left + 10, rect.centery)
        pygame.draw.rect(superficie, pal["sfondo"], campione, border_radius=6)
        pygame.draw.rect(superficie, pal["primario"], campione, width=3, border_radius=6)
        # Ogni palette (tutte monocromatiche) mostra un pallino col colore primario.
        pygame.draw.circle(superficie, pal["primario"], campione.center, int(campione.height * 0.28))

        # Bordo del pulsante + focus.
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
        if selezionato:
            widget.disegna_focus(superficie, rect)

        nome = tema.nome_palette(id_palette)
        centro_testo = (rect.left + int(rect.width * 0.58), rect.centery)
        widget.disegna_testo_centrato(superficie, nome, self.app.font_corpo, tema.COLORE_PRIMARIO, centro_testo)
