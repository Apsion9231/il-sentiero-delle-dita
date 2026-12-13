"""Scena SCEGLI IL GIOCO: il sentiero dal rifugio alla vetta (Fase 3).

Il pulsante GIOCO del Percorso apriva un gioco solo, quello che un ciclo lungo
cinque assegnava alla lezione. L'educatrice ha chiesto di cambiare impianto (27
agosto 2026): **molti bambini si fissano su un gioco, o ne leggono uno meglio
degli altri per ragioni di vista**, e il ciclo glielo impediva. Ora GIOCO apre
questa schermata, dove ci sono tutti e dieci i posti e si sceglie.

Il ciclo e' finito in `archivio/registro.py`. Il gioco continua ad **adattarsi
alla lezione** senza che qui ci sia niente da fare: riceve `numero_lezione` e
ricava il pool da `Lezioni.caratteri_fino_a`, che e' cumulativa -- marmotte
scelto alla lezione 4 gioca con le lettere delle lezioni 1-4.

**Quattro pagine da TRE POSTI**, sfogliabili con una freccia grande:

    1) rifugio · gioco 1 · gioco 2          avanti
    2) giochi 3 · 4 · 5                     indietro, avanti
    3) giochi 6 · 7 · 8                     indietro, avanti
    4) giochi 9 · 10 · vetta                indietro

Questo con tutti e dieci accesi. **L'educatrice puo' spegnerne qualcuno**
(Impostazioni -> Giochi, 24 ottobre 2026): i giochi spenti spariscono e il
sentiero si ricompatta, senza buchi -- vedi `impagina`.

Tre per pagina non e' un numero a caso: con tre card piu' le due frecce si resta
a CINQUE elementi a schermata, cioe' dentro la redline, senza le deroghe che sono
servite alla pagina Record giochi. Ed e' anche quello che rende le card grandi --
440 px di lato a 1080p, le piu' grandi dell'app dopo le tessere della home, che
per un bambino ipovedente e' tutto il punto.

**Dentro la card va solo l'immagine** (decisione di Riccardo): l'animale
protagonista, disegnato da `ui/avatar.py` -- lo stesso foglio e la stessa
funzione delle tessere dei profili, quindi nessun ramo da tenere in piedi per la
palette monocromatica. Il **titolo intero sta SOTTO**, col corpo piu' grande che
ci sta, anche su due righe.

Rifugio e vetta sono **scenografia, non comandi**: niente cornice, niente
pannello chiaro, e stanno direttamente sul fondo, piu' grandi delle card
(richiesta di Riccardo, 27 agosto 2026). La cornice dice "questo si preme" e il
pannello dice "questa e' una tessera": loro non sono ne' l'una ne' l'altra cosa,
sono il posto da cui il sentiero parte e quello a cui arriva. Non prendono il
focus e non si cliccano. Crescono verso il MARGINE ESTERNO, che sulle loro due
pagine e' libero -- la prima non ha la freccia indietro e l'ultima non ha quella
avanti -- cosi' non si mangiano il varco delle orme.

Le **orme** fra un posto e il successivo non stanno in fila: descrivono una
mezza luna che scavalca il varco una volta per sopra e una volta per sotto.

Un gioco che non esiste ancora sarebbe un **quadrato vuoto**: nessun disegno,
nessuna scritta, nessun focus. Oggi i dieci posti sono tutti pieni; il giorno
che un gioco nasce basta aggiungerlo a `giochi/elenco.py::_GIOCHI`.
"""
from __future__ import annotations

import math

import pygame

import config
from giochi import elenco
from ui import avatar, grafica, tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena

_TITOLO = "Scegli il gioco"

# --- Asset: il rifugio e la vetta --------------------------------------------
# Due fogli PROPRI, portati da Riccardo il 27 agosto 2026 al posto delle due
# iconcine ritagliate da `percorso.svg` che c'erano al primo giro: quelle sono
# tarate per stare dentro un pannello grande quanto un pulsante, qui i due
# soggetti aprono e chiudono il sentiero e devono avere presenza.
#
# Un soggetto per foglio, quindi il ritaglio e' il foglio intero e non c'e'
# niente da tarare al pixel. Tutti e due 1024x1038.
_MISURA_SCENOGRAFIA = (1024, 1038)
_FOGLI_SCENOGRAFIA = {"rifugio": "rifugio_sentiero.svg",
                      "vetta": "montagna_bandiera.svg"}

# I codici colore del ricalco non hanno significato: qui diventano ruoli. Tutte
# e nove le campiture dichiarate dal file hanno il loro (c'e' un test).
#
# I due legni scuri sono ruoli nuovi: "pelo" fa le pareti e "pelo_chiaro" le assi
# del ballatoio, ma travi e porta stanno una dentro l'altra e sullo stesso ruolo
# la porta sparirebbe nel proprio stipite. Il vetro delle finestre va su "bianco"
# come ogni vetro del progetto.
_RUOLI_RIFUGIO = {
    "#110705": "tratto",
    "#966e4c": "pelo",          # pareti e tavolato
    "#6e4c31": "bruno",         # travi del tetto e cornici
    "#553a26": "bruno_scuro",   # porta
    "#cca272": "pelo_chiaro",   # assi del ballatoio
    "#8e8172": "pelo_grigio",   # pietra dello zoccolo
    "#59524c": "legno",         # falda del tetto e muro sotto il portico
    "#b3dce7": "bianco",        # vetri
    "#405e98": "blu",           # lo zaino appoggiato alla porta
}

