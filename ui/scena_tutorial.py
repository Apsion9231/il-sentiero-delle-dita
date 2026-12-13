"""Scena ISTRUZIONI (FASE-2 §7; si chiamava "Come si fa" fino al 10 settembre 2026).

In alto un pulsante per ogni tasto nuovo della lezione. Al centro
la tastiera virtuale con le mani SOPRA (Fase 3: prima stavano in un riquadro a
parte sotto la tastiera). Chiedendo un tasto (pulsante, clic sulla tastiera o
pressione fisica del tasto), il tasto bersaglio si evidenzia in modo STATICO
(nessun lampeggio, WCAG 2.3.1) con feedback sonoro e il dito giusto lo raggiunge.
Usa la mappa core/dita.py.

I pulsanti vengono da `tasti_da_mostrare` e non da `caratteri_nuovi`: alla lezione
8 i caratteri nuovi sono quindici (tutte le maiuscole che il MAIUSC destro apre)
e i pulsanti si stringerebbero fino a sparire, mentre i TASTI nuovi sono tre.
Una voce puo' quindi essere un carattere oppure un tasto che carattere non e'
(SPAZIO, INVIO, MAIUSC, ALT GR): la traduce core/lezioni.py.

Fino al 10 settembre 2026 i pulsanti erano preceduti da TUTTI, che riportava
alla vista d'insieme. Tolto su richiesta dell'educatrice: la vista d'insieme
resta quella d'INGRESSO (`tasto_corrente` nasce None), si perde solo il modo di
tornarci dopo aver chiesto un tasto.

Le Istruzioni di OGNI lezione si aprono su una pagina in due passi, "Dove mettere
le dita" (E15, 24 ottobre 2026): le otto dita sulla fila base, con gli indici su F
e J, poi i pollici sulla barra. La posizione di partenza e' la stessa in tutte le
lezioni, quindi la pagina c'e' sempre (scelta di Riccardo: prima era solo nella
lezione 1, e in tre passi). Le mani sono quelle di ui/mani.py, a riposo: un dito che "raggiunge"
il proprio tasto di riposo non si muove ma si accende, quindi la pagina non
ridisegna niente e prende da sola qualunque cambiamento delle mani.
"""
from __future__ import annotations

import pygame

import config
from audio.suoni import slug_lettera
from core import dita, lezioni as mod_lezioni
from ui import mani, tema, widget
from ui.scena import Scena
from ui.widget_tastiera import TastieraVirtuale

# I passi della pagina "Dove mettere le dita": (slug, scritta, testo della
# voce, dita accese). Stanno in config perche' li legge anche il manifesto.
PASSI_DITA = config.ISTRUZIONI_PASSI_DITA
TITOLO_DITA = "Dove mettere le dita"

# I tasti che non scrivono un carattere, come voci delle lezioni: quello della
# tastiera disegnata (codice) e quello premuto davvero (tasto di pygame).
_VOCE_DEL_CODICE = {
    dita.TASTO_MAIUSC_SX: mod_lezioni.NUOVO_MAIUSC_SX,
    dita.TASTO_MAIUSC_DX: mod_lezioni.NUOVO_MAIUSC_DX,
    dita.TASTO_ALTGR: mod_lezioni.NUOVO_ALTGR,
}
_VOCE_DEL_MODIFICATORE = {
    pygame.K_LSHIFT: mod_lezioni.NUOVO_MAIUSC_SX,
    pygame.K_RSHIFT: mod_lezioni.NUOVO_MAIUSC_DX,
    pygame.K_RALT: mod_lezioni.NUOVO_ALTGR,
    pygame.K_MODE: mod_lezioni.NUOVO_ALTGR,  # ALT GR su alcune versioni di SDL
}


