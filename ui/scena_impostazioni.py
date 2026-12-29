"""Scena IMPOSTAZIONI (educatrice): l'hub delle preferenze (Fase 3).

Fino alla Fase 2 il pulsante "Impostazioni" della home apriva direttamente
l'elenco delle palette. Ora apre questa schermata, che e' un hub a TESSERE
QUADRATE: oggi SEI (Colori, Carattere, Tastiera, Sonoro, Schermo, Giochi), piu'
"Icona sul desktop" nella sola versione dello Store (core/collegamento.py), e da
quando sono piu' di `PaginaMixin.PER_PAGINA` si sfogliano a pagine, tre per
volta, con le frecce ai lati -- lo stesso impianto di "Profili salvati", tenuto
in comune in `ui/paginazione.py`. Aggiungerne una costa una riga in `_VOCI`,
piu' la scena figlia che apre e la sua clip vocale.

Ogni tessera porta un CAMPIONCINO di cosa c'e' dentro: per Colori la ruota dei
colori ricalcata (`assets/grafica/colori.svg`), per Tastiera una tastiera
ricalcata (`assets/grafica/tastiera.svg`), per Schermo un monitor ricalcato
(`assets/grafica/schermo.svg`), per Giochi la montagna con la bandiera che
chiude il sentiero di "Scegli il gioco", per l'icona la marmotta che si vedra'
sul desktop, per Carattere una "Aa" nel font in uso,
per Sonoro una croma disegnata con le primitive di pygame. Cosi' l'educatrice
riconosce la tessera senza doverci entrare -- che e' esattamente il motivo per
cui le tessere della home sono illustrate.

I campioncini sono fatti in tre modi diversi ed e' voluto: ruota, tastiera,
monitor e croma sono DISEGNI, quindi posano su un pannello chiaro e i loro
colori passano da `tema.palette_illustrazione()`; la "Aa" e' TESTO, quindi sta
sul fondo della palette col colore primario -- la regola del progetto vieta il
testo sopra un pannello illustrato, e su un pannello chiaro in monocromatica
sparirebbe.

La misura della tessera la decide `PaginaMixin._colonne()`, cioe' il TOTALE
delle tessere fino a un massimo di tre, non quante ne stanno su questa pagina:
e' quello che la tiene identica da una pagina all'altra invece di farla
respirare mentre si sfoglia. Non e' `len(_VOCI)`: con cinque voci la tessera
sarebbe grande i due quinti del dovuto.

Il testo non finisce mai sopra il campioncino: l'etichetta sta sotto.

La riga di aiuto in fondo la porta SOLO questa schermata: le figlie (oggi
cinque) l'avevano uguale e ripeterla a ogni schermata era ridondante (richiesta
dell'educatrice, 25 agosto 2026). Qui compare una volta sola, dove ci si arriva
per primi.
"""
from __future__ import annotations

import pygame

import config
from core import collegamento
from ui import avatar, grafica, tema, widget
from ui.menu import MenuMouseMixin
from ui.paginazione import PaginaMixin
from ui.scena import Scena

# --- Asset -------------------------------------------------------------------
# Ruota a CINQUE spicchi piu' l'anello esterno. Il quinto spicchio nel ricalco e'
# un BUCO -- il bianco che il "Rimuovi sfondo" di Inkscape ha portato via, come
# occhi e denti negli altri fogli -- e lo richiude `chiudi_fori`.
_FOGLIO_COLORI = (1352, 738)
# Il soggetto sta in mezzo a un foglio molto piu' largo: il ritaglio e'
# l'inchiostro misurato (get_bounding_rect) piu' due pixel di margine.
_RITAGLI_COLORI = {"ruota": (423, 138, 507, 522)}
_RUOLI_COLORI = {
    "#020203": "tratto",    # anello esterno E spicchio nero
    "#f7c702": "giallo",
    "#204195": "blu",
    "#c2090c": "accento",   # rosso
    # 0,19 % del disegno: e' il velo del path sottostante, lo stesso spicchio
    # rosso visto da sotto. Va sul ruolo della tinta vicina, mai su uno proprio.
    "#b20f0f": "accento",
}

