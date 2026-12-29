"""Scena ICONA: "Vuoi l'icona sul desktop?" (solo versione del Microsoft Store).

Ci si arriva in due modi: da sola, sopra la home, alla prima apertura
(`main.App._offri_icona`), e dalla tessera "Icona sul desktop" delle Impostazioni.
Il collegamento lo fa `core/collegamento.py`, e solo dopo un Si'.

Una pagina per volta: la domanda con Si' e No, poi l'esito con "Prosegui". Se
l'icona c'e' gia', si apre direttamente la pagina che lo dice.

**All'inizio nessun pulsante e' selezionato**, a differenza delle altre schermate:
Invio e barra spaziatrice sono i tasti che un bambino preme a caso, e con il fuoco
gia' sul Si' un tasto sfiorato metterebbe l'icona senza che nessuno l'abbia
deciso. Finche' non si sceglie, quei due tasti ridicono la domanda. Vale anche col
mouse: il puntatore che passa sul Si' (o che ci sta gia' all'apertura: SDL lo
manda da solo) lo illumina e lo dice, ma per sceglierlo serve il clic, o una
freccia. Trovato dal verificatore indipendente il 15 dicembre 2026.

Ogni uscita vale come risposta, Esc compreso: la domanda non si ripete piu'. Chi
chiude il programma senza rispondere, invece, la ritrova alla prossima apertura.
"""
from __future__ import annotations

import pygame

import config
from core import collegamento
from ui import tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena

# Per pagina: (id, scritta, slug della clip) dei pulsanti.
_SI_NO = (("si", "Sì", "si"), ("no", "No", "no"))
_PROSEGUI = (("prosegui", "Prosegui", "prosegui"),)


class ScenaIcona(MenuMouseMixin, Scena):
    def __init__(self, app):
        super().__init__(app)
        self._mostra(collegamento.GIA_PRESENTE if collegamento.presente() else "domanda")

    def _mostra(self, pagina: str) -> None:
        self.pagina = pagina
        self.slug, self.titolo, self.righe = config.ICONA_PAGINE[pagina]
        self.pulsanti = _SI_NO if pagina == "domanda" else _PROSEGUI
        self.selezione = -1 if pagina == "domanda" else 0
        # Invio e barra spaziatrice valgono solo su un pulsante scelto coi tasti.
        self.scelto_coi_tasti = pagina != "domanda"

    def _annuncia_pagina(self) -> None:
        # Protetta: all'apertura il puntatore puo' stare gia' sopra un pulsante, e
        # la sua etichetta taglierebbe la domanda.
        self.app.suoni.annuncia(self.slug, fallback="cambio_schermata", protetta=True)

    def entra(self) -> None:
        self._annuncia_pagina()

    def esce(self) -> None:
        self.app.segna_icona_chiesta()

    def mostra_indietro(self) -> bool:
        # La domanda ha gia' il suo No e l'esito il suo Prosegui.
        return False

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        prima = self.selezione
        if self.gestisci_mouse(evento):
            if self.pagina == "domanda" and self.selezione != prima:
                self.scelto_coi_tasti = False
            return
        if evento.type != pygame.KEYDOWN:
            return
        n = len(self.pulsanti)
        if evento.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % n
            self.scelto_coi_tasti = True
            self.annuncia_focus()
        elif evento.key in (pygame.K_LEFT, pygame.K_UP):
            self.selezione = (max(self.selezione, 0) - 1) % n
            self.scelto_coi_tasti = True
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.scelto_coi_tasti:
                self._attiva()
            else:
                self._annuncia_pagina()
        elif evento.key == pygame.K_F1:
            self._annuncia_pagina()

    def _etichetta_vocale(self, indice):
        return self.pulsanti[indice][2]

    def _attiva(self) -> None:
        if self.pulsanti[self.selezione][0] == "si":
            self._mostra(collegamento.crea())
            self._annuncia_pagina()
            return
        self.app.suoni.ferma_voce()
        self.app.pop()

    # --- layout condiviso (disegno + mouse) ----------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        larg = int(larghezza * config.PULSANTE_ICONA[0])
        alt = int(altezza * config.PULSANTE_ICONA[1])
        gap = int(larghezza * config.GAP_PULSANTI_ICONA)
        n = len(self.pulsanti)
        x0 = (larghezza - larg * n - gap * (n - 1)) // 2
        y = int(altezza * config.CENTRO_Y_PULSANTI_ICONA) - alt // 2
        return [(pygame.Rect(x0 + i * (larg + gap), y, larg, alt), i) for i in range(n)]

    # --- disegno -------------------------------------------------------------
    def font_titolo(self, size) -> pygame.font.Font:
        """Il corpo dei titoli, piu' piccolo solo se il titolo non ci sta."""
        larghezza = int(size[0] * config.LARGHEZZA_TITOLO_ICONA)
        if self.app.font_titolo.size(self.titolo)[0] <= larghezza:
            return self.app.font_titolo
        fascia = pygame.Rect(0, 0, larghezza, self.app.font_titolo.get_height())
        return widget.font_nel_riquadro(fascia, self.titolo, frazione=1.0)

    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        widget.disegna_testo_centrato(
            superficie, self.titolo, self.font_titolo((larghezza, altezza)),
            tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_TITOLO_ICONA)),
        )
        widget.disegna_paragrafo(
            superficie, list(self.righe), self.app.font_corpo, tema.COLORE_PRIMARIO,
            larghezza // 2, int(altezza * config.CENTRO_Y_RIGHE_ICONA),
        )
        for rect, i in self._zone((larghezza, altezza)):
            widget.disegna_pulsante(superficie, rect, self.pulsanti[i][1],
                                    self.app.font_corpo, selezionato=(i == self.selezione))