class ScenaTutorial(Scena):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app)
        self.numero = numero_lezione
        self.tastiera = TastieraVirtuale()
        nuovi = app.lezioni.tasti_da_mostrare(numero_lezione)
        self.tasti_nuovi = [v for v in nuovi if mod_lezioni.tasto_di(v) is not None]
        # Un pulsante per tasto nuovo: il TUTTI che li precedeva non c'e' piu'.
        self.voci: list[str] = list(self.tasti_nuovi)
        self.selezione = 0
        # None = la tastiera accende TUTTI i tasti nuovi. E' lo stato d'ingresso,
        # e da qui non ci si torna piu': lo si lascia chiedendo un tasto.
        self.tasto_corrente: str | None = None
        self._t_dito = 0.0  # tempo dalla richiesta: muove il dito verso il tasto
        # Indice in PASSI_DITA, o None fuori dalla pagina "Dove mettere le dita".
        # Ogni lezione ci entra, ogni volta.
        self.passo_dita: int | None = 0

    def aggiorna(self, dt: float) -> None:
        self._t_dito += dt

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.passo_dita is not None:
            self.app.suoni.annuncia(PASSI_DITA[self.passo_dita][0])

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        size = self.app.schermo.get_size()
        if self.passo_dita is not None:
            self._evento_dita(evento, size)
            return
        if evento.type == pygame.MOUSEMOTION:
            for rect, i in self._zone_bottoni(size):
                if rect.collidepoint(evento.pos) and i != self.selezione:
                    self.selezione = i
                    self.app.suoni.riproduci("cambio_schermata")
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for rect, i in self._zone_bottoni(size):
                if rect.collidepoint(evento.pos):
                    self.selezione = i
                    self._mostra(self.voci[i])
                    return
            rect_tast = self._rect_tastiera(size)
            ch = self.tastiera.carattere_a(rect_tast, evento.pos)
            if ch is None:
                # MAIUSC, ALT GR e INVIO un carattere non lo scrivono, e fino al
                # 7 novembre 2026 cliccarli non diceva niente (l'educatrice:
                # "alt gr non lo descrive del tutto"). Sono pero' voci delle
                # lezioni come le altre, quindi si chiedono come quelle.
                ch = self._voce_del_tasto(self.tastiera.tasto_a(rect_tast, evento.pos))
            if ch is not None:
                self._mostra(ch)
            return
        if evento.type == pygame.TEXTINPUT:
            # Il carattere com'e' arrivato, maiuscola compresa (R22, 24 ottobre
            # 2026). Fino ad allora qui c'era un .lower(), e MAIUSC+a si vedeva
            # e si sentiva come "a": si perdeva proprio cio' che le lezioni dei
            # MAIUSC insegnano. "A" e' un tasto composto come "!": accende il
            # MAIUSC della mano opposta e muove due dita.
            for ch in evento.text:
                if dita.dito_di(ch) is not None:
                    self._mostra(ch)
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in _VOCE_DEL_MODIFICATORE:
            # Premere da solo un tasto che non scrive (il TEXTINPUT non arriva)
            # lo mostra come un clic. Se poi arriva il carattere -- MAIUSC+1 --
            # il "!" prende il posto del MAIUSC, che e' quello che si vuole.
            # Il Ctrl che Windows manda insieme ad ALT GR non e' in tabella.
            self._mostra(_VOCE_DEL_MODIFICATORE[evento.key])
        elif evento.key in (pygame.K_RIGHT, pygame.K_DOWN):
            self.selezione = (self.selezione + 1) % len(self.voci)
            self._mostra(self.voci[self.selezione])
        elif evento.key in (pygame.K_LEFT, pygame.K_UP):
            self.selezione = (self.selezione - 1) % len(self.voci)
            self._mostra(self.voci[self.selezione])
        elif evento.key == pygame.K_TAB:
            # A differenza delle frecce (che girano in tondo) il TAB avanza SENZA
            # tornare all'inizio: dall'ultimo pulsante il prossimo TAB esce verso
            # Indietro (al_confine sotto), stesso contratto di ScenaPercorso.
            self.selezione = min(self.selezione + 1, len(self.voci) - 1)
            self._mostra(self.voci[self.selezione])
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._mostra(self.voci[self.selezione])

    def _evento_dita(self, evento: pygame.event.Event, size) -> None:
        """La pagina "Dove mettere le dita": un pulsante solo, PROSEGUI.

        Avanza col clic, con INVIO e con le frecce destra e giu'; le frecce
        sinistra e su tornano al passo prima. NON avanza con la barra spaziatrice
        ne' con le lettere, al contrario degli altri Prosegui dell'app: qui il
        bambino sta appoggiando le dita sulla tastiera, e un pollice che sfiora la
        barra salterebbe il passo prima che lo abbia sentito.
        """
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.rect_prosegui(size).collidepoint(evento.pos):
                self.prosegui_dita()
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_RIGHT, pygame.K_DOWN):
            self.prosegui_dita()
        elif evento.key in (pygame.K_LEFT, pygame.K_UP) and self.passo_dita > 0:
            self.passo_dita -= 1
            self.app.suoni.annuncia(PASSI_DITA[self.passo_dita][0])

    def prosegui_dita(self) -> None:
        """Il passo dopo; dopo l'ultimo, le Istruzioni di sempre."""
        if self.passo_dita is None:
            return
        self.passo_dita += 1
        if self.passo_dita >= len(PASSI_DITA):
            self.passo_dita = None
            self.selezione = 0
            self.app.suoni.riproduci("cambio_schermata")
        else:
            self.app.suoni.annuncia(PASSI_DITA[self.passo_dita][0])

    # --- aggancio col pulsante "Indietro" globale (main.py) -------------------
    def al_confine(self) -> bool:
        if self.passo_dita is not None:
            return True  # PROSEGUI e' l'unico pulsante: il TAB va a Indietro
        return self.selezione >= len(self.voci) - 1

    def assumi_focus(self) -> None:
        if self.passo_dita is not None:
            self.app.suoni.annuncia("prosegui")
            return
        self.selezione = 0
        self._mostra(self.voci[self.selezione])

    def _mostra(self, tasto: str) -> None:
        self.passo_dita = None  # chiedere un tasto e' gia' uscire dalla pagina
        self.tasto_corrente = tasto
        self._t_dito = 0.0  # il dito riparte dalla fila base
        # Voce: "effe - indice sinistro" (tasto + dito, clip pre-generate), e sul
        # tasto COMPOSTO anche il modificatore, nello stesso ordine della scritta
        # sotto la tastiera: "punto esclamativo - mignolo sinistro - maiuscolo
        # destro" per "!  -  mignolo sinistro  +  MAIUSC".
        #
        # Dal 9 settembre al 7 novembre 2026 il dito qui cedeva il posto al
        # modificatore, perche' il canale voce reggeva due clip e non tre (scelta
        # di Riccardo di allora). L'educatrice ha chiesto il dito anche li', e
        # `GestoreSuoni.annuncia` ora tiene in fila quante clip servono.
        slug_tasto = mod_lezioni.voce_di(tasto) or slug_lettera(tasto)
        slugs = (slug_tasto, self._slug_dito(self._dito_principale(tasto)),
                 self._slug_modificatore(tasto))
        self.app.suoni.annuncia(*(s for s in slugs if s), fallback="tutorial_tasto")

    @staticmethod
    def _slug_dito(id_dito: str | None) -> str | None:
        """La clip che nomina il dito.

        I POLLICI si dicono "pollice", senza lato: lo spazio si preme con
        l'uno o con l'altro (i due pollici riposano li' entrambi), e ALT GR
        lo raggiunge solo il destro, quindi il lato non aggiunge niente che le
        mani a schermo non mostrino gia'. Prima si cercava "pollice_destro",
        clip che non e' mai esistita, e la voce taceva sul dito: "spazio" e
        basta (l'educatrice, 7 novembre 2026).
        """
        if id_dito is None:
            return None
        if id_dito.startswith("pollice"):
            return "pollice"
        return dita.nome_dito(id_dito).replace(" ", "_")

    def _voce_del_tasto(self, codice: str | None) -> str | None:
        """La voce delle lezioni di un tasto che non scrive, o None."""
        if codice is None:
            return None
        if codice in self.tastiera.tastiera.codici_invio:
            return mod_lezioni.NUOVO_INVIO
        return _VOCE_DEL_CODICE.get(codice)

    def _slug_modificatore(self, voce: str) -> str | None:
        """La clip che nomina il tasto da tenere premuto, o None se non serve.

        Il MAIUSC e' quello della mano OPPOSTA alla lettera (core/dita.py), quindi
        destro o sinistro lo decide il dito che preme il bersaglio, non il
        carattere.
        """
        modificatore = dita.modificatore_di(voce)
        if modificatore == "altgr":
            return "tasto_altgr"
        if modificatore != "maiusc":
            return None
        id_dito = self._dito_principale(voce)
        if id_dito is None:
            return None
        return ("maiuscolo_destro" if dita.dito_maiusc(id_dito) == "mignolo_dx"
                else "maiuscolo_sinistro")

    def _dito_principale(self, voce: str) -> str | None:
        """Il dito che preme il tasto bersaglio (non quello del modificatore)."""
        codice = mod_lezioni.tasto_di(voce)
        for id_dito, tasto in mod_lezioni.dita_di(voce).items():
            if tasto == codice:
                return id_dito
        return None

    # --- stato della tastiera -------------------------------------------------
    def stato_tastiera(self) -> tuple[set[str], str | None]:
        """(tasti accesi, bersaglio) di questo fotogramma.

        Pubblico perche' il test parta dalla SCENA e non rifaccia per conto suo
        la formula del disegno. Finche' non e' stato chiesto un tasto -- cioe'
        all'ingresso, che e' l'unico momento in cui capita da quando il pulsante
        TUTTI non c'e' piu' -- sono accesi TUTTI i tasti nuovi e non c'e'
        bersaglio.
        """
        if self.passo_dita is not None:
            return {dita.TASTO_RIPOSO[d] for d in PASSI_DITA[self.passo_dita][3]}, None
        if self.tasto_corrente is None:
            nuovi = {mod_lezioni.tasto_di(v) for v in self.tasti_nuovi}
            return {c for c in nuovi if c}, None
        codice = mod_lezioni.tasto_di(self.tasto_corrente)
        altri = {t for t in mod_lezioni.dita_di(self.tasto_corrente).values()
                 if t != codice}
        return altri, codice

    # --- layout --------------------------------------------------------------
    def _rect_tastiera(self, size) -> pygame.Rect:
        return widget.riquadro(config.RIQUADRO_TASTIERA_TUTORIAL, size)

    def _zone_bottoni(self, size):
        larghezza, altezza = size
        n = len(self.voci)
        gap = int(larghezza * 0.012)
        larg = int((larghezza * 0.9 - gap * (n - 1)) / n)
        larg = min(larg, int(larghezza * 0.13))
        y_fraz, alt_fraz = config.PULSANTI_TUTORIAL
        alt = int(altezza * alt_fraz)
        totale = larg * n + gap * (n - 1)
        x0 = (larghezza - totale) // 2
        y = int(altezza * y_fraz)
        return [(pygame.Rect(x0 + i * (larg + gap), y, larg, alt), i) for i in range(n)]

    def rect_prosegui(self, size) -> pygame.Rect:
        """PROSEGUI della pagina delle dita: nella fascia dei pulsanti, al centro."""
        larghezza, altezza = size
        y_fraz, alt_fraz = config.PULSANTI_TUTORIAL
        larg = int(larghezza * config.LARGHEZZA_PROSEGUI_DITA)
        return pygame.Rect((larghezza - larg) // 2, int(altezza * y_fraz),
                           larg, int(altezza * alt_fraz))

    def bersagli_mani(self) -> dict[str, str]:
        """Dito -> tasto per ui/mani.py.

        Nella pagina delle dita ogni dito acceso "raggiunge" il proprio tasto di
        riposo: le mani lo disegnano acceso e fermo (ui/mani.py::disegna_mani,
        il caso del bersaglio uguale al riposo).
        """
        if self.passo_dita is not None:
            return {d: dita.TASTO_RIPOSO[d] for d in PASSI_DITA[self.passo_dita][3]}
        return mod_lezioni.dita_di(self.tasto_corrente) if self.tasto_corrente else {}

    def font_pulsante(self, rect: pygame.Rect, testo: str) -> pygame.font.Font:
        """Il corpo della scritta di un pulsante, misurato in QUEL pulsante (E6).

        Il corpo lo decide l'altezza, quindi tutti i pulsanti di un solo
        carattere hanno la stessa misura; le parole (SPAZIO, MAIUSC SX, ALT GR)
        si fermano prima, quando tocca la larghezza. Pubblico perche' il test
        misuri cio' che la scena disegna, non una formula rifatta.
        """
        return widget.font_nel_riquadro(rect, testo,
                                        frazione=config.FRAZIONE_SCRITTA_PULSANTE_TUTORIAL)

    @staticmethod
    def scritta(voce: str) -> str:
        """Come si scrive una voce sui pulsanti e nella riga in basso.

        Un carattere si scrive COME LO SCRIVE IL BAMBINO: "a" e non "A", "ì" e
        non "Ì" (R22, 24 ottobre 2026). Prima passava da `etichetta_di`, che
        alza tutto come sui tasti veri, e "a" e "A" diventavano la stessa
        scritta proprio quando la schermata doveva distinguerle. I tasti che un
        carattere non sono (SPAZIO, MAIUSC, ALT GR, INVIO) restano in maiuscolo.
        La tastiera disegnata non cambia: li' le lettere sono stampate come
        sulla tastiera vera.
        """
        return voce if len(voce) == 1 else mod_lezioni.etichetta_di(voce)

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        pagina_dita = self.passo_dita is not None
        titolo = TITOLO_DITA if pagina_dita else f"Istruzioni - Lezione {self.numero}"
        widget.disegna_testo_centrato(
            superficie, titolo, self.app.font_corpo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.06)),
        )
        if pagina_dita:
            rect = self.rect_prosegui((larghezza, altezza))
            widget.disegna_pulsante(superficie, rect, "PROSEGUI",
                                    self.font_pulsante(rect, "PROSEGUI"), selezionato=True)
        # Pulsanti in alto: un tasto nuovo ciascuno (non nella pagina delle dita).
        for rect, i in ([] if pagina_dita else self._zone_bottoni((larghezza, altezza))):
            testo = self.scritta(self.voci[i])
            widget.disegna_pulsante(
                superficie, rect, testo, self.font_pulsante(rect, testo),
                selezionato=(i == self.selezione),
            )
        # Tastiera: bersaglio singolo, oppure tutti i nuovi evidenziati. Si parla
        # per CODICE di tasto, non per carattere: 'A' e 'a' sono lo stesso tasto.
        rect_tast = self._rect_tastiera((larghezza, altezza))
        bersagli = self.bersagli_mani()
        evidenziati, bersaglio = self.stato_tastiera()
        self.tastiera.disegna(superficie, rect_tast, self.app.font_corpo,
                              evidenziati=evidenziati, bersaglio=bersaglio)
        # Mani sopra la tastiera, col dito (o i due dita, con MAIUSC) che raggiunge
        # il tasto. All'ingresso, prima che un tasto sia chiesto, restano a riposo.
        mani.disegna_mani(superficie, self.tastiera.rettangoli(rect_tast),
                          bersagli=bersagli,
                          avanzamento=mani.avanzamento(self._t_dito, bersagli))
        if pagina_dita:
            widget.disegna_testo_centrato(
                superficie, PASSI_DITA[self.passo_dita][1], self.app.font_corpo,
                tema.COLORE_EVIDENZA, (larghezza // 2, int(altezza * 0.955)),
            )
            return
        # Etichetta testuale ridondante (tasto - dito).
        dito = self._dito_principale(self.tasto_corrente) if self.tasto_corrente else None
        if self.tasto_corrente is not None and dito is not None:
            testo = f"{self.scritta(self.tasto_corrente)}  -  {dita.nome_dito(dito)}"
            modificatore = dita.modificatore_di(self.tasto_corrente)
            if modificatore == "maiusc":
                testo = f"{testo}  +  MAIUSC"
            elif modificatore == "altgr":
                testo = f"{testo}  +  ALT GR"
            widget.disegna_testo_centrato(
                superficie, testo, self.app.font_corpo, tema.COLORE_EVIDENZA,
                (larghezza // 2, int(altezza * 0.955)),
            )