# Tastiera in prospettiva, cinque tinte tutte grigie. Il ritaglio e' l'inchiostro
# MISURATO: il soggetto riempie quasi tutto il foglio, ma non del tutto.
#
# A differenza della ruota qui NON serve `chiudi_fori`, ed e' misurato e non
# dedotto: applicarla aggiunge zero pixel, perche' il disegno e' pieno e le uniche
# zone trasparenti dentro il rettangolo sono gli angoli lasciati liberi dalla
# tastiera messa di sbieco -- che toccano il bordo del ritaglio e sono sfondo,
# non fori.
_FOGLIO_TASTIERA = (1380, 752)
_RITAGLI_TASTIERA = {"tastiera": (52, 88, 1328, 651)}
_RUOLI_TASTIERA = {
    "#06080a": "tratto",                  # il contorno nero di tutto
    "#868c92": "tastiera_corpo",          # il piano su cui i tasti sono infilati
    "#545b60": "tastiera_tasto",          # la faccia dei tasti
    "#2f3538": "tastiera_tasto_scuro",    # i tasti scuri (modificatori, funzione)
    # 0,75 % del disegno, sparso in oltre cinquecento frammenti: e' il velo di
    # texture sulle facce dei tasti. Va sul ruolo della tinta vicina (dista otto
    # punti da #868c92) e quindi sparisce, che e' l'esito voluto -- una texture
    # puntinata ricolorata e' il difetto che aveva gia' fatto rifiutare un foglio
    # delle orme del lupo.
    "#7e858a": "tastiera_corpo",
}

# Monitor di tre quarti, ricalco di Riccardo (11 settembre 2026). Sei tinte, e
# `controlla_ricalco.py` le ha trovate TUTTE ISOLATE -- nessuna famiglia -- quindi
# qui il difetto delle schegge accese dalla palette non si applica: e' misurato,
# non dedotto.
#
# Come la tastiera, e per la stessa ragione misurata, NON vuole `chiudi_fori`:
# nel foglio c'e' una sola area trasparente e tocca il bordo da tutti e quattro i
# lati, cioe' e' lo sfondo del soggetto ritagliato e non un buco da riempire.
#
# Il foglio si rasterizza a meta' della misura da cui viene il ritaglio
# (2816x1536 -> 1408x768): il campioncino a schermo e' alto un terzo di tessera, e
# la meta' basta ampiamente. I quattro numeri del ritaglio sono quelli misurati,
# dimezzati esatti.
_FOGLIO_SCHERMO = (1408, 768)
_RITAGLI_SCHERMO = {"schermo": (374, 102, 660, 612)}
_RUOLI_SCHERMO = {
    "#e3edec": "bianco",                  # la faccia accesa dello schermo
    "#697377": "schermo_scocca",          # cornice, collo e piede
    "#040506": "tratto",                  # il contorno di tutto
    "#9d9990": "schermo_ombra",           # l'ellisse d'ombra a terra
    "#444f53": "schermo_scocca_scura",    # il bordo scuro sotto la cornice
    "#adb7b9": "schermo_scocca_chiara",   # la lumeggiatura lungo il bordo alto
}

# (id, etichetta a schermo, slug della clip vocale). Lo slug "colori" non ha
# niente a che vedere con la palette di id "colori", che e' "Rosso su nero".
_VOCI = (
    ("colori", "Colori", "colori"),
    ("carattere", "Carattere", "carattere"),
    ("tastiera", "Tastiera", "tastiera"),
    ("sonoro", "Sonoro", "sonoro"),
    ("schermo", "Schermo", "schermo"),
    ("giochi", "Giochi", "giochi"),
)
# In fondo alle altre, e solo dove si puo' fare davvero (core/collegamento.py).
_VOCE_ICONA = ("icona", "Icona sul desktop", "icona_sul_desktop")


