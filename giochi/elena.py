"""Gioco "Pulisci il bosco" (Fase 3, tema montagna) -- decimo minigioco.

Elena l'ecologista (una bambina plogger, canottiera arancione e gonnellina a
fiori) ripulisce un bosco. In uno di TRE punti fissi del sentiero compare un
RIFIUTO -- lattina, cartaccia, bottiglia di plastica o sacchetto, scelto a caso
solo per varieta' visiva -- con una lettera sopra: chi la digita lo manda nel
sacco. Dopo `config.ELENA_RIFIUTI_PER_TAPPA` rifiuti Elena si ferma per una
tappa. Il tempo che resta e' un timer invisibile come negli altri nove
(`tempo_visibile_s`): a tempo finito il rifiuto se ne va da solo e costa una
vita, esattamente come la lettera sbagliata.

Ricalca `giochi/pastore.py`: una SCENA INTERA a pieno campo (`bosco_elena.svg`)
con i soggetti posati in punti fissi. **Non si muove niente**, mai: la scena e'
ferma, Elena e' ferma, il rifiuto e' fermo. E' la forma piu' estrema della
regola comune ai dieci giochi -- il bersaglio sta fermo mentre la lettera e'
leggibile -- e qui e' anche l'unica possibile, perche' un foglio con un punto di
fuga al centro non si affianca a se stesso e quindi non si puo' far scorrere.

Fino all'8 settembre 2026 ricalcava invece `giochi/lupo.py`: mondo che scorre,
camera che insegue, un corridoio di tronchi seminato a caso lungo il percorso
(con un tronco che spariva per un fotogramma quando capitava dietro al
bersaglio) e un terreno disegnato a due fasce di colore. Riccardo l'ha bocciato
-- "la grafica e' tremenda" -- e il diario di quel giro e delle misure che hanno
portato qui sta in `note/giochi/elena.md`.

Alla tappa Elena non deve raggiungere nessun traguardo fisico: scatta appena il
ventesimo rifiuto e' raccolto, con due annunci in coda sulla STESSA chiamata
(`annuncia` accoda fino a due clip) -- "Ottimo lavoro! Fallo anche tu a casa." e
poi l'invito a continuare piu' veloce -- mostrati insieme nello stesso pannello
centrato nel campo, la stessa funzione gia' usata per la fase "pronti"
(`giochi/gioco_base.py::disegna_pronti`).

Grafica: tre fogli ricalcati. `bosco_elena.svg` (la scena intera),
`elena.svg` (quattro pose: le tre di gioco piu' una di presentazione usata solo
dalla card in `ui/scena_scelta_gioco.py`) e `rifiuti_bosco.svg` (i quattro
rifiuti).
"""
from __future__ import annotations

import math
import random

import pygame

import config
from audio.suoni import slugs_lettera
from core import profili
from giochi.gioco_base import GiocoBase, disegna_pronti
from ui import grafica, tema, widget

# Nome sotto cui il record di questo gioco sta nel profilo (vedi core/profili.py).
NOME_GIOCO = "elena"
# Titolo leggibile: pagina Record giochi, card della schermata di scelta e
# testo della sua clip vocale.
TITOLO_GIOCO = "Pulisci il bosco"
# Elena e' umana: fra i sei animali di montagna nessuno le somiglia, stesso
# caso di pastore (stambecco) e parete (cervo). L'id resta valido
# (ui.avatar.AVATAR_DISEGNI) ma non viene mai disegnato: la card usa
# `CARD_GIOCO` sotto.
AVATAR_GIOCO = "marmotta"
CARD_GIOCO = "elena"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

_POSE = ("elena_cammina", "elena_contenta", "elena_delusa")

