"""Scena dell'esercizio sulle frasi (FASE-1 §4.2, rifatta in Fase 3).

La frase sta in alto, grande; sotto c'e' la TASTIERA col tasto da premere acceso.
Errore = suono, il cursore non avanza. Il simbolo ® richiede Invio (KEYDOWN).
Le quattro frecce (e PagSu/PagGiu) saltano tra le frasi. A fine frase: riepilogo
con battute/minuto.

Rifacimento di Fase 3 (richieste di Riccardo sullo screenshot):

- **corpo del carattere adattivo**: ogni frase prende il piu' grande che sta nella
  sua fascia. Dal 23 agosto 2026 la frase sta SEMPRE su una riga; dal 23 ottobre
  il massimo e' piu' grande (E4) e le poche frasi che li' non ci stanno scendono
  quanto basta, mai sotto il massimo di prima (vedi config.py);
- **tastiera sotto la frase, senza mani**: qui il bambino sa gia' quale dito usare
  (ci arriva dall'esercizio Tasti e dal Tutorial) e la frase si porta via
  l'altezza, quindi si accende il tasto e basta;
- **la frase si legge a voce** appena compare, con la clip pre-generata (letta piu'
  lenta delle etichette: vedi scripts/genera_voci.ps1). Da qui l'eco della lettera
  appena digitata e' stata TOLTA: il canale voce e' monofonico, quindi tagliava a
  meta' la lettura, e il tasto acceso dice la stessa cosa senza rumore;
- **il progresso si vede**: la parte digitata cambia colore (COLORE_DIGITATO) e
  sotto di essa corre una barra piena. La barra e' la ridondanza di forma del
  colore, ed e' l'unico modo di far vedere uno SPAZIO digitato.

Revisione del 23 agosto 2026 (osservazioni dell'educatrice con un bambino):

- via il riquadro nero **"Hai premuto: X"**: resta il solo suono d'errore, che a
  lei va bene com'e';
- **"Frecce: cambia frase" e' diventato un pulsante**, gemello di "Ripeti frase":
  cliccabile, raggiungibile col TAB, con la cornice di focus e la clip vocale. Le
  quattro frecce continuano a funzionare come prima;
- **a fine frase la frase non si rilegge piu'**: al suo posto "Frase completata!";
- **Prosegui e Indietro si leggono a voce** anche passandoci sopra col mouse, e il
  pulsante Indietro globale in alto sparisce dal riepilogo (ce n'e' gia' uno
  grande al centro).
"""
from __future__ import annotations

import pygame

import config
from audio.suoni import slug_frase
from core import dita, profili
from core.lezioni import TOKEN_INVIO
from core.motore_frasi import CORRETTO, MotoreFrasi
from ui import tema, widget
from ui.scena import Scena
from ui.widget_tastiera import TastieraVirtuale