# Le tre tinte della roccia vanno tutte su "pelo_grigio" (che nel Percorso e'
# gia' la roccia della vetta) e le tre della neve tutte su "bianco": sono
# sfumature dello stesso materiale, e la redline vuole tinte piene -- a tenere il
# rilievo restano i contorni neri, che il ricalco disegna anche dentro la sagoma.
#
# Le SETTE strisce della bandiera invece devono restare sette: una bandiera
# arcobaleno con due strisce uguali non e' piu' quella bandiera. E' l'unico
# disegno del progetto in cui il vincolo "un esadecimale per ruolo" morde per
# davvero, e da qui vengono i quattro ruoli nuovi di PALETTE_ILLUSTRAZIONE.
_RUOLI_MONTAGNA = {
    "#0c0c0f": "tratto",
    "#768491": "pelo_grigio", "#76828e": "pelo_grigio", "#898f97": "pelo_grigio",
    "#41423d": "legno", "#545659": "legno", "#6d6c8a": "legno",  # roccia scura, asta
    "#e3f1f8": "bianco", "#caddeb": "bianco", "#d2e5f0": "bianco",
    "#6f3b8a": "viola", "#334b93": "blu", "#30a2ca": "azzurro",
    "#298e4c": "verde", "#d8b245": "giallo", "#ec7427": "arancio",
    "#d22e28": "accento",
}
_RUOLI_SCENOGRAFIA = {"rifugio": _RUOLI_RIFUGIO, "vetta": _RUOLI_MONTAGNA}

# --- Asset: le card con illustrazione dedicata ----------------------------------
# Quasi tutte le card mostrano l'avatar semplice del gioco. Due no, e ognuna per
# la sua ragione:
#
#  - "Il nido dell'aquila" (30 agosto 2026 pomeriggio, richiesta di Riccardo,
#    decisa insieme a lui): l'aquila in volo col verme, cioe' lo stesso ricalco
#    del minigioco, perche' l'illustrazione dedicata si legge molto meglio
#    dell'avatar;
#  - "Il salto del salmone" (31 agosto 2026): qui non e' una preferenza, e' un
#    obbligo. Il sesto gioco ha per protagonista l'ORSO, che e' gia' l'avatar
#    del secondo ("Il pranzo dell'orso"): con l'avatar semplice le due card
#    mostrerebbero lo stesso animale e diventerebbero indistinguibili per un
#    bambino che il titolo non lo legge ancora. La card mostra il salmone, che
#    e' il bersaglio del gioco ed e' anche quello che gli da' il nome.
#
# Ogni ricetta punta al ricalco del suo minigioco, gia' rasterizzato una volta
# per il gioco e una volta qui perche' le due chiamate hanno palette diverse
# (`PALETTE_GIOCO` per il campo di gioco, `palette_illustrazione()` qui: vedi
# `ui/grafica.py::foglio`). I ruoli sono PROPRI (`aquila_*`, `salmone_card_*` in
# `ui/tema.py::PALETTE_ILLUSTRAZIONE`) per non legare l'avatar semplice, che sta
# sul ruolo generico `pelo`, a questi disegni piu' dettagliati.
#
# La chiave del dizionario e' quella che il modulo del gioco dichiara in
# `CARD_GIOCO` e che `giochi/elenco.py` porta fin qui come `Posto.card`.
_CARD_DEDICATE = {
    "aquila": {
        "foglio": "aquila_nido.svg",
        "misura": (2814, 1536),
        "ritaglio": (680, 94, 1461, 784),
        "ruoli": {
            "#120907": "tratto", "#645b57": "tratto",
            "#532e15": "aquila_piuma", "#4f3326": "aquila_piuma_scura",
            "#784625": "aquila_piuma_chiara", "#ab9a8b": "aquila_testa",
            "#efb42b": "aquila_becco", "#e1b35d": "aquila_becco_chiaro",
            "#da5651": "aquila_verme", "#9c5d54": "aquila_verme_scuro",
        },
    },
    "salmone": {
        "foglio": "salmoni.svg",
        "misura": (2816, 1536),
        "ritaglio": (116, 117, 639, 757),
        "ruoli": {
            "#050606": "tratto",
            "#516770": "salmone_card", "#c7d2d9": "salmone_card_chiaro",
            "#d7868e": "salmone_card_striscia", "#9e9d9e": "salmone_card_pinna",
            # Il galleggiante sta su un altro soggetto dello stesso foglio e non
            # entra in questo ritaglio: se resta senza ruolo pero' tiene il
            # colore del disegno, e in palette monocromatica diventa una macchia
            # colorata. Va mappato lo stesso (trappola nota, vedi CLAUDE.md).
            "#b43528": "accento", "#f4c32c": "giallo",
        },
    },
    "pecora": {
        "foglio": "pecore.svg",
        "misura": (2816, 1536),
        # La pecora INTERA, non quella tosata: e' quella che il bambino vede
        # all'inizio di ogni giro ed e' cio' che il gioco chiede di tosare
        # (scelta di Riccardo). Il protagonista del settimo gioco e' un uomo, e
        # fra gli otto avatar non ce n'e' uno che gli somigli: la card dedicata
        # qui non serve a distinguere due giochi con lo stesso animale, serve
        # perche' l'avatar non saprebbe cosa mostrare.
        "ritaglio": (104, 118, 1275, 1305),
        "ruoli": {
            "#0e0c0b": "tratto",
            "#f2eee3": "pecora_lana", "#d2c9b6": "pecora_lana_ombra",
            # I due rosa della pecora TOSATA, che sta nell'altra meta' del foglio
            # e fuori da questo ritaglio: vanno mappati lo stesso, o tengono il
            # colore del disegno e in monocromatica diventano una macchia
            # colorata. Stessa trappola del galleggiante qui sopra.
            "#e6b4a2": "pecora_pelle", "#e5b19d": "pecora_pelle",
            "#cf8f7a": "pecora_pelle_ombra",
        },
    },
    "arrampicatore": {
        "foglio": "arrampicatore.svg",
        "misura": (2750, 1536),
        # La posa del TRIONFO, braccia alzate a V (scelta di Riccardo). Delle
        # sette del foglio e' l'unica che racconta il gioco in un'immagine sola --
        # ce l'ha fatta -- e non chiede di sapere cos'e' una parete per
        # funzionare. Le quattro pose di spalle non servirebbero: viste da dietro
        # e senza faccia, su una card sono una sagoma e basta. Il bambino e' stato
        # ridisegnato il 30 ottobre 2026 (E7 + D6 del piano di ottobre).
        "ritaglio": (1166, 852, 410, 602),
        "ruoli": {
            "#1f1613": "tratto",
            "#e7b89a": "arrampicatore_card_pelle",
            "#dab133": "arrampicatore_card_maglietta",
            "#325477": "arrampicatore_card_pantaloni",
            "#903e2d": "arrampicatore_card_casco",
            "#592f26": "arrampicatore_card_capelli",
            "#a09a95": "arrampicatore_card_sacchetto",
            "#625a58": "arrampicatore_card_sacchetto_ombra",
        },
    },
    "lupo_luna": {
        "foglio": "lupo_luna_card.svg",
        "misura": (2752, 1536),
        # La luna piena con la sagoma nera del lupo che ulula davanti: e' la
        # stessa illustrazione della scena (nono gioco), ricalcata a parte per
        # la card. Il nono gioco riusa l'avatar "lupo", gia' del terzo (Le
        # tracce del lupo): senza una card dedicata le due sarebbero
        # indistinguibili per un bambino che il titolo non lo legge ancora.
        "ritaglio": (844, 234, 1064, 1069),
        "ruoli": {
            "#060503": "tratto",
            "#f0e4cd": "lupo_luna_card",
            "#d8c6a5": "lupo_luna_card_cratere",
            "#ccbd9b": "lupo_luna_card_cratere_scuro",
            "#9e9075": "lupo_luna_card_orlo",
        },
    },
    "elena": {
        "foglio": "elena.svg",
        "misura": (2816, 1536),
        # La posa di PRESENTAZIONE (sacchetto in una mano, lattina nell'altra,
        # sorridente verso chi guarda): delle quattro del foglio e' l'unica
        # pensata per la card, non per il gioco (dove servono le tre di
        # profilo). Elena e' umana, e fra i sei avatar animali non ce n'e' uno
        # che le somigli -- stesso caso di pastore e parete, la card dedicata
        # non serve a distinguerla da un altro gioco, serve perche' l'avatar
        # non saprebbe cosa mostrare.
        "ritaglio": (2030, 162, 702, 1254),
        "ruoli": {
            "#060100": "tratto",
            "#e6a672": "elena_card_pelle",
            "#e4a26d": "elena_card_pelle",       # fusa, dist 6.7
            "#e1b18c": "elena_card_pelle_chiara",
            "#471610": "elena_card_capelli",
            "#30110a": "elena_card_capelli_scuro",  # vedi giochi/elena.py::_RUOLI_ELENA
            "#4b8f51": "elena_card_gonnellina",
            "#ef7413": "elena_card_canottiera",
            "#7a4c27": "elena_card_accessori",
            "#83522b": "elena_card_accessori",   # fusa, dist 11.5
            "#c91e1f": "elena_card_accento",
            "#a0a29e": "elena_card_accessori",   # scheggia minuscola
            "#916c51": "elena_card_accessori",   # scheggia minuscola
            "#5d6454": "elena_card_accessori",   # scheggia minuscola
        },
    },
}

