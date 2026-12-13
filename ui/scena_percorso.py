"""Scena PERCORSO: hub della lezione (FASE-2 §6). Sostituisce "Scegli lezione".

Contiene: fascia titolo (nome + lezione), selettore lezione gigante con frecce,
tastiera virtuale coi tasti nuovi evidenziati, colonna dei tasti nuovi con
l'avatar del bambino, barra sblocchi a due tratti LETTERE / PAROLE E FRASI (0/50/100) legata
ai punti reali del profilo, e i quattro pulsanti (TASTI, PAROLE E FRASI, GIOCO,
ISTRUZIONI),
uguali per tutte le lezioni.

Controlli: frecce sinistra/destra o ◀▶ = cambia lezione; Tab/su/giù o mouse =
scegli pulsante; Invio/clic = apri; digita una lettera o clicca un tasto della
tastiera = salta alla lezione che la introduce. Elementi bloccati sono mostrati
(mai nascosti) con feedback visivo + sonoro se aperti.

Grafica (Fase 3): impianto a DUE COLONNE. La tastiera si prende la meta' sinistra
con i tasti finalmente QUADRATI -- prima erano larghi il triplo di quanto fossero
alti, e non somigliavano alla tastiera vera che il bambino ha davanti
(segnalazione dell'educatrice); la colonna destra tiene i tasti nuovi scritti
grandi, e sopra un ritratto -- LA GUIDA che indica la tastiera se il bambino ha
scelto proprio lei come avatar, altrimenti l'AVATAR SCELTO DAL BAMBINO (unico
posto dell'app dove si rivede, dopo "Nuovo profilo": richiesta di Riccardo, 29
agosto 2026 -- vedi `_disegna_colonna`). La barra dei punti non e' piu' una lettura
numerica: la meta' e' un rifugio, la fine e' la vetta, e ogni pulsante ha la sua
icona perche' si riconosca senza saperlo leggere. Tutti i soggetti vengono da un
unico ricalco, `assets/grafica/percorso.svg`, ricolorato per ruolo come la home e
gli avatar.

REDLINE rispettata: le illustrazioni posano sempre su un pannello chiaro
(`fondo_tessera`), il TESTO resta sempre sul fondo della palette.
"""
from __future__ import annotations

import pygame

import config
from core import lezioni as mod_lezioni
from ui import avatar, grafica, tema, widget
from ui.scena import Scena
from ui.scena_lezioni import SelettoreLezioni
from ui.widget_tastiera import TastieraVirtuale

# "PAROLE E FRASI" dal 23 ottobre 2026 (E3, l'educatrice: "spesso c'e' solo una
# parola con l'articolo"). L'id resta "frasi", ed e' anche lo slug della clip: e'
# cambiato solo il testo che la clip dice, quindi va rifatta per nome (pacchetto 9).
_ETICHETTE = {
    "tasti": "TASTI",
    "frasi": "PAROLE E FRASI",
    "gioco": "GIOCO",
    "istruzioni": "ISTRUZIONI",
}

# --- Asset -------------------------------------------------------------------
# Foglio unico con sette soggetti (griglia 4x2): la marmotta-guida, il rifugio e
# la vetta della barra, e le quattro icone dei pulsanti. I ritagli sono nello
# spazio del foglio rasterizzato a _FOGLIO (rettangoli dati da controlla_ricalco.py).
_FOGLIO = (2816, 1536)
_RITAGLI: dict[str, tuple[int, int, int, int]] = {
    "vetta": (1474, 118, 628, 620),     # fine della barra: gioco
    "tasti": (2158, 194, 588, 470),     # cartellino vuoto
    "frasi": (111, 922, 620, 474),      # quaderno aperto
    "gioco": (1471, 920, 634, 532),     # marmotta che sbuca dalla buca
    "istruzioni": (2228, 860, 451, 592),  # mano col dito indice
    # Del foglio restano fuori tre soggetti: la seconda marmotta-nella-buca in
    # (806, 925, 613, 519), quasi identica a quella tenuta; il RIFUGIO in
    # (798, 118, 634, 621) -- cadeva a meta' barra, cioe' proprio sotto la
    # tastiera, e per stargli lontana la tastiera doveva tenere il tasto piccolo;
    # e la MARMOTTA-GUIDA in (72, 84, 675, 676), sostituita prima dalla guida che
    # indica la tastiera e poi dall'avatar del bambino (vedi `_disegna_colonna`).
    #
    # I rettangoli non si accavallano, quindi niente `ripulisci`: su questo foglio
    # cancellerebbe la bandierina della vetta, che tocca il bordo del ritaglio ed
    # e' staccata dalla montagna.
}
# I codici colore del ricalco non hanno significato: qui diventano ruoli. Le
# tinte sotto l'1% sono frange di antialiasing e vanno sullo stesso ruolo della
# tinta vicina (qui il contorno), mai su un ruolo proprio.
#
# Il disegno e' uscito senza rosso, quindi il ruolo "accento" non serve: i due
# bruni della marmotta bastano anche per il tetto del rifugio, la copertina del
# quaderno e il bordo della buca, e il grigio-azzurro fa sia le pareti del
# rifugio sia la cornice del cartellino. Nessuno di questi elementi deve mai
# avere un colore diverso da quello con cui divide il ruolo, quindi va bene.
_RUOLI = {
    "#050202": "tratto",
    "#56524d": "tratto", "#4b3c31": "tratto", "#3a271c": "tratto",
    "#22130b": "tratto", "#462510": "tratto", "#251308": "tratto",
    "#a95b27": "pelo",          # pelo, tetto, copertina del quaderno, terra della buca
    "#e6b883": "pelo_chiaro",   # ventre, muso, faccia del cartellino, pelle della mano
    "#5d6b71": "legno",         # pareti del rifugio, cornice del cartellino, ombra della vetta
    "#8e969b": "pelo_grigio",   # roccia della vetta
}

