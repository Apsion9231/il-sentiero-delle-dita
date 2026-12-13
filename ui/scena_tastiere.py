"""Scena TASTIERA (educatrice): scelta della geometria di tastiera (Fase 3).

Nasce da una segnalazione dell'educatrice: la tastiera del suo portatile non e'
quella che l'app disegnava. Fotografandone nove vere (25 agosto 2026, desktop e
portatili) sono venute fuori TRE geometrie, che si distinguono in due punti soli
-- se l'Invio e' ad L o rettangolare, e se il tasto `<>` sta accanto alla Z o in
basso vicino ad ALT GR. Sette delle nove erano ISO, che infatti resta il default.

Struttura come ui/scena_colori.py e ui/scena_font.py: elenco di righe,
frecce/Tab o mouse, Invio conferma e salva, Esc esce senza cambiare niente. In
fondo NON c'e' la riga di aiuto ("Frecce o mouse per scegliere..."): la porta
gia' l'hub da cui si arriva, e ripeterla su ognuna delle tre schermate figlie
era ridondante (richiesta dell'educatrice, 25 agosto 2026).

**Manca pero' l'ANTEPRIMA DAL VIVO che hanno le altre due, ed e' voluto**: qui
non c'e' niente da mostrare, perche' la schermata e' di solo testo e la tastiera
virtuale si vede solo dentro gli esercizi. Applicare la geometria al passaggio
del focus e poi annullarla con Esc lascerebbe solo l'occasione di un disallineamento
fra quello che l'app usa e quello che c'e' scritto sul disco.

A schermo va il nome col segno che si riconosce guardando la propria tastiera
("Invio non ad L", "< > vicino ad ALT GR"); nella clip vocale solo il nome corto,
perche' SAPI su parentesi e simboli fa il pasticcio gia' noto. E' lo stesso
trattamento a due forme di "Liberation Sans (Arial)", e le due forme stanno in
config.TASTIERE_DISPONIBILI.

In fondo c'e' il recapito per chi ha una tastiera diversa da tutte e tre. E'
SOLO UNA SCRITTA: non entra in `self.ids`, non ha zona in `_zone`, quindi non
prende mai il focus e non viene mai letta a voce -- esattamente come il
sottotitolo della home. Non e' cliccabile: l'app resta offline e a schermo intero.
"""
from __future__ import annotations

import pygame

import config
from core import tastiera as _tastiera
from ui import tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena


class ScenaTastiere(MenuMouseMixin, Scena):
    def __init__(self, app):
        super().__init__(app)
        self.ids = list(config.TASTIERE_IDS)
        try:
            self.selezione = self.ids.index(self.app.impostazioni.tastiera)
        except ValueError:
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
            self.selezione = (self.selezione + 1) % len(self.ids)
            self.annuncia_focus()
        elif evento.key == pygame.K_UP:
            self.selezione = (self.selezione - 1) % len(self.ids)
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _etichetta_vocale(self, indice):
        return config.TASTIERE_DISPONIBILI[self.ids[indice]]["voce"]

    def _attiva(self) -> None:
        self.app.imposta_tastiera(self.ids[self.selezione])
        self.app.suoni.riproduci("profilo_creato")
        self.app.pop()

    # --- layout condiviso ----------------------------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        larg = int(larghezza * config.FRAZIONE_LARGHEZZA_RIGA_TASTIERE)
        alt = int(altezza * config.FRAZIONE_ALTEZZA_RIGA_TASTIERE)
        gap = int(altezza * config.GAP_RIGHE_TASTIERE)
        y0 = int(altezza * config.AREA_TOP_RIGHE_TASTIERE)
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
            superficie, "Tastiera", self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.12)),
        )
        for rect, i in self._zone((larghezza, altezza)):
            self._disegna_riga(superficie, rect, self.ids[i], i == self.selezione)
        self._disegna_recapito(superficie, (larghezza, altezza))

    def _riquadro_nome(self, rect: pygame.Rect) -> pygame.Rect:
        """Lo spazio in cui il nome della geometria deve stare."""
        return rect.inflate(-int(rect.width * 0.06), -int(rect.height * 0.30))

    def _font_riga(self, rect: pygame.Rect, nome: str = "") -> pygame.font.Font:
        """Il corpo si MISURA e non si stima: la riga dell'ANSI e' lunga il
        doppio di quella dell'ISO, e a 1280x720 con un corpo fisso uscirebbe dai
        bordi del pulsante. E' lo stesso conto che fa la schermata Carattere per
        "Liberation Sans (Arial)".

        Ma qui si misura sul nome PIU' LUNGO e lo si usa per tutte e tre, mentre
        Carattere misura riga per riga: li' ogni riga e' scritta nel font che
        rappresenta e i corpi diversi si spiegano da soli, qui invece tre corpi
        diversi si leggerebbero come tre cose di importanza diversa. E' lo stesso
        motivo per cui i contatori dell'esercizio Lettere si misurano sulla
        stringa piu' lunga possibile e non su quella del momento.
        """
        piu_lungo = max((d["nome"] for d in config.TASTIERE_DISPONIBILI.values()), key=len)
        return widget.font_nel_riquadro(self._riquadro_nome(rect), piu_lungo)

    def _disegna_riga(self, superficie, rect, id_tastiera, selezionato) -> None:
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
        if selezionato:
            widget.disegna_focus(superficie, rect)

        nome = config.TASTIERE_DISPONIBILI[id_tastiera]["nome"]
        widget.disegna_testo_centrato(
            superficie, nome, self._font_riga(rect, nome),
            tema.COLORE_PRIMARIO, rect.center,
        )

    def _impagina_recapito(self, size) -> tuple[list[str], int, int]:
        """Righe del recapito, y della prima e passo fra le righe.

        Sta a parte dal disegno cosi' il collaudo del layout misura QUESTO e non
        una propria copia del conto: un test che rifa' l'impaginazione per conto
        suo collauda `widget.avvolgi`, non la schermata.
        """
        larghezza, altezza = size
        font = self.app.font_piccolo
        righe = widget.avvolgi(
            config.TESTO_ALTRE_TASTIERE, font,
            int(larghezza * config.FRAZIONE_LARGHEZZA_RECAPITO_TASTIERE),
        )
        return (righe,
                int(altezza * config.CENTRO_Y_RECAPITO_TASTIERE),
                int(font.get_height() * tema.INTERLINEA))

    def _disegna_recapito(self, superficie, size) -> None:
        """Il recapito per chi ha una tastiera diversa da tutte e tre.

        Il testo si impagina su piu' righe da se': e' lungo, e a 1280x720 su una
        riga sola andrebbe a un corpo illeggibile. L'indirizzo va su una riga
        sua in COLORE_EVIDENZA.
        """
        font = self.app.font_piccolo
        righe, y, _ = self._impagina_recapito(size)
        fine = widget.disegna_paragrafo(
            superficie, righe, font, tema.COLORE_PRIMARIO, size[0] // 2, y)
        widget.disegna_testo_centrato(
            superficie, config.INDIRIZZO_SITO, font, tema.COLORE_EVIDENZA,
            (size[0] // 2, fine))
