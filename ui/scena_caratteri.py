"""Scena dell'esercizio sui caratteri (FASE-1 §4.1, rifatta in Fase 3).

Mostra il carattere da premere; la digitazione arriva da pygame.TEXTINPUT.
Feedback ridondante: corretto/errato = suono + effetto visivo simultanei.
Termina a 20 corretti con schermata "Vuoi proseguire?".

Rifacimento grafico di Fase 3: era l'unica schermata rimasta a solo testo (una
lettera gigante su fondo nero). Ora la lettera sta in un riquadro in alto e sotto
c'e' la TASTIERA intera col tasto da premere acceso e le MANI sopra, col dito
giusto che lo raggiunge (ui/mani.py). Il bambino vede cosi' non solo COSA
scrivere, ma dove sta il tasto e con quale dito prenderlo, senza uscire
dall'esercizio per andare nel tutorial.

Revisione del 23 agosto 2026 (osservazioni dell'educatrice con un bambino):

- via il riquadro nero **"Hai premuto: X"**: resta il solo suono d'errore;
- via il **nome del dito**, che era scritto in font_piccolo in mezzo alla riga
  informativa: il bambino non lo vedeva. Si perde con lui la ridondanza TESTUALE
  del dito acceso sulle mani -- restano il tasto col bordo doppio e il dito
  disegnato opaco;
- **"Corretti" ed "Errori"** si prendono lo spazio liberato dal riquadro d'errore,
  incolonnati in alto a destra e molto piu' grandi;
- a fine esercizio **"Ottimo lavoro!"** al posto di "Bravo!", e viene letto;
  Prosegui e Indietro si leggono a voce anche col mouse, e il pulsante Indietro
  globale in alto sparisce dal riepilogo.
"""
from __future__ import annotations

import pygame

import config
from audio.suoni import slugs_lettera
from core import dita, profili
from core.motore_caratteri import CORRETTO, MotoreCaratteri
from ui import mani, tema, widget
from ui.scena import Scena
from ui.widget_tastiera import TastieraVirtuale