# --- Asset: le orme del sentiero ---------------------------------------------
# Le sei impronte di `orme.svg`, le stesse del gioco del lupo. NIENTE
# `ripulisci`: butterebbe via i polpastrelli, che sono componenti staccate dal
# cuscinetto (e' annotato in giochi/lupo.py e vale anche qui).
#
# I colori NON passano da palette_illustrazione(): le orme posano sul fondo nudo,
# senza pannello sotto, quindi vanno tutte sul primario come le mani sopra la
# tastiera (vedi tema.palette_orme). Con i ruoli-illustrazione il contorno
# sparirebbe nel fondo in monocromatica e i grigi scenderebbero sotto il 7:1
# nelle palette a fondo chiaro.
_FOGLIO_ORME = (1175, 372)
_RITAGLI_ORME = {
    "orma_a": (37, 134, 203, 134),
    "orma_b": (400, 68, 174, 109),
    "orma_c": (319, 214, 192, 126),
    "orma_d": (644, 179, 171, 103),
    "orma_e": (795, 69, 161, 97),
    "orma_f": (965, 230, 183, 111),
}
_RUOLI_ORME = {
    "#14161a": "linea",
    "#455565": "linea", "#474e56": "linea",
    "#3b454f": "linea", "#353b44": "linea",
    "#a0a0a0": "linea",
}
_ORME = tuple(_RITAGLI_ORME)


def scenografia(nome: str) -> pygame.Surface:
    """Il rifugio o la vetta, ritagliati sull'inchiostro e non ancora scalati.

    La vetta la usa anche la tessera "Giochi" delle Impostazioni: e' il posto a
    cui il sentiero dei giochi arriva.
    """
    P = tema.palette_illustrazione()
    pezzo = grafica.foglio(
        _FOGLI_SCENOGRAFIA[nome], _RUOLI_SCENOGRAFIA[nome], P,
        {nome: (0, 0, *_MISURA_SCENOGRAFIA)}, _MISURA_SCENOGRAFIA,
        chiave_palette=tema.chiave_illustrazione(),
        # `ripulisci`: sotto la montagna il ricalco lascia una fila di briciole
        # attaccate al bordo basso del foglio, che senza questo si vedrebbero
        # come una riga tratteggiata sotto il disegno. La sagoma vera e' la
        # componente piu' grande e resta.
        ripulisci=(nome,),
        # `con_fori`: sono pochi pixel ma stanno dove si vedono -- il portatile
        # sul tavolino del rifugio e il laccio del bastoncino sono bianchi nel
        # disegno, e il "Rimuovi sfondo" di Inkscape li ha lasciati trasparenti
        # come ogni altro bianco.
        con_fori=(nome,), colore_fori=P["bianco"],
    )[nome]
    # Ritaglio sull'INCHIOSTRO, misurato: nei due fogli il soggetto non tocca i
    # bordi (la montagna comincia a un decimo dall'alto), e scalando il foglio
    # intero il disegno verrebbe piu' piccolo del dovuto e scentrato in basso. Si
    # misura qui e non una volta per tutte perche' va fatto DOPO `ripulisci`, che
    # toglie le briciole attaccate al bordo -- misurato prima, il rettangolo le
    # comprende.
    return pezzo.subsurface(pezzo.get_bounding_rect()).copy()