# --- Asset: Elena --------------------------------------------------------------
# Foglio a quattro pose: le tre di gioco qui sotto, piu' "elena_presentazione"
# (sacchetto in una mano, lattina nell'altra) che serve solo alla card dedicata
# di `ui/scena_scelta_gioco.py` e non e' ritagliata qui.
_FOGLIO_ELENA = "elena.svg"
_FOGLIO_ELENA_MISURA = (2816, 1536)
_RITAGLI_ELENA = {
    "elena_cammina": (116, 148, 746, 1268),
    "elena_contenta": (884, 142, 522, 1274),
    # Larghezza ridotta da 552 a 498 (misurato con `collauda_pezzo.py`): il
    # ritaglio auto-rilevato arrivava fino a 2084, ma la posa "presentazione"
    # comincia gia' a 2030 -- 54 px di sovrapposizione in cui la mano che
    # tiene la lattina rossa entrava in questo ritaglio. Il `ripulisci`
    # (`solo_soggetto`) non basta da solo: al bordo la sagoma bleed tocca
    # quella di Elena e diventa lo stesso componente connesso.
    "elena_delusa": (1532, 150, 498, 1266),
}
# I codici del ricalco non hanno significato: qui diventano ruoli, scelti
# guardando il foglio a contatto (mai dedotti dall'esadecimale). Stivali,
# sacco e impugnatura del bastone condividono lo stesso bruno nel ricalco
# (`#7a4c27`/`#83522b`, a 11,5 di distanza: sotto la soglia dei 12, si
# fondono su un ruolo solo).
_RUOLI_ELENA = {
    "#060100": "tratto",
    "#e6a672": "elena_pelle",
    "#e4a26d": "elena_pelle",          # fusa, dist 6.7
    "#e1b18c": "elena_pelle_chiara",
    "#471610": "elena_capelli",
    # Famiglia con "elena_capelli" (dist 24,3 nel ricalco, sopra la soglia dei
    # 12: ruolo suo, valore = ancora + il delta del ricalco). Misurato con
    # `collauda_pezzo.py` -- la prima lettura ("e' tratteggio fine sparso su
    # tutta la figura") portava la coppia a 54 di distanza in palette contro
    # i 24 del ricalco: le schegge si sarebbero accese. Il colore resta
    # comunque scuro (ciocche in ombra della treccia).
    "#30110a": "elena_capelli_scuro",
    "#4b8f51": "elena_gonnellina",
    "#ef7413": "elena_canottiera",
    "#7a4c27": "elena_accessori",
    "#83522b": "elena_accessori",      # fusa, dist 11.5
    "#c91e1f": "elena_accento",
    "#a0a29e": "elena_accessori",      # scheggia minuscola (0,14%)
    "#916c51": "elena_accessori",      # scheggia minuscola (0,06%)
    "#5d6454": "elena_accessori",      # scheggia minuscola (0,05%)
}

# --- Asset: la scena del bosco -------------------------------------------------
# Foglio a PIENO SCHERMO (nessun soggetto da ritagliare): il sentiero che si
# allontana verso il punto di fuga, la fascia di terra battuta in primo piano e,
# dal 30 ottobre 2026, il prato aperto a sinistra con un abete solo; a destra
# l'abete e la quercia di sempre. Stesso impianto di `pascolo.svg` in
# `giochi/pastore.py`: una scena unica, non un fondo costruito a fasce di colore.
#
# E' il SECONDO ricalco (E25 del piano di ottobre): l'educatrice ha chiesto via gli
# alberi dietro Elena, che sui tronchi marroni si leggeva male. Riccardo ha
# ricalcato un'immagine ripulita pixel per pixel
# (`Mock Giochi/Prototipi Elena/bosco_con_abete.py`): il sentiero non e' stato
# toccato, quindi i tre punti dei rifiuti e i piedi di Elena restano veri. Le tinte
# sono quelle di prima spostate di un'unita' da Inkscape, meno una: il verde-grigio
# (`#656b46`, il muschio sulla quercia) e' stato fuso dalle scansioni nel verde
# d'ombra, a cui distava 17,8, e il suo ruolo non c'e' piu'.
#
# I ruoli li dice il FOGLIO A CONTATTO (`controlla_ricalco.py`), mai l'esadecimale.
# Le famiglie -- chioma (28,1) e corteccia (26,0) -- tengono in palette gli stessi
# valori del ricalco: una traslazione IDENTITA' conserva tutte le distanze, quindi
# non c'e' nessuna scheggia da accendere. Il pastore invece trasla i suoi verdi su
# `terra` per restare in famiglia con gli altri giochi: qui la stessa traslazione
# (-43, +42, +44) porterebbe i TRONCHI -- che nel ricalco distano 37 dal fogliame,
# quindi sono vincolati e si dovrebbero muovere con loro -- da marroni a verde acqua.
_FOGLIO_SCENA = "bosco_elena.svg"
_FOGLIO_SCENA_MISURA = (3072, 1395)
_RITAGLI_SCENA = {"scena": (0, 0, 3072, 1395)}
_RUOLI_SCENA = {
    "#98cfeb": "bosco_cielo",             # il cielo
    "#b78d5d": "bosco_terra",             # la terra battuta del sentiero
    "#947350": "bosco_terra_scura",       # le chiazze scure dentro il sentiero
    "#819445": "bosco_prato",             # l'erba (e le luci della chioma)
    "#647537": "bosco_verde_ombra",       # il verde d'ombra, muschio compreso
    "#684c31": "bosco_corteccia",         # famiglia, ANCORA: i tronchi in luce
    "#553b2c": "bosco_corteccia_scura",   # = ancora + (-19, -17, -5)
    "#4b6337": "bosco_chioma",            # famiglia, ANCORA: il fogliame e gli abeti
    "#3b4d30": "bosco_chioma_scura",      # = ancora + (-16, -22, -7)
    "#15150b": "tratto",
}