class ScenaPercorso(Scena):
    def __init__(self, app, corrente: int = 1):
        super().__init__(app)
        self.selettore = SelettoreLezioni(app.lezioni, corrente)
        self.tastiera = TastieraVirtuale()
        self.selezione = 0
        self._misura = None   # (dimensione schermo, colori) per cui i disegni sono pronti
        self._disegni: dict[str, pygame.Surface] = {}

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()

    def esce(self) -> None:
        pygame.key.stop_text_input()
        self.app.profilo_attivo.ultima_lezione = self.selettore.corrente
        self.app.salva_profilo_attivo()

    # --- stato ---------------------------------------------------------------
    def _voci(self) -> list[str]:
        # Quattro pulsanti, uguali per tutte le lezioni. Il quinto, "MAIUSC: SI/NO"
        # (opzione "tutto maiuscolo"), compariva solo nelle lezioni 1-6 ed e' stato
        # tolto: e' proprio la meta' del percorso in cui il MAIUSC non e' ancora
        # stato insegnato, quindi era un interruttore senza senso per il bambino --
        # e per l'educatrice era il solo comando che cambiava la fila di pulsanti
        # da una lezione all'altra (decisione di Riccardo, 11 agosto 2026).
        return ["tasti", "frasi", "gioco", "istruzioni"]

    def _totale_voci(self) -> int:
        """Le due frecce lezione + i pulsanti veri: e' il ciclo di TAB/frecce.

        Le frecce (indici globali 0 e 1) precedono i pulsanti (2..) perche' a
        schermo stanno sopra di loro (richiesta dell'educatrice, 22 agosto 2026:
        Tab non le raggiungeva affatto).
        """
        return 2 + len(self._voci())

    def _stato(self):
        return self.app.profilo_attivo.stato_lezione(self.selettore.corrente)

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        size = self.app.schermo.get_size()
        if evento.type == pygame.MOUSEMOTION:
            for rect, gi in self._zone_bottoni(size):
                if rect.collidepoint(evento.pos) and gi != self.selezione:
                    self.selezione = gi
                    self._annuncia_selezione()
            for rect, gi, _ in self._zone_frecce(size):
                if rect.collidepoint(evento.pos) and gi != self.selezione:
                    self.selezione = gi
                    self._annuncia_selezione()
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            self._click(evento.pos, size)
            return
        if evento.type == pygame.TEXTINPUT:
            for ch in evento.text:
                self._salta(ch)
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key == pygame.K_LEFT:
            self._cambia_lezione(-1)
        elif evento.key == pygame.K_RIGHT:
            self._cambia_lezione(+1)
        elif evento.key in (pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % self._totale_voci()
            self._annuncia_selezione()
        elif evento.key == pygame.K_UP:
            self.selezione = (self.selezione - 1) % self._totale_voci()
            self._annuncia_selezione()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._attiva()

    def al_confine(self) -> bool:
        return self.selezione == self._totale_voci() - 1

    def assumi_focus(self) -> None:
        self.selezione = 0
        self._annuncia_selezione()

    def _annuncia_selezione(self) -> None:
        """Voce della selezione a fuoco; se e' bloccata lo dice ("frasi, bloccato").

        Le due frecce lezione non hanno una clip vocale dedicata: resta il solo
        suono di spostamento, come per qualunque voce senza slug specifico.
        """
        if self.selezione in (0, 1):
            self.app.suoni.annuncia(fallback="cambio_schermata",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                    cede=True)
            return
        voce = self._voci()[self.selezione - 2]
        stato = self._stato()
        bloccato = (voce == "frasi" and not stato.frasi_sbloccate) or \
                   (voce == "gioco" and not stato.gioco_sbloccato)
        # Antirimbalzo come nelle altre schermate: passando il mouse fra due
        # pulsanti vicini la stessa voce ripartiva da capo di continuo.
        if bloccato:
            self.app.suoni.annuncia(voce, "bloccato", fallback="cambio_schermata",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                    cede=True)
        else:
            self.app.suoni.annuncia(voce, fallback="cambio_schermata",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S,
                                    cede=True)

    def _click(self, pos, size) -> None:
        for rect, gi, azione in self._zone_frecce(size):
            if rect.collidepoint(pos):
                self.selezione = gi
                self._cambia_lezione(-1 if azione == "sx" else +1)
                return
        ch = self.tastiera.carattere_a(self._rect_tastiera(size), pos)
        if ch is not None:
            self._salta(ch)
            return
        for rect, gi in self._zone_bottoni(size):
            if rect.collidepoint(pos):
                self.selezione = gi
                self._attiva()
                return

    def _annuncia_lezione(self) -> None:
        # Clip unica "Lezione N" (niente pausa tra "lezione" e il numero).
        self.app.suoni.annuncia(
            f"lezione_{self.selettore.corrente}", fallback="lezione_cambiata",
        )

    def _cambia_lezione(self, delta: int) -> None:
        mosso = self.selettore.avanti() if delta > 0 else self.selettore.indietro()
        if mosso:
            self._annuncia_lezione()
            self.selezione = min(self.selezione, self._totale_voci() - 1)

    def _salta(self, carattere: str) -> None:
        if carattere.isspace():
            return
        if self.selettore.salta_a_carattere(carattere):
            self._annuncia_lezione()
            self.selezione = min(self.selezione, self._totale_voci() - 1)
        else:
            self.app.suoni.riproduci("errore")

    def _attiva(self) -> None:
        if self.selezione == 0:
            self._cambia_lezione(-1)
            return
        if self.selezione == 1:
            self._cambia_lezione(+1)
            return
        voce = self._voci()[self.selezione - 2]
        numero = self.selettore.corrente
        stato = self._stato()
        if voce == "tasti":
            from ui.scena_caratteri import ScenaCaratteri

            self.app.push(ScenaCaratteri(self.app, numero))
        elif voce == "frasi":
            if stato.frasi_sbloccate:
                from ui.scena_frasi import ScenaFrasi

                self.app.push(ScenaFrasi(self.app, numero))
            else:
                self.app.suoni.annuncia("ancora_esercizio", fallback="elemento_bloccato")
        elif voce == "gioco":
            if stato.gioco_sbloccato:
                # Non apre piu' un gioco: apre la SCELTA fra tutti e dieci
                # (richiesta dell'educatrice, 27 agosto 2026). Il ciclo che
                # decideva quale toccasse alla lezione e' in archivio/registro.py.
                from ui.scena_scelta_gioco import ScenaSceltaGioco

                self.app.push(ScenaSceltaGioco(self.app, numero))
            else:
                self.app.suoni.annuncia("ancora_esercizio", fallback="elemento_bloccato")
        elif voce == "istruzioni":
            from ui.scena_tutorial import ScenaTutorial

            self.app.push(ScenaTutorial(self.app, numero))

    # --- layout --------------------------------------------------------------
    def _rect_tastiera(self, size) -> pygame.Rect:
        return widget.riquadro(config.RIQUADRO_TASTIERA_PERCORSO, size)

    def _rect_colonna(self, size) -> pygame.Rect:
        return widget.riquadro(config.RIQUADRO_COLONNA_PERCORSO, size)

    def _rect_barra(self, size) -> pygame.Rect:
        return widget.riquadro(config.RIQUADRO_BARRA_PERCORSO, size)

    def _rect_guida(self, size) -> pygame.Rect:
        """Pannello dell'avatar: parte alta della colonna destra. Il nome viene
        dalla guida che indica la tastiera, che ci stava fino al 24 ottobre 2026.

        La larghezza e' limitata rispetto all'altezza: presa tutta la colonna il
        pannello verrebbe una feritoia larga il triplo di quanto e' alta, e il
        disegno ci nuoterebbe dentro.
        """
        colonna = self._rect_colonna(size)
        alt = int(colonna.height * config.FRAZIONE_PANNELLO_GUIDA)
        larg = min(colonna.width, int(alt * config.PROPORZIONE_PANNELLO_GUIDA))
        rect = pygame.Rect(0, 0, larg, alt)
        rect.midtop = (colonna.centerx, colonna.top)
        return rect

    def _zone_frecce(self, size):
        """Le due frecce, indici globali 0 (precedente) e 1 (successiva): sono le
        prime due voci del ciclo TAB, prima dei quattro pulsanti (stanno sopra
        di loro a schermo)."""
        larghezza, altezza = size
        y = int(altezza * 0.16)
        sx = pygame.Rect(0, 0, int(larghezza * 0.10), int(altezza * 0.12))
        sx.center = (int(larghezza * 0.34), y)
        dx = pygame.Rect(0, 0, int(larghezza * 0.10), int(altezza * 0.12))
        dx.center = (int(larghezza * 0.66), y)
        return [(sx, 0, "sx"), (dx, 1, "dx")]

    def _zone_bottoni(self, size):
        """I quattro pulsanti, indici globali 2..5 (dopo le due frecce lezione)."""
        fascia = widget.riquadro(config.RIQUADRO_BOTTONI_PERCORSO, size)
        n = len(self._voci())
        gap = int(size[0] * 0.02)
        larg = int((fascia.width - gap * (n - 1)) / n)
        return [
            (pygame.Rect(fascia.left + i * (larg + gap), fascia.top, larg, fascia.height), i + 2)
            for i in range(n)
        ]

    # --- asset ---------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        """Ritaglia e scala le illustrazioni (una volta per schermo e colori).

        `tema.chiave_illustrazione()` sta nella chiave perche' passare alla palette
        monocromatica cambia i colori del ricalco; le quattro palette a colori
        condividono la stessa chiave e quindi una sola rasterizzazione.
        """
        chiave = (size, tema.chiave_illustrazione())
        if self._misura == chiave or not _RITAGLI:
            return
        P = tema.palette_illustrazione()
        pezzi = grafica.foglio(
            "percorso.svg", _RUOLI, P, _RITAGLI, _FOGLIO,
            chiave_palette=tema.chiave_illustrazione(),
            # Il ricalco ha tolto il bianco ovunque: occhi, denti, neve, finestre
            # del rifugio e pagine del quaderno sono aree chiuse trasparenti.
            con_fori=tuple(_RITAGLI), colore_fori=P["bianco"],
        )
        # Ogni soggetto entra nel suo pannello senza deformarsi: hanno proporzioni
        # molto diverse (il rifugio e' largo, la vetta e' alta).
        inset = config.FRAZIONE_ILLUSTRAZIONE_PANNELLO
        lato_bottone = int(self._zone_bottoni(size)[0][0].height
                           * config.FRAZIONE_ICONA_BOTTONE * inset)
        lati = {"vetta": int(size[1] * config.FRAZIONE_ICONA_BARRA * inset)}
        self._disegni = {
            n: grafica.scala_per_contenere(img, lati.get(n, lato_bottone))
            for n, img in pezzi.items()
        }
        self._misura = chiave

    def _pannello(self, superficie, rect, nome=None, disegno=None) -> None:
        """Pannello chiaro + illustrazione centrata dentro `rect`.

        L'illustrazione e' `disegno` se passato, altrimenti `self._disegni[nome]`:
        la seconda forma serve ai soggetti gia' pronti in cache (vetta, icone dei
        pulsanti), la prima a chi porta un disegno preparato altrove
        (l'avatar del bambino, che vive nella cache di `ui.avatar`).

        Il pannello da' al contorno nero qualcosa su cui mordere quando i colori
        sono pieni; nella palette monocromatica pannello e contorno valgono il
        colore di sfondo, quindi spariscono da soli. Finche' il ricalco non c'e',
        resta il solo pannello: il layout e' gia' quello definitivo.
        """
        P = tema.palette_illustrazione()
        pygame.draw.rect(superficie, P["fondo_tessera"], rect, border_radius=12)
        pygame.draw.rect(superficie, P["tratto"], rect, width=4, border_radius=12)
        if disegno is None:
            disegno = self._disegni.get(nome)
        if disegno is not None:
            superficie.blit(disegno, disegno.get_rect(center=rect.center))

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        size = superficie.get_size()
        larghezza, altezza = size
        numero = self.selettore.corrente
        lez = self.app.lezioni.lezione(numero)
        self._prepara_asset(size)

        # 1. Fascia titolo.
        widget.disegna_testo_centrato(
            superficie, f"{self.app.profilo_attivo.nome}  -  Lezione {numero}",
            self.app.font_corpo, tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.06)),
        )
        # 2. Selettore lezione + frecce.
        widget.disegna_testo_centrato(
            superficie, str(numero), self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.16)),
        )
        for rect, gi, azione in self._zone_frecce(size):
            widget.disegna_freccia(superficie, rect.center, azione, int(rect.height * 0.8), tema.COLORE_PRIMARIO)
            if gi == self.selezione:
                widget.disegna_focus(superficie, rect)

        # 3. Tastiera coi tasti nuovi evidenziati (colonna sinistra). Si accendono
        # i TASTI della lezione, non i caratteri: alla 8 il MAIUSC destro apre
        # quindici maiuscole, ma i tasti nuovi da mostrare sono tre.
        nuovi = {mod_lezioni.tasto_di(v) for v in self.app.lezioni.tasti_da_mostrare(numero)}
        self.tastiera.disegna(
            superficie, self._rect_tastiera(size), self.app.font_corpo,
            evidenziati={c for c in nuovi if c},
        )
        # 4. Colonna destra: l'avatar del bambino + tasti nuovi.
        self._disegna_colonna(superficie, lez.tasti_introdotti)
        # 5. Barra sblocchi con rifugio e vetta.
        self._disegna_sblocchi(superficie)
        # 6. Pulsanti.
        self._disegna_bottoni(superficie)

    def disegno_avatar(self, size) -> pygame.Surface:
        """L'avatar del bambino, scalato per il pannello in cima alla colonna.

        Pubblico perche' il test che verifica che entri nel pannello deve partire
        dalla scena, non rifare il conto per conto suo.
        """
        lato = int(min(self._rect_guida(size).size) * config.FRAZIONE_ILLUSTRAZIONE_PANNELLO)
        return avatar.superficie_avatar(self.app.profilo_attivo.avatar, lato)

    def _disegna_colonna(self, superficie, tasti: str) -> None:
        size = superficie.get_size()
        colonna = self._rect_colonna(size)
        guida = self._rect_guida(size)
        # In cima alla colonna non compare piu' la guida ma l'avatar SCELTO dal
        # bambino (richiesta di Riccardo, 29 agosto 2026): e' l'unico punto
        # dell'app dove quella scelta si rivede, dopo la schermata "Nuovo
        # profilo". Niente posa che indica per gli animali -- non esiste, e non
        # e' il punto -- solo il ritratto gia' pronto in `ui.avatar`, scalato al
        # pannello (min lato * FRAZIONE_ILLUSTRAZIONE_PANNELLO). Il pannello si
        # chiama ancora `_rect_guida` perche' ci stava la guida che indica la
        # tastiera: la si vedeva solo col suo avatar, e quando la guida e' uscita
        # dagli avatar (24 ottobre 2026) e' finita in `archivio/guida_indica.py`.
        self._pannello(superficie, guida, disegno=self.disegno_avatar(size))

        # Sotto il pannello, sul fondo della palette (mai sopra l'illustrazione):
        # l'etichetta piccola e i tasti nuovi scritti grandi, che sono il punto
        # della lezione. Prima stavano tutti su una riga larga tutto lo schermo.
        y = guida.bottom + int(self.app.font_piccolo.get_height() * 0.8)
        widget.disegna_testo_centrato(
            superficie, "TASTI NUOVI", self.app.font_piccolo,
            tema.COLORE_PRIMARIO, (colonna.centerx, y),
        )
        righe = widget.avvolgi(tasti, self.app.font_corpo, colonna.width)
        widget.disegna_paragrafo(
            superficie, righe[:2], self.app.font_corpo, tema.COLORE_EVIDENZA,
            colonna.centerx, y + int(self.app.font_corpo.get_height() * 0.9),
        )

    def _disegna_sblocchi(self, superficie) -> None:
        size = superficie.get_size()
        larghezza, altezza = size
        punti = self._stato().punti
        # Barra in due tratti: LETTERE (0 -> 50) e FRASI (50 -> 100). Il gioco non
        # e' piu' un tratto della barra: si sblocca a barra piena (100).
        barra = self._rect_barra(size)
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, barra, width=3, border_radius=6)
        pieno = barra.copy()
        pieno.width = int(barra.width * min(punti, config.PUNTI_MAX_LEZIONE) / config.PUNTI_MAX_LEZIONE)
        if pieno.width > 0:
            pygame.draw.rect(superficie, tema.COLORE_FATTO, pieno, border_radius=6)

        # Tacca della soglia frasi + la VETTA in fondo, meta del sentiero. La
        # vetta sostituisce la lettura numerica del traguardo, che un bambino di
        # 6 anni non legge; le etichette testuali restano sotto la barra.
        tacca = barra.left + int(barra.width * config.SOGLIA_FRASI / config.PUNTI_MAX_LEZIONE)
        pygame.draw.line(superficie, tema.COLORE_PRIMARIO, (tacca, barra.top), (tacca, barra.bottom), 2)
        lato = int(altezza * config.FRAZIONE_ICONA_BARRA)
        vetta = pygame.Rect(0, 0, lato, lato)
        vetta.center = (barra.right, int(altezza * config.CENTRO_ICONA_BARRA))
        self._pannello(superficie, vetta, "vetta")

        # Etichette dei due tratti + punti, tutte sulla riga sotto la barra.
        for soglia, testo in ((0, "LETTERE"), (config.SOGLIA_FRASI, _ETICHETTE["frasi"])):
            x = barra.left + int(barra.width * soglia / config.PUNTI_MAX_LEZIONE)
            widget.disegna_testo(superficie, testo, self.app.font_piccolo,
                                 tema.COLORE_PRIMARIO, (x + 4, barra.bottom + 2))
        punteggio = f"Punti: {punti}/{config.PUNTI_MAX_LEZIONE}"
        widget.disegna_testo(
            superficie, punteggio, self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (barra.right - self.app.font_piccolo.size(punteggio)[0], barra.bottom + 2),
        )

    def _font_etichette(self, larghezza: int) -> pygame.font.Font:
        """Il corpo delle quattro etichette: `font_piccolo`, se la piu' lunga ci sta.

        "PAROLE E FRASI" a 16:9 entra (357 px su 403 a 1080p, 233 su 269 a 720p),
        ma in una finestra 4:3 no (248 su 215 a 1024x768), e un carattere piu'
        largo puo' non entrare nemmeno a 16:9. Li' le quattro scendono INSIEME
        alla misura che entra, cosi' restano uguali fra loro. La misura passa da
        `widget.font_nel_riquadro`, la cui cache ha gia' il font nella chiave.
        """
        font = self.app.font_piccolo
        piu_lunga = max(_ETICHETTE.values(), key=lambda t: font.size(t)[0])
        misurato = widget.font_nel_riquadro(
            pygame.Rect(0, 0, larghezza, font.get_height() * 2), piu_lunga)
        return misurato if misurato.get_height() < font.get_height() else font

    def _disegna_bottoni(self, superficie) -> None:
        voci = self._voci()
        stato = self._stato()
        zone = self._zone_bottoni(superficie.get_size())
        font = self._font_etichette(zone[0][0].width)
        for rect, gi in zone:
            voce = voci[gi - 2]
            bloccato = (voce == "frasi" and not stato.frasi_sbloccate) or \
                       (voce == "gioco" and not stato.gioco_sbloccato)
            # Lo stato bloccato e' reso dal grigio + voce/suono all'apertura
            # (scelta di Riccardo: niente scritta aggiuntiva).
            self._bottone(superficie, rect, _ETICHETTE[voce], voce,
                          gi == self.selezione, bloccato, font)

    def _bottone(self, superficie, rect, testo, voce, selezionato, bloccato, font) -> None:
        colore = tema.COLORE_BLOCCATO if bloccato else tema.COLORE_PRIMARIO
        pygame.draw.rect(superficie, colore, rect, width=3, border_radius=8)
        if selezionato:
            widget.disegna_focus(superficie, rect)
        lato = int(rect.height * config.FRAZIONE_ICONA_BOTTONE)
        icona = pygame.Rect(0, 0, lato, lato)
        icona.center = (rect.centerx, rect.top + int(rect.height * 0.35))
        self._pannello(superficie, icona, voce)
        widget.disegna_testo_centrato(
            superficie, testo, font, colore,
            (rect.centerx, rect.bottom - int(rect.height * 0.17)),
        )
