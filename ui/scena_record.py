"""Scena RECORD GIOCHI (dal menu del bambino): una riga per gioco, il suo record.

Sostituisce la vecchia schermata Statistiche (FASE-2 §8), che l'educatrice ha
giudicato inservibile: era una tabella di sessioni in carattere piccolo,
scorribile cinque righe alla volta, con un pulsante di export CSV. Roba da
adulti, e per giunta niente che il bambino potesse riconoscere come suo.

Questa e' una pagina PER IL BAMBINO: `config.TOTALE_GIOCHI` righe -- il nome del
gioco e il punteggio piu' alto che ha fatto -- tutte in una schermata sola, col
carattere piu' grande che ci sta. Niente scorrimento: era proprio quello a
rendere inutile la schermata di prima.

Dieci righe superano la redline "<= 5 elementi per schermata". E' una deroga
voluta (richiesta di Riccardo, 26 agosto 2026): sono una TABELLA da leggere, non
dieci comandi fra cui scegliere. Nessuna riga prende il focus, nessuna si clicca.

Non ha voci selezionabili -- niente MenuMouseMixin -- quindi si esce col
pulsante Indietro globale di main.py o con Esc.

Il titolo viene letto a voce all'entrata. Le righe NO, ed e' un limite noto: il
punteggio e' un numero qualunque e le clip sono tutte pre-generate (redline
offline, nessun TTS a runtime), quindi una riga letta direbbe il nome del gioco e
tacerebbe proprio il dato che conta.
"""
from __future__ import annotations

import pygame

import config
from giochi import elenco
from ui import tema, widget
from ui.scena import Scena

_TITOLO = "Record giochi"


class ScenaRecord(Scena):
    def entra(self) -> None:
        self.app.suoni.annuncia("record_giochi", fallback="cambio_schermata")

    def al_confine(self) -> bool:
        """Nessuna riga prende il focus (vedi sopra): il TAB esce SEMPRE subito
        verso il pulsante Indietro, non c'e' altro da scorrere in questa
        schermata."""
        return True

    # --- dati ----------------------------------------------------------------
    def righe(self) -> list[tuple[str, str]]:
        """Le righe da mostrare: (nome del gioco, punteggio gia' scritto).

        Il record e' il massimo su TUTTE le lezioni (`Profilo.record_massimo`):
        lo stesso gioco ricade su piu' lezioni e ognuna tiene il proprio record.
        Trattino dove non c'e' niente da mostrare -- gioco non ancora esistente
        oppure esistente ma mai giocato: lo zero direbbe "partita andata male".
        """
        profilo = self.app.profilo_attivo
        righe = []
        for posto in elenco.GIOCHI:
            punti = 0
            if posto.chiave is not None and profilo is not None:
                punti = profilo.record_massimo(posto.chiave)
            righe.append((posto.titolo, str(punti) if punti else config.SENZA_RECORD))
        return righe

    # --- layout --------------------------------------------------------------
    def _zone(self, size) -> list[pygame.Rect]:
        """Il rettangolo di ogni riga: unica fonte della geometria."""
        larghezza, altezza = size
        larg = int(larghezza * config.FRAZIONE_LARGHEZZA_RIGA_RECORD)
        alt = int(altezza * config.FRAZIONE_ALTEZZA_RIGA_RECORD)
        gap = int(altezza * config.GAP_RIGHE_RECORD)
        y0 = int(altezza * config.AREA_TOP_RIGHE_RECORD)
        zone = []
        for i in range(config.TOTALE_GIOCHI):
            rect = pygame.Rect(0, 0, larg, alt)
            rect.topleft = ((larghezza - larg) // 2, y0 + i * (alt + gap))
            zone.append(rect)
        return zone

    def _riquadro_interno(self, rect: pygame.Rect) -> pygame.Rect:
        return rect.inflate(
            -int(rect.width * config.MARGINE_ORIZZONTALE_RIGA_RECORD * 2),
            -int(rect.height * config.MARGINE_VERTICALE_RIGA_RECORD * 2),
        )

    def _font_riga(self, rect: pygame.Rect) -> pygame.font.Font:
        """Un corpo SOLO per tutte le righe, misurato sulla piu' lunga possibile.

        Dieci corpi diversi si leggerebbero come dieci cose di importanza diversa
        (e' la lezione della schermata Tastiera). La stringa di prova e' il titolo
        piu' lungo piu' un punteggio a quattro cifre: cosi' il corpo non cambia
        quando un bambino passa da 999 a 1000 punti.
        """
        piu_lungo = max((posto.titolo for posto in elenco.GIOCHI), key=len)
        return widget.font_nel_riquadro(
            self._riquadro_interno(rect), f"{piu_lungo}    0000"
        )

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        widget.disegna_testo_centrato(
            superficie, _TITOLO, self.app.font_titolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_TITOLO_RECORD)),
        )
        zone = self._zone((larghezza, altezza))
        font = self._font_riga(zone[0])
        for rect, (nome, punti) in zip(zone, self.righe()):
            self._disegna_riga(superficie, rect, font, nome, punti)

    def _disegna_riga(self, superficie, rect, font, nome: str, punti: str) -> None:
        """Nome a sinistra, punteggio a destra, dentro la cornice della riga.

        La cornice e' quello che li tiene insieme: fra la fine del nome e il
        punteggio restano quattrocento pixel di vuoto a 1080p, e senza una riga
        che li leghi si leggerebbero come due colonne scollegate (per lo stesso
        motivo la riga non e' larga quanto lo schermo). Non e' una cornice di
        focus -- qui non c'e' focus e non si clicca niente -- quindi resta il
        bordo sottile di sempre, non quello grosso di ui/widget.py::disegna_focus.
        """
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
        interno = self._riquadro_interno(rect)
        widget.disegna_testo_centrato(
            superficie, nome, font, tema.COLORE_PRIMARIO,
            (interno.left + font.size(nome)[0] // 2, rect.centery),
        )
        # Il punteggio in evidenza, il trattino no: quello non e' un traguardo.
        colore = tema.COLORE_PRIMARIO if punti == config.SENZA_RECORD else tema.COLORE_EVIDENZA
        widget.disegna_testo_centrato(
            superficie, punti, font, colore,
            (interno.right - font.size(punti)[0] // 2, rect.centery),
        )