# --- Asset: i quattro rifiuti -----------------------------------------------
_FOGLIO_RIFIUTI = "rifiuti_bosco.svg"
_FOGLIO_RIFIUTI_MISURA = (2816, 1536)
_RITAGLI_RIFIUTI = {
    "lattina": (154, 327, 456, 907),
    "cartaccia": (759, 458, 731, 682),
    "bottiglia": (1652, 334, 1010, 356),
    "sacchetto": (1686, 826, 996, 534),
}
_RUOLI_RIFIUTI = {
    "#040504": "tratto",
    "#a2d2c8": "plastica",
    "#aab9c0": "plastica_chiara",
    "#71b3a8": "plastica_piega",
    "#ded1b3": "carta",
    "#ccbd9c": "carta_chiara",
    "#cb403e": "lattina_etichetta",
    "#d34e4d": "lattina_etichetta",    # fusa, variante minima della stessa etichetta
    "#b53030": "lattina_corpo",
    "#ccefe8": "lattina_metallo",
    "#94a5a8": "lattina_metallo",      # fusa, stesso metallo
    "#555148": "ombra_rifiuto",
}
_RIFIUTI = tuple(_RITAGLI_RIFIUTI)


class _Rifiuto:
    """Un rifiuto in attesa, con la sua lettera e il suo tipo (varieta' visiva).

    Non porta la propria eta', a differenza della `_Zampata` del lupo: qui i
    rifiuti vivi sono sempre uno solo, quindi il timer sta nel gioco
    (`PuliziaBosco.eta`) invece che dentro l'oggetto.

    `punto` e' l'indice in `config.ELENA_PUNTI`, non una posizione nel mondo: la
    scena e' fissa e i punti sono tre. Il tipo si semina invece su `spawn`
    (quanti rifiuti sono comparsi in tutta la partita) e NON su `punto`: coi soli
    tre punti il rifiuto del punto lontano sarebbe sempre lo stesso oggetto per
    tutta la partita.
    """
    __slots__ = ("punto", "carattere", "tipo")

    def __init__(self, punto: int, carattere: str, spawn: int):
        self.punto = punto
        self.carattere = carattere
        rng = random.Random(config.ELENA_RIFIUTO_SEME * 7919 + spawn)
        self.tipo = _RIFIUTI[rng.randrange(len(_RIFIUTI))]