class ScenaFrasi(Scena):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app)
        self.numero = numero_lezione
        # Frasi in ordine casuale, evitando l'ultima mostrata (per non ripetere).
        self.motore = MotoreFrasi(
            app.lezioni, numero_lezione, mescola=True,
            evita=app.ultima_frase.get(numero_lezione),
        )
        self.fase = "gioca"  # "gioca" | "riepilogo"
        self.risultato = None
        self.sel_riepilogo = 0
        # Sblocco scattato completando questa frase: None | "frasi" | "gioco".
        self.sblocco: str | None = None
        self.tastiera = TastieraVirtuale()
        # Corpo del carattere scelto per la frase corrente: (chiave, font).
        self._font_memo: tuple[tuple, pygame.font.Font] | None = None
        # Pulsante in fondo sotto il mouse / col focus da TAB (-1 = nessuno).
        self._hover_comando = -1
        self._focus_comando = -1
        # La barra spaziatrice ha appena premuto un pulsante: lo spazio di testo
        # che la segue va buttato (vedi _testo_digitato).
        self._scarta_spazio = False

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        self._leggi_frase()

    def esce(self) -> None:
        pygame.key.stop_text_input()

    def mostra_indietro(self) -> bool:
        """Sul riepilogo c'e' gia' un Indietro grande al centro: quello piccolo in
        alto e' ridondante (segnalazione dell'educatrice)."""
        return self.fase != "riepilogo"

    def protegge_da_esc(self) -> bool:
        """Esc chiede "Vuoi uscire?" mentre si digita; sul riepilogo il giro e'
        gia' finito e salvato, ed esce subito (D9, 21 ottobre 2026)."""
        return self.fase == "gioca"

    def _leggi_frase(self) -> None:
        """Legge a voce la frase intera, prima che il bambino inizi a scriverla.

        Tutte le frasi del corpus hanno la loro clip pre-generata in
        assets/audio/voce/ (NESSUNA sintesi a runtime).
        """
        self.app.suoni.annuncia(slug_frase(self.motore.frase_testo))

    # --- i due pulsanti in fondo ---------------------------------------------
    def _comandi(self) -> tuple[tuple[tuple, str, str], ...]:
        """(riquadro, etichetta, slug vocale) nell'ordine in cui il TAB li tocca."""
        return (
            (config.RIQUADRO_CAMBIA_FRASI, "Cambia frase", "cambia_frase"),
            (config.RIQUADRO_RIPETI_FRASI, "Ripeti frase", "ripeti_frase"),
        )

    def _zone_comandi(self, size) -> list[tuple[pygame.Rect, int]]:
        return [(widget.riquadro(r, size), i)
                for i, (r, _, _) in enumerate(self._comandi())]

    def _attiva_comando(self, indice: int) -> None:
        if indice == 0:
            self._cambia_frase(avanti=True)
        else:
            self._leggi_frase()

    def _annuncia_comando(self, indice: int) -> None:
        """Voce del pulsante che ha appena preso il focus.

        Antirimbalzo e cessione come in ui/menu.py::annuncia_focus: sul bordo di
        un pulsante il puntatore entra ed esce di continuo, e all'apertura di una
        schermata il focus non l'ha scelto nessuno.
        """
        self.app.suoni.annuncia(
            self._comandi()[indice][2], fallback="cambio_schermata",
            antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True,
        )

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "gioca":
            self._eventi_gioca(evento)
        else:
            self._eventi_riepilogo(evento)

    def _eventi_gioca(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.TEXTINPUT:
            self._focus_comando = -1  # si e' tornati a digitare
            for carattere in self._testo_digitato(evento.text):
                # Finita la frase, i caratteri rimasti nello stesso evento non
                # contano: rientrerebbero nel ramo di fine e la frase si
                # accrediterebbe due volte (R17).
                if self.fase != "gioca":
                    break
                # La lettera digitata NON si vocalizza: interromperebbe la lettura
                # della frase (canale voce monofonico) e la tastiera accesa dice
                # gia' qual e' il prossimo tasto.
                self._verifica(self.motore.premi_carattere(carattere))
        elif evento.type == pygame.MOUSEMOTION:
            precedente = self._hover_comando
            self._hover_comando = -1
            for rect, i in self._zone_comandi(self.app.schermo.get_size()):
                if rect.collidepoint(evento.pos):
                    self._hover_comando = i
            if self._hover_comando >= 0 and self._hover_comando != precedente:
                self._annuncia_comando(self._hover_comando)
            self._focus_comando = -1  # il mouse ha sempre la precedenza
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for rect, i in self._zone_comandi(self.app.schermo.get_size()):
                if rect.collidepoint(evento.pos):
                    self._attiva_comando(i)
                    return
        elif evento.type == pygame.KEYDOWN:
            self._scarta_spazio = False
            if evento.key == pygame.K_TAB:
                # Il TAB scorre i pulsanti in fondo; dall'ultimo si esce verso
                # Indietro tramite Scena.al_confine/App._evento_tab_indietro, che
                # intercetta l'evento prima che arrivi qui. Il tetto e' comunque
                # esplicito: la scena non deve dipendere da chi la ospita.
                self._focus_comando = min(self._focus_comando + 1,
                                          len(self._comandi()) - 1)
                self._annuncia_comando(self._focus_comando)
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self._focus_comando >= 0:
                    self._attiva_comando(self._focus_comando)
                else:
                    self._verifica(self.motore.premi_invio())
            elif evento.key == pygame.K_SPACE and self._focus_comando >= 0:
                self._scarta_spazio = True
                self._attiva_comando(self._focus_comando)
            elif evento.key == pygame.K_F1:
                self._leggi_frase()
            # Cambio frase: le QUATTRO frecce direzionali (sono quelle che si
            # usano davvero, PagSu/PagGiu restano per compatibilita').
            elif evento.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_PAGEDOWN):
                self._focus_comando = -1
                self._cambia_frase(avanti=True)
            elif evento.key in (pygame.K_LEFT, pygame.K_UP, pygame.K_PAGEUP):
                self._focus_comando = -1
                self._cambia_frase(avanti=False)

    def _testo_digitato(self, testo: str) -> str:
        """Il testo di un TEXTINPUT, senza lo spazio della barra che ha appena
        premuto un pulsante (R2 del piano di ottobre 2026).

        pygame manda un TEXTINPUT(" ") dietro al KEYDOWN della barra
        spaziatrice: il KEYDOWN preme "Prosegui", "Ripeti frase" o "Cambia
        frase", e lo spazio arrivava dopo come se fosse stato battuto -- un
        errore, o peggio uno spazio della frase preso gratis. Nei giochi lo
        spazio si scarta sempre (note/giochi/comuni.md); qui no, perche' lo
        spazio e' un tasto della frase: si scarta solo QUELLO.
        """
        if self._scarta_spazio and testo.startswith(" "):
            testo = testo[1:]
        self._scarta_spazio = False
        return testo

    def al_confine(self) -> bool:
        return (self.fase == "gioca"
                and self._focus_comando >= len(self._comandi()) - 1)

    def assumi_focus(self) -> None:
        if self.fase == "gioca":
            self._focus_comando = 0
            self._annuncia_comando(0)

    def _cambia_frase(self, *, avanti: bool) -> None:
        """Frase successiva o precedente, con la nuova lettura a voce.

        In fondo (o all'inizio) all'elenco suona il segnale di elemento bloccato:
        il silenzio si legge come "il tasto non funziona".
        """
        if avanti:
            cambiata = self.motore.prossima_frase()
        else:
            cambiata = self.motore.frase_precedente()
        if not cambiata:
            self.app.suoni.riproduci("elemento_bloccato")
            return
        self.app.suoni.riproduci("cambio_schermata")
        self._leggi_frase()

    def _verifica(self, esito: str) -> None:
        if not self.motore.frase_completata:
            self.app.suoni.riproduci("corretto" if esito == CORRETTO else "errore")
            return
        # Frase completata: la registra come "ultima" (per non ripeterla).
        self.app.ultima_frase[self.numero] = self.motore.frase_testo
        self.risultato = self.motore.risultato_frase()
        self.fase = "riepilogo"
        self.sel_riepilogo = 0
        self.app.suoni.riproduci("fine")
        self.sblocco = self._accredita_punti()
        self._annuncia_fine()

    def _annuncia_fine(self) -> None:
        """UNA sola chiamata per tutta la schermata di fine frase.

        La frase appena scritta NON si rilegge (l'educatrice: e' una ripetizione
        che non serve a niente). E lo sblocco non puo' essere un secondo annuncio
        dopo il primo: il canale voce e' monofonico e accoda una clip sola, quindi
        due annunci di fila si taglierebbero a vicenda. Qui le clip sono sempre al
        massimo due, che e' il limite di pygame.
        """
        if self.sblocco == "gioco":
            self.app.suoni.annuncia("ottimo_lavoro", "sbloccato_gioco",
                                    fallback="sblocco_gioco")
        elif self.sblocco == "frasi":
            self.app.suoni.annuncia("ottimo_lavoro", "sbloccato_frasi",
                                    fallback="sblocco_frasi")
        else:
            self.app.suoni.annuncia("frase_completata", fallback="fine")

    def _accredita_punti(self) -> str | None:
        """Aggiorna punti/sblocchi/sessioni del profilo e salva (FASE-2 §5).

        Restituisce quale sblocco e' appena scattato: voce e titolo della
        schermata li decide poi il chiamante, in un colpo solo.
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

    def _voci_riepilogo(self) -> list[str]:
        ultima = self.motore.indice_frase >= self.motore.numero_frasi - 1
        return ["Indietro"] if ultima else ["Prosegui", "Indietro"]

    def _annuncia_voce_riepilogo(self) -> None:
        """Legge il pulsante selezionato: "Prosegui" o "Indietro".

        Non venivano letti ne' col mouse ne' col TAB (segnalazione
        dell'educatrice). Le due clip esistono da sempre nel manifesto; gli slug
        sono l'etichetta in minuscolo.
        """
        slug = self._voci_riepilogo()[self.sel_riepilogo].lower()
        self.app.suoni.annuncia(slug, fallback="cambio_schermata",
                                antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True)

    def _eventi_riepilogo(self, evento: pygame.event.Event) -> None:
        voci = self._voci_riepilogo()
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for rect, i in self._zone_riepilogo(self.app.schermo.get_size()):
                if rect.collidepoint(evento.pos):
                    self.sel_riepilogo = i
                    self._conferma_riepilogo(voci)
            return
        if evento.type == pygame.MOUSEMOTION:
            for rect, i in self._zone_riepilogo(self.app.schermo.get_size()):
                if rect.collidepoint(evento.pos) and i != self.sel_riepilogo:
                    self.sel_riepilogo = i
                    self._annuncia_voce_riepilogo()
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_DOWN, pygame.K_UP, pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT):
            self.sel_riepilogo = (self.sel_riepilogo + 1) % len(voci)
            self._annuncia_voce_riepilogo()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._scarta_spazio = evento.key == pygame.K_SPACE
            self._conferma_riepilogo(voci)

    def _conferma_riepilogo(self, voci) -> None:
        if voci[self.sel_riepilogo] == "Prosegui":
            self.motore.prossima_frase()
            self.fase = "gioca"
            self.sblocco = None
            self._leggi_frase()
        else:
            self.app.pop()

    def _zone_riepilogo(self, size):
        larghezza, altezza = size
        voci = self._voci_riepilogo()
        larg_puls = int(larghezza * 0.34)
        alt_puls = int(altezza * 0.13)
        gap = int(larghezza * 0.04)
        totale = larg_puls * len(voci) + gap * (len(voci) - 1)
        x0 = larghezza // 2 - totale // 2
        return [
            (pygame.Rect(x0 + i * (larg_puls + gap), int(altezza * 0.68), larg_puls, alt_puls), i)
            for i in range(len(voci))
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
        larghezza, altezza = size
        widget.disegna_testo_centrato(
            superficie,
            f"Frase {self.motore.indice_frase + 1} / {self.motore.numero_frasi}",
            self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.Y_CONTATORE_FRASI)),
        )
        self._disegna_frase(superficie, size)
        self._disegna_tastiera(superficie, size)
        self._disegna_riga_comandi(superficie, size)

    def _indicazioni(self) -> list[str]:
        """Le scritte dei tasti in fondo alla schermata.

        Ne resta una sola, la legenda dell'INVIO, e compare SOLO nelle frasi che
        contengono davvero il simbolo ®. Dal 23 agosto 2026 nessuna frase del
        corpus ne ha uno, quindi in pratica non compare mai: il ramo resta perche'
        e' esattamente la guardia giusta se una frase col ® tornasse.

        F1 NON si scrive qui (deciso da Riccardo): il pulsante "Ripeti frase" e'
        a due centimetri di distanza e dice la stessa cosa. La scorciatoia resta,
        senza etichetta.
        """
        if TOKEN_INVIO in self.motore.token:
            return [f"Invio = {config.SIMBOLO_INVIO}"]
        return []

    def _disegna_riga_comandi(self, superficie: pygame.Surface, size) -> None:
        """I due pulsanti in fondo e, in mezzo, la legenda dell'INVIO se serve."""
        larghezza, altezza = size
        # Il focus da tastiera vince sull'hover: se e' stato usato il TAB, il
        # mouse l'ha gia' azzerato (convenzione del progetto).
        acceso = self._focus_comando if self._focus_comando >= 0 else self._hover_comando
        for (_, testo, _), (rect, i) in zip(self._comandi(), self._zone_comandi(size)):
            widget.disegna_pulsante(
                superficie, rect, testo, self.app.font_corpo,
                selezionato=(i == acceso),
            )
        indicazioni = self._indicazioni()
        if indicazioni:
            widget.disegna_testo_centrato(
                superficie, "     ".join(indicazioni),
                self.app.font_piccolo, tema.COLORE_PRIMARIO,
                (int(larghezza * config.X_AIUTI_FRASI), int(altezza * config.Y_AIUTI_FRASI)),
            )

    def _disegna_frase(self, superficie: pygame.Surface, size) -> None:
        """La frase impaginata nella sua fascia, col progresso colore + barra."""
        rect = widget.riquadro(config.RIQUADRO_FRASE_FRASI, size)
        font = self._font_frase(size)
        glifi = self._glifi_frase()
        # Il blocco impaginato si centra nella fascia: y_inizio e' il centro della
        # PRIMA riga, quindi si scala di meta' delle righe successive.
        passo = int(font.get_height() * tema.INTERLINEA)
        righe = len(widget.righe_frase(glifi, font, rect.width))
        y = rect.centery - (righe - 1) * passo // 2
        widget.disegna_frase(
            superficie, glifi, font, rect.centerx, y, rect.width,
            digitati=self.motore.posizione, colore_barra=tema.COLORE_DIGITATO,
        )

    def _font_frase(self, size) -> pygame.font.Font:
        """Il corpo piu' grande con cui la frase corrente sta nella sua fascia.

        La fascia e' alta UNA riga al corpo massimo (dal 23 ottobre 2026, E4),
        quindi "sta nella fascia" vuol dire "sta su una riga": una frase che al
        massimo andrebbe a capo scende finche' non ci sta. Su una finestra 16:9
        succede a una frase sola del corpus, ed e' sempre piu' grande del massimo
        di prima; l'invariante la garantisce un test sul corpus vero, non questo
        metodo. A 4:3, dove la fascia e' molto piu' stretta, il ciclo lavora di
        piu': meglio una frase rimpicciolita che una frase tagliata.

        Memoizzato su (risoluzione, indice della frase): si ricalcola al cambio di
        frase, non a ogni fotogramma.
        """
        chiave = (size, self.motore.indice_frase)
        if self._font_memo is not None and self._font_memo[0] == chiave:
            return self._font_memo[1]
        altezza = size[1]
        rect = widget.riquadro(config.RIQUADRO_FRASE_FRASI, size)
        glifi = self._glifi_frase()
        px_min = tema.px_da_frazione(altezza, config.FRAZIONE_FONT_FRASE_MIN)
        px = tema.px_da_frazione(altezza, config.FRAZIONE_FONT_FRASE_MAX)
        font = tema.crea_font(px)
        while px > px_min and widget.altezza_frase(glifi, font, rect.width) > rect.height:
            px -= 2
            font = tema.crea_font(px)
        self._font_memo = (chiave, font)
        return font

    def _disegna_tastiera(self, superficie: pygame.Surface, size) -> None:
        """Tastiera intera col tasto atteso acceso. Nessuna mano: vedi il modulo."""
        rect = widget.riquadro(config.RIQUADRO_TASTIERA_FRASI, size)
        bersaglio, altri = self._bersagli()
        if not config.MOSTRA_BERSAGLIO_FRASI:
            bersaglio, altri = None, frozenset()
        self.tastiera.disegna(
            superficie, rect, self.app.font_corpo,
            evidenziati=altri, bersaglio=bersaglio,
        )

    def _bersagli(self) -> tuple[str | None, set[str]]:
        """Tasto da premere ora e altri tasti da accendere (il modificatore).

        Il token INVIO non e' un carattere: va preso per CODICE di tasto, e i
        pezzi da accendere possono essere DUE, perche' sulla geometria ISO
        l'INVIO e' a L e nei dati sta come due tasti, uno per riga --
        accenderne uno solo illumina mezzo tasto. Sulle altre due geometrie
        e' un rettangolo su una fila sola e il pezzo e' uno: per questo i
        codici si chiedono alla tastiera in uso invece di scriverli qui. Lo
        spazio invece passa dalla via normale (`dita_per(" ")` da' il pollice
        sulla barra), quindi non ha bisogno di casi speciali.
        """
        token = self.motore.token_corrente
        if token is None:  # frase completata: tastiera spenta
            return None, frozenset()
        if token == TOKEN_INVIO:
            bersaglio, *altre_meta = dita.tasti_invio()
            return bersaglio, set(altre_meta)
        bersaglio, _ = dita.tasto_e_modificatore(token)
        altri = {t for t in dita.dita_per(token).values() if t != bersaglio}
        return bersaglio, altri

    def _glifi_frase(self) -> list[tuple[str, tuple]]:
        glifi: list[tuple[str, tuple]] = []
        for i, token in enumerate(self.motore.token):
            glifo = config.SIMBOLO_INVIO if token == TOKEN_INVIO else token
            colore = (tema.COLORE_DIGITATO if i < self.motore.posizione
                      else tema.COLORE_PRIMARIO)
            glifi.append((glifo, colore))
        return glifi

    def _titolo_riepilogo(self) -> str:
        """Ottimo lavoro quando si e' appena sbloccato qualcosa, se no il normale
        "Frase completata!" (richiesta dell'educatrice: la parola grossa va tenuta
        per il traguardo grosso)."""
        return "Ottimo lavoro!" if self.sblocco else "Frase completata!"

    def _disegna_riepilogo(self, superficie: pygame.Surface) -> None:
        larghezza, altezza = superficie.get_size()
        r = self.risultato
        widget.disegna_testo_centrato(
            superficie, self._titolo_riepilogo(), self.app.font_titolo,
            tema.COLORE_FATTO, (larghezza // 2, int(altezza * 0.16)),
        )
        righe = [
            f"Battute al minuto: {r.bpm:.0f}",
            f"Errori: {r.errori}",
        ]
        widget.disegna_paragrafo(
            superficie, righe, self.app.font_corpo, tema.COLORE_PRIMARIO,
            larghezza // 2, int(altezza * 0.36),
        )
        voci = self._voci_riepilogo()
        for rect, i in self._zone_riepilogo((larghezza, altezza)):
            widget.disegna_pulsante(
                superficie, rect, voci[i], self.app.font_corpo,
                selezionato=(i == self.sel_riepilogo),
            )
