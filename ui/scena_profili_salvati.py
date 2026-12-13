"""Scena PROFILI SALVATI: elenco dei profili + gestione (FASE-2 §3, §4).

Raggiunta dalla home (dalla tessera "Chi si allena oggi?"). Il titolo e' tornato
"Profili salvati" il 10 settembre 2026: era "Sentieri salvati" dal 3 settembre,
e la tessera che apre la schermata ora non porta piu' lo stesso nome del titolo
-- e' voluto (decisione di Riccardo). Il nome interno era ed e' rimasto
"profilo" in ogni caso, vedi core/profili.py.
Mostra i profili a **tre tessere per pagina**, sfogliabili con una freccia
(stesso impianto di `ui/scena_scelta_gioco.py`, senza le rifiniture di quella
schermata -- niente scorrimento animato, niente scenografia: qui basta la
freccia). Selezionando un profilo si entra nel suo menu. Un pulsante "Elimina
profili" attiva la modalita' di cancellazione (per l'educatrice): si tocca il
profilo obsoleto e si conferma con "Si'"/"No", cosi' un bambino non lo cancella
per sbaglio.

**Perche' la paginazione** (29 agosto 2026, richiesta di Riccardo): con piu' di
tre profili la griglia andava a due righe e le tessere si rimpicciolivano --
proprio quello che il limite `config.MAX_PROFILI` (tolto in questa stessa
modifica) doveva evitare facendo eliminare un profilo vecchio. Con le pagine il
limite non serve piu': la tessera resta sempre alla stessa misura, quanti che
siano i profili.

Tre modalita': "scegli" (default), "elimina" (in attesa del profilo da togliere),
"conferma" (Si'/No sul profilo scelto). Mouse e tastiera, annuncio sonoro al focus.
"""
from __future__ import annotations

import pygame

from core import profili
from ui import avatar, tema, widget
from ui.menu import MenuMouseMixin
from ui.paginazione import PaginaMixin
from ui.scena import Scena

# I conti delle pagine e le frecce stanno in ui/paginazione.py dal 10 settembre
# 2026: li usa anche l'hub delle Impostazioni, arrivato a quattro tessere.
_TESSERE_PER_PAGINA = PaginaMixin.PER_PAGINA