def illustrazione_dedicata(nome: str, lato: int) -> pygame.Surface:
    """L'illustrazione di una card di `_CARD_DEDICATE`, gia' scalata a `lato`.

    Non tiene cache: la rasterizzazione la tiene `grafica.foglio`, e la misura
    scalata la tiene chi la chiede (questa scena e Impostazioni -> Giochi, che
    mostra le stesse card all'educatrice).
    """
    P = tema.palette_illustrazione()
    ricetta = _CARD_DEDICATE[nome]
    pezzo = grafica.foglio(
        ricetta["foglio"], ricetta["ruoli"], P, {nome: ricetta["ritaglio"]},
        ricetta["misura"], chiave_palette=tema.chiave_illustrazione(),
        # `ripulisci`: sui fogli a piu' pose (elena.svg) i rettangoli di due pose
        # vicine si sfiorano, e un pezzetto della posa accanto puo' entrare nel
        # ritaglio (vedi la card "elena"). No-op sui fogli a soggetto singolo (un
        # solo componente connesso non viene toccato).
        ripulisci=(nome,), con_fori=(nome,), colore_fori=P["bianco"],
    )[nome]
    return grafica.scala_per_contenere(pezzo, lato)


def disegna_su_pannello(superficie, rect, disegno) -> None:
    """Il pannello chiaro delle card con dentro `disegno`, centrato.

    Stessa ricetta di `avatar.disegna_avatar` (stesse frazioni
    `config.FRAZIONE_PANNELLO_AVATAR`), cosi' una card con illustrazione
    dedicata resta identica alle altre a parte l'immagine.
    """
    P = tema.palette_illustrazione()
    lato_pannello = int(min(rect.width, rect.height) * config.FRAZIONE_PANNELLO_AVATAR)
    pannello = pygame.Rect(0, 0, lato_pannello, lato_pannello)
    pannello.center = rect.center
    pygame.draw.rect(superficie, P["fondo_tessera"], pannello, border_radius=12)
    pygame.draw.rect(superficie, P["tratto"], pannello, width=4, border_radius=12)
    if disegno is not None:
        superficie.blit(disegno, disegno.get_rect(center=rect.center))


def posti(spenti=()) -> list[tuple[str, elenco.Posto | None]]:
    """I posti del sentiero: rifugio, i giochi accesi, vetta.

    `spenti` sono le chiavi dei giochi che l'educatrice ha tolto dalla scelta
    (Impostazioni -> Giochi, E11 del piano di ottobre, 24 ottobre 2026): non
    lasciano un buco, SPARISCONO, e il sentiero si ricompatta. Se fossero spenti
    tutti -- dall'app non si puo', ma il file delle impostazioni si puo'
    scrivere a mano -- tornano tutti: una schermata senza giochi non e' una
    scelta.

    Funzione e non costante perche' i test devono poterla rileggere dopo aver
    cambiato `config.TOTALE_GIOCHI` o l'elenco.
    """
    giochi = [p for p in elenco.GIOCHI if p.chiave not in spenti]
    if not any(p.esiste for p in giochi):
        giochi = list(elenco.GIOCHI)
    return ([("rifugio", None)]
            + [("gioco", p) for p in giochi]
            + [("vetta", None)])


def impagina(spenti=()) -> list[list[tuple[str, elenco.Posto | None]]]:
    """I posti divisi in pagine: tre alla volta, ma mai la vetta da sola.

    Con tutti e dieci i giochi accesi sono dodici posti, quattro pagine piene.
    Spegnendone qualcuno all'ultima pagina possono restare due posti -- un gioco
    e la vetta, e va bene -- oppure UNO, cioe' la sola vetta: una pagina da
    sfogliare per non trovarci niente da giocare. In quel caso le ultime due
    pagine si dividono a due e due. Una pagina da due si disegna centrata
    (`_slot`), quindi in nessun caso resta un posto vuoto.
    """
    tutti = posti(spenti)
    n = config.POSTI_PER_PAGINA_SCELTA
    fogli = [tutti[i:i + n] for i in range(0, len(tutti), n)]
    if len(fogli) > 1 and len(fogli[-1]) == 1:
        fogli[-1].insert(0, fogli[-2].pop())
    return fogli


def pagine(spenti=()) -> int:
    """Quante pagine servono, tre posti alla volta."""
    return len(impagina(spenti))


