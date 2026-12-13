"""Schermata figlia di Impostazioni a RIGHE: una preferenza, un elenco di opzioni.

Estratta il 12 settembre 2026 da `ui/scena_sonoro.py` e `ui/scena_schermo.py`,
che erano la stessa schermata scritta due volte: `gestisci_evento`,
`_etichetta_vocale`, `_zone`, `disegna` e `_disegna_riga` erano identiche riga
per riga, e cambiavano solo la tupla delle opzioni, il titolo e il metodo di
`App` da chiamare all'Invio. E' la stessa ragione per cui `ui/paginazione.py`
esiste: la seconda copia non doveva esistere, e la terza sarebbe arrivata con la
prossima preferenza.

Cosa mette la scena che eredita:

  - `TITOLO`, la scritta in cima;
  - `VOCI`, una tupla di `(valore, testo a schermo, slug della clip)`; l'ordine
    e' quello che l'educatrice legge, e per convenzione la prima e' l'opzione di
    sempre, che e' anche il default;
  - `_valore_corrente()`, cosa dice oggi l'impostazione -- decide su quale riga
    si apre la schermata;
  - `_applica(valore)`, il metodo di `App` che salva e applica.

**Niente anteprima dal vivo**, a differenza di `ui/scena_colori.py` e
`ui/scena_font.py`: le preferenze che passano di qui non hanno un "prima" da
mostrare (una si sente, l'altra cambia la finestra intera), e accenderle al
passaggio del focus vorrebbe dire cambiare il mondo sotto chi sta ancora
scegliendo. Se un giorno servisse, il posto e' un gancio in `_dopo_spostamento`.

Le tre sorelle piu' vecchie -- Colori, Carattere, Tastiera -- **non** sono state
portate qui, ed e' una scelta e non una dimenticanza: hanno l'anteprima dal
vivo, un `esce()` che la annulla, un campione disegnato dentro la riga e una
geometria loro. Farle entrare vuol dire aggiungere ganci per tutte e tre le
cose, cioe' un lavoro con un rischio suo; questa base e' scritta perche' quel
giorno sia possibile, non perche' sia gia' stato fatto.
"""
from __future__ import annotations

import pygame

from ui import tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena


class ScenaScelta(MenuMouseMixin, Scena):
    # Le proporzioni della schermata. Sono attributi di classe e non letterali
    # sparsi nei metodi cosi' una figlia con righe piu' alte o piu' strette le
    # ritocca senza ricopiare `_zone`.
    TITOLO = ""
    VOCI: tuple[tuple[object, str, str], ...] = ()
    CENTRO_Y_TITOLO = 0.12
    LARGHEZZA_RIGA = 0.82
    ALTEZZA_RIGA = 0.145
    GAP_RIGHE = 0.04
    AREA_TOP_RIGHE = 0.32
    # Quanto la riga si stringe prima di misurarci dentro il testo.
    MARGINE_RIGA = (0.08, 0.30)

    def __init__(self, app):
        super().__init__(app)
        corrente = self._valore_corrente()
        self.selezione = next(
            (i for i, (valore, _, _) in enumerate(self.VOCI) if valore == corrente), 0)

    # --- cosa mette la figlia ------------------------------------------------
    def _valore_corrente(self):  # pragma: no cover - ridefinito dalle figlie
        raise NotImplementedError

    def _applica(self, valore) -> None:  # pragma: no cover - ridefinito
        raise NotImplementedError

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.gestisci_mouse(evento):
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % len(self.VOCI)
            self.annuncia_focus()
        elif evento.key == pygame.K_UP:
            self.selezione = (self.selezione - 1) % len(self.VOCI)
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _etichetta_vocale(self, indice):
        return self.VOCI[indice][2]

    def _attiva(self) -> None:
        self._applica(self.VOCI[self.selezione][0])
        # La conferma e' un SUONO e non una voce, quindi si sente anche a
        # riproduzione vocale spenta -- ed e' l'unico modo di sapere che l'Invio
        # e' arrivato, proprio nella schermata dove la voce si spegne. E' la
        # stessa clip delle altre schermate figlie.
        self.app.suoni.riproduci("profilo_creato")
        self.app.pop()

    # --- layout condiviso (disegno + mouse) ----------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        larg = int(larghezza * self.LARGHEZZA_RIGA)
        alt = int(altezza * self.ALTEZZA_RIGA)
        gap = int(altezza * self.GAP_RIGHE)
        y0 = int(altezza * self.AREA_TOP_RIGHE)
        zone = []
        for i in range(len(self.VOCI)):
            rect = pygame.Rect(0, 0, larg, alt)
            rect.center = (larghezza // 2, y0 + i * (alt + gap) + alt // 2)
            zone.append((rect, i))
        return zone

    def interno_riga(self, rect: pygame.Rect) -> pygame.Rect:
        """Lo spazio in cui il testo della riga deve stare.

        Pubblico perche' il test lo chieda alla SCENA invece di ricopiarne la
        formula: un test che rifa' il conto della scena collauda se stesso.
        """
        return rect.inflate(-int(rect.width * self.MARGINE_RIGA[0]),
                            -int(rect.height * self.MARGINE_RIGA[1]))

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        widget.disegna_testo_centrato(
            superficie, self.TITOLO, self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * self.CENTRO_Y_TITOLO)),
        )
        for rect, i in self._zone((larghezza, altezza)):
            self._disegna_riga(superficie, rect, self.VOCI[i][1], i == self.selezione)

    def _disegna_riga(self, superficie, rect, testo, selezionato) -> None:
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
        if selezionato:
            widget.disegna_focus(superficie, rect)
        # Il corpo si MISURA e non si stima: le righe del Sonoro sono lunghe (36
        # e 39 caratteri) e a 1280x720 il corpo di scena sborderebbe dal
        # pulsante. Vale anche dove oggi le righe sono corte: una stima buona per
        # "Finestra" sborderebbe il giorno che ne arrivasse una lunga.
        interno = self.interno_riga(rect)
        widget.disegna_testo_centrato(
            superficie, testo, widget.font_nel_riquadro(interno, testo),
            tema.COLORE_PRIMARIO, rect.center,
        )