class PuliziaBosco(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.rifiuto: _Rifiuto | None = None   # uno alla volta
        self.spawn = 0             # quanti rifiuti sono comparsi in tutta la partita
        self.raccolti = 0          # rifiuti raccolti verso questa tappa
        self.totale = 0            # rifiuti raccolti in tutta la partita
        self.tappe = 0             # quante tappe raggiunte
        self.vite = config.ELENA_VITE
        self.punteggio = 0
        self.fase = "pronti"       # "pronti" | "gioca" | "festa" | "finito"
        self.velocita = self._velocita_impostata()
        self.tempo_spawn = 0.0
        self.eta = 0.0             # da quanto si vede il rifiuto attivo
        self.record_battuto = False
        self.posa = "elena_cammina"
        self.reazione = 0.0        # secondi che restano alla posa non di cammino
        self._hover_vel: int | None = None
        self._misura = None
        self._scena: pygame.Surface | None = None
        self._elena: dict[str, pygame.Surface] = {}
        self._rifiuti_scalati: dict[tuple[str, int], pygame.Surface] = {}
        self._vita: pygame.Surface | None = None
        self._font_lettera: pygame.font.Font | None = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            self.app.suoni.annuncia(config.ELENA_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' -------------------------------------------------------------
    def _nome_velocita(self) -> str:
        return self.velocita

    def _velocita_impostata(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.ELENA_VELOCITA else config.ELENA_VELOCITA_DEFAULT

    def _prossima_velocita(self) -> str | None:
        i = _VELOCITA_ORDINE.index(self.velocita)
        return _VELOCITA_ORDINE[i + 1] if i + 1 < len(_VELOCITA_ORDINE) else None

    def _preset(self) -> dict:
        return config.ELENA_VELOCITA[self._nome_velocita()]

    def _punti_rifiuto(self) -> int:
        return config.ELENA_PUNTI_RIFIUTO.get(
            self._nome_velocita(), config.ELENA_PUNTI_RIFIUTO[config.ELENA_VELOCITA_DEFAULT]
        )

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.velocita and nome == self.app.impostazioni.velocita_gioco:
            return
        self.velocita = nome
        self.salva_velocita(nome)

    def _velocita_attiva(self) -> bool:
        return self.fase in ("gioca", "festa")

    # --- geometria -------------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.ELENA_FRAZIONE_CAMPO, size)

    def scena_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Dove finisce la scena del bosco dentro il campo.

        Si scala per COPRIRE (il maggiore dei due rapporti) e si centra: il
        foglio e' 2,20:1 contro i 2,17:1 del campo a 16:9, quindi il ritaglio e'
        di ~1,5% per lato. A 4:3 arriva al 13% per lato, ma il punto di fuga e il
        sentiero stanno al centro e non escono mai. Puramente geometrico: non
        dipende dagli asset gia' caricati, cosi' un test lo misura senza rifare
        il conto dentro il test.
        """
        largo, alto = _FOGLIO_SCENA_MISURA
        scala = max(campo.width / largo, campo.height / alto)
        rect = pygame.Rect(0, 0, max(1, int(largo * scala)), max(1, int(alto * scala)))
        rect.center = campo.center
        return rect

    def _punto_scena(self, scena: pygame.Rect, fx: float, fy: float) -> tuple[int, int]:
        """Un punto in frazioni di SCENA, non di campo: le coordinate del
        sentiero sono misurate sul ricalco, e il campo lo ritaglia."""
        return (scena.left + int(fx * scena.width), scena.top + int(fy * scena.height))

    def elena_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Dove va posata Elena: piedi sulla terra battuta in primo piano.

        La linea di base e' la stessa per le tre pose (hanno la stessa altezza),
        cosi' passare da "cammina" a "contenta" non la fa saltare di quota.
        """
        fx, fy = config.ELENA_PIEDI
        img = self._elena[self.posa]
        return img.get_rect(midbottom=(
            campo.left + int(fx * campo.width),
            self.scena_rect(campo).top + int(fy * self.scena_rect(campo).height)))

    def rifiuto_rect(self, campo: pygame.Rect) -> pygame.Rect | None:
        """Dove poggia il rifiuto attivo: uno dei tre punti fissi del sentiero."""
        if self.rifiuto is None:
            return None
        img = self._rifiuti_scalati[(self.rifiuto.tipo, self.rifiuto.punto)]
        fx, fy, _ = config.ELENA_PUNTI[self.rifiuto.punto]
        return img.get_rect(midbottom=self._punto_scena(self.scena_rect(campo), fx, fy))

    def elena_finale_rect(self, size) -> pygame.Rect:
        """Dove va Elena sulla schermata di fine partita, che non passa dal campo.

        E' qui che la testa tagliata si vedeva per prima: la schermata finale la
        disegna a tutta figura, e finche' la scala veniva dalla larghezza del
        campo il ritaglio la prendeva in pieno.
        """
        img = grafica.scala_ad_altezza(
            self._elena["elena_contenta"],
            max(4, int(size[1] * config.ELENA_FINALE_ALTEZZA)))
        return img.get_rect(
            midtop=(size[0] // 2, int(size[1] * config.ELENA_FINALE_CIMA)))

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _corpo_lettera(self, size) -> int:
        return tema.px_da_frazione(size[1], config.FRAZIONE_FONT_ELENA_LETTERA)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        larghezza, _ = size
        banda = widget.riquadro(config.ELENA_FRAZIONE_BARRA_VITE, size)
        piu_lunga = max(self.app.font_piccolo.size(e)[0]
                        for e in _VELOCITA_ETICHETTE.values())
        larg = piu_lunga + int(larghezza * 0.018)
        gap = int(larghezza * 0.01)
        x0 = larghezza - int(larghezza * 0.03) - (larg * 3 + gap * 2)
        return banda, x0, larg, gap

    def _barra_vite(self, size) -> pygame.Rect:
        banda, x0, _, gap = self._fascia_fondo(size)
        banda.width = min(banda.width, max(1, x0 - gap - banda.left))
        return banda

    def _zone_velocita(self, size):
        banda, x0, larg, gap = self._fascia_fondo(size)
        alt = int(size[1] * 0.055)
        y = banda.y + (banda.height - alt) // 2
        return [
            (pygame.Rect(x0 + i * (larg + gap), y, larg, alt), i)
            for i in range(len(_VELOCITA_ORDINE))
        ]

    def _indice_velocita(self, pos):
        for rect, i in self._zone_velocita(self.app.schermo.get_size()):
            if rect.collidepoint(pos):
                return i
        return None

    # --- asset -------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        soggetti = _carica_soggetti(P)
        campo = self._campo(size)
        scena = self.scena_rect(campo)
        self._scena = grafica.su_fondo(
            pygame.transform.smoothscale(soggetti["scena"], scena.size),
            P["neve"]).convert_alpha()
        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        # Sull'ALTEZZA, mai sulla larghezza (vedi il commento in `config.py`):
        # e' quello che le tiene la testa dentro il campo. Tutte e tre le pose
        # escono cosi' alte uguali, quindi cambiare posa non la fa saltare.
        alta = max(4, int(campo.height * config.ELENA_FRAZIONE_ALTEZZA))
        self._elena = {
            nome: grafica.scala_ad_altezza(soggetti[nome], alta).convert_alpha()
            for nome in _POSE
        }
        # La chiave contiene il PUNTO, non solo il nome: i tre punti scalano lo
        # stesso oggetto a tre altezze diverse, e una chiave incompleta e' il
        # difetto piu' ricorrente del progetto (la seconda chiamata riceve il
        # pezzo della prima).
        self._rifiuti_scalati = {
            (nome, i): grafica.scala_ad_altezza(
                soggetti[nome], max(4, int(campo.height * quota[2]))
            ).convert_alpha()
            for nome in _RIFIUTI
            for i, quota in enumerate(config.ELENA_PUNTI)
        }
        self._vita = grafica.scala_ad_altezza(
            soggetti["lattina"],
            max(4, int(campo.height * config.ELENA_VITA_SU_CAMPO))).convert_alpha()
        self._misura = size

    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): il carattere da battere adesso."""
        return self.rifiuto.carattere if self.rifiuto is not None else None

    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "finito":
            self.gestisci_evento_fine(evento)
            return
        if (self.fase == "pronti" and evento.type == pygame.KEYDOWN
                and evento.key == pygame.K_SPACE):
            self.fase = "gioca"
            return
        if (self.fase == "festa" and evento.type == pygame.KEYDOWN
                and evento.key == pygame.K_SPACE):
            self._prosegui()
            return
        if self.fase not in ("gioca", "festa"):
            return
        if self.gestisci_f1(evento):
            return
        if self.gestisci_evento_velocita(evento):
            return
        if evento.type == pygame.MOUSEMOTION:
            self._hover_vel = self._indice_velocita(evento.pos)
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            i = self._indice_velocita(evento.pos)
            if i is not None:
                self._imposta_velocita(_VELOCITA_ORDINE[i])
            return
        if evento.type == pygame.TEXTINPUT:
            # La barra spaziatrice arriva anche come TEXTINPUT (" "): senza
            # questo scarto verrebbe letta come una lettera sbagliata (stessa
            # nota in giochi/lupo.py e giochi/silvia.py).
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase != "gioca" or self.rifiuto is None:
            return
        # Confronto ESATTO, maiuscola compresa (regola non negoziabile, vale
        # in tutti e dieci i giochi): "A" non si prende con "a".
        if carattere != self.rifiuto.carattere:
            self._sbaglia()
            return
        self.rifiuto = None
        self.raccolti += 1
        self.totale += 1
        self.punteggio += self._punti_rifiuto()
        self._posa("elena_contenta", config.ELENA_REAZIONE_S)
        self.app.suoni.riproduci("gioco_preso")
        if self.raccolti >= config.ELENA_RIFIUTI_PER_TAPPA:
            self._raggiunge_tappa()

    def _sbaglia(self) -> None:
        """Lettera che non e' quella del rifiuto: il rifiuto resta li'."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._posa("elena_delusa", config.ELENA_DELUSIONE_S)
        if config.ELENA_VITA_SU_ERRORE:
            self._perdi_vita()

    def _scaduto(self) -> None:
        """Tempo finito: il rifiuto se ne va da solo e costa una vita.

        Qui il bersaglio NON resta -- come nel pastore, da cui viene la forma:
        sparisce, e il successivo arriva dalla strada di sempre (`tempo_spawn`
        che matura fino a `pausa_s`, poi `_genera`). La vita si perde sempre,
        anche se `ELENA_VITA_SU_ERRORE` fosse spento: quella regola parla della
        lettera sbagliata, non della scadenza.
        """
        self.app.suoni.riproduci("gioco_sbagliato")
        self._posa("elena_delusa", config.ELENA_DELUSIONE_S)
        self.rifiuto = None
        self.tempo_spawn = 0.0
        self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    def _posa(self, nome: str, durata: float) -> None:
        self.posa = nome
        self.reazione = durata

    def _raggiunge_tappa(self) -> None:
        """Tappa raggiunta: si ferma e aspetta la barra spaziatrice.

        A differenza del lupo non c'e' nessun traguardo fisico da
        raggiungere (nessuna "famiglia"): scatta appena il rifiuto numero
        `ELENA_RIFIUTI_PER_TAPPA` e' raccolto. I due annunci -- la reazione e
        l'invito a proseguire piu' veloce -- passano in coda sulla STESSA
        chiamata (`annuncia` accoda fino a due clip) e il pannello mostra
        insieme i due testi, cosi' quello che si sente e quello che si legge
        coincidono sempre.
        """
        self.fase = "festa"
        self.tappe += 1
        self.rifiuto = None
        self.punteggio += config.ELENA_BONUS_TAPPA
        self.posa = "elena_contenta"
        self.reazione = 0.0
        self.app.suoni.annuncia(config.ELENA_SLUG_TAPPA, config.ELENA_SLUG_SFIDA)

    def _prosegui(self) -> None:
        """Barra spaziatrice sulla festa: si riparte, un po' piu' veloci.

        Come nel lupo, la scala finisce alla velocita' massima ma i viaggi
        no: si continua a "veloce" finche' ci sono vite.
        """
        prossima = self._prossima_velocita()
        if prossima is not None:
            self.velocita = prossima
            self.app.suoni.annuncia(prossima, fallback="cambio_schermata")
        self.raccolti = 0
        self.tempo_spawn = 0.0
        self.fase = "gioca"
        self.posa = "elena_cammina"

    def _finisci(self) -> None:
        self.fase = "finito"
        self.rifiuto = None
        if self.app.profilo_attivo is not None:
            self.record_battuto = profili.registra_record_gioco(
                self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
            )
            self.app.salva_profilo_attivo()
        self.annuncia_fine()

    # --- aggiornamento -------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase in ("finito", "pronti", "festa"):
            # "pronti" e "festa" sono le stesse: la schermata resta FERMA
            # sotto il pannello, finche' non arriva la barra spaziatrice.
            return
        if self.reazione > 0.0:
            self.reazione = max(0.0, self.reazione - dt)
            if self.reazione == 0.0:
                self.posa = "elena_cammina"
        if self.rifiuto is not None:
            # Timer invisibile, come negli altri nove: il tempo che resta non si
            # legge da nessun conto alla rovescia, si vede solo quando finisce.
            self.tempo_spawn = 0.0
            self.eta += dt
            if self.eta >= self._preset()["tempo_visibile_s"]:
                self._scaduto()
            return
        self.tempo_spawn += dt
        if self.tempo_spawn >= self._preset()["pausa_s"]:
            self.tempo_spawn = 0.0
            self._genera()

    def _genera(self) -> None:
        if self.rifiuto is not None:
            return
        carattere = self.estrai_carattere()
        self.rifiuto = _Rifiuto(self.spawn % len(config.ELENA_PUNTI), carattere, self.spawn)
        self.eta = 0.0             # il timer parte da qui: e' l'unico posto dove
                                   # il rifiuto nasce, quindi l'unico che lo azzera
        self.spawn += 1
        slugs = slugs_lettera(carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        P = tema.PALETTE_GIOCO
        superficie.fill(P["sfondo"])
        self._prepara_asset(superficie.get_size())
        if self.fase == "finito":
            self._disegna_finito(superficie)
            return
        self._disegna_header(superficie)
        campo = self._campo(superficie.get_size())
        raggio = max(6, int(campo.height * 0.04))
        pygame.draw.rect(superficie, P["sottobosco"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        superficie.blit(self._scena, self.scena_rect(campo))
        self._disegna_rifiuto(superficie, campo)
        superficie.blit(self._elena[self.posa], self.elena_rect(campo))
        self._disegna_cartello(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.ELENA_ISTRUZIONI_PRONTI)
        elif self.fase == "festa":
            disegna_pronti(superficie, campo,
                           config.ELENA_FRASE_TAPPA + "\n\n" + config.ELENA_ISTRUZIONI_SFIDA)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        widget.disegna_testo(
            superficie, "PULISCI IL BOSCO", self.app.font_corpo, P["testo"],
            (int(larghezza * 0.24), int(altezza * 0.022)),
        )
        img = self.app.font_corpo.render(f"PUNTI {self.punteggio}", True, P["testo_accento"])
        pad = int(altezza * 0.012)
        badge = img.get_rect()
        badge.inflate_ip(pad * 4, pad * 2)
        badge.topright = (int(larghezza * 0.97), int(altezza * 0.018))
        pygame.draw.rect(superficie, P["accento"], badge, border_radius=badge.height // 2)
        pygame.draw.rect(superficie, P["bordo"], badge, width=max(3, pad // 2),
                         border_radius=badge.height // 2)
        superficie.blit(img, img.get_rect(center=badge.center))

    def _disegna_rifiuto(self, superficie, campo: pygame.Rect) -> None:
        if self.rifiuto is None:
            return
        superficie.blit(self._rifiuti_scalati[(self.rifiuto.tipo, self.rifiuto.punto)],
                        self.rifiuto_rect(campo))

    # --- il cartellino della lettera -------------------------------------------
    def _rettangolo_cartello(self, campo: pygame.Rect) -> tuple[pygame.Rect, pygame.Surface, int]:
        P = tema.PALETTE_GIOCO
        img = self._font_lettera.render(self.rifiuto.carattere, True, P["testo_accento"])
        pad = max(6, int(img.get_height() * config.ELENA_CARTELLO_MARGINE))
        cartello = img.get_rect().inflate(pad * 2, pad)
        rifiuto = self.rifiuto_rect(campo)
        cartello.centerx = rifiuto.centerx
        punta = max(4, int(campo.height * config.ELENA_CARTELLO_PUNTA))
        cartello.bottom = rifiuto.top - int(campo.height * config.ELENA_CARTELLO_SOPRA)
        bordo = self._bordo(campo)
        cartello.top = max(cartello.top, campo.top + bordo + punta)
        cartello.left = max(campo.left + bordo,
                            min(cartello.left, campo.right - bordo - cartello.width))
        return cartello, img, punta

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        if self.rifiuto is None or self._font_lettera is None:
            return
        P = tema.PALETTE_GIOCO
        cartello, img, punta = self._rettangolo_cartello(campo)
        rifiuto = self.rifiuto_rect(campo)
        pad = max(6, int(img.get_height() * config.ELENA_CARTELLO_MARGINE))
        raggio = max(6, pad)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        giu = min(rifiuto.top, cartello.bottom + punta)
        pygame.draw.polygon(superficie, P["cartello"], [
            (cartello.centerx - punta, cartello.bottom - 1),
            (cartello.centerx + punta, cartello.bottom - 1),
            (cartello.centerx, giu),
        ])
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        superficie.blit(img, img.get_rect(center=cartello.center))

    def _disegna_vite(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        size = superficie.get_size()
        barra = self._barra_vite(size)
        raggio = max(6, barra.height // 3)
        pygame.draw.rect(superficie, P["barra"], barra, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], barra, width=max(3, int(size[1] * 0.005)),
                         border_radius=raggio)
        widget.disegna_testo_centrato(
            superficie, "VITE", self.app.font_piccolo, P["testo_accento"],
            (barra.left + int(size[0] * 0.045), barra.centery))
        segno = self._vita
        passo = int(segno.get_width() * 1.35)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.ELENA_VITE):
            centro = (x0 + i * passo + segno.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(segno, segno.get_rect(center=centro))
            else:
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(segno.get_width() * 0.42),
                                   width=max(3, segno.get_width() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Pubblica perche' la collauda un test (stessa forma di lupo/silvia/orso)."""
        barra = self._barra_vite(size)
        segno = self._vita
        passo = int(segno.get_width() * 1.35)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.ELENA_VITE * passo + passo // 3)
        testo = (f"{self.vite} su {config.ELENA_VITE}   RIFIUTI "
                 f"{self.raccolti}/{config.ELENA_RIFIUTI_PER_TAPPA}")
        resto = pygame.Rect(sinistra, barra.top,
                            max(1, barra.right - int(size[0] * 0.012) - sinistra),
                            barra.height)
        font = self.app.font_piccolo
        if font.size(testo)[0] > resto.width:
            font = widget.font_nel_riquadro(resto, testo, frazione=0.86)
        return testo, font, sinistra, resto

    def _disegna_velocita(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        corrente = self._nome_velocita()
        for rect, i in self._zone_velocita(superficie.get_size()):
            nome = _VELOCITA_ORDINE[i]
            attivo = nome == corrente
            colore = P["accento"] if attivo else P["testo"]
            pygame.draw.rect(superficie, colore, rect, width=3, border_radius=6)
            if i == self._hover_vel or i == self._focus_vel:
                widget.disegna_focus(superficie, rect, raggio=8, colore=P["accento"])
            etichetta = _VELOCITA_ETICHETTE[nome]
            widget.disegna_testo_centrato(superficie, etichetta, self.app.font_piccolo,
                                          colore, rect.center)

    def _disegna_finito(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        record = self.punteggio
        if self.app.profilo_attivo is not None:
            record = self.app.profilo_attivo.record_massimo(NOME_GIOCO)
        rect = self.elena_finale_rect((larghezza, altezza))
        superficie.blit(
            grafica.scala_ad_altezza(self._elena["elena_contenta"], rect.height), rect)
        widget.disegna_testo_centrato(
            superficie, self.titolo_fine(), self.app.font_titolo, P["accento"],
            (larghezza // 2, int(altezza * config.ELENA_FINALE_TITOLO)))
        widget.disegna_testo_centrato(superficie, f"Rifiuti raccolti: {self.totale}",
                                      self.app.font_corpo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.58)))
        widget.disegna_testo_centrato(superficie, f"Punteggio: {self.punteggio}",
                                      self.app.font_corpo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.66)))
        riga_record = "Nuovo record!" if self.record_battuto else f"Record: {record}"
        widget.disegna_testo_centrato(superficie, riga_record, self.app.font_corpo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.74)))
        widget.disegna_testo_centrato(superficie, "Premi un tasto per tornare",
                                      self.app.font_piccolo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.85)))


# --- Soggetti dal ricalco -----------------------------------------------------
def _carica_soggetti(palette: dict) -> dict[str, pygame.Surface]:
    """Pose di Elena, tronchi e rifiuti, dai tre fogli ricalcati.

    Le aree chiuse lasciate trasparenti dal ricalco di Elena (occhi, bocca:
    16 in tutto sulle quattro pose) vanno riempite di bianco -- stesso ruolo
    condiviso `neve` usato per occhi/denti in tutti gli altri giochi, anche
    se qui non c'e' neve in scena. Il sacchetto dei rifiuti ne porta due
    proprie (le pieghe aperte), riempite del suo stesso bruno di piega.
    """
    elena = grafica.foglio(
        _FOGLIO_ELENA, _RUOLI_ELENA, palette, _RITAGLI_ELENA, _FOGLIO_ELENA_MISURA,
        chiave_palette="elena",
        # `ripulisci`: i quattro ritagli del foglio si sfiorano (delusa e
        # presentazione condividono 54 px in x), e un pezzetto della posa
        # accanto entra nel ritaglio -- misurato con `collauda_pezzo.py`,
        # vedi il commento su "#30110a" qui sopra.
        ripulisci=_POSE, con_fori=_POSE, colore_fori=palette["neve"],
    )
    # Niente `con_fori` e niente `chiudi_fori`: e' una scena a PIENO FOGLIO, non
    # un soggetto ritagliato, e non ha nessuno sfondo da tenere trasparente. Il
    # controllo del ricalco conferma "Aree trasparenti: nessuna". La chiave di
    # cache e' sua e distinta dalle altre tre del gioco.
    scena = grafica.foglio(
        _FOGLIO_SCENA, _RUOLI_SCENA, palette, _RITAGLI_SCENA, _FOGLIO_SCENA_MISURA,
        chiave_palette="elena-scena",
    )
    rifiuti = grafica.foglio(
        _FOGLIO_RIFIUTI, _RUOLI_RIFIUTI, palette, _RITAGLI_RIFIUTI, _FOGLIO_RIFIUTI_MISURA,
        chiave_palette="elena-rifiuti", con_fori=("sacchetto",),
        colore_fori=palette["plastica_piega"],
    )
    pezzi: dict[str, pygame.Surface] = {}
    pezzi.update(scena)
    pezzi.update(elena)
    pezzi.update(rifiuti)
    return pezzi