class ScenaProfiliSalvati(PaginaMixin, MenuMouseMixin, Scena):
    SUONO_FOCUS = "profilo_focus"

    def __init__(self, app):
        super().__init__(app)
        self.modalita = "scegli"       # "scegli" | "elimina" | "conferma"
        self.bersaglio = None          # profilo in attesa di conferma eliminazione
        # L'ultima eliminazione non e' riuscita (file bloccato, cartella in sola
        # lettura): la conferma resta aperta e lo dice. Vedi `_risolvi_conferma`.
        self.fallita = False
        self.pagina = 0
        self.selezione = 0
        self.voci: list[tuple[str, object]] = []
        self._costruisci_voci()

    def _totale(self) -> int:
        return len(self.app.profili)

    def _costruisci_voci(self) -> None:
        if self.modalita == "conferma":
            self.voci = [("si", None), ("no", None)]
        else:
            tessere = [("profilo", p) for p in self._fetta(self.app.profili)]
            self.voci = self._con_frecce(tessere)
            if self.app.profili:  # "Elimina profili" solo se c'e' qualcosa da togliere
                self.voci.append(("elimina", None))
        if self.selezione >= len(self.voci):
            self.selezione = max(0, len(self.voci) - 1)

    def entra(self) -> None:
        self._costruisci_voci()
        self.app.suoni.riproduci("cambio_schermata")

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.gestisci_mouse(evento):
            return
        if evento.type != pygame.KEYDOWN:
            return
        n = len(self.voci)
        if n == 0:
            return
        if evento.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % n
            self.annuncia_focus()
        elif evento.key in (pygame.K_LEFT, pygame.K_UP):
            self.selezione = (self.selezione - 1) % n
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _etichetta_vocale(self, indice):
        tipo, dato = self.voci[indice]
        if tipo == "profilo":
            return dato.avatar
        return {"elimina": "elimina_profili", "si": "si", "no": "no",
                "sx": "indietro", "dx": "avanti"}[tipo]

    def _attiva(self) -> None:
        if not self.voci:
            return
        tipo, dato = self.voci[self.selezione]
        if self.modalita == "conferma":
            self._risolvi_conferma(tipo)
            return
        if tipo in ("sx", "dx"):
            self._gira(+1 if tipo == "dx" else -1)
        elif tipo == "elimina":
            # Attiva/disattiva la modalita' eliminazione.
            self.modalita = "elimina" if self.modalita == "scegli" else "scegli"
            self.selezione = 0
            self._costruisci_voci()
            self.app.suoni.annuncia("elimina_profili", fallback="cambio_schermata")
        elif self.modalita == "scegli":
            self.app.profilo_attivo = dato
            from ui.scena_profilo import ScenaProfilo

            self.app.push(ScenaProfilo(self.app))
        else:  # modalita == "elimina": profilo scelto -> conferma
            self.bersaglio = dato
            self.modalita = "conferma"
            self.fallita = False
            self.selezione = 1  # default su "No" (piu' sicuro)
            self._costruisci_voci()
            self.app.suoni.riproduci("errore")  # attira l'attenzione (azione seria)

    def _risolvi_conferma(self, tipo: str) -> None:
        if tipo == "si" and self.bersaglio is not None:
            if not profili.elimina_profilo(self.bersaglio):
                # Prima il suono di conferma partiva comunque, e l'educatrice
                # sentiva "fatto" con il profilo ancora li' (R23 del revisore,
                # 24 ottobre 2026). Ora la conferma resta aperta, il titolo dice
                # che non e' riuscito e si sente l'errore: scritta e suono
                # insieme, come ogni evento informativo. Si puo' riprovare o
                # rinunciare con gli stessi due pulsanti.
                self.fallita = True
                self.selezione = 1  # di nuovo su "No"
                self.app.ricarica_profili()
                self.app.suoni.riproduci("errore")
                return
            self.app.ricarica_profili()
            self.app.suoni.riproduci("profilo_creato")  # conferma (riuso clip)
        self.fallita = False
        self.bersaglio = None
        self.modalita = "scegli"
        self.selezione = 0
        self._costruisci_voci()

    # --- layout --------------------------------------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        if self.modalita == "conferma":
            return self._zone_conferma(size)
        zone = []
        totale = len(self.app.profili)
        if totale == 0:
            return zone
        # Il lato della tessera lo decide il numero TOTALE di profili (fino a
        # tre), non quanti ne stanno su questa pagina: cosi' resta identico da
        # una pagina all'altra, e con tre o meno (una sola pagina, nessuna
        # freccia) e' la stessa misura di sempre.
        cella_w = int(larghezza * self._banda() / self._colonne())
        # Il lato si CENTRA nello spazio verticale libero fra il titolo e il
        # pulsante "Elimina profili", non parte da una quota fissa: con una
        # tessera piu' piccola della fascia (il caso comune, colonne=3) una
        # quota fissa lasciava le tessere "appiccicate" in alto e uno spazio
        # vuoto sotto, prima del pulsante (segnalato da Riccardo).
        titolo_sotto = altezza * 0.16
        bottone_sopra = altezza * 0.855
        area_h_max = bottone_sopra - titolo_sotto
        lato = int(min(cella_w, area_h_max) * 0.86)
        area_top = int((titolo_sotto + bottone_sopra) / 2 - lato / 2)
        tessere = [i for i, (t, _) in enumerate(self.voci) if t == "profilo"]
        n_pagina = len(tessere)
        x0 = (larghezza - cella_w * n_pagina) // 2
        for pos, i in enumerate(tessere):
            rect = pygame.Rect(0, 0, lato, lato)
            rect.center = (x0 + pos * cella_w + cella_w // 2, area_top + lato // 2)
            zone.append((rect, i))
        zone += self._zone_frecce(size, area_top + lato // 2)
        # Pulsante "Elimina profili" in basso.
        idx_el = next((i for i, (t, _) in enumerate(self.voci) if t == "elimina"), None)
        if idx_el is not None:
            rect_el = pygame.Rect(0, 0, int(larghezza * 0.44), int(altezza * 0.09))
            rect_el.center = (larghezza // 2, int(altezza * 0.90))
            zone.append((rect_el, idx_el))
        return zone

    def _zone_conferma(self, size):
        larghezza, altezza = size
        larg = int(larghezza * 0.30)
        alt = int(altezza * 0.13)
        gap = int(larghezza * 0.05)
        totale = larg * 2 + gap
        x0 = larghezza // 2 - totale // 2
        y = int(altezza * 0.58)
        return [
            (pygame.Rect(x0, y, larg, alt), 0),
            (pygame.Rect(x0 + larg + gap, y, larg, alt), 1),
        ]

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        if self.modalita == "conferma":
            self._disegna_conferma(superficie)
            return

        titolo = "Chi tolgo?" if self.modalita == "elimina" else "Profili salvati"
        colore_titolo = tema.COLORE_ERRORE if self.modalita == "elimina" else tema.COLORE_PRIMARIO
        widget.disegna_testo_centrato(
            superficie, titolo, self.app.font_titolo,
            colore_titolo, (larghezza // 2, int(altezza * 0.11)),
        )
        if not self.app.profili:
            widget.disegna_testo_centrato(
                superficie, "Nessun profilo. Torna indietro e crea il primo.",
                self.app.font_corpo, tema.COLORE_PRIMARIO,
                (larghezza // 2, int(altezza * 0.5)),
            )
            return
        for rect, i in self._zone((larghezza, altezza)):
            tipo, dato = self.voci[i]
            if tipo == "elimina":
                attivo = self.modalita == "elimina"
                widget.disegna_pulsante(
                    superficie, rect,
                    "Annulla" if attivo else "Elimina profili",
                    self.app.font_corpo, selezionato=(i == self.selezione),
                )
            elif tipo in ("sx", "dx"):
                self._disegna_freccia(superficie, rect, tipo, i == self.selezione)
            else:
                self._disegna_tessera(superficie, rect, dato, i == self.selezione)

    def _disegna_tessera(self, superficie, rect, profilo, selezionato) -> None:
        eliminando = self.modalita == "elimina"
        bordo_col = tema.COLORE_ERRORE if eliminando else tema.COLORE_PRIMARIO
        pygame.draw.rect(superficie, bordo_col, rect, width=3, border_radius=12)
        if selezionato:
            widget.disegna_focus(superficie, rect, raggio=14)
        # Il disegno sale fin quasi al bordo della tessera: sotto resta giusto lo
        # spazio del nome, che ha un corpo fisso (frazione dell'altezza schermo).
        lato = int(rect.width * 0.68)
        reg = pygame.Rect(0, 0, lato, lato)
        reg.center = (rect.centerx, rect.top + int(rect.height * 0.38))
        avatar.disegna_avatar(superficie, profilo.avatar, reg)
        nome = f"Togli: {profilo.nome}" if eliminando else profilo.nome
        widget.disegna_testo_centrato(
            superficie, nome, self._font_che_ci_sta(nome, rect.width * 0.92,
                                                    self.app.font_corpo),
            bordo_col, (rect.centerx, rect.bottom - int(rect.height * 0.13)),
        )

    @staticmethod
    def _font_che_ci_sta(testo: str, larghezza: float, font):
        """`font` se `testo` ci sta in `larghezza`, altrimenti il corpo piu'
        grande, mai piu' grande di `font`, che ci sta.

        Serve a "Togli: Massimiliano" (R23, 24 ottobre 2026): dodici lettere,
        il massimo che il nome accetta, piu' "Togli: " uscivano dalla tessera.
        Un nome corto resta al corpo di sempre; solo quelli lunghi scendono, e
        quanto basta.
        """
        if font.size(testo)[0] <= larghezza:
            return font
        riquadro = pygame.Rect(0, 0, int(larghezza), font.get_height())
        return widget.font_nel_riquadro(riquadro, testo, frazione=1.0)

    def _disegna_conferma(self, superficie) -> None:
        larghezza, altezza = superficie.get_size()
        nome = self.bersaglio.nome if self.bersaglio is not None else ""
        domanda = "Eliminazione non riuscita" if self.fallita else "Eliminare questo profilo?"
        widget.disegna_testo_centrato(
            superficie, domanda,
            self._font_che_ci_sta(domanda, larghezza * 0.92, self.app.font_titolo),
            tema.COLORE_ERRORE, (larghezza // 2, int(altezza * 0.22)),
        )
        widget.disegna_testo_centrato(
            superficie, nome, self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.38)),
        )
        etichette = {0: "Si', elimina", 1: "No, tieni"}
        for rect, i in self._zone_conferma((larghezza, altezza)):
            widget.disegna_pulsante(
                superficie, rect, etichette[i], self.app.font_corpo,
                selezionato=(i == self.selezione),
            )