class ScenaSceltaGioco(MenuMouseMixin, Scena):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app)
        self.numero = numero_lezione
        # I giochi spenti dall'educatrice si leggono UNA volta, entrando: mentre
        # il bambino e' qui le Impostazioni non si possono aprire.
        impostazioni = getattr(app, "impostazioni", None)
        self._fogli = impagina(getattr(impostazioni, "giochi_spenti", ()))
        self.pagina = 0
        self.selezione = 0
        # Scorrimento fra due pagine: secondi che restano, pagina che esce, verso.
        self._resta = 0.0
        self._uscente = 0
        self._verso = 0
        self._misura = None
        self._disegni: dict[str, pygame.Surface] = {}
        self._orme: dict[str, pygame.Surface] = {}
        # Dove sta il puntatore, se a comandare e' stato il mouse (None se e'
        # stata la tastiera). Serve solo a decidere dove va il focus dopo un
        # cambio pagina: vedi `_porta_il_focus`.
        self._puntatore = None

    def entra(self) -> None:
        self.app.suoni.annuncia("scegli_il_gioco", fallback="cambio_schermata")

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        # Durante lo scorrimento non si ascolta niente: i rettangoli sono gia'
        # quelli della pagina d'arrivo, che a schermo sta ancora entrando, e un
        # clic ci aprirebbe un gioco che il dito non ha ancora visto.
        if self._resta > 0:
            return
        # Chi ha dato il comando decide dove va il focus se la pagina cambia:
        # col mouse il focus E' il puntatore, e non deve andarsene altrove.
        self._puntatore = evento.pos if evento.type in (
            pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN) else None
        if self.gestisci_mouse(evento):
            return
        if evento.type != pygame.KEYDOWN:
            return
        voci = self._voci(self.app.schermo.get_size())
        if not voci:
            return
        if evento.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % len(voci)
            self.annuncia_focus()
        elif evento.key in (pygame.K_LEFT, pygame.K_UP):
            self.selezione = (self.selezione - 1) % len(voci)
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _etichetta_vocale(self, indice):
        voci = self._voci(self.app.schermo.get_size())
        if not 0 <= indice < len(voci):
            return None
        _, tipo, posto = voci[indice]
        if tipo == "sx":
            return "indietro"
        if tipo == "dx":
            return "avanti"
        return f"gioco_{posto.chiave}"

    def _attiva(self) -> None:
        voci = self._voci(self.app.schermo.get_size())
        if not 0 <= self.selezione < len(voci):
            return
        _, tipo, posto = voci[self.selezione]
        if tipo == "sx":
            self._gira(-1)
        elif tipo == "dx":
            self._gira(+1)
        else:
            self.app.push(posto.classe(self.app, self.numero))

    def _gira(self, verso: int) -> None:
        nuova = self.pagina + verso
        if not 0 <= nuova < len(self._fogli):
            self.app.suoni.riproduci("elemento_bloccato")
            return
        self._uscente = self.pagina
        self.pagina = nuova
        self._verso = verso
        self._resta = 0 if config.RIDUCI_MOVIMENTO else config.DURATA_ANIMAZIONE_MS / 1000
        self.app.suoni.riproduci("cambio_schermata")
        self._porta_il_focus(verso)

    def _porta_il_focus(self, verso: int) -> None:
        """Dopo aver girato pagina: sulla prima card giocabile se c'e'.

        Se la pagina non ne ha nessuna -- oggi e' il caso della terza, tutti
        segnaposto -- il focus resta sulla freccia che continua nella stessa
        direzione, cosi' si sfoglia avanti senza dover tornare indietro col TAB.
        Andando all'indietro si va sull'ULTIMA card, che e' quella da cui si
        arriva.

        MA SOLO SE a girare pagina e' stata la TASTIERA. Col mouse il focus e'
        il puntatore: resta dov'e' il dito -- di solito sulla freccia stessa, che
        nella pagina nuova sta nello stesso punto -- e non si annuncia niente.
        Annunciare il nome della prima card mentre il puntatore e' ancora sulla
        freccia era il difetto segnalato da Riccardo: passando dalla pagina 1
        alla 2 si sentiva subito "Le tracce del lupo" senza aver scelto niente.
        """
        voci = self._voci(self.app.schermo.get_size())
        if self._puntatore is not None:
            indice = self._indice_sotto(self._puntatore)
            self.selezione = indice if indice is not None else 0
            return
        carte = [i for i, (_, tipo, _) in enumerate(voci) if tipo == "card"]
        if carte:
            self.selezione = carte[0] if verso > 0 else carte[-1]
        else:
            atteso = "dx" if verso > 0 else "sx"
            frecce = [i for i, (_, tipo, _) in enumerate(voci) if tipo == atteso]
            self.selezione = frecce[0] if frecce else 0
        self.annuncia_focus()

    def aggiorna(self, dt: float) -> None:
        if self._resta > 0:
            self._resta = max(0.0, self._resta - dt)

    # --- layout --------------------------------------------------------------
    def _lato_card(self, size) -> int:
        """Il lato della card: il minimo fra cella e altezza, mai deformato.

        Stessa regola dei tasti quadrati della tastiera virtuale: il riquadro e'
        uno SPAZIO DISPONIBILE, non una forma da riempire.
        """
        larghezza, altezza = size
        cella = larghezza * config.FASCIA_POSTI_SCELTA / config.POSTI_PER_PAGINA_SCELTA
        return int(min(cella * config.FRAZIONE_CARD_SCELTA,
                       altezza * config.FRAZIONE_ALTEZZA_CARD_SCELTA))

    def _lato_scenografia(self, size) -> int:
        """Rifugio e vetta sono piu' grandi delle card, col tetto della cella.

        Piu' grandi perche' non sono tessere da premere ma l'inizio e la fine del
        sentiero; col tetto perche' oltre la cella si mangerebbero il varco in cui
        vanno le orme.
        """
        larghezza = size[0]
        cella = int(larghezza * config.FASCIA_POSTI_SCELTA) // config.POSTI_PER_PAGINA_SCELTA
        return int(min(self._lato_card(size) * config.FRAZIONE_SCENOGRAFIA_SCELTA,
                       cella * 0.96))

    def _top_card(self, size) -> int:
        """y del bordo alto delle card: il blocco si CENTRA, non parte da una
        quota fissa (richiesta di Riccardo -- restava una striscia vuota in fondo).

        Il blocco va dal bordo alto della scenografia, che sporge sopra le card,
        al fondo dei titoli.

        Dei titoli si conta UNA riga sola, non le due che il riquadro riserva:
        su dieci titoli una riga basta a nove, e contarne due qui spingerebbe in
        su tutta la fila per una seconda riga che quasi nessuna card usa. La
        seconda riga, quando serve, scende nel margine che resta sotto -- c'e' un
        test che verifica che ci stia a tutte e due le risoluzioni.
        """
        altezza = size[1]
        lato = self._lato_card(size)
        sporgenza = (self._lato_scenografia(size) - lato) // 2
        blocco = (sporgenza + lato + int(altezza * config.GAP_TITOLO_SCELTA)
                  + int(altezza * config.FRAZIONE_ALTEZZA_TITOLO_SCELTA)
                  // config.RIGHE_TITOLO_SCELTA)
        cima = int(altezza * config.AREA_TOP_CONTENUTO_SCELTA)
        return cima + max(0, (altezza - cima - blocco)) // 2 + sporgenza

    def _celle(self, size) -> list[pygame.Rect]:
        """I tre rettangoli-card della fila, da sinistra a destra."""
        larghezza = size[0]
        n = config.POSTI_PER_PAGINA_SCELTA
        banda = int(larghezza * config.FASCIA_POSTI_SCELTA)
        cella = banda // n
        x0 = (larghezza - banda) // 2
        lato = self._lato_card(size)
        top = self._top_card(size)
        celle = []
        for i in range(n):
            rect = pygame.Rect(0, 0, lato, lato)
            rect.center = (x0 + i * cella + cella // 2, top + lato // 2)
            celle.append(rect)
        return celle

    def _rect_titolo(self, card: pygame.Rect, size) -> pygame.Rect:
        larghezza, altezza = size
        cella = int(larghezza * config.FASCIA_POSTI_SCELTA) // config.POSTI_PER_PAGINA_SCELTA
        rect = pygame.Rect(0, 0, cella, int(altezza * config.FRAZIONE_ALTEZZA_TITOLO_SCELTA))
        rect.midtop = (card.centerx, card.bottom + int(altezza * config.GAP_TITOLO_SCELTA))
        return rect

    def _rect_freccia(self, size, verso: str) -> pygame.Rect:
        larghezza, altezza = size
        banda = int(larghezza * config.FASCIA_POSTI_SCELTA)
        margine = (larghezza - banda) // 2
        # Il rettangolo E' il triangolo, non un riquadro piu' largo intorno: cosi'
        # la cornice di focus gli sta addosso invece di galleggiargli intorno.
        # `disegna_freccia` fa il triangolo largo 0.7 della propria altezza,
        # quindi se il margine non ce lo contiene e' la LARGHEZZA a comandare --
        # la stessa regola del lato dei tasti della tastiera virtuale.
        alto = min(int(altezza * config.FRAZIONE_ALTEZZA_FRECCIA_SCELTA),
                   int(larghezza * config.FRAZIONE_LARGHEZZA_FRECCIA_SCELTA / 0.7))
        rect = pygame.Rect(0, 0, int(alto * 0.7), alto)
        card = self._celle(size)[0]
        x = margine // 2 if verso == "sx" else larghezza - margine // 2
        rect.center = (x, card.centery)
        return rect

    def _fascia_scorrimento(self, size) -> pygame.Rect:
        """La fascia dentro cui la fila si disegna e scorre.

        Tiene fuori le sole FRECCE, non tutta la banda dei posti. Rifugio e vetta
        crescono verso il margine esterno, ed e' proprio in quel margine che
        finiscono: con un ritaglio largo quanto la banda si vedevano tagliati di
        netto -- il rifugio a sinistra e la montagna a destra (segnalazione di
        Riccardo, 27 agosto 2026). Dove la freccia non c'e', e sulle loro due
        pagine non c'e', la fascia arriva al bordo dello schermo.

        Il margine intorno alla freccia e' quello della cornice di focus: la
        pagina che scorre non deve entrarle sotto.
        """
        larghezza, altezza = size
        sinistra, destra = 0, larghezza
        if self.pagina > 0:
            sinistra = (self._rect_freccia(size, "sx").right
                        + tema.FOCUS_SPORGENZA_PX + tema.FOCUS_BORDO_PX)
        if self.pagina < len(self._fogli) - 1:
            destra = (self._rect_freccia(size, "dx").left
                      - tema.FOCUS_SPORGENZA_PX - tema.FOCUS_BORDO_PX)
        return pygame.Rect(sinistra, 0, max(1, destra - sinistra), altezza)

    def _slot(self, size, pagina: int):
        """[(rect, tipo, posto|None)] dei posti di `pagina` (tre, o due centrati).

        Il rettangolo e' quello VERO del posto: la card e' il quadrato di sempre,
        rifugio e vetta sono piu' grandi. Cosi' le orme, che si posano nel varco
        fra due rettangoli, lasciano da sole lo spazio giusto senza sapere niente
        di cosa ci sia dentro.

        La scenografia cresce VERSO FUORI, non verso la card accanto: il rifugio
        e' sempre il primo posto della sua pagina e la vetta l'ultimo della sua
        (anche quando i giochi spenti la ricompattano), quindi si allargano nel
        margine esterno -- che su quelle due pagine e'
        libero, perche' la prima non ha la freccia indietro e l'ultima non ha
        quella avanti. Crescendo verso il centro si mangerebbero il varco delle
        orme, e l'arco si accartoccerebbe proprio li'.
        """
        foglio = self._fogli[pagina] if 0 <= pagina < len(self._fogli) else []
        grande = self._lato_scenografia(size)
        celle = self._celle(size)
        # Una pagina con meno di tre posti (giochi spenti dall'educatrice) si
        # CENTRA: le celle restano della stessa misura, si sposta solo la fila,
        # cosi' non resta un posto vuoto in fondo.
        cella = int(size[0] * config.FASCIA_POSTI_SCELTA) // config.POSTI_PER_PAGINA_SCELTA
        spinta = (len(celle) - len(foglio)) * cella // 2
        fila = []
        for rect, (tipo, posto) in zip(celle, foglio):
            rect = rect.move(spinta, 0)
            if tipo != "gioco":
                fuori = pygame.Rect(0, 0, grande, grande)
                fuori.centery = rect.centery
                if tipo == "rifugio":
                    fuori.right = rect.right
                else:
                    fuori.left = rect.left
                rect = fuori
            fila.append((rect, tipo, posto))
        return fila

    def _voci(self, size):
        """Le voci ATTIVE della pagina corrente: frecce e card giocabili.

        Quadrati vuoti, rifugio e vetta non ci sono: non si cliccano e non
        prendono il focus. L'ordine e' quello a schermo, da sinistra a destra,
        cosi' il TAB segue l'occhio.
        """
        voci = []
        if self.pagina > 0:
            voci.append((self._rect_freccia(size, "sx"), "sx", None))
        for rect, tipo, posto in self._slot(size, self.pagina):
            if tipo == "gioco" and posto.esiste:
                voci.append((rect, "card", posto))
        if self.pagina < len(self._fogli) - 1:
            voci.append((self._rect_freccia(size, "dx"), "dx", None))
        return voci

    def _zone(self, size):
        return [(rect, i) for i, (rect, _, _) in enumerate(self._voci(size))]

    # --- asset ---------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        """Ritaglia e scala rifugio, vetta e orme (una volta per schermo e colori)."""
        chiave = (size, tema.chiave_illustrazione(), tema.chiave_orme())
        if self._misura == chiave:
            return
        lato = self._lato_scenografia(size)
        self._disegni = {}
        for nome in _FOGLI_SCENOGRAFIA:
            self._disegni[nome] = grafica.scala_per_contenere(scenografia(nome), lato)
        # Le card con illustrazione dedicata: stesso trattamento di
        # `avatar.disegna_avatar` (pannello chiaro + illustrazione centrata, vedi
        # `_disegna_card`), cosi' restano uguali alle altre a parte il disegno
        # dentro.
        lato_illustrazione = int(self._lato_card(size) * config.FRAZIONE_ILLUSTRAZIONE_AVATAR)
        for nome in _CARD_DEDICATE:
            self._disegni[f"card_{nome}"] = illustrazione_dedicata(nome, lato_illustrazione)
        impronte = grafica.foglio(
            "orme.svg", _RUOLI_ORME, tema.palette_orme(), _RITAGLI_ORME, _FOGLIO_ORME,
            chiave_palette=tema.chiave_orme(),
        )
        alta = max(2, int(size[1] * config.FRAZIONE_ORMA_SCELTA))
        self._orme = {
            # `convert_alpha`: le orme non passano da `con_fori`, e senza restano
            # nel formato del rasterizzatore SVG (vedi tests/test_formato_superfici.py).
            n: grafica.scala_ad_altezza(img, alta).convert_alpha()
            for n, img in impronte.items()
        }
        self._misura = chiave

    def _font_titolo_card(self, size) -> pygame.font.Font:
        """UN corpo solo per tutti e dieci i titoli, il piu' piccolo che li tiene.

        Dieci corpi diversi si leggerebbero come dieci cose di importanza diversa
        (e' la lezione della pagina Record giochi). Il piu' lungo e' "Marmotte in
        montagna", ma si misurano tutti: un gioco nuovo col nome piu' lungo
        rimpicciolisce da solo anche gli altri nove, senza che nessuno debba
        accorgersene.
        """
        rect = self._rect_titolo(self._celle(size)[0], size)
        font = None
        for posto in elenco.GIOCHI:
            if not posto.esiste:
                continue
            prova = widget.font_nel_riquadro_avvolto(
                rect, posto.titolo, righe_max=config.RIGHE_TITOLO_SCELTA)
            if font is None or prova.get_height() < font.get_height():
                font = prova
        return font or self.app.font_corpo

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        size = superficie.get_size()
        larghezza, altezza = size
        self._prepara_asset(size)
        widget.disegna_testo_centrato(
            superficie, _TITOLO, self.app.font_titolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_TITOLO_SCELTA)),
        )

        # La fila scorre, le frecce no: sono i comandi, e un comando che scappa
        # mentre lo si guarda e' peggio di nessuna animazione. Il ritaglio tiene
        # la pagina che entra fuori dalla loro fascia.
        banda = self._fascia_scorrimento(size)
        precedente = superficie.get_clip()
        superficie.set_clip(banda)
        if self._resta > 0:
            avanz = 1 - self._resta / (config.DURATA_ANIMAZIONE_MS / 1000)
            # Addolcita agli estremi: parte e si ferma senza strappo.
            avanz = avanz * avanz * (3 - 2 * avanz)
            dentro = int(larghezza * (1 - avanz) * self._verso)
            self._disegna_pagina(superficie, self._uscente, dentro - larghezza * self._verso)
            self._disegna_pagina(superficie, self.pagina, dentro)
        else:
            self._disegna_pagina(superficie, self.pagina, 0)
        superficie.set_clip(precedente)

        for rect, tipo, _ in self._voci(size):
            if tipo in ("sx", "dx"):
                self._disegna_freccia(superficie, rect, tipo)

    def _disegna_pagina(self, superficie, pagina: int, dx: int) -> None:
        size = superficie.get_size()
        font = self._font_titolo_card(size)
        fila = self._slot(size, pagina)
        self._disegna_orme(superficie, fila, dx)
        for rect, tipo, posto in fila:
            spostato = rect.move(dx, 0)
            if tipo == "rifugio" or tipo == "vetta":
                self._disegna_scenografia(superficie, spostato, tipo)
            elif posto.esiste:
                self._disegna_card(superficie, spostato, posto, font, dx)
            else:
                self._disegna_vuoto(superficie, spostato)

    def _disegna_illustrazione_card(self, superficie, rect, nome: str) -> None:
        """L'illustrazione dedicata di una card, dentro il suo pannello chiaro.

        Stessa ricetta di `avatar.disegna_avatar` (pannello + illustrazione
        centrata, stesse frazioni `config.FRAZIONE_PANNELLO_AVATAR`/
        `FRAZIONE_ILLUSTRAZIONE_AVATAR`), ma col disegno di `_CARD_DEDICATE`
        invece dell'avatar semplice: la card resta identica alle altre a parte
        l'immagine dentro.
        """
        disegna_su_pannello(superficie, rect, self._disegni.get(f"card_{nome}"))

    def _disegna_card(self, superficie, rect, posto, font, dx: int) -> None:
        """Solo l'immagine dentro, il titolo intero sotto (decisione di Riccardo).

        Il disegno lo fa `ui/avatar.py`: stesso foglio e stessa funzione delle
        tessere dei profili, quindi il pannello chiaro, la cache e l'eccezione
        dei colori della guida arrivano gia' fatti. ECCEZIONE: i giochi che
        dichiarano `CARD_GIOCO` mostrano un'illustrazione dedicata
        (`_disegna_illustrazione_card`) invece dell'avatar semplice -- vedi
        `_CARD_DEDICATE` per quali sono e perche'.
        """
        size = superficie.get_size()
        if posto.card in _CARD_DEDICATE:
            self._disegna_illustrazione_card(superficie, rect, posto.card)
        else:
            avatar.disegna_avatar(superficie, posto.avatar, rect)
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=12)
        # La cornice di focus solo quando la pagina e' ferma al suo posto: durante
        # lo scorrimento la voce a fuoco e' gia' quella d'arrivo, e accenderla su
        # una card che sta ancora entrando farebbe vedere due cose in movimento.
        if dx == 0 and self._e_a_fuoco(size, rect):
            widget.disegna_focus(superficie, rect, raggio=14)
        # I titoli si allineano IN ALTO, non al centro del proprio riquadro:
        # alcuni stanno su una riga e altri su due, e centrandoli le prime righe
        # di card vicine cadrebbero a quote diverse -- una fila storta a leggersi.
        titolo = self._rect_titolo(rect, size)
        righe = widget.avvolgi(posto.titolo, font, int(titolo.width * 0.92))
        widget.disegna_paragrafo(
            superficie, righe, font, tema.COLORE_PRIMARIO, titolo.centerx,
            titolo.top + font.get_height() // 2,
        )

    def _e_a_fuoco(self, size, rect) -> bool:
        voci = self._voci(size)
        return (0 <= self.selezione < len(voci)
                and voci[self.selezione][0] == rect)

    def _disegna_scenografia(self, superficie, rect, nome: str) -> None:
        """Rifugio e vetta: il disegno e basta, sul fondo nudo.

        Niente cornice e NIENTE pannello chiaro (richiesta di Riccardo, 27 agosto
        2026). La cornice e' quello che dice "questo si preme", e qui non c'e'
        niente da premere; il pannello e' quello che dice "questa e' una tessera",
        e questi due non lo sono -- sono il posto da cui il sentiero parte e
        quello a cui arriva. Senza pannello si vedono anche piu' grandi a parita'
        di spazio, che era l'altra meta' della richiesta.
        """
        disegno = self._disegni.get(nome)
        if disegno is not None:
            superficie.blit(disegno, disegno.get_rect(center=rect.center))

    def _disegna_vuoto(self, superficie, rect) -> None:
        """Il quadrato di un gioco che non esiste ancora: vuoto, e basta.

        Richiesta di Riccardo. Niente disegno, niente scritta, niente focus: dice
        "qui ci sara' qualcosa" senza promettere un nome che ancora non c'e'.
        """
        pygame.draw.rect(superficie, tema.COLORE_BLOCCATO, rect, width=3, border_radius=12)

    def orme_in_fila(self, fila, dx: int = 0):
        """[(impronta, rect)] delle orme fra un posto e il successivo.

        Sono il sentiero. Le posizioni le decide l'indice del tratto, non il
        caso: la stessa pagina si disegna sempre uguale e lo stesso gioco si
        ritrova sempre allo stesso punto del percorso.

        E' pubblica perche' e' anche l'unico posto da cui si puo' verificare che
        le impronte restino dentro il varco: la formula scritta due volte (qui e
        nel test) collauderebbe se stessa invece del disegno.
        """
        messe = []
        if not self._orme or len(fila) < 2:
            return messe
        per_tratto = config.ORME_PER_TRATTO_SCELTA
        gobba = self.app.schermo.get_height() * config.FRAZIONE_ARCO_ORME_SCELTA
        for k in range(len(fila) - 1):
            sinistra = fila[k][0].move(dx, 0)
            destra = fila[k + 1][0].move(dx, 0)
            varco = destra.left - sinistra.right
            if varco <= 0:
                continue
            # Una MEZZA LUNA per varco, che scavalca una volta per sopra e una
            # volta per sotto (richiesta di Riccardo). E' una semiellisse: larga
            # quanto il varco, alta quanto `gobba` -- se fosse un semicerchio
            # vero, su un varco stretto la gobba sarebbe alta la meta' del varco
            # e non si leggerebbe come un arco.
            verso = -1 if k % 2 == 0 else +1
            for j in range(per_tratto):
                impronta = self._orme[_ORME[(k * per_tratto + j) % len(_ORME)]]
                # Le impronte si spalmano da un capo all'altro dell'arco: la
                # prima e l'ultima sull'asse, in mezzo quella in cima. E' quello
                # che le tiene staccate -- sull'arco le due esterne stanno alla
                # stessa quota, quindi a separarle puo' essere solo la x, e a
                # capo e coda del varco e' dove la x e' piu' larga.
                fase = j / (per_tratto - 1) if per_tratto > 1 else 0.5
                largo = impronta.get_width()
                utile = max(0, varco - largo)
                x = sinistra.right + largo // 2 + int(utile * fase)
                y = sinistra.centery + verso * gobba * math.sin(math.pi * fase)
                messe.append((impronta, impronta.get_rect(center=(x, int(y)))))
        return messe

    def _disegna_orme(self, superficie, fila, dx: int) -> None:
        for impronta, rect in self.orme_in_fila(fila, dx):
            superficie.blit(impronta, rect)

    def _disegna_freccia(self, superficie, rect, verso: str) -> None:
        widget.disegna_freccia(superficie, rect.center, verso,
                               int(rect.height * 0.9), tema.COLORE_PRIMARIO)
        size = superficie.get_size()
        if self._e_a_fuoco(size, rect):
            widget.disegna_focus(superficie, rect)
