"""Entry point de "Il sentiero delle dita": game loop, stack di scene, risorse.

Avvio: python main.py. Esc torna indietro; durante una partita o un esercizio, e
dalla prima schermata, prima chiede "Vuoi uscire?" (Esc di nuovo = si'). F4 non
fa niente.
"""
from __future__ import annotations

import os
import sys

import pygame

import config
from audio.suoni import GestoreSuoni
from core.lezioni import Lezioni, carica_lezioni
from ui import tema


class App:
    def __init__(self, *, schermo_intero: bool = True, dimensione: tuple[int, int] | None = None):
        # Prima di accendere il video, che e' quando SDL la legge: senza, con la
        # scala di Windows al 125-150% l'app viene stirata come una fotografia e
        # le scritte escono sfocate (vedi config.SCALA_WINDOWS_SDL). Un
        # `setdefault`: chi la imposta da fuori vince.
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", config.SCALA_WINDOWS_SDL)
        # Mixer prima di pygame.init per minimizzare la latenza (FASE-1 §6).
        pygame.mixer.pre_init(
            config.MIXER_FREQUENZA, config.MIXER_DIMENSIONE,
            config.MIXER_CANALI, config.MIXER_BUFFER,
        )
        pygame.init()
        try:
            pygame.mixer.init(
                config.MIXER_FREQUENZA, config.MIXER_DIMENSIONE,
                config.MIXER_CANALI, config.MIXER_BUFFER,
            )
        except pygame.error:
            pass  # ambiente senza audio: si prosegue in silenzio

        pygame.display.set_caption(config.TITOLO_FINESTRA)
        # Prima del set_mode, come chiede SDL: senza, nella barra delle
        # applicazioni c'e' il serpentello di pygame (E1, 21 ottobre 2026). Un
        # file che manca non deve impedire di aprire l'app.
        try:
            pygame.display.set_icon(pygame.image.load(str(config.ICONA_FINESTRA)))
        except (pygame.error, OSError):
            pass
        if schermo_intero:
            self.schermo = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        elif dimensione is not None:
            # Finestra di misura data: la strada di sviluppo (SENTIERO_FINESTRA), le
            # rese di Mock Giochi e i test. Niente RESIZABLE, cosi' la misura
            # chiesta resta quella che si misura.
            self.schermo = pygame.display.set_mode(dimensione)
        else:
            self.schermo = self._apri_finestra_massimizzata()
        # Prima di qualunque caricamento: senza, quello che si vede per i secondi
        # che seguono e' memoria video, non una schermata (vedi `_dipingi_attesa`).
        self._dipingi_attesa()
        pygame.mouse.set_visible(True)  # il mouse e' un input di prima classe (Fase 2)

        # Impostazioni globali (educatrice): palette, font e tastiera scelti.
        from core import impostazioni
        from core import tastiera as _tastiera

        self.impostazioni = impostazioni.carica()
        tema.applica_palette(self.impostazioni.palette)
        tema.applica_font(self.impostazioni.font)
        _tastiera.applica_tastiera(self.impostazioni.tastiera)
        # Ora si sanno i colori e il carattere scelti dall'educatrice, e la
        # schermata d'attesa puo' essere la sua. Da qui al primo fotogramma vero
        # passa tutto il caricamento pesante.
        self._dipingi_attesa(config.TESTO_ATTESA)

        larghezza, self.altezza = self.schermo.get_size()
        self._prepara_font()

        self.lezioni: Lezioni = carica_lezioni()
        self.suoni = GestoreSuoni(eventi_voce=config.EVENTI_VOCE,
                                  voce_attiva=self.impostazioni.voce_attiva)
        # Il mixer non e' partito (nessuna scheda audio, cuffie USB staccate,
        # servizio audio spento): in un'app che parla, il silenzio senza una
        # spiegazione non va (revisore, R14). Prima della prima schermata si
        # mostra un avviso scritto per l'educatrice, che si chiude con un tasto.
        self._avviso_audio = pygame.mixer.get_init() is None

        # Profili (Fase 2): caricati all'avvio; il profilo attivo si sceglie
        # nella scena Profili. profili_corrotti = file recuperati (per l'avviso).
        self.profilo_attivo = None
        self.profili: list = []
        self.profili_corrotti: list = []
        self.ricarica_profili()
        # Ultima frase mostrata per lezione (per non ripeterla al rientro).
        self.ultima_frase: dict[int, str] = {}

        self.clock = pygame.time.Clock()
        self.in_esecuzione = True
        # Vero mentre l'app non e' in primo piano: il tempo delle scene si ferma
        # (vedi `gestisci_eventi` e `aggiorna`).
        self._senza_fuoco = False
        # Un tasto tenuto giu' (revisore, R4): dopo mezzo secondo Windows ripete
        # il CARATTERE una trentina di volte al secondo, e ognuno era una
        # battuta -- 5 vite perse in meno di un secondo. La PRESSIONE invece non
        # si ripete (pygame scarta i KEYDOWN ripetuti finche' non si chiama
        # `key.set_repeat`), quindi un carattere passa solo se e' il primo dopo
        # un KEYDOWN. MAIUSC+a e ALT GR+o' passano: il KEYDOWN della lettera
        # arriva dopo quello del modificatore. Il filtro vale per tutte le
        # schermate perche' sta qui, prima di loro, e i dieci giochi non lo
        # devono ricordare.
        self._testo_atteso = False
        # Vero mentre a schermo c'e' "Vuoi uscire?" (vedi `_apri_domanda_uscita`),
        # e il pulsante sotto il mouse (0 = Si', 1 = No, -1 = nessuno).
        self._domanda_uscita = False
        self._sel_domanda = -1
        self._stack: list = []
        self._hover_indietro = False
        self._focus_indietro = False  # TAB ha portato il focus su Indietro

        # Radice di Fase 2: la scelta del profilo.
        from ui.scena_profili import ScenaProfili

        self.push(ScenaProfili(self))
        self._offri_icona()
        # Protetta: finche' i campanacci suonano, il focus non parla sopra. Il
        # puntatore all'apertura si trova gia' da qualche parte e SDL manda
        # subito un MOUSEMOTION per la sua posizione: senza questo, una tessera
        # a caso veniva letta a voce tagliando titolo e musichetta.
        self.suoni.riproduci("avvio", protetta=True)

    def _offri_icona(self) -> None:
        """Alla prima apertura della versione dello Store chiede se mettere l'icona
        sul desktop, sopra la home gia' pronta. Una volta sola, e mai se c'e' gia'
        (core/collegamento.py)."""
        from core import collegamento

        if (self.impostazioni.icona_chiesta or not collegamento.disponibile()
                or collegamento.presente()):
            return
        from ui.scena_icona import ScenaIcona

        self.push(ScenaIcona(self))

    def segna_icona_chiesta(self) -> None:
        """La domanda sull'icona ha avuto una risposta: non si ripete piu'."""
        from core import impostazioni

        if not self.impostazioni.icona_chiesta:
            self.impostazioni.icona_chiesta = True
            impostazioni.salva(self.impostazioni)

    # --- finestra (Impostazioni -> Schermo) ----------------------------------
    @staticmethod
    def _dipingi_attesa(testo: str = "") -> None:
        """Riempie la finestra e la mostra SUBITO, prima di caricare qualsiasi cosa.

        In tutto il file c'e' un solo `flip()`, quello del ciclo di gioco: fra il
        `set_mode` e quel primo fotogramma passa tutto il caricamento -- lezioni,
        mixer, clip, profili, illustrazioni della prima scena. Sono 4,7 s misurati
        da sorgente, di piu' dall'exe, in cui la finestra esiste e nessuno le ha
        mai disegnato dentro: Windows mostra la memoria video com'e', quasi tutta
        a zero (nera) con dentro i frammenti di quello che c'era prima. Sono i
        rettangoli bianchi visti da Riccardo il 12 settembre 2026 -- niente di
        rotto, ma niente di voluto, e si tolgono con un riempimento e un `flip()`.

        Si chiama due volte, e le due non sono la stessa cosa: la prima subito
        dopo il `set_mode`, quando la palette scelta non si conosce ancora e il
        fondo e' quello di partenza; la seconda appena il file delle impostazioni
        e' stato letto, e li' arriva anche la scritta, nei colori e nel carattere
        dell'educatrice. Fra le due passano pochi millesimi.

        Ferma: nessun puntino che scorre, nessun lampeggio (WCAG 2.3.1). Legge la
        superficie dal display invece di riceverla perche' la prima chiamata
        arriva da dentro `_apri_finestra_massimizzata`, dove `self.schermo` non
        esiste ancora -- ed e' anche il motivo per cui non cade se non c'e'
        nessun display aperto.
        """
        schermo = pygame.display.get_surface()
        if schermo is None:
            return
        schermo.fill(tema.COLORE_SFONDO)
        if testo:
            px = tema.px_da_frazione(schermo.get_height(), config.FRAZIONE_FONT_CORPO)
            reso = tema.crea_font(px).render(testo, True, tema.COLORE_PRIMARIO)
            schermo.blit(reso, reso.get_rect(center=schermo.get_rect().center))
        pygame.display.flip()

    @staticmethod
    def _misura_finestra_ripristinata(desktop: tuple[int, int]) -> tuple[int, int]:
        """La misura con cui nasce la finestra, cioe' la sua geometria RIPRISTINATA.

        Non e' la misura con cui l'app si mostra -- si apre massimizzata -- ma
        quella che Windows ricorda per il pulsante di mezzo della barra del
        titolo. Deve stare STRETTAMENTE sotto il desktop: un'area client grande
        quanto lo schermo, piu' la barra del titolo, non ci sta, e la barra
        finisce fuori schermo portandosi via i pulsanti (vedi
        `config.FRAZIONE_FINESTRA_RIPRISTINATA` per le misure del difetto).

        Sotto gli 800x600 le due regole non stanno insieme: comanda il minimo,
        che e' la soglia di usabilita', non l'estetica della finestra. Su uno
        schermo cosi' l'altezza ripristinata torna uguale a quella del desktop e
        il difetto qui sopra si ripresenta: e' una scelta, non una svista, ed e'
        fissata apposta da `test_su_un_desktop_minuscolo_vince_il_minimo`.
        """
        larghezza = max(config.LARGHEZZA_MINIMA_FINESTRA,
                        int(desktop[0] * config.FRAZIONE_FINESTRA_RIPRISTINATA))
        altezza = max(config.ALTEZZA_MINIMA_FINESTRA,
                      int(desktop[1] * config.FRAZIONE_FINESTRA_RIPRISTINATA))
        return larghezza, altezza

    @classmethod
    def _apri_finestra_massimizzata(cls) -> pygame.Surface:
        """Una normale finestra di Windows, aperta gia' massimizzata.

        RESIZABLE non e' un di piu': e' misurato (SDL 2.32.10, provato con e
        senza) che `maximize()` su una finestra non ridimensionabile non fa
        assolutamente niente, e la finestra resta della misura di partenza. Il
        prezzo e' che la finestra si puo' anche trascinare, da cui il minimo
        applicato in `_ridimensiona`.

        La finestra nasce piccola e CENTRATA, e viene massimizzata subito:
        quella misura di partenza e' la geometria a cui si torna col pulsante di
        mezzo, quindi dev'essere una finestra vera. Il fotogramma piccolo di
        mezzo non si vede -- `maximize()` arriva prima del primo `flip()`.

        Se la finestra non si riuscisse a raggiungere resta della misura di
        partenza senza essere massimizzata: si vede piu' piccola, ma e' una
        finestra usabile, e vale molto piu' di un avvio fallito.

        **`from_display_module()` e' DEPRECATA** (pygame-ce 2.5.7: "This method
        will be removed in a future version"), e non esiste un'altra strada per
        arrivare alla `Window` di un display aperto con `pygame.display.set_mode`
        -- l'unica alternativa e' rinunciare a `set_mode` e passare a
        `Window` + `get_surface()` + `flip()`, che vorrebbe dire riscrivere come
        l'app apre lo schermo, qui e in tutti i test. Non si fa per una
        deprecazione. Il rischio vero e' che il giorno in cui il metodo sparisce
        l'`except` qui sotto lo assorba e la finestra si apra semplicemente
        piccola, senza che cada niente: a renderlo rumoroso c'e'
        `tests/test_main.py::test_la_strada_per_massimizzare_esiste_ancora`.

        Si usa il nome PUBBLICO `pygame.Window` e non `pygame._sdl2.video.Window`:
        e' lo stesso identico oggetto (verificato con `is`), ma uno dei due e' un
        modulo privato e l'altro no.
        """
        desktop = pygame.display.get_desktop_sizes()[0]
        partenza = cls._misura_finestra_ripristinata(desktop)
        schermo = pygame.display.set_mode(partenza, pygame.RESIZABLE)
        try:
            finestra = pygame.Window.from_display_module()
            finestra.position = ((desktop[0] - partenza[0]) // 2,
                                 (desktop[1] - partenza[1]) // 2)
            # `restore()` prima di `maximize()` non e' superfluo: venendo da uno
            # schermo intero nello stesso processo -- cioe' quando l'educatrice
            # cambia modalita' dalle Impostazioni -- il `maximize()` da solo
            # attecchisce UNA volta su cinque e la finestra resta della misura di
            # partenza. Misurato su cinque passaggi: 1/5 senza, 5/5 con. All'avvio
            # non cambia niente, e li' costa una chiamata a vuoto.
            finestra.restore()
            finestra.maximize()
        except (ImportError, AttributeError, pygame.error):
            pass
        # Vale per l'avvio e per il cambio di modalita' a caldo: la finestra si
        # apre gia' dipinta invece di mostrare memoria video.
        cls._dipingi_attesa()
        return schermo

    def applica_schermo(self, intero: bool) -> None:
        """Passa fra schermo intero e finestra SUBITO, senza riaprire l'app.

        Misurato prima di scriverlo, perche' rifare il `set_mode` mentre le scene
        sono vive e le illustrazioni sono in cache era la cosa che spaventava:
        il disegno dopo il passaggio e' PIXEL-IDENTICO a una resa pulita alla
        stessa misura (0 differenze su 83.200 campionati) e la velocita' non
        cambia (0,93 ms contro 0,96). Le superfici `convert_alpha` in cache
        reggono il cambio di display, quindi non c'e' niente da svuotare.

        Alle scene non serve dire niente: leggono le misure dalla superficie che
        ricevono a ogni fotogramma. Le uniche tre righe che congelano la
        geometria stanno qui, e le rimette a posto `_ridimensiona` -- che in
        modalita' finestra arriva da solo col VIDEORESIZE di `maximize()`, ma a
        schermo intero no, e per questo qui si aggiorna a mano.
        """
        if intero:
            self.schermo = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.schermo = self._apri_finestra_massimizzata()
        # Vale per tutti e due i rami. In finestra l'altezza VERA arriva poi col
        # VIDEORESIZE di `maximize()`: questa e' la misura di partenza, buona
        # finche' quello non arriva. A schermo intero e' gia' quella definitiva.
        self.altezza = self.schermo.get_height()
        self._prepara_font()

    def _ridimensiona(self, dimensione: tuple[int, int]) -> None:
        """Applica una misura nuova della finestra (evento VIDEORESIZE).

        Tre righe di questo file sono le UNICHE del progetto che congelano la
        geometria: `_prepara_font` e `_rect_indietro` leggono `self.altezza`,
        presa una volta all'avvio. Tutto il resto (284 letture fra ui/ e giochi/)
        ricalcola il layout dalla superficie a ogni fotogramma, e quindi si
        adatta da solo. Senza questo metodo font e pulsante Indietro resterebbero
        alla misura di partenza, e non si tratta solo di chi trascina il bordo:
        `maximize()` genera lui stesso il primo VIDEORESIZE.

        Il minimo non e' un layout minimo -- le schermate sono tutte frazioni e
        si rimpiccioliscono senza rompersi -- e' la soglia sotto cui l'app smette
        di essere usabile da un ipovedente.
        """
        larghezza = max(config.LARGHEZZA_MINIMA_FINESTRA, dimensione[0])
        altezza = max(config.ALTEZZA_MINIMA_FINESTRA, dimensione[1])
        if (larghezza, altezza) != tuple(dimensione):
            self.schermo = pygame.display.set_mode((larghezza, altezza), pygame.RESIZABLE)
        else:
            self.schermo = pygame.display.get_surface()
        self.altezza = altezza
        self._prepara_font()

    # --- profili (Fase 2) ----------------------------------------------------
    def ricarica_profili(self) -> None:
        """Ricarica dal disco l'elenco dei profili (dopo creazione/modifica)."""
        from core import profili

        self.profili_corrotti = []
        self.profili = profili.carica_profili(corrotti=self.profili_corrotti)

    def salva_profilo_attivo(self) -> None:
        """Salvataggio atomico del profilo attivo (a fine esercizio/chiusura)."""
        if self.profilo_attivo is not None:
            from core import profili

            profili.salva_profilo(self.profilo_attivo)

    def imposta_palette(self, nome: str) -> None:
        """Cambia palette a runtime e la rende persistente (Impostazioni -> Colori)."""
        from core import impostazioni

        tema.applica_palette(nome)
        self.impostazioni.palette = tema.PALETTE_CORRENTE
        impostazioni.salva(self.impostazioni)

    def anteprima_font(self, nome: str) -> None:
        """Cambia font a runtime SENZA salvarlo (anteprima dal vivo).

        Non c'e' nessuna cache da svuotare a mano: tema.applica_font pulisce la
        propria, e le altre due che dipendono dal font (i corpi misurati di
        ui/widget.py e i glifi di ui/widget_tastiera.py) lo portano nella chiave.
        Resta il _font_memo di ui/scena_frasi.py e i _font_lettera dei giochi,
        che sono per-ISTANZA: mentre le Impostazioni
        sono aperte nessuna di quelle scene e' viva (ci si arriva solo dalla home),
        quindi non c'e' niente da invalidare.
        """
        tema.applica_font(nome)
        self._prepara_font()

    def imposta_font(self, nome: str) -> None:
        """Cambia font a runtime e lo rende persistente (Impostazioni -> Carattere)."""
        from core import impostazioni

        self.anteprima_font(nome)
        self.impostazioni.font = tema.FONT_CORRENTE
        impostazioni.salva(self.impostazioni)

    def imposta_voce(self, attiva: bool) -> None:
        """Accende o spegne la riproduzione vocale dei testi, e la rende
        persistente (Impostazioni -> Sonoro).

        Si applica subito, senza riavviare: il gestore suoni tiene la scelta in un
        attributo e la guarda a ogni annuncio.
        """
        from core import impostazioni

        self.suoni.voce_attiva = attiva
        self.impostazioni.voce_attiva = attiva
        impostazioni.salva(self.impostazioni)

    def imposta_schermo(self, intero: bool) -> None:
        """Schermo intero o finestra: si applica SUBITO e si rende persistente.

        Il primo giro la rimandava alla riapertura, ed era una rinuncia presa
        senza misurare: `applica_schermo` mostra che il passaggio a caldo non
        guasta niente. Cambiare modalita' e non vedere succedere niente era
        proprio il difetto che l'educatrice avrebbe segnalato per primo.
        """
        from core import impostazioni

        self.impostazioni.schermo_intero = intero
        impostazioni.salva(self.impostazioni)
        self.applica_schermo(intero)

    def imposta_tastiera(self, nome: str) -> None:
        """Cambia geometria di tastiera e la rende persistente.

        Non ha la gemella `anteprima_*` che hanno palette e font, ed e' voluto:
        la schermata Tastiera e' di solo testo, quindi non c'e' niente da
        mostrare dal vivo -- e applicare una geometria che poi Esc annulla
        lascerebbe l'app diversa da quello che c'e' scritto sul disco. Le scene
        che disegnano la tastiera si arrivano solo dalla home, quindi mentre
        le Impostazioni sono aperte nessuna e' viva; e comunque
        `ui/widget_tastiera.py` rilegge la geometria a ogni fotogramma e la
        porta nella chiave della propria cache, quindi non c'e' niente da
        invalidare a mano.
        """
        from core import impostazioni
        from core import tastiera as _tastiera

        _tastiera.applica_tastiera(nome)
        self.impostazioni.tastiera = _tastiera.TASTIERA_CORRENTE
        impostazioni.salva(self.impostazioni)

    def imposta_giochi_spenti(self, spenti) -> None:
        """Quali giochi sono tolti dalla scelta, e lo rende persistente
        (Impostazioni -> Giochi). Non c'e' niente da applicare: "Scegli il
        gioco" li legge entrando, e mentre le Impostazioni sono aperte non e'
        viva."""
        from core import impostazioni

        self.impostazioni.giochi_spenti = list(spenti)
        impostazioni.salva(self.impostazioni)

    # --- font (nativamente grandi, in frazione dell'altezza) -----------------
    def _prepara_font(self) -> None:
        h = self.altezza
        # Niente font_frase: l'esercizio Frasi sceglie il corpo frase per frase
        # (il piu' grande che sta nella sua fascia), quindi se lo crea da se'.
        self.font_titolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_PICCOLO))
        # Solo per la scritta del pulsante Indietro (config.FRAZIONE_FONT_INDIETRO):
        # font_piccolo e' condiviso da decine di altre schermate e non va toccato.
        self.font_indietro = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_INDIETRO))

    # --- gestione dello stack di scene ---------------------------------------
    @property
    def scena_attiva(self):
        return self._stack[-1] if self._stack else None

    def push(self, scena) -> None:
        if self.scena_attiva is not None:
            self.scena_attiva.esce()
        self._stack.append(scena)
        self._focus_indietro = False
        scena.entra()
        self._scarta_tempo_di_entra()

    def pop(self) -> None:
        if not self._stack:
            return
        self._stack.pop().esce()
        self._focus_indietro = False
        if self.scena_attiva is not None:
            self.scena_attiva.entra()
        self._scarta_tempo_di_entra()

    def sostituisci(self, scena) -> None:
        """Mette `scena` al posto di quella in cima, SENZA rientrare in quella sotto.

        `pop()` seguito da `push()` fa la stessa cosa sullo stack, ma in mezzo
        richiama `entra()` sulla scena sottostante: nata per "Nuovo profilo",
        dove sotto c'e' la home, che rientrando legge "Il sentiero delle dita"
        come clip protetta e copriva il "Benvenuto" appena detto (R16 del
        revisore, 24 ottobre 2026).
        """
        if self._stack:
            self._stack.pop().esce()
        self._stack.append(scena)
        self._focus_indietro = False
        scena.entra()
        self._scarta_tempo_di_entra()

    def _scarta_tempo_di_entra(self) -> None:
        """Azzera l'orologio dopo `entra()`, che a volte carica asset pesanti.

        `entra()` gira FRA due `clock.tick()` di `esegui()`: se carica ~2,4 s di
        asset (l'ottavo gioco, al primo ingresso), quel tempo si accumula nel
        prossimo `dt` invece di sparire. Un `dt` cosi' grande arriva alla scena
        appena entrata come se il tempo fosse passato DAVVERO mentre lei era gia'
        attiva, e un timer avviato dentro `entra()` (la prima battuta del
        dialogo della parete) scatta subito: la voce viene interrotta a meta'
        dalla battuta successiva. Non succede sempre, solo quando gli asset non
        sono ancora in cache -- cioe' al primo ingresso nel gioco, che e'
        esattamente il sintomo segnalato. Un `tick()` scartato qui riporta
        l'orologio a "adesso", cosi' il primo `dt` della scena nuova torna a
        misurare solo il tempo vero trascorso da quando e' entrata.
        """
        self.clock.tick()

    def sostituisci_radice(self, scena) -> None:
        """Sostituisce l'intero stack con una nuova radice (usato in Fase 2)."""
        while self._stack:
            self._stack.pop().esce()
        self.push(scena)

    def esci(self) -> None:
        self.in_esecuzione = False

    # --- pulsante "Indietro" (mouse, sempre presente sotto la radice) ---------
    def _rect_indietro(self) -> pygame.Rect:
        # +20% (rettangolo e scritta) su richiesta dell'educatrice, 22 agosto 2026:
        # era 0.075. Larghezza e posizione derivano da "alt" e crescono da sole.
        alt = int(self.altezza * 0.090)
        return pygame.Rect(int(self.altezza * 0.02), int(self.altezza * 0.02),
                           int(alt * 3.4), alt)

    def _indietro_visibile(self) -> bool:
        """Il pulsante Indietro globale c'e' solo se serve davvero.

        Non c'e' sotto la radice (non c'e' dove tornare) e non c'e' nelle scene
        che ne hanno gia' uno proprio, grande e al centro: vedi
        Scena.mostra_indietro.
        """
        if len(self._stack) <= 1:
            return False
        return self.scena_attiva is None or self.scena_attiva.mostra_indietro()

    def _evento_indietro(self, evento) -> bool:
        """Gestisce hover/clic sul pulsante Indietro. True se consumato."""
        if not self._indietro_visibile():
            self._hover_indietro = False
            return False
        rect = self._rect_indietro()
        if evento.type == pygame.MOUSEMOTION:
            dentro = rect.collidepoint(evento.pos)
            if dentro and not self._hover_indietro:
                # Antirimbalzo: il pulsante e' piccolo e sta in un angolo, quindi
                # il puntatore ne esce e rientra di continuo. Senza, si sentiva
                # "in-in-indietro" (segnalazione di Riccardo).
                self.suoni.annuncia("indietro", fallback="cambio_schermata",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                    cede=True)
            self._hover_indietro = dentro
            return dentro
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 \
                and rect.collidepoint(evento.pos):
            self._hover_indietro = False
            self.pop()
            return True
        return False

    def _evento_tab_indietro(self, evento) -> bool:
        """TAB fa entrare/uscire il focus dal pulsante Indietro. True se consumato.

        Il mouse ha sempre la precedenza (convenzione del progetto): qualunque
        evento di mouse toglie il focus da tastiera a Indietro, gestito altrove.
        """
        if not self._indietro_visibile():
            self._focus_indietro = False  # sparito da sotto: non tiene il focus
            return False
        if evento.type != pygame.KEYDOWN:
            return False
        if self._focus_indietro:
            if evento.key == pygame.K_TAB:
                self._focus_indietro = False
                if self.scena_attiva is not None:
                    self.scena_attiva.assumi_focus()
                return True
            if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._focus_indietro = False
                self.pop()
                return True
            # Qualunque altro tasto: il focus lascia Indietro e l'evento prosegue
            # verso la scena, che ritrova la propria selezione di prima.
            self._focus_indietro = False
            return False
        if evento.key == pygame.K_TAB and self.scena_attiva is not None \
                and self.scena_attiva.al_confine():
            self._focus_indietro = True
            self.suoni.annuncia("indietro", fallback="cambio_schermata",
                                antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                cede=True)
            return True
        return False

    def _disegna_indietro(self) -> None:
        if not self._indietro_visibile():
            return
        rect = self._rect_indietro()
        from ui import widget

        # Scritta e freccia restano SEMPRE sul primario: si colora solo la
        # cornice, come ogni altro pulsante dell'app (richiesta dell'educatrice,
        # 22 agosto 2026). Prima l'evidenza tingeva anche il testo, ed era
        # l'unico punto dell'app a farlo.
        pygame.draw.rect(self.schermo, tema.COLORE_SFONDO, rect, border_radius=8)
        pygame.draw.rect(self.schermo, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
        if self._hover_indietro or self._focus_indietro:
            widget.disegna_focus(self.schermo, rect, raggio=10)
        widget.disegna_freccia(
            self.schermo, (rect.left + int(rect.height * 0.55), rect.centery),
            "sx", int(rect.height * 0.5), tema.COLORE_PRIMARIO,
        )
        widget.disegna_testo_centrato(
            self.schermo, "Indietro", self.font_indietro, tema.COLORE_PRIMARIO,
            (rect.left + int(rect.width * 0.60), rect.centery),
        )

    # --- Esc: "Vuoi uscire?" (revisore R8, decisione D9, 21 ottobre 2026) ----
    def _esc_chiede_conferma(self) -> bool:
        """Dalla prima schermata Esc chiuderebbe il programma, e riaprire l'exe
        costa parecchi secondi e spesso l'educatrice: chiede sempre. Altrove
        decide la scena (`Scena.protegge_da_esc`)."""
        if len(self._stack) <= 1:
            return True
        return self.scena_attiva.protegge_da_esc()

    def _esci_con_esc(self) -> None:
        """Quello che Esc ha sempre fatto: indietro di una schermata, o fuori
        dal programma se si e' sulla prima."""
        if len(self._stack) > 1:
            self.pop()
        else:
            self.esci()

    def _apri_domanda_uscita(self) -> None:
        """Ferma tutto e chiede. La scena non riceve ne' tempo ne' eventi
        finche' non si risponde, quindi riprende identica -- come quando la
        finestra perde il fuoco."""
        self._domanda_uscita = True
        self._sel_domanda = -1
        self._focus_indietro = False
        self._hover_indietro = False
        self.suoni.annuncia("vuoi_uscire", fallback="cambio_schermata")

    def _rispondi_domanda_uscita(self, esci: bool) -> None:
        self._domanda_uscita = False
        self.suoni.ferma_voce()
        if esci:
            self._esci_con_esc()

    def _zone_domanda_uscita(self) -> list[pygame.Rect]:
        """I due pulsanti Si'/No, misurati come quelli del riepilogo dei Tasti."""
        larghezza, altezza = self.schermo.get_size()
        larg = int(larghezza * 0.30)
        alt = int(altezza * 0.13)
        gap = int(larghezza * 0.06)
        x0 = larghezza // 2 - (larg * 2 + gap) // 2
        return [pygame.Rect(x0 + i * (larg + gap), int(altezza * 0.66), larg, alt)
                for i in range(2)]

    def _evento_domanda_uscita(self, evento) -> bool:
        """Esc o "Si'" = esce; un altro tasto o "No" = si continua. True se si
        e' usciti (lo stack e' cambiato e gli eventi rimasti non valgono piu').

        Il tasto che risponde NON arriva alla scena, e nemmeno il suo carattere:
        `_testo_atteso` torna falso, quindi il filtro della ripetizione scarta
        il TEXTINPUT che lo segue. Se no la lettera premuta per continuare
        sarebbe una battuta, magari sbagliata.
        """
        if evento.type == pygame.KEYDOWN:
            self._testo_atteso = False
            esci = evento.key == pygame.K_ESCAPE
            self._rispondi_domanda_uscita(esci)
            return esci
        if evento.type == pygame.MOUSEMOTION:
            sotto = next((i for i, r in enumerate(self._zone_domanda_uscita())
                          if r.collidepoint(evento.pos)), -1)
            if sotto != self._sel_domanda and sotto >= 0:
                self.suoni.annuncia(("si", "no")[sotto], fallback="cambio_schermata",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True)
            self._sel_domanda = sotto
            return False
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, rect in enumerate(self._zone_domanda_uscita()):
                if rect.collidepoint(evento.pos):
                    self._rispondi_domanda_uscita(i == 0)
                    return i == 0
        return False

    def _disegna_pagina(self, titolo: str, righe) -> None:
        """Una pagina di solo testo al posto della scena: la domanda di Esc e
        l'avviso dell'audio. Titolo in alto, righe sotto, il resto vuoto."""
        from ui import widget

        larghezza, altezza = self.schermo.get_size()
        self.schermo.fill(tema.COLORE_SFONDO)
        widget.disegna_testo_centrato(
            self.schermo, titolo, self.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.22)),
        )
        widget.disegna_paragrafo(
            self.schermo, list(righe), self.font_corpo,
            tema.COLORE_PRIMARIO, larghezza // 2, int(altezza * 0.40),
        )

    # --- loop ----------------------------------------------------------------
    def gestisci_eventi(self, eventi) -> None:
        for evento in eventi:
            if evento.type == pygame.QUIT:
                self.esci()
                return
            if evento.type == pygame.VIDEORESIZE:
                # Arriva solo in modalita' finestra, e ci arriva SEMPRE almeno
                # una volta: la manda `maximize()`. Non passa alle scene, che le
                # misure se le rileggono da sole a ogni fotogramma.
                self._ridimensiona(evento.size)
                continue
            if evento.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
                # Il tasto Windows premuto per sbaglio, un altro programma davanti:
                # i tasti non arrivano piu' qui, e SDL non ferma il ciclo. Senza
                # questo il gioco correva di nascosto e ogni lettera scaduta
                # toglieva una vita (aquila: 5 -> 2 in 15 s, misurato il
                # 14 ottobre 2026). Non WINDOWRESTORED: lo manda anche il cambio
                # di modalita' a caldo, senza nessun "fuoco perso" prima.
                self._senza_fuoco = True
            elif evento.type == pygame.WINDOWFOCUSGAINED:
                self._senza_fuoco = False
            if evento.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                # Tasto o clic = azione voluta: la clip d'ingresso perde la
                # precedenza e la voce torna subito a seguire chi comanda.
                self.suoni.interrompi_protezione()
            if evento.type == pygame.KEYDOWN:
                self._testo_atteso = True
            elif evento.type == pygame.TEXTINPUT:
                if not self._testo_atteso:
                    continue  # ripetizione automatica di Windows: vedi __init__
                self._testo_atteso = False
            # F4 non fa piu' niente (D9, 21 ottobre 2026): stava sopra il 4 e il
            # 5 delle lezioni dei numeri e chiudeva il programma senza chiedere.
            if self._avviso_audio:
                if evento.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    # Il tasto che chiude l'avviso non e' una battuta: il suo
                    # carattere lo scarta il filtro qui sopra (vedi R8).
                    self._testo_atteso = False
                    self._avviso_audio = False
                continue
            if self._domanda_uscita:
                if self._evento_domanda_uscita(evento):
                    return
                continue
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                if self._esc_chiede_conferma():
                    self._apri_domanda_uscita()
                    continue
                self._esci_con_esc()
                return
            if evento.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                self._focus_indietro = False  # il mouse ha sempre la precedenza
            if self._evento_indietro(evento):
                continue
            if self._evento_tab_indietro(evento):
                continue
            if self.scena_attiva is not None:
                self.scena_attiva.gestisci_evento(evento)

    def aggiorna(self, dt: float) -> None:
        self.suoni.aggiorna()  # ripristino ducking
        if self._senza_fuoco or self._domanda_uscita or self._avviso_audio:
            # Fermo silenzioso: la scena non riceve tempo, e al ritorno riprende
            # identica -- stessa lettera, stesso tempo rimasto, stesse vite. Il
            # disegno continua, cosi' una finestra coperta a meta' resta dipinta.
            return
        if self.scena_attiva is not None:
            self.scena_attiva.aggiorna(dt)

    def disegna(self) -> None:
        from ui import widget

        if self._avviso_audio:
            self._disegna_pagina(config.TESTO_AUDIO_ASSENTE, config.RIGHE_AUDIO_ASSENTE)
            return
        if self._domanda_uscita:
            # Al posto della scena, non sopra: niente trasparenze (redline).
            self._disegna_pagina(config.TESTO_VUOI_USCIRE, config.RIGHE_VUOI_USCIRE)
            for i, rect in enumerate(self._zone_domanda_uscita()):
                widget.disegna_pulsante(self.schermo, rect, config.PULSANTI_VUOI_USCIRE[i],
                                        self.font_corpo, selezionato=(i == self._sel_domanda))
            return
        # Una cornice di focus alla volta in tutta la finestra: se la tiene
        # Indietro, la scena sotto non disegna la propria.
        widget.FOCUS_FUORI_SCENA = self._focus_indietro
        if self.scena_attiva is not None:
            self.scena_attiva.disegna(self.schermo)
        widget.FOCUS_FUORI_SCENA = False
        self._disegna_indietro()

    def esegui(self) -> None:
        while self.in_esecuzione:
            # Con un tetto: se l'app e' rimasta ferma (sospesa, bloccata) il tempo
            # perso non arriva ai giochi tutto insieme (config.DT_MASSIMO_S).
            dt = min(self.clock.tick(config.FPS) / 1000.0, config.DT_MASSIMO_S)
            self.gestisci_eventi(pygame.event.get())
            self.aggiorna(dt)
            self.disegna()
            pygame.display.flip()
        pygame.quit()


def main() -> int:
    from core import impostazioni as _impostazioni
    from core import percorsi_utente

    if not percorsi_utente.prendi_lucchetto():
        # Un'altra copia e' gia' aperta (o si sta ancora aprendo: l'exe ci mette
        # qualche secondo). Si esce in silenzio, prima di aprire la finestra:
        # resta quella, e i progressi non si rubano a vicenda.
        return 0

    finestra = os.environ.get("SENTIERO_FINESTRA")  # es. "1280x720" per sviluppo
    if finestra:
        # La variabile d'ambiente vince sull'impostazione: e' la strada di
        # sviluppo ("Avvia in finestra.bat"), e chiede una misura PRECISA che
        # l'educatrice non deve poter cambiare da dentro l'app.
        larg, _, alt = finestra.partition("x")
        app = App(schermo_intero=False, dimensione=(int(larg), int(alt)))
    else:
        # Le impostazioni si leggono qui e non dentro App perche' la scelta
        # serve PRIMA del set_mode, che e' la prima cosa che App fa. App le
        # ricarica per conto suo subito dopo: sono un JSON di poche righe.
        app = App(schermo_intero=_impostazioni.carica().schermo_intero)
    app.esegui()
    return 0


if __name__ == "__main__":
    sys.exit(main())