class ScenaImpostazioni(PaginaMixin, MenuMouseMixin, Scena):
    # La banda piena resta quella di config: il mixin la stringe da se' quando le
    # pagine sono piu' d'una, per far posto alle frecce.
    BANDA_PIENA = config.FRAZIONE_LARGHEZZA_TESSERE_IMPOSTAZIONI

    def __init__(self, app):
        super().__init__(app)
        self.selezione = 0
        self.pagina = 0
        self.voci: list[tuple[str, object]] = []
        self._tessere = _VOCI + ((_VOCE_ICONA,) if collegamento.disponibile() else ())
        self._costruisci_voci()
        # Un memo per campione illustrato: chiave (lato, colori) -> superficie.
        self._disegni: dict[str, tuple[tuple, pygame.Surface]] = {}

    def _totale(self) -> int:
        return len(self._tessere)

    def _costruisci_voci(self) -> None:
        self.voci = self._con_frecce([("voce", v) for v in self._fetta(list(self._tessere))])
        if self.selezione >= len(self.voci):
            self.selezione = max(0, len(self.voci) - 1)

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.gestisci_mouse(evento):
            return
        if evento.type != pygame.KEYDOWN:
            return
        n = len(self.voci)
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
        # Le due frecce dicono la stessa parola dei pulsanti che fanno la stessa
        # cosa altrove: "indietro" e' la clip del pulsante globale.
        return dato[2] if tipo == "voce" else {"sx": "indietro", "dx": "avanti"}[tipo]

    def _attiva(self) -> None:
        genere, dato = self.voci[self.selezione]
        if genere in ("sx", "dx"):
            self._gira(+1 if genere == "dx" else -1)
            return
        tipo = dato[0]
        if tipo == "colori":
            from ui.scena_colori import ScenaColori

            self.app.push(ScenaColori(self.app))
        elif tipo == "carattere":
            from ui.scena_font import ScenaFont

            self.app.push(ScenaFont(self.app))
        elif tipo == "tastiera":
            from ui.scena_tastiere import ScenaTastiere

            self.app.push(ScenaTastiere(self.app))
        elif tipo == "sonoro":
            from ui.scena_sonoro import ScenaSonoro

            self.app.push(ScenaSonoro(self.app))
        elif tipo == "schermo":
            from ui.scena_schermo import ScenaSchermo

            self.app.push(ScenaSchermo(self.app))
        elif tipo == "giochi":
            from ui.scena_giochi import ScenaGiochi

            self.app.push(ScenaGiochi(self.app))
        elif tipo == "icona":
            from ui.scena_icona import ScenaIcona

            self.app.push(ScenaIcona(self.app))

    # --- layout condiviso (disegno + mouse) ----------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        # La cella la decide il TOTALE delle tessere (fino a tre), non quante ne
        # stanno su questa pagina: e' quello che tiene la tessera della stessa
        # misura da una pagina all'altra.
        cella_w = int(larghezza * self._banda() / self._colonne())
        tetto = int(altezza * config.FRAZIONE_ALTEZZA_TESSERA_IMPOSTAZIONI)
        lato = int(min(cella_w, tetto) * config.FRAZIONE_LATO_TESSERA_IMPOSTAZIONI)
        area_top = int(altezza * config.AREA_TOP_TESSERE_IMPOSTAZIONI)
        tessere = [i for i, (t, _) in enumerate(self.voci) if t == "voce"]
        x0 = (larghezza - cella_w * len(tessere)) // 2
        zone = []
        for posto, i in enumerate(tessere):
            rect = pygame.Rect(0, 0, lato, lato)
            rect.center = (x0 + posto * cella_w + cella_w // 2, area_top + lato // 2)
            zone.append((rect, i))
        zone += self._zone_frecce(size, area_top + lato // 2)
        return zone

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        widget.disegna_testo_centrato(
            superficie, "Impostazioni", self.app.font_titolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_TITOLO_IMPOSTAZIONI)),
        )
        for rect, i in self._zone((larghezza, altezza)):
            tipo, dato = self.voci[i]
            if tipo == "voce":
                self._disegna_tessera(superficie, rect, dato, i == self.selezione)
            else:
                self._disegna_freccia(superficie, rect, tipo, i == self.selezione)
        widget.disegna_testo_centrato(
            superficie, "Frecce o mouse per scegliere   -   Invio per aprire   -   Esc per uscire",
            self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * 0.94)),
        )

    def _disegna_tessera(self, superficie, rect, voce, selezionato) -> None:
        tipo, nome, _ = voce
        # Rettangolo, non quadrato: la ruota e la "Aa" sono 1:1 e la limita
        # l'altezza (quindi restano della misura di sempre), la tastiera e' larga
        # il doppio della propria altezza e si prende la larghezza in piu'.
        righe, font = self.etichetta(rect, nome)
        una = len(righe) == 1
        campione = pygame.Rect(
            0, 0,
            int(rect.width * config.FRAZIONE_CAMPIONE_LARGO_IMPOSTAZIONI),
            int(rect.height * (config.FRAZIONE_CAMPIONE_IMPOSTAZIONI if una else
                               config.FRAZIONE_CAMPIONE_DUE_RIGHE_IMPOSTAZIONI)),
        )
        campione.center = (
            rect.centerx,
            rect.top + int(rect.height * (config.CENTRO_CAMPIONE_IMPOSTAZIONI if una else
                                          config.CENTRO_CAMPIONE_DUE_RIGHE_IMPOSTAZIONI)),
        )
        if tipo == "carattere":
            self._campione_carattere(superficie, campione)
        elif tipo == "sonoro":
            self._campione_sonoro(superficie, campione)
        else:
            self._campione_illustrato(superficie, campione, tipo)

        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=12)
        if selezionato:
            widget.disegna_focus(superficie, rect, raggio=14)
        centro = config.CENTRO_Y_ETICHETTA_IMPOSTAZIONI if una else \
            config.CENTRO_ETICHETTA_DUE_RIGHE_IMPOSTAZIONI
        passo = int(font.get_height() * tema.INTERLINEA)
        widget.disegna_paragrafo(
            superficie, righe, font, tema.COLORE_PRIMARIO, rect.centerx,
            rect.bottom - int(rect.height * centro) - passo * (len(righe) - 1) // 2,
        )

    def etichetta(self, rect: pygame.Rect, nome: str) -> tuple[list[str], pygame.font.Font]:
        """Le righe del nome e il loro corpo: quello di scena se il nome ci sta, piu'
        piccolo se no ("Icona sul desktop"), su due righe se su una scenderebbe
        sotto il corpo piccolo dell'app."""
        larghezza = int(rect.width * config.FRAZIONE_LARGHEZZA_ETICHETTA_TESSERA)
        corpo = self.app.font_corpo
        if corpo.size(nome)[0] <= larghezza:
            return [nome], corpo
        fascia = pygame.Rect(0, 0, larghezza, corpo.get_height())
        font = widget.font_nel_riquadro(fascia, nome, frazione=1.0)
        if font.get_height() >= self.app.font_piccolo.get_height():
            return [nome], font
        fascia.height = int(rect.height * config.ALTEZZA_ETICHETTA_DUE_RIGHE_IMPOSTAZIONI)
        font = widget.font_nel_riquadro_avvolto(fascia, nome, frazione=1.0)
        return widget.avvolgi(nome, font, larghezza), font

    def _prepara_disegno(self, tipo: str, larghezza: int, altezza: int) -> pygame.Surface:
        """Ritaglia e scala un campione illustrato (una volta per misura e colori).

        `tema.chiave_illustrazione()` sta nella chiave perche' la monocromatica
        cambia i colori del ricalco; le quattro palette a colori condividono la
        stessa chiave e quindi una sola rasterizzazione.

        La ruota vuole `chiudi_fori` (il suo quinto spicchio e' un buco lasciato
        dal "Rimuovi sfondo" di Inkscape), la tastiera e il monitor no: e'
        misurato, non dedotto -- su quei due fogli la chiusura aggiunge zero
        pixel, perche' l'unica zona trasparente tocca il bordo ed e' sfondo.
        """
        chiave = (larghezza, altezza, tema.chiave_illustrazione())
        memo = self._disegni.get(tipo)
        if memo is not None and memo[0] == chiave:
            return memo[1]

        P = tema.palette_illustrazione()
        if tipo == "colori":
            pezzo = grafica.foglio(
                "colori.svg", _RUOLI_COLORI, P, _RITAGLI_COLORI, _FOGLIO_COLORI,
                chiave_palette=tema.chiave_illustrazione(),
                con_fori=("ruota",), colore_fori=P["bianco"],
            )["ruota"]
        elif tipo == "giochi":
            # La vetta di "Scegli il gioco", gia' ritagliata sull'inchiostro: e'
            # il posto a cui arriva il sentiero dei giochi (24 ottobre 2026).
            from ui.scena_scelta_gioco import scenografia

            pezzo = scenografia("vetta")
        elif tipo == "icona":
            # La marmotta dell'icona vera, dagli avatar: cosi' segue le palette.
            return avatar.superficie_avatar("marmotta", min(larghezza, altezza))
        elif tipo == "schermo":
            pezzo = grafica.foglio(
                "schermo.svg", _RUOLI_SCHERMO, P, _RITAGLI_SCHERMO,
                _FOGLIO_SCHERMO, chiave_palette=tema.chiave_illustrazione(),
            )["schermo"]
        else:
            pezzo = grafica.foglio(
                "tastiera.svg", _RUOLI_TASTIERA, P, _RITAGLI_TASTIERA,
                _FOGLIO_TASTIERA, chiave_palette=tema.chiave_illustrazione(),
            )["tastiera"]
        # `convert_alpha`: tastiera e schermo non passano da `con_fori`, e senza
        # restano nel formato del rasterizzatore SVG (vedi
        # tests/test_formato_superfici.py).
        pronto = grafica.scala_nel_riquadro(pezzo, larghezza, altezza).convert_alpha()
        self._disegni[tipo] = (chiave, pronto)
        return pronto

    def _campione_illustrato(self, superficie, rect, tipo: str) -> None:
        """Un ricalco su un pannello chiaro (la ruota dei colori, la tastiera).

        Il pannello e' quello delle tessere della home, e serve allo stesso
        scopo: da' al contorno nero qualcosa su cui mordere. Nelle palette
        monocromatiche pannello e contorno valgono tutti e due il colore di
        sfondo, quindi spariscono da soli e resta il disegno sul primario --
        nessun ramo condizionale da tenere in piedi.

        Il disegno si CENTRA e non si stira: la ruota e' quadrata, la tastiera e'
        larga il doppio della propria altezza, e `scala_per_contenere` le fa
        entrare tutte e due nello stesso quadrato senza deformarle.

        Il pannello poi ADERISCE al disegno invece di restare quadrato per tutti.
        Sulla ruota non cambia niente; sulla tastiera toglie le due fasce vuote
        che restavano sopra e sotto, e che facevano sembrare la tessera meno
        piena delle altre due pur avendo il disegno della stessa misura.
        """
        P = tema.palette_illustrazione()
        disegno = self._prepara_disegno(
            tipo, int(rect.width * 0.98), int(rect.height * 0.86))
        pannello = disegno.get_rect().inflate(
            int(rect.width * config.MARGINE_PANNELLO_IMPOSTAZIONI),
            int(rect.height * config.MARGINE_PANNELLO_IMPOSTAZIONI),
        )
        pannello.center = rect.center
        pygame.draw.rect(superficie, P["fondo_tessera"], pannello, border_radius=8)
        pygame.draw.rect(superficie, P["tratto"], pannello, width=4, border_radius=8)
        superficie.blit(disegno, disegno.get_rect(center=rect.center))

    def _campione_sonoro(self, superficie, rect) -> None:
        """Una croma disegnata con le primitive di pygame: niente asset.

        E' il terzo modo di fare un campione, e sta con i DISEGNI e non col testo:
        pannello chiaro sotto, contorno, e la nota su una campitura di
        `palette_illustrazione()`. Quindi in monocromatica il pannello e il
        contorno spariscono da soli (valgono tutti e due il colore di sfondo) e
        resta la nota sul primario, come per la ruota e la tastiera -- nessun ramo
        condizionale da tenere in piedi.

        Il colore e' una CAMPITURA (`blu`) e non `tratto`: il tratto in
        monocromatica vale il colore di sfondo, e una nota disegnata li' sopra
        sarebbe invisibile proprio nella palette di chi vede peggio. Contorno nero
        non ce n'e': lo stacco dal pannello lo fa gia' il blu pieno, e ricalcarlo
        a mano su tre forme separate darebbe una nota sbavata.

        Un solo asset non serviva: la nota e' tre forme geometriche, e un SVG
        avrebbe portato con se' ritagli, ruoli e una rasterizzazione da mettere in
        cache per due centimetri di disegno.
        """
        P = tema.palette_illustrazione()
        quadrato = pygame.Rect(0, 0, rect.height, rect.height)
        quadrato.center = rect.center
        pygame.draw.rect(superficie, P["fondo_tessera"], quadrato, border_radius=8)
        pygame.draw.rect(superficie, P["tratto"], quadrato, width=4, border_radius=8)

        lato = quadrato.height
        colore = P["blu"]
        testa = pygame.Rect(0, 0, int(lato * 0.40), int(lato * 0.28))
        testa.bottomleft = (quadrato.left + int(lato * 0.20),
                            quadrato.bottom - int(lato * 0.18))
        pygame.draw.ellipse(superficie, colore, testa)
        gambo_w = max(3, int(lato * 0.07))
        alto = quadrato.top + int(lato * 0.16)
        gambo = pygame.Rect(testa.right - gambo_w, alto, gambo_w, testa.centery - alto)
        pygame.draw.rect(superficie, colore, gambo)
        # La bandierina: un quadrilatero pieno appeso al gambo, non una curva --
        # a questa taglia (un quinto di tessera) la differenza non si vede.
        pygame.draw.polygon(superficie, colore, [
            (gambo.right, gambo.top),
            (gambo.right + int(lato * 0.20), gambo.top + int(lato * 0.16)),
            (gambo.right + int(lato * 0.16), gambo.top + int(lato * 0.34)),
            (gambo.right, gambo.top + int(lato * 0.20)),
        ])

    def _campione_carattere(self, superficie, rect) -> None:
        """Una "Aa" nel font in uso: maiuscola e minuscola insieme, che sono le
        due forme su cui i font si distinguono a colpo d'occhio.

        Il corpo lo MISURA font_nel_riquadro invece di stimarlo da una frazione:
        i due font hanno riga e larghezze diverse, e una stima buona per uno
        sborderebbe con l'altro.
        """
        quadrato = pygame.Rect(0, 0, rect.height, rect.height)
        quadrato.center = rect.center
        rect = quadrato
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=4, border_radius=8)
        interno = rect.inflate(-int(rect.width * 0.22), -int(rect.height * 0.22))
        widget.disegna_testo_centrato(
            superficie, "Aa", widget.font_nel_riquadro(interno, "Aa"),
            tema.COLORE_PRIMARIO, rect.center,
        )