class ScenaCaratteri(Scena):
    def __init__(self, app, numero_lezione: int, *, maiuscolo: bool = False):
        super().__init__(app)
        self.numero = numero_lezione
        self.maiuscolo = maiuscolo
        self.fase = "gioca"  # "gioca" | "riepilogo"
        self.risultato = None
        self.voci_riepilogo = ["Prosegui", "Indietro"]
        self.sel_riepilogo = 0
        # Sblocco scattato finendo l'esercizio: None | "frasi" | "gioco".
        self.sblocco: str | None = None
        # Ritardo (s) prima di annunciare la lettera successiva: None = niente in coda.
        self._ritardo_voce: float | None = None
        self.tastiera = TastieraVirtuale()
        # Tempo trascorso dalla comparsa della lettera corrente: muove il dito.
        self._t_dito = 0.0
        # La barra spaziatrice ha appena confermato "Prosegui": lo spazio di
        # testo che la segue va buttato (vedi _testo_digitato).
        self._scarta_spazio = False
        self._nuovo_motore()

    def _nuovo_motore(self) -> None:
        self.motore = MotoreCaratteri(
            self.app.lezioni, self.numero, maiuscolo=self.maiuscolo
        )
        self.fase = "gioca"
        self.risultato = None
        self.sel_riepilogo = 0
        self.sblocco = None
        self._ritardo_voce = None
        self._t_dito = 0.0

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        self._annuncia_lettera()

    def esce(self) -> None:
        pygame.key.stop_text_input()
        self._ritardo_voce = None  # niente annunci fuori scena

    def mostra_indietro(self) -> bool:
        """Sul riepilogo c'e' gia' un Indietro grande al centro: quello piccolo in
        alto e' ridondante (segnalazione dell'educatrice)."""
        return self.fase != "riepilogo"

    def protegge_da_esc(self) -> bool:
        """Esc chiede "Vuoi uscire?" mentre si digita; sul riepilogo il giro e'
        gia' finito e salvato, ed esce subito (D9, 21 ottobre 2026)."""
        return self.fase == "gioca"

    def al_confine(self) -> bool:
        """Durante "gioca" non c'e' nient'altro da selezionare (si digita e
        basta): il TAB esce subito verso Indietro. Sul riepilogo il TAB scorre
        gia' da solo Prosegui/Indietro (_eventi_riepilogo), e li' l'Indietro
        globale non c'e' nemmeno (mostra_indietro sopra)."""
        return self.fase == "gioca"

    def aggiorna(self, dt: float) -> None:
        """Fa scattare l'annuncio della lettera successiva dopo la breve pausa."""
        self._t_dito += dt
        if self._ritardo_voce is None:
            return
        self._ritardo_voce -= dt
        if self._ritardo_voce <= 0.0:
            self._ritardo_voce = None
            if self.fase == "gioca":
                self._annuncia_lettera()

    def _annuncia_lettera(self) -> None:
        """Legge a voce la lettera da premire (guida vocale)."""
        slugs = slugs_lettera(self.motore.corrente)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    def _ripeti_lettera(self) -> None:
        """F1 ridice la lettera (R11 del piano di ottobre 2026).

        La stessa convenzione delle Frasi e dei giochi (`GiocoBase.gestisci_f1`):
        se la voce si perde, al bambino restava solo leggere, che e' la cosa
        difficile. F1 non si scrive a schermo, come nelle Frasi. Se e' gia' in
        attesa l'annuncio della lettera nuova lo si annulla, o la lettera
        verrebbe detta due volte di fila. Non e' mai un errore: F1 non produce
        un TEXTINPUT. Su molti portatili serve Fn+F1.
        """
        self._ritardo_voce = None
        self._annuncia_lettera()

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "gioca":
            if evento.type == pygame.KEYDOWN:
                self._scarta_spazio = False
                if evento.key == pygame.K_F1:
                    self._ripeti_lettera()
            elif evento.type == pygame.TEXTINPUT:
                for carattere in self._testo_digitato(evento.text):
                    # Un evento puo' portare piu' caratteri (tastiere virtuali,
                    # programmi che incollano testo): quelli dopo la fine del giro
                    # non contano, o il giro si accrediterebbe due volte (R17).
                    if self.fase != "gioca":
                        break
                    self._digita(carattere)
        else:
            self._eventi_riepilogo(evento)

    def _testo_digitato(self, testo: str) -> str:
        """Il testo di un TEXTINPUT, senza lo spazio della barra che ha appena
        confermato un pulsante (R2 del piano di ottobre 2026).

        pygame manda un TEXTINPUT(" ") dietro al KEYDOWN della barra
        spaziatrice: il KEYDOWN conferma "Prosegui", e lo spazio arrivava a giro
        nuovo gia' partito, contato come primo errore. Lo stesso difetto gia'
        corretto nei giochi (note/giochi/comuni.md), ma qui si scarta solo QUELLO
        spazio, non tutti: le Frasi lo spazio lo fanno battere, e le due scene
        seguono la stessa regola.
        """
        if self._scarta_spazio and testo.startswith(" "):
            testo = testo[1:]
        self._scarta_spazio = False
        return testo

    def _digita(self, carattere: str) -> None:
        esito = self.motore.digita(carattere)
        if self.motore.finito:
            self._ritardo_voce = None
            self.app.suoni.riproduci("corretto" if esito == CORRETTO else "errore")
            self.risultato = self.motore.risultato()
            self.fase = "riepilogo"
            self.app.suoni.riproduci("fine")
            self.sblocco = self._accredita_punti()
            self._annuncia_fine()
        elif esito == CORRETTO:
            # Il suono della battuta giusta (segnalazione dell'educatrice: qui
            # suonava solo l'errore). Va sul canale effetti, quindi non tocca la
            # voce che annuncia la lettera successiva mezzo secondo dopo.
            self.app.suoni.riproduci("corretto")
            # Corretto: la nuova lettera compare subito a schermo, ma la voce la
            # annuncia dopo una breve pausa (evita la "corsa in avanti"). Il tasto
            # premuto NON viene vocalizzato.
            self._ritardo_voce = config.RITARDO_ANNUNCIO_TASTI_S
            # Il dito riparte dalla fila base: "torna a casa, poi vai".
            self._t_dito = 0.0
        else:
            self.app.suoni.riproduci("errore")

    def _accredita_punti(self) -> str | None:
        """Aggiorna punti/sblocchi/sessioni del profilo e salva (FASE-2 §5).

        Restituisce quale sblocco e' appena scattato: voce e titolo li decide poi
        il chiamante, in un colpo solo.
        """
        if self.app.profilo_attivo is None:
            return None
        eventi = profili.registra_risultato(self.app.profilo_attivo, self.risultato)
        self.app.salva_profilo_attivo()
        if eventi["sblocco_gioco"]:
            return "gioco"
        if eventi["sblocco_frasi"]:
            return "frasi"
        return None

    def _annuncia_fine(self) -> None:
        """UNA sola chiamata per la schermata di fine esercizio.

        "Ottimo lavoro" c'e' sempre; se e' appena scattato uno sblocco, lo si
        accoda. Non possono essere due annunci separati: il canale voce e'
        monofonico e il secondo taglierebbe il primo. Due clip e' anche il massimo
        che pygame sa accodare.
        """
        if self.sblocco == "gioco":
            self.app.suoni.annuncia("ottimo_lavoro", "sbloccato_gioco",
                                    fallback="sblocco_gioco")
        elif self.sblocco == "frasi":
            self.app.suoni.annuncia("ottimo_lavoro", "sbloccato_frasi",
                                    fallback="sblocco_frasi")
        else:
            self.app.suoni.annuncia("ottimo_lavoro", fallback="fine")

    def _eventi_riepilogo(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for rect, i in self._zone_riepilogo(self.app.schermo.get_size()):
                if rect.collidepoint(evento.pos):
                    self.sel_riepilogo = i
                    self._conferma_riepilogo()
            return
        if evento.type == pygame.MOUSEMOTION:
            for rect, i in self._zone_riepilogo(self.app.schermo.get_size()):
                if rect.collidepoint(evento.pos) and i != self.sel_riepilogo:
                    self.sel_riepilogo = i
                    self._annuncia_voce_riepilogo()
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_DOWN, pygame.K_TAB, pygame.K_UP, pygame.K_LEFT, pygame.K_RIGHT):
            self.sel_riepilogo = (self.sel_riepilogo + 1) % len(self.voci_riepilogo)
            self._annuncia_voce_riepilogo()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._scarta_spazio = evento.key == pygame.K_SPACE
            self._conferma_riepilogo()

    def _annuncia_voce_riepilogo(self) -> None:
        """Legge il pulsante selezionato: "Prosegui" o "Indietro".

        Non venivano letti ne' col mouse ne' col TAB (segnalazione
        dell'educatrice). Le due clip esistono da sempre nel manifesto; gli slug
        sono l'etichetta in minuscolo.
        """
        slug = self.voci_riepilogo[self.sel_riepilogo].lower()
        self.app.suoni.annuncia(slug, fallback="cambio_schermata",
                                antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True)

    def _conferma_riepilogo(self) -> None:
        if self.voci_riepilogo[self.sel_riepilogo] == "Prosegui":
            self._nuovo_motore()
            self._annuncia_lettera()
        else:
            self.app.pop()

    def _zone_riepilogo(self, size):
        larghezza, altezza = size
        larg_puls = int(larghezza * 0.34)
        alt_puls = int(altezza * 0.13)
        gap = int(larghezza * 0.04)
        totale = larg_puls * 2 + gap
        x0 = larghezza // 2 - totale // 2
        return [
            (pygame.Rect(x0 + i * (larg_puls + gap), int(altezza * 0.70), larg_puls, alt_puls), i)
            for i in range(len(self.voci_riepilogo))
        ]

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        if self.fase == "gioca":
            self._disegna_gioca(superficie)
        else:
            self._disegna_riepilogo(superficie)

    def _disegna_gioca(self, superficie: pygame.Surface) -> None:
        size = superficie.get_size()
        carattere = self.motore.carattere_mostrato
        tasto, _ = dita.tasto_e_modificatore(carattere)
        bersagli = dita.dita_per(carattere)

        self._disegna_riquadro_lettera(superficie, carattere)
        self._disegna_contatori(superficie, size)

        # Tastiera col tasto da premere acceso. E' un aiuto (trasforma il richiamo
        # in copiatura): l'educatrice puo' toglierlo da config senza perdere le mani.
        rect_tastiera = widget.riquadro(config.RIQUADRO_TASTIERA_TASTI, size)
        tasti = self.tastiera.rettangoli(rect_tastiera)
        # Col MAIUSC (o con Alt Gr) si accendono due tasti: la lettera fa da
        # bersaglio (bordo ingrossato), il modificatore resta un evidenziato
        # normale. Il tasto del modificatore si accende anche quando nessun dito
        # riesce a raggiungerlo, che e' il caso del pollice su Alt Gr.
        altri = {t for t in bersagli.values() if t != tasto}
        self.tastiera.disegna(
            superficie, rect_tastiera, self.app.font_corpo,
            evidenziati=altri if config.MOSTRA_BERSAGLIO_TASTI else frozenset(),
            bersaglio=tasto if config.MOSTRA_BERSAGLIO_TASTI else None,
        )
        # Col MAIUSC le dita che si muovono sono due e vanno in sequenza: il
        # tempo lo conta mani.avanzamento, che sa quante fasi servono.
        mani.disegna_mani(superficie, tasti, bersagli=bersagli,
                          avanzamento=mani.avanzamento(self._t_dito, bersagli))

    def _disegna_riquadro_lettera(self, superficie: pygame.Surface, carattere: str) -> None:
        """La lettera dentro una cornice a contorno, MAI su un pannello chiaro."""
        rect = widget.riquadro(config.RIQUADRO_LETTERA_TASTI, superficie.get_size())
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=4, border_radius=8)
        # Il corpo si misura, non si stima: il piu' grande che riempie il riquadro.
        # La misura dipende dall'altezza del riquadro, non dal glifo, quindi la
        # lettera non cambia dimensione fra una battuta e l'altra.
        font = widget.font_nel_riquadro(
            rect, carattere, frazione=config.FRAZIONE_INCHIOSTRO_RIQUADRO_LETTERA,
        )
        widget.disegna_testo_centrato(
            superficie, carattere, font, tema.COLORE_PRIMARIO, rect.center,
        )

    def _disegna_contatori(self, superficie: pygame.Surface, size) -> None:
        """I due contatori incolonnati nello spazio bianco in alto a destra.

        Erano due scritte in font_piccolo ai due estremi di una riga sopra la
        tastiera, con in mezzo il nome del dito: l'educatrice ha chiesto di
        toglierlo e di ingrandire molto i due numeri (23 agosto 2026). Lo spazio
        e' quello liberato dal riquadro d'errore, che non c'e' piu'.

        Il corpo si MISURA su meta' riquadro e sulla stringa piu' lunga possibile,
        non sul testo corrente: cosi' le righe non cambiano misura quando il
        numero passa da una cifra a due.
        """
        rect = widget.riquadro(config.RIQUADRO_CONTATORI_TASTI, size)
        riga = pygame.Rect(rect.x, rect.y, rect.width, rect.height // 2)
        massima = f"Corretti: {config.CARATTERI_PER_ESERCIZIO} / {config.CARATTERI_PER_ESERCIZIO}"
        font = widget.font_nel_riquadro(riga, massima)
        testi = (
            f"Corretti: {self.motore.corretti} / {config.CARATTERI_PER_ESERCIZIO}",
            f"Errori: {self.motore.errori}",
        )
        for n, testo in enumerate(testi):
            widget.disegna_testo_centrato(
                superficie, testo, font, tema.COLORE_PRIMARIO,
                (rect.centerx, rect.y + riga.height // 2 + n * riga.height),
            )

    def _disegna_riepilogo(self, superficie: pygame.Surface) -> None:
        larghezza, altezza = superficie.get_size()
        r = self.risultato
        widget.disegna_testo_centrato(
            superficie, "Ottimo lavoro!", self.app.font_titolo,
            tema.COLORE_FATTO, (larghezza // 2, int(altezza * 0.16)),
        )
        righe = [
            f"Corretti: {r.corretti}",
            f"Errori: {r.errori}",
        ]
        widget.disegna_paragrafo(
            superficie, righe, self.app.font_corpo, tema.COLORE_PRIMARIO,
            larghezza // 2, int(altezza * 0.34),
        )
        widget.disegna_testo_centrato(
            superficie, "Vuoi proseguire?", self.app.font_corpo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.55)),
        )
        for rect, i in self._zone_riepilogo((larghezza, altezza)):
            widget.disegna_pulsante(
                superficie, rect, self.voci_riepilogo[i], self.app.font_corpo,
                selezionato=(i == self.sel_riepilogo),
            )
