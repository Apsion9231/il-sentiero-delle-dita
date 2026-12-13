"""Scena CARATTERE (educatrice): scelta del font (Fase 3).

Nasce da una segnalazione dell'educatrice: Atkinson Hyperlegible non le va bene
su alcune lettere in italiano, e lo standard che usa a scuola e' Arial. Il font
non e' piu' una decisione del codice ma una sua scelta, come gia' i colori. Dal
24 ottobre 2026 le righe sono tre (Liberation, Luciole, DejaVu Sans) e Atkinson
non c'e' piu': l'elenco e' `config.FONT_DISPONIBILI`, e qui non c'e' niente da
cambiare quando cresce.

Struttura identica a ui/scena_colori.py: elenco di righe, frecce/Tab o mouse,
ANTEPRIMA DAL VIVO (spostando il focus l'app intera si ridisegna in quel font),
Invio conferma e salva, uscire senza confermare ripristina il font salvato.

Ogni riga scrive il proprio nome NEL FONT CHE RAPPRESENTA: il campione e' il nome
stesso, e non serve altro per confrontarli.

A schermo c'e' il nome tecnico ("Liberation Sans (Arial)"), nella clip vocale il
nome semplice ("Arial"): la sintesi su "parentesi" fa un pasticcio.
Le due forme stanno in config.FONT_DISPONIBILI.
"""
from __future__ import annotations

import pygame

import config
from ui import tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena


class ScenaFont(MenuMouseMixin, Scena):
    def __init__(self, app):
        super().__init__(app)
        self.ids = list(config.FONT_IDS)
        try:
            self.selezione = self.ids.index(self.app.impostazioni.font)
        except ValueError:
            self.selezione = 0

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")

    def esce(self) -> None:
        # Ripristina il font salvato (annulla un'anteprima non confermata).
        self.app.anteprima_font(self.app.impostazioni.font)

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

    def _etichetta_vocale(self, indice):
        return tema.voce_font(self.ids[indice])

    def _anteprima(self) -> None:
        self.app.anteprima_font(self.ids[self.selezione])

    def _attiva(self) -> None:
        self.app.imposta_font(self.ids[self.selezione])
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
            superficie, "Carattere", self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.12)),
        )
        for rect, i in self._zone((larghezza, altezza)):
            self._disegna_riga(superficie, rect, self.ids[i], i == self.selezione)

    def _disegna_riga(self, superficie, rect, id_font, selezionato) -> None:
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
        if selezionato:
            widget.disegna_focus(superficie, rect)

        nome = tema.nome_font(id_font)
        # Scritta NEL FONT CHE RAPPRESENTA, non in quello corrente: con l'anteprima
        # dal vivo le due righe diventerebbero uguali proprio mentre le si confronta.
        # Il corpo si MISURA (i font hanno larghezze diverse e a 1280x720
        # "Liberation Sans (Arial)" uscirebbe dai bordi del pulsante).
        interno = rect.inflate(-int(rect.width * 0.10), -int(rect.height * 0.28))
        widget.disegna_testo_centrato(
            superficie, nome,
            widget.font_nel_riquadro(interno, nome, id_font=id_font),
            tema.COLORE_PRIMARIO, rect.center,
        )
