"""Ottavo minigioco: "Il piccolo arrampicatore" (2 settembre 2026; titolo e
battute riscritti il 30 ottobre 2026).

Un bambino incontra il rifugista ai piedi di una parete di roccia e gli dice che
vuole diventare un arrampicatore; il rifugista lo aspetta in cima. Ogni lettera
indovinata lo fa salire di una presa; ogni lettera sbagliata gli costa una vita
**e** una presa. A venti prese arriva in cima, dove il programmatore lo aspetta.

Le due cose che nessuno degli altri sette giochi ha:

  * **il mondo scorre in verticale.** Nel lupo scorreva in orizzontale, e li' era
    il modo di non far stare venti zampate in una schermata sola. Qui e' il
    contrario: la parete e' alta e la si guarda un pezzo per volta, come la
    guarderebbe chi ci sta appeso.
  * **sbagliare fa perdere terreno.** In tutti gli altri l'errore costa una vita
    e basta -- un numero che cala in fondo allo schermo. Qui costa anche una
    presa, cioe' una cosa che si VEDE: il bambino scende, la parete scorre
    all'indietro. E' la richiesta di Riccardo, ed e' l'unico gioco in cui il
    prezzo di un errore e' visibile senza saper leggere un conto.

**Il bersaglio sta FERMO mentre la lettera e' leggibile**, la regola imposta
dall'educatrice bocciando la prima aquila. La parete quindi NON scorre di
continuo come il mondo del lupo: si muove solo mentre il bambino sale o scende,
e il cartellino si accende solo a movimento finito. Nell'inquadratura ci stanno
due o tre prese, e la lettera compare su una sola alla volta -- quella appena
sopra di lui.

**Il passo fra una presa e l'altra non e' scelto, e' ricavato dalla parete**: le
venti prese si distribuiscono fra la linea del terreno di `parete_1` e il bordo
della cima di `parete_4`, quindi viene poco piu' di un terzo di campo. Se un
giorno cambiassero i fogli, il passo si aggiusterebbe da solo.

Grafica: sette ricalchi del 2 settembre 2026. `parete_1/2/3/4.svg` sono la
parete, impilati dal basso in alto e scalati alla larghezza del campo;
`cengia.svg` porta tre gradini orizzontali che coprono le tre giunture fra i
fogli; `appigli.svg` le tre sporgenze su cui si sale; `arrampicatore.svg` le
sette pose del bambino (ridisegnato il 30 ottobre 2026). Il programmatore invece
**non e' un asset nuovo**: e' `avatar_programmatore.svg`, gia' nel repo dal 29
agosto.

Le giunture sono il punto delicato di tutto il gioco, ed e' un problema che gli
altri sette non hanno mai avuto: qui sei fogli diversi devono sembrare la stessa
roccia. Regge per due motivi, e nessuno dei due e' un caso -- la roccia dominante
dei sei ricalchi sta entro ~7 punti e va tutta sul ruolo `parete`, quindi dopo la
ricolorazione e' lo stesso identico grigio; e sopra ogni giuntura si posa una
cengia, che e' quello che una parete vera ha fra uno strato e l'altro. La cengia
non e' un cerotto: prima di lei si era provato a chiedere ai disegni una fascia
di roccia piatta lungo i bordi, e Gemini la disegnava ogni volta come una barra
separata con una riga nera sotto -- peggio della giuntura che doveva nascondere.
"""
from __future__ import annotations

import pygame

import config
from audio.suoni import slugs_lettera
from core import profili
from giochi.gioco_base import (GiocoBase, disegna_pannello_istruzioni,
                               disegna_pronti, font_righe, rettangolo_pannello)
from ui import avatar, grafica, tema, widget

# Nome sotto cui il record di questo gioco sta nel profilo (vedi core/profili.py).
NOME_GIOCO = "parete"
# Titolo leggibile: pagina Record giochi, card della schermata di scelta,
# intestazione del gioco e testo della sua clip vocale. Scelto da Riccardo il 30
# ottobre 2026 fra tre proposte (E7 del piano di ottobre): il primo titolo
# portava il soprannome del bambino, tolto con la presa in giro.
TITOLO_GIOCO = "Il piccolo arrampicatore"
# Animale protagonista. Qui non viene MAI disegnato, come lo stambecco del
# pastore: il protagonista e' un bambino, e fra gli otto avatar non ce n'e' uno
# che gli somigli. Il cervo e' l'unico ancora libero. Il campo resta obbligatorio
# (`tests/test_elenco.py` vuole un id vero di `ui.avatar.AVATAR_DISEGNI`).
AVATAR_GIOCO = "cervo"
# Illustrazione dedicata della card: il bambino con le braccia alzate in trionfo
# (scelta di Riccardo). E' la posa che racconta il gioco in un'immagine sola --
# ce l'ha fatta -- e non ha bisogno di sapere cos'e' una parete per funzionare.
CARD_GIOCO = "arrampicatore"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset: i quattro fogli della parete -----------------------------------------
# Ognuno e' una scena intera senza soggetti da ritagliare, come `fiume.svg` della
# pesca e `pascolo.svg` del pastore. I primi tre sono verticali (16:18) e valgono
# poco piu' di due campi ciascuno; il quarto e' orizzontale (16:9) e porta il
# bordo della cima col cielo.
_MISURE_FOGLI = {
    "parete_1.svg": (1378, 1536),
    "parete_2.svg": (1378, 1536),
    "parete_3.svg": (1378, 1536),
    "parete_4.svg": (2752, 1536),
}
# I RUOLI dei quattro fogli, uno per foglio: le tinte non coincidono da un
# ricalco all'altro, ma i ruoli su cui atterrano si'. E' quello a rendere
# invisibili le giunture -- vedi la nota lunga in `ui/tema.py`.
#
# Nessuna tinta e' stata scelta guardandone il nome: i satelliti dentro ogni
# famiglia sono RICAVATI col delta che stampa `controlla_ricalco.py`, e chi sta
# sotto i 12 e' fuso sull'ancora. Fondere anche sopra i 12 sarebbe stato piu'
# corto e sbagliato: azzera una distanza e ne allarga un'altra.
_RUOLI_PARETE_1 = {
    "#a8a092": "parete_chiara", "#a79e92": "parete_chiara",
    "#9b9385": "parete_chiara_scura",
    "#827a6d": "parete", "#837b70": "parete",
    "#8a8579": "parete_costola",
    "#4f483e": "parete_crepa", "#585248": "parete_scura",
    "#5aab6a": "terra", "#060604": "tratto",
}
_RUOLI_PARETE_2 = {
    "#857e70": "parete", "#868072": "parete",
    "#a39c8c": "parete_chiara", "#aca494": "parete_placca",
    "#625c4f": "parete_diedro", "#595449": "parete_scura",
    "#070605": "tratto", "#62ac70": "terra",
}
_RUOLI_PARETE_3 = {
    "#837b6e": "parete", "#857d71": "parete", "#898074": "parete",
    "#a79e91": "parete_chiara", "#a8a093": "parete_chiara",
    "#5a5247": "parete_scura", "#382d22": "parete_ombra",
    "#60aa6e": "terra",
}
_RUOLI_PARETE_4 = {
    "#878074": "parete", "#867e73": "parete",
    "#85c3dc": "nido_cielo", "#fcfdfd": "neve",
    "#030605": "tratto", "#585449": "parete_scura",
    # `#75ab9e` e' lo 0,03 % dell'inchiostro: e' la frangia che il rasterizzatore
    # lascia dove il cielo tocca l'erba sul filo del bordo. Non ha vicini entro
    # 30, quindi non e' vincolata da nessuno, ma un `fill` senza ruolo terrebbe
    # il colore del disegno e in monocromatica diventerebbe una macchia colorata.
    "#61af72": "terra", "#75ab9e": "terra",
}
_RUOLI_FOGLI = {
    "parete_1.svg": _RUOLI_PARETE_1,
    "parete_2.svg": _RUOLI_PARETE_2,
    "parete_3.svg": _RUOLI_PARETE_3,
    "parete_4.svg": _RUOLI_PARETE_4,
}

# --- Asset: la cima ----------------------------------------------------------------
# La scena finale, portata da Riccardo il 2 settembre 2026: la piattaforma della
# vetta vista di lato, lo strapiombo a sinistra, il cielo con tre nuvole e le
# cime lontane a destra. Foglio a scena intera, nessun soggetto da ritagliare.
#
# Non ha nessuna tinta sua: cielo e roccia atterrano sugli stessi ruoli dei
# quattro pannelli della parete, ed e' quello che la fa leggere come la cima di
# QUESTA parete e non di un'altra. I due satelliti (`#888171`, `#867d6f`) sono
# ricavati col delta del ricalco e cadono a 6 punti da `parete_costola`: dentro i
# 12 della regola, quindi si fondono li' invece di aprire un ruolo nuovo.
_FOGLIO_CIMA = "cima.svg"
_FOGLIO_CIMA_MISURA = (2752, 1536)
_RITAGLI_CIMA = {"cima": (0, 0, 2752, 1536)}
_RUOLI_CIMA = {
    "#030606": "tratto",
    "#82c5e1": "nido_cielo", "#7cbdd5": "nido_cielo",
    "#7b7367": "parete",
    "#888171": "parete_costola", "#867d6f": "parete_costola",
    "#9d9586": "parete_chiara",
}
# La nuvola d'angolo, spostata a destra (2 settembre 2026, terzo giro, mock di
# Riccardo). Le tre nuvole, misurate come componenti connesse sulla scena
# ricolorata a piena risoluzione (`mask.get_bounding_rects()`, non a occhio):
# quella d'angolo tocca il bordo sinistro del foglio (era la nuvola azzurra,
# vedi sopra) e restava li' incollata anche da bianca -- corretta di colore
# ma ancora tagliata a meta' e schiacciata nell'angolo. Si cancella (un
# rettangolo di puro `nido_cielo`, che e' esattamente lo sfondo intorno a
# ogni nuvola: incollarci sopra un altro rettangolo di sfondo non lascia
# nessuna giuntura) e al suo posto si ricopia la nuvola C, l'unica delle tre
# ne' tagliata ne' vicina a un bordo, spostata nel cielo libero a destra
# delle cime lontane (che nel ricalco finiscono a x=2752, ben sotto y=561).
_NUVOLA_ANGOLO = pygame.Rect(0, 99, 273, 258)
_NUVOLA_MODELLO = pygame.Rect(844, 130, 456, 258)
_NUVOLA_DESTINAZIONE = pygame.Rect(2280, 160, 456, 258)

# --- Asset: le cenge --------------------------------------------------------------
# Tre gradini orizzontali di profilo diverso, uno per giuntura. Il foglio e' un
# magazzino di soggetti su SFONDO BIANCO -- l'unico dei sette in cui Inkscape non
# l'ha tolto (`#fdfdfd` copre il 43 % dell'inchiostro) -- e le tre bande sono
# state misurate a mano sul foglio nativo 441x246 (y 13-72, 90-157, 172-232),
# poi riportate al raster. Lo script non le trova da solo perche' toccano i
# margini laterali: per lui sono un soggetto unico grande quanto il foglio.
_FOGLIO_CENGE = "cengia.svg"
_FOGLIO_CENGE_MISURA = (2752, 1536)
_RITAGLI_CENGE = {
    "cengia_1": (0, 78, 2752, 375),
    "cengia_2": (0, 559, 2752, 425),
    "cengia_3": (0, 1071, 2752, 381),
}
_CENGE = tuple(_RITAGLI_CENGE)
_RUOLI_CENGE = {
    "#867e71": "parete", "#888175": "parete",
    "#a59d90": "parete_chiara", "#a8a295": "parete_chiara",
    "#564f45": "parete_scura",
    # `#48443c` e' lo 0,11 % in 391 frammenti: rumore del ricalco. Prende
    # `parete_crepa` e non `parete_ombra` perche' il valore giusto e' quello che
    # tiene il delta (ancora -14,-11,-9), e `parete_ombra` sta 42 punti piu' in
    # la' -- mandarcelo accendeva tutte le sue schegge dentro il campo scuro.
    "#48443c": "parete_crepa",
    "#040403": "tratto", "#fdfdfd": "neve",
}

# --- Asset: gli appigli -----------------------------------------------------------
# Dal foglio dei pezzi servono SOLO le tre sporgenze della prima riga. Crepe,
# ciuffi d'erba, placca e la striscia del bordo stanno nello stesso foglio e non
# si usano: la struttura della roccia la porta la parete disegnata, e sparpagliare
# quegli elementi sopra un fondo piatto era il primo assetto -- bocciato, perche'
# si leggevano come adesivi su un rettangolo grigio.
_FOGLIO_APPIGLI = "appigli.svg"
_FOGLIO_APPIGLI_MISURA = (2816, 1536)
_RITAGLI_APPIGLI = {
    "appiglio_1": (126, 124, 784, 292),
    "appiglio_2": (1067, 124, 729, 314),
    "appiglio_3": (1954, 124, 736, 318),
}
_APPIGLI = tuple(_RITAGLI_APPIGLI)
_RUOLI_APPIGLI = {
    "#878174": "parete", "#857e72": "parete",
    "#a8a195": "parete_chiara", "#5a554b": "parete_scura",
    # Cielo ed erba stanno negli altri soggetti del foglio, fuori da questi tre
    # ritagli. Vanno mappati lo stesso: un `fill` senza ruolo tiene il colore del
    # disegno e in monocromatica diventa una macchia (trappola nota, gia' costata
    # un giro sul galleggiante dei salmoni).
    "#8dc4dd": "nido_cielo", "#60b26f": "terra", "#050604": "tratto",
}

# --- Asset: il bambino -------------------------------------------------------------
# Sette pose in un foglio solo. Le quattro di SPALLE (la fase d'arrampicata) sono
# nella riga alta e le tre di scena in quella bassa.
#
# Il disegno e' del 30 ottobre 2026 (E7 + D6 del piano di ottobre): un bambino
# con caschetto, imbrago e sacchetto della magnesite, al posto di quello col
# pannolone. Generato con Gemini e ricalcato da Riccardo.
#
# I quattro ritagli di spalle hanno la STESSA misura e sono ancorati sul centro
# del SACCHETTO DELLA MAGNESITE, non sui bordi dell'inchiostro. Come li da'
# `controlla_ricalco.py` hanno altezze 701/720/721/700 e cime a y 72/52/52/50:
# ancorandoli col bordo il bambino scivolerebbe a ogni fotogramma, ed e' il
# problema gia' risolto in `giochi/silvia.py::_RITAGLI_PASSI` (ritagli identici
# centrati sullo zaino). Il sacchetto sta alla cintura, al centro della schiena,
# nelle quattro pose: chiesto apposta a Gemini perche' facesse il lavoro che nel
# disegno di prima faceva il pannolino. I suoi centri (la macchia piu' grande
# della tinta `#a09a95` in ogni sagoma) stanno a (402,520), (1037,518),
# (1724,518) e (2356,539), e da li' vengono i quattro rettangoli qui sotto.
#
# La misura del ritaglio non e' scelta: 430 di larghezza e' il margine piu'
# largo fra sacchetto e bordo dell'inchiostro (205 a sinistra, 203 a destra);
# 780 di altezza e 500 di ancora lasciano sopra la testa e sotto i piedi la
# stessa proporzione di vuoto del ritaglio di prima (inchiostro 701 su 780 nella
# posa "ferma", come 660 su 735), quindi `PARETE_FRAZIONE_BAMBINO` e
# `PARETE_PIEDI_SOPRA_PRESA` non sono cambiati.
_FOGLIO_BAMBINO = "arrampicatore.svg"
_FOGLIO_BAMBINO_MISURA = (2750, 1536)
# Il centro del sacchetto cade a (215, 500) dentro OGNI ritaglio di spalle: e'
# quel punto a tenere ferma la sagoma fra una posa e l'altra.
_ANCORA_SPALLE = (215, 500)
# Le tre pose a terra hanno ritagli ADERENTI all'inchiostro, come li da'
# `controlla_ricalco.py`: il trionfo e' anche la card, e la schermata di scelta
# vuole ogni disegno ritagliato sull'inchiostro (un margine trasparente lo
# farebbe venire piu' piccolo e scentrato).
_RITAGLI_BAMBINO = {
    "ferma": (187, 20, 430, 780),      # le due mani in alto, gambe unite
    "sale_dx": (822, 18, 430, 780),    # braccio destro teso in alto, ginocchio alzato
    "sale_sx": (1509, 18, 430, 780),   # la specchiata della precedente
    "scivola": (2141, 39, 430, 780),   # braccia tese in alto, gambe che penzolano
    "profilo": (696, 856, 204, 594),   # in piedi a terra, guarda in alto
    "trionfo": (1166, 852, 410, 602),  # braccia a V: la card e la schermata finale
}
# La settima posa del foglio, di tre quarti con le mani sui fianchi, non la usa
# nessuna schermata e quindi non si ritaglia. Il suo rettangolo, se un giorno
# servisse, e' (1818, 854, 267, 604); i due buchi fra braccia e fianchi sono
# sfondo racchiuso e devono restare trasparenti (niente `con_fori`).
# Le quattro pose di spalle, nell'ordine in cui si alternano salendo.
_POSE_SALITA = ("sale_dx", "sale_sx")
# "Distanza grande": la risposta di `aria_dal_bambino` quando cartellino e
# bambino non si sovrappongono nemmeno in verticale, cioe' quando la distanza
# orizzontale fra i due non vuol dire niente. Un numero, non `inf`: qui si
# confrontano pixel interi.
_ARIA_LARGA = 1 << 30
# Scritti guardando il foglio a contatto di `controlla_ricalco.py`, una tinta per
# pannello. Il rosso mattone fa insieme caschetto, imbrago e scarpette: e' un
# tracciato solo e non si separa. Il marrone scuro sono i capelli, le righe del
# caschetto e l'interno della bocca, piu' un filo sottile lungo tutti i
# contorni: per questo `arrampicatore_capelli` resta scuro, vicino al tratto, o
# quel filo si accenderebbe intorno a tutto il bambino.
_RUOLI_BAMBINO = {
    "#1f1613": "tratto",
    "#e7b89a": "arrampicatore_pelle",
    "#dab133": "arrampicatore_maglietta",
    "#325477": "arrampicatore_pantaloni",
    "#903e2d": "arrampicatore_casco",        # caschetto, imbrago, scarpette
    "#592f26": "arrampicatore_capelli",
    "#a09a95": "arrampicatore_sacchetto",
    "#625a58": "arrampicatore_sacchetto_ombra",
}
# Le pose con un BUCO da riempire di bianco: il trionfo per i denti, il profilo
# per il calzino fra pantaloni e scarpa. Guardati ingranditi uno per uno, non
# dedotti: nella posa di tre quarti (non ritagliata) i buchi sono invece sfondo
# fra braccio e fianco, e riempiti di bianco diventerebbero due macchie.
_POSE_CON_FORI = ("profilo", "trionfo")


def _sposta_nuvola_angolo(scena: pygame.Surface, palette: dict) -> None:
    """Cancella la nuvola d'angolo di `cima.svg` e ne ricopia una pulita a
    destra, sulla scena a piena risoluzione (2752x1536), prima di scalarla al
    campo.

    Lavora per RETTANGOLI e non per maschera perche' lo sfondo intorno a ogni
    nuvola e' un `nido_cielo` piatto e uniforme: un rettangolo di sfondo
    incollato sopra un altro rettangolo dello stesso sfondo non lascia nessuna
    giuntura, ed e' esattamente il motivo per cui questa correzione e' sicura
    (non e' un ricalco nuovo, e' una copia-incolla dentro un'area piatta).
    """
    modello = scena.subsurface(_NUVOLA_MODELLO).copy()
    scena.fill(pygame.Color(*palette["nido_cielo"]), _NUVOLA_ANGOLO.inflate(8, 8))
    scena.blit(modello, _NUVOLA_DESTINAZIONE.topleft)


# --- La geometria della parete, funzioni pure di modulo -----------------------------
# Tutte in "larghezze di campo": la parete si scala alla larghezza del campo,
# quindi quella e' l'unita' naturale e non dipende dalla risoluzione. Sono
# pubbliche e pure come `aquila.corsia_y` e `silvia.arrivo_x`, perche' le usano
# il gioco, le rese di controllo e i test -- un test che rifacesse questi conti
# collauderebbe se stesso.

def _alto_foglio(nome: str) -> float:
    largo, alto = _MISURE_FOGLI[nome]
    return alto / largo


def altezza_parete() -> float:
    """Quanto e' alta tutta la parete, in larghezze di campo (~3,90)."""
    return sum(_alto_foglio(n) for n in config.PARETE_FOGLI)


def cima_foglio(nome: str) -> float:
    """Distanza dalla CIMA della parete al bordo alto di quel foglio.

    I fogli sono impilati dal basso in alto (`parete_1` in fondo, col terreno;
    `parete_4` in cima, col cielo), quindi il primo dell'elenco e' l'ultimo a
    partire dall'alto.
    """
    y = 0.0
    for altro in reversed(config.PARETE_FOGLI):
        if altro == nome:
            return y
        y += _alto_foglio(altro)
    raise KeyError(nome)


def giunture() -> tuple[float, ...]:
    """Le tre quote in cui un foglio finisce e comincia il successivo.

    Sono i punti su cui si posa una cengia: la giuntura non si nasconde, si
    trasforma nello stacco fra due strati di roccia.
    """
    return tuple(cima_foglio(n) for n in config.PARETE_FOGLI[:-1])


def y_terreno() -> float:
    """Il filo fra la roccia e l'erba: la base della scala delle prese.

    NON e' dove il bambino appoggia i piedi (per quello c'e' `y_piedi`): e' il
    riferimento da cui si contano le venti prese e su cui si blocca la
    telecamera. Tenerli separati e' cio' che permette di appoggiare i piedi
    sull'erba senza spostare la scala e senza mandare il bambino fuori dal campo
    a 4:3.
    """
    primo = config.PARETE_FOGLI[0]
    return cima_foglio(primo) + config.PARETE_TERRENO_IN_FOGLIO * _alto_foglio(primo)


def y_piedi() -> float:
    """Dove si posano i piedi del bambino quando e' ancora a terra: sull'erba."""
    primo = config.PARETE_FOGLI[0]
    return cima_foglio(primo) + config.PARETE_PIEDI_IN_FOGLIO * _alto_foglio(primo)


def y_bordo() -> float:
    """Il filo della cima, dove aspetta il programmatore."""
    ultimo = config.PARETE_FOGLI[-1]
    return cima_foglio(ultimo) + config.PARETE_BORDO_IN_FOGLIO * _alto_foglio(ultimo)


def passo_prese() -> float:
    """Quanto si sale con una presa. RICAVATO, non scelto: e' la distanza fra il
    terreno e l'ultima presa divisa per il numero di prese."""
    alta = y_terreno() - (y_bordo() + config.PARETE_ULTIMA_SOTTO_BORDO)
    return alta / config.PARETE_PRESE_PER_VETTA


def y_presa(presa: int) -> float:
    """Quota di una presa, in larghezze di campo dalla cima della parete.

    `presa` va da 0 (a terra, non e' una presa vera) a PARETE_PRESE_PER_VETTA.
    """
    return y_terreno() - presa * passo_prese()


def x_presa(presa: int) -> float:
    """Ascissa di una presa, in frazioni della larghezza del campo."""
    if presa <= 0:
        return config.PARETE_TERRA_X
    xs = config.PARETE_PRESE_X
    return xs[(presa - 1) % len(xs)]


def scorrimento(presa: int, alto_campo: float) -> float:
    """Dove sta la telecamera quando il bambino e' a quella presa.

    Torna la quota della parete che cade sul bordo ALTO del campo, in larghezze
    di campo. `alto_campo` e' l'altezza del campo nella stessa unita' (cioe'
    campo.height / campo.width).

    Il bambino resta a `PARETE_BAMBINO_NEL_CAMPO` dell'altezza del campo, tranne
    ai due estremi: li' la telecamera si blocca contro il fondo e contro la cima
    della parete, ed e' il bambino a spostarsi da quella quota. E' giusto cosi':
    a finire e' il muro, non l'inquadratura.
    """
    grezzo = y_presa(presa) - config.PARETE_BAMBINO_NEL_CAMPO * alto_campo
    return max(0.0, min(max(0.0, altezza_parete() - alto_campo), grezzo))


class PiccoloArrampicatore(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        # Dov'e' il bambino: 0 = a terra, 1..20 = sulle prese. La lettera sta
        # sempre sulla presa SUCCESSIVA, cioe' quella che deve ancora afferrare.
        self.presa = 0
        self.carattere: str | None = None
        self.eta = 0.0                  # secondi da quando la lettera e' leggibile
        # Fase del MOVIMENTO, indipendente da quella della partita:
        #   "ferma"  il bambino e' appeso alla sua presa: la lettera si legge
        #   "muove"  sta salendo o scendendo, e con lui scorre la parete
        self.fase_salita = "ferma"
        self.t_salita = 0.0
        self.da_presa = 0
        self.a_presa = 0
        self.scende = False             # l'ultimo movimento era una discesa
        self.prese_totali = 0
        self.vette = 0                  # quante volte si e' arrivati in cima
        self.punteggio = 0
        self.vite = config.PARETE_VITE
        # La velocita' in corso: parte da quella dell'educatrice e sale a ogni
        # sfida, dentro la partita. Non si riscrive nelle impostazioni.
        self.velocita = self._velocita_impostata()
        # "intro" | "pronti" | "gioca" | "vetta" | "sfida" | "finito"
        self.fase = "intro"
        self.battuta = 0                # quale riga del dialogo si sta dicendo
        self.t_fase = 0.0
        self.record_battuto = False
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        self._font_lettera: pygame.font.Font | None = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        # Gli asset si caricano QUI, prima di parlare, e non al primo `disegna`.
        # Sono sette fogli e la prima volta costano ~2,4 s: parlando prima, la
        # battuta partiva a schermata ancora vecchia e finiva mezza detta quando
        # il gioco compariva (segnalato da Riccardo il 2 settembre 2026). Non e'
        # un dettaglio di questo gioco soltanto -- e' che gli altri sette hanno
        # meno asset e il difetto non si vedeva. Adesso l'attesa sta PRIMA della
        # voce: si sente il suono di cambio schermata, la scena si prepara, e la
        # battuta comincia col primo fotogramma nuovo.
        self._prepara_asset(self.app.schermo.get_size())
        if self.fase == "intro":
            self._parla(self._slug_battuta())

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- il dialogo ---------------------------------------------------------------
    # Le tre battute d'ingresso e le due della cima passano UNA ALLA VOLTA, con la
    # barra spaziatrice o da sole quando la voce ha finito. Non e' una scelta di
    # ritmo: il canale voce e' monofonico e accoda una sola clip in piu' (vedi
    # CLAUDE.md), quindi tre battute mandate insieme taglierebbero le prime due.
    _BATTUTE = {
        "intro": (
            (config.PARETE_INTRO_1, config.PARETE_SLUG_INTRO_1, "programmatore"),
            (config.PARETE_INTRO_2, config.PARETE_SLUG_INTRO_2, "bambino"),
            (config.PARETE_INTRO_3, config.PARETE_SLUG_INTRO_3, "programmatore"),
        ),
        "vetta": (
            (config.PARETE_VETTA_1, config.PARETE_SLUG_VETTA_1, "programmatore"),
            (config.PARETE_VETTA_2, config.PARETE_SLUG_VETTA_2, "bambino"),
        ),
    }

    def battute(self) -> tuple:
        """Le battute della fase parlata corrente, o vuoto se non ce ne sono."""
        return self._BATTUTE.get(self.fase, ())

    def battuta_corrente(self):
        """(testo, slug, chi parla) della battuta in corso, o None."""
        righe = self.battute()
        return righe[self.battuta] if self.battuta < len(righe) else None

    def _slug_battuta(self) -> str:
        corrente = self.battuta_corrente()
        return corrente[1] if corrente else ""

    def _avanza_battuta(self) -> None:
        """Alla battuta dopo; finite, si passa alla fase seguente."""
        self.battuta += 1
        if self.battuta_corrente() is not None:
            self._parla(self._slug_battuta())
            return
        if self.fase == "intro":
            self._vai_a_pronti()
        else:
            self._vai_a_sfida()

    # --- velocita' ------------------------------------------------------------------
    # La velocita' IN CORSO vive in `self.velocita` e non si rilegge dalle
    # impostazioni: dalla seconda tornata sale da sola, e il pulsante acceso e' il
    # modo in cui il bambino se ne accorge. E' il modello di lupo, Silvia e pastore.
    def _nome_velocita(self) -> str:
        return self.velocita

    def _velocita_impostata(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.PARETE_VELOCITA else config.PARETE_VELOCITA_DEFAULT

    def _prossima_velocita(self) -> str | None:
        """La velocita' dopo questa, o None se e' gia' l'ultima (li' si smette)."""
        i = _VELOCITA_ORDINE.index(self.velocita)
        return _VELOCITA_ORDINE[i + 1] if i + 1 < len(_VELOCITA_ORDINE) else None

    def _preset(self) -> dict:
        return config.PARETE_VELOCITA[self._nome_velocita()]

    def _punti_presa(self) -> int:
        return config.PARETE_PUNTI_PRESA.get(
            self._nome_velocita(),
            config.PARETE_PUNTI_PRESA[config.PARETE_VELOCITA_DEFAULT],
        )

    def _imposta_velocita(self, nome: str) -> None:
        """Cambio chiesto dall'educatrice coi tre pulsanti: questo si', si salva."""
        if nome == self.velocita and nome == self.app.impostazioni.velocita_gioco:
            return
        self.velocita = nome
        self.salva_velocita(nome)

    # --- geometria ------------------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.PARETE_FRAZIONE_CAMPO, size)

    @staticmethod
    def unita(campo: pygame.Rect) -> float:
        """Quanti pixel vale una "larghezza di campo" della parete.

        Le quote della parete (prese, giunture, terreno) sono in larghezze di
        campo, e fino al 7 novembre 2026 lo erano davvero. Ora l'inquadratura e'
        avvicinata di `PARETE_INGRANDIMENTO`: parete, appigli, bambino e
        programmatore crescono insieme, e il cartellino della lettera no, perche'
        si misura sul campo vero. Ingrandire solo il bambino non andava: le sue
        mani, che la posa "ferma" tiene sull'appiglio successivo, l'avrebbero
        superato (`note/giochi/parete.md`, 7 novembre 2026).

        Le ascisse invece restano frazioni del campo vero (`punto_parete`): i
        fogli si allargano oltre i bordi e il ritaglio del campo li taglia ai
        lati, ma le prese restano dove stavano, cosi' fra una presa a sinistra e
        il bordo resta lo spazio per il cartellino.
        """
        return campo.width * config.PARETE_INGRANDIMENTO

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _corpo_lettera(self, size) -> int:
        """Il corpo della lettera: il MINIMO fra una frazione dell'altezza dello
        schermo (come in tutti gli altri giochi) e una della larghezza del campo.

        A 16:9 le due danno lo stesso numero al pixel, e la seconda non fa
        niente. Serve alle proporzioni piu' strette: li' il campo si stringe in
        larghezza mentre il corpo, legato all'altezza, non si stringe -- e a 4:3
        il cartellino arrivava a toccare il bambino di 4 px nelle transizioni in
        cui la presa da prendere sta a sinistra. Misurato, non stimato: e' il
        motivo per cui la seconda frazione vale 0,120 e non un numero tondo.
        """
        campo = self._campo(size)
        return min(tema.px_da_frazione(size[1], config.FRAZIONE_FONT_PARETE_LETTERA),
                   tema.px_da_frazione(campo.width,
                                       config.FRAZIONE_FONT_PARETE_LETTERA_LARGA))

    def _avanzamento(self) -> float:
        """Da 0 (il bambino e' ancora alla presa di partenza) a 1 (e' arrivato)."""
        if self.fase_salita == "ferma":
            return 1.0
        durata = config.PARETE_SALITA_S
        return 1.0 if durata <= 0 else min(1.0, self.t_salita / durata)

    def scorrimento_ora(self, campo: pygame.Rect) -> float:
        """La quota della parete che cade sul bordo alto del campo, adesso.

        Durante un movimento interpola fra la posizione di partenza e quella
        d'arrivo; da fermi le due coincidono e non c'e' nessuno scorrimento.
        """
        alto = campo.height / self.unita(campo)
        da = scorrimento(self.da_presa, alto)
        a = scorrimento(self.a_presa, alto)
        return da + (a - da) * self._avanzamento()

    def punto_parete(self, campo: pygame.Rect, x: float, y: float) -> tuple[int, int]:
        """Un punto della parete (frazione di larghezza, quota) portato a schermo."""
        return (campo.left + int(x * campo.width),
                campo.top + int((y - self.scorrimento_ora(campo)) * self.unita(campo)))

    def presa_rect(self, campo: pygame.Rect, presa: int) -> pygame.Rect:
        """Dove sta a schermo l'appiglio di quella presa."""
        img = self._pezzi[self._nome_appiglio(presa)]
        return img.get_rect(center=self.punto_parete(campo, x_presa(presa),
                                                     y_presa(presa)))

    def _nome_appiglio(self, presa: int) -> str:
        return _APPIGLI[(presa - 1) % len(_APPIGLI)]

    def altezza_ora(self) -> float:
        """La quota del bambino adesso, interpolata durante il movimento."""
        da, a = y_presa(self.da_presa), y_presa(self.a_presa)
        return da + (a - da) * self._avanzamento()

    def x_ora(self) -> float:
        da, a = x_presa(self.da_presa), x_presa(self.a_presa)
        return da + (a - da) * self._avanzamento()

    def bambino_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Dove va posato il bambino, a terra o appeso alla parete.

        Sulla parete l'ancora e' il punto dei PIEDI, non il centro del
        ritaglio: i piedi devono appoggiare sull'appiglio della presa che il
        bambino gia' TIENE (`self.presa`, quello senza lettera -- il
        bersaglio con la lettera e' un gradino piu' in su). E' la correzione
        di un primo giro che ancorava le MANI alla presa e lasciava i piedi
        pendere dalla sagoma, quasi due gradini piu' in basso di qualunque
        appiglio (segnalato da Riccardo, 2 settembre 2026, col mock: una freccia
        sull'appiglio gia' disegnato, "va messo qui", non un gradino nuovo
        sotto i piedi). Con l'ancora ai piedi le mani, che il
        ricalco disegna tese in alto, arrivano da sole vicino al prossimo
        appiglio: e' il gesto di chi sta su un gradino e allunga il braccio
        al successivo, senza bisogno di un secondo calcolo apposta.
        """
        img = self._pezzi[self._posa_bambino()]
        rect = img.get_rect()
        if self.presa <= 0 and self.fase_salita == "ferma":
            rect.centerx = campo.left + int(config.PARETE_TERRA_X * campo.width)
            rect.bottom = self.punto_parete(campo, config.PARETE_TERRA_X,
                                            y_piedi())[1]
            return rect
        piedi = self.punto_parete(
            campo, self.x_ora(),
            self.altezza_ora() + config.PARETE_PIEDI_SOPRA_PRESA)
        rect.centerx = piedi[0]
        rect.bottom = piedi[1]
        return rect

    def _posa_bambino(self) -> str:
        if self.presa <= 0 and self.fase_salita == "ferma":
            return "profilo"
        if self.fase_salita == "muove":
            return "scivola" if self.scende else _POSE_SALITA[self.a_presa % 2]
        return "ferma"

    # --- la schermata della cima ------------------------------------------------
    def sulla_cima(self) -> bool:
        """Se la scena da disegnare e' la CIMA e non la parete.

        Sono le due fasi che vengono dopo le venti prese: la battuta del
        programmatore e l'invito a ripartire. Nella seconda la scena resta quella
        della prima, come nel pastore col maglione -- e' il premio, non si toglie
        di mezzo appena detto.
        """
        return self.fase in ("vetta", "sfida")

    def cima_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Dove finisce a schermo il foglio della cima.

        Scalato alla LARGHEZZA del campo, quindi piu' alto di lui: sborda sopra
        (altro cielo) e sotto (altra roccia), e il ritaglio del campo li taglia.
        L'ancoraggio non e' un bordo ma il PIANO della piattaforma, che e' l'unica
        cosa che deve cadere dove dico -- e' li' che stanno in piedi i due.

        Puramente geometrico: non dipende dagli asset gia' caricati, cosi' lo
        possono chiamare `_prepara_asset` e i test.
        """
        largo, alto = _FOGLIO_CIMA_MISURA
        altezza = int(campo.width * alto / largo)
        piano = campo.top + int(campo.height * config.PARETE_CIMA_IN_CAMPO)
        return pygame.Rect(campo.left,
                           piano - int(altezza * config.PARETE_CIMA_LINEA),
                           campo.width, altezza)

    def punto_cima(self, campo: pygame.Rect, frazioni) -> tuple[int, int]:
        scena = self.cima_rect(campo)
        return (scena.left + int(frazioni[0] * scena.width),
                scena.top + int(frazioni[1] * scena.height))

    def cima_bambino_rect(self, campo: pygame.Rect) -> pygame.Rect:
        img = self._pezzi["cima_bambino"]
        rect = img.get_rect()
        rect.centerx, rect.bottom = self.punto_cima(campo, config.PARETE_CIMA_BAMBINO)
        return rect

    def programmatore_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Il programmatore che aspetta: sul filo della parete mentre si sale,
        in piedi sulla piattaforma una volta arrivati."""
        if self.sulla_cima():
            img = self._pezzi["cima_programmatore"]
            rect = img.get_rect()
            rect.centerx, rect.bottom = self.punto_cima(
                campo, config.PARETE_CIMA_PROGRAMMATORE)
            return rect
        img = self._pezzi["programmatore"]
        rect = img.get_rect()
        punto = self.punto_parete(campo, config.PARETE_PROGRAMMATORE_X, y_bordo())
        rect.centerx = punto[0]
        rect.bottom = punto[1]
        return rect

    def prese_visibili(self, campo: pygame.Rect) -> tuple[int, ...]:
        """Le prese che cadono dentro il campo, bordi compresi.

        Serve a non disegnare venti appigli quando se ne vedono tre, ed e'
        pubblica perche' la collauda un test: che nell'inquadratura ce ne stiano
        due o tre e' la richiesta di Riccardo, non un dettaglio.
        """
        alto = campo.height / self.unita(campo)
        cima = self.scorrimento_ora(campo)
        dentro = []
        for presa in range(1, config.PARETE_PRESE_PER_VETTA + 1):
            if cima <= y_presa(presa) <= cima + alto:
                dentro.append(presa)
        return tuple(dentro)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap)."""
        larghezza, altezza = size
        banda = widget.riquadro(config.PARETE_FRAZIONE_BARRA_VITE, size)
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

    # --- asset ----------------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        campo = self._campo(size)
        unita = self.unita(campo)
        ingrandimento = config.PARETE_INGRANDIMENTO
        pezzi: dict[str, pygame.Surface] = {}

        # I quattro fogli della parete, ognuno scalato alla larghezza del campo e
        # posato su un fondo pieno del colore della roccia: sono disegni a pieno
        # foglio senza sfondo da tenere trasparente, e cosi' si blittano senza
        # alfa. Il fondo e' `parete` e non il bianco degli altri giochi -- se una
        # frangia trasparente restasse, deve tornare roccia, non una riga chiara.
        for nome in config.PARETE_FOGLI:
            intero = grafica.foglio(
                nome, _RUOLI_FOGLI[nome], P, {"scena": (0, 0, *_MISURE_FOGLI[nome])},
                _MISURE_FOGLI[nome], chiave_palette=f"parete-{nome}",
            )["scena"]
            pezzi[nome] = grafica.su_fondo(
                grafica.scala_a_larghezza(intero, int(unita)), P["parete"]
            ).convert_alpha()

        # Le cenge. `togli_sfondo` e non `chiudi_fori`: qui il bianco non e' un
        # buco interno da riempire, e' lo sfondo del foglio -- l'unico dei sette
        # ricalchi in cui Inkscape non l'ha tolto. Si toglie cio' che e' collegato
        # al bordo del ritaglio, cioe' il bianco sopra e sotto il gradino, e il
        # gradino resta intero perche' non e' bianco.
        # La cima: stesso trattamento dei quattro pannelli (scena intera, scalata
        # alla larghezza del campo, posata su un fondo pieno). Le due nuvole sono
        # aree chiuse trasparenti e le richiude `chiudi_fori` col bianco; il fondo
        # sotto e' `nido_cielo` e non `parete`, perche' qui la tinta che tocca i
        # bordi in alto e' il cielo.
        cima = grafica.foglio(
            _FOGLIO_CIMA, _RUOLI_CIMA, P, _RITAGLI_CIMA, _FOGLIO_CIMA_MISURA,
            chiave_palette="parete-cima",
            con_fori=tuple(_RITAGLI_CIMA), colore_fori=P["neve"],
        )["cima"]
        # `su_fondo` qui e' la stessa trappola gia' vista in `pascolo.svg` (nota
        # in `note/giochi.md`, 1 settembre 2026): le nuvole del ricalco sono
        # TRE, ma solo due sono aree chiuse -- la terza sfiora il bordo
        # sinistro del foglio, quindi `chiudi_fori` la lascia apposta
        # trasparente (tocca il bordo = sfondo, per lei). Chiudendo `con_fori`
        # sulle due chiuse e poi posando su un fondo `nido_cielo`, quella
        # terza nuvola restava trasparente e mostrava il cielo sotto: una
        # nuvola azzurra invece che bianca. E' comunque una nuvola, non un
        # lembo di cielo: il fondo va chiuso con lo stesso `neve` di
        # `chiudi_fori`, non con `nido_cielo`.
        scena_cima = grafica.su_fondo(cima, P["neve"])
        _sposta_nuvola_angolo(scena_cima, P)
        pezzi["cima"] = grafica.scala_a_larghezza(
            scena_cima, campo.width).convert_alpha()

        cenge = grafica.foglio(
            _FOGLIO_CENGE, _RUOLI_CENGE, P, _RITAGLI_CENGE, _FOGLIO_CENGE_MISURA,
            chiave_palette="parete-cenge",
        )
        for nome in _CENGE:
            pezzi[nome] = grafica.scala_a_larghezza(
                grafica.togli_sfondo(cenge[nome], (P["neve"],)), int(unita)
            ).convert_alpha()

        appigli = grafica.foglio(
            _FOGLIO_APPIGLI, _RUOLI_APPIGLI, P, _RITAGLI_APPIGLI,
            _FOGLIO_APPIGLI_MISURA, chiave_palette="parete-appigli",
            # I tre ritagli sono ben distanziati sul foglio, ma la riga sotto ha
            # crepe e ciuffi: `ripulisci` tiene solo la componente piu' grande di
            # ogni rettangolo, cosi' nessuno si porta dentro una briciola.
            ripulisci=_APPIGLI,
        )
        largo_appiglio = max(4, int(unita * config.PARETE_FRAZIONE_APPIGLIO))
        for nome in _APPIGLI:
            pezzi[nome] = grafica.scala_a_larghezza(
                appigli[nome], largo_appiglio).convert_alpha()

        bambino = grafica.foglio(
            _FOGLIO_BAMBINO, _RUOLI_BAMBINO, P, _RITAGLI_BAMBINO,
            _FOGLIO_BAMBINO_MISURA, chiave_palette="parete-bambino",
            # I denti del trionfo e il calzino del profilo sono aree chiuse
            # trasparenti: il ricalco ha tolto il bianco ovunque, come sempre
            # (vedi `_POSE_CON_FORI`).
            con_fori=_POSE_CON_FORI, colore_fori=P["neve"],
        )
        alto_bambino = max(
            4, int(campo.height * config.PARETE_FRAZIONE_BAMBINO * ingrandimento))
        for nome in ("ferma", "sale_dx", "sale_sx", "scivola"):
            pezzi[nome] = grafica.scala_ad_altezza(
                bambino[nome], alto_bambino).convert_alpha()
        # A terra il bambino aspetta proprio SOTTO la prima presa. Il bambino si
        # scala sull'altezza del campo e il passo fra le prese sulla larghezza,
        # quindi a 4:3 il caschetto arrivava a toccare l'appiglio (2 px gia' con
        # l'inquadratura di prima, 3 con quella avvicinata). Un freno: non piu'
        # alto dello spazio fra l'erba e l'appiglio, meno un filo d'aria. A 16:9
        # lo spazio avanza di ~100 px e il freno non fa niente. Il ritaglio del
        # profilo e' aderente, quindi la sua altezza e' quella dell'inchiostro.
        appiglio = pezzi[_APPIGLI[0]]           # quello della presa 1
        sotto_appiglio = appiglio.get_bounding_rect().bottom - appiglio.get_height() / 2
        spazio = ((y_piedi() - y_presa(1)) * unita - sotto_appiglio
                  - campo.height * config.PARETE_TERRA_ARIA)
        pezzi["profilo"] = grafica.scala_ad_altezza(
            bambino["profilo"],
            max(4, int(min(campo.height * config.PARETE_FRAZIONE_BAMBINO_TERRA
                           * ingrandimento, spazio))),
        ).convert_alpha()
        # Il bambino delle schermate parlate e di quella finale: due misure sue,
        # perche' li' non c'e' nessun campo a cui rapportarsi.
        pezzi["intro_bambino"] = grafica.scala_ad_altezza(
            bambino["profilo"], max(4, int(size[1] * config.PARETE_INTRO_ALTEZZA))
        ).convert_alpha()
        pezzi["finale"] = grafica.scala_ad_altezza(
            bambino["trionfo"], max(4, int(size[1] * config.PARETE_ALTEZZA_FINALE))
        ).convert_alpha()
        # La vita e' la faccia del bambino in miniatura: si riusa il trionfo, che
        # e' la posa piu' compatta e riconoscibile delle sette.
        pezzi["vita"] = grafica.scala_per_contenere(
            bambino["trionfo"],
            int(size[1] * config.PARETE_FRAZIONE_BARRA_VITE[3] * 0.80),
        ).convert_alpha()

        # Il programmatore NON e' un asset nuovo: e' l'avatar gia' nel repo, con
        # la sua palette dedicata (`tema.palette_programmatore`), la stessa che lo
        # disegna nei Crediti. Ridisegnarlo per questo gioco avrebbe prodotto due
        # programmatori diversi nella stessa app.
        # `superficie_avatar` scala per CONTENERE in un quadrato di quel lato, e
        # il programmatore e' piu' alto che largo: passargli l'altezza voluta da'
        # gia' l'altezza voluta, senza una seconda scalatura.
        pezzi["programmatore"] = avatar.superficie_avatar(
            "programmatore",
            max(4, int(campo.height * config.PARETE_FRAZIONE_PROGRAMMATORE
                       * ingrandimento)),
        ).convert_alpha()
        pezzi["intro_programmatore"] = avatar.superficie_avatar(
            "programmatore", max(4, int(size[1] * config.PARETE_INTRO_ALTEZZA)),
        ).convert_alpha()
        # I due sulla cima: si misurano in altezze della SCENA e non del campo,
        # perche' li' quello che decide quanto sono grandi e' il disegno sotto.
        alta_cima = self.cima_rect(campo).height
        pezzi["cima_bambino"] = grafica.scala_ad_altezza(
            bambino["trionfo"],
            max(4, int(alta_cima * config.PARETE_CIMA_ALTEZZA_BAMBINO)),
        ).convert_alpha()
        pezzi["cima_programmatore"] = avatar.superficie_avatar(
            "programmatore",
            max(4, int(alta_cima * config.PARETE_CIMA_ALTEZZA_PROGRAMMATORE)),
        ).convert_alpha()

        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        self._pezzi = pezzi
        self._misura = size

    # --- eventi -----------------------------------------------------------------------
    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): il carattere da battere adesso."""
        return self.carattere

    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "finito":
            self.gestisci_evento_fine(evento)
            return
        barra = evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE
        if self.fase in ("intro", "vetta"):
            # La barra salta avanti di una battuta: chi le ha gia' sentite non
            # deve riascoltarle per intero a ogni partita.
            if barra:
                self._avanza_battuta()
            return
        if self.fase == "pronti":
            if barra:
                self._comincia()
            return
        if self.fase == "sfida":
            # Qui la BARRA riparte e Esc esce: Esc pero' lo intercetta `main.py`
            # prima di arrivare qui, e va bene -- il record e' gia' stato salvato
            # entrando in "vetta".
            if barra:
                self._riparti()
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
            # La barra spaziatrice arriva anche come TEXTINPUT (" "): senza questo
            # scarto verrebbe letta come una lettera sbagliata.
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase != "gioca" or self.fase_salita != "ferma" or self.carattere is None:
            # Mentre il bambino si muove non c'e' nessuna lettera leggibile, e un
            # tasto premuto li' non toglie ne' assegna nulla.
            return
        # Confronto ESATTO, maiuscola compresa (decisione di Riccardo, 29 agosto
        # 2026, valida per tutti i giochi). Una lettera maiuscola e' un tasto che
        # si preme col MAIUSC: se il bersaglio e' "A", premere "a" e' un errore, e
        # viceversa. Nessun `.lower()` da nessuna delle due parti.
        if carattere != self.carattere:
            self._sbaglia()
            return
        self._sale()

    # --- il ciclo dell'arrampicata ------------------------------------------------------
    def _accendi_lettera(self) -> None:
        """Mette la lettera sulla presa SUCCESSIVA e la legge a voce.

        Si chiama solo a bambino fermo: e' la regola del bersaglio fermo, la
        lettera non compare mai mentre qualcosa si muove.
        """
        self.carattere = self.estrai_carattere()
        self.eta = 0.0
        slugs = slugs_lettera(self.carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    def _muovi(self, verso: int) -> None:
        """Fa partire il movimento di una presa, in su o in giu'.

        La lettera si spegne QUI e si riaccende solo a movimento finito: e' il
        momento in cui la parete scorre, e su qualcosa che si muove non si legge.
        """
        self.carattere = None
        self.eta = 0.0
        self.da_presa = self.presa
        self.a_presa = max(0, min(config.PARETE_PRESE_PER_VETTA, self.presa + verso))
        self.scende = verso < 0
        self.presa = self.a_presa
        self.fase_salita = "muove"
        self.t_salita = 0.0
        if config.RIDUCI_MOVIMENTO:
            self._fine_movimento()

    def _fine_movimento(self) -> None:
        self.da_presa = self.a_presa
        self.fase_salita = "ferma"
        self.t_salita = 0.0
        if self.presa >= config.PARETE_PRESE_PER_VETTA:
            self._traguardo()
            return
        if self.fase == "gioca":
            self._accendi_lettera()

    def _sale(self) -> None:
        """Lettera giusta: una presa piu' in su, e la parete scorre con lui."""
        self.prese_totali += 1
        self.punteggio += self._punti_presa()
        self.app.suoni.riproduci("gioco_preso")
        self._muovi(+1)

    def _sbaglia(self) -> None:
        """Lettera sbagliata: una vita in meno E una presa in meno.

        E' la regola che distingue questo gioco dagli altri sette, e va nei due
        ordini giusti: prima si scende (cosi' la discesa si vede anche quando era
        l'ultima vita), poi si scala la vita. Alla presa 0 non si scende sotto --
        e' gia' a terra -- ma la vita si perde lo stesso.
        """
        self.app.suoni.riproduci("gioco_sbagliato")
        self._muovi(-1)
        if config.PARETE_VITA_SU_ERRORE:
            self._perdi_vita()

    def _scaduto(self) -> None:
        """Il timer nascosto e' finito: costa esattamente come un errore."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._muovi(-1)
        self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    # --- i passaggi di fase --------------------------------------------------------------
    def _parla(self, *slugs: str) -> None:
        self.t_fase = 0.0
        if slugs and slugs[0]:
            self.app.suoni.annuncia(*slugs)

    def _attesa_voce(self, *slugs: str) -> float:
        """Quanto dura la battuta, piu' un margine. Se le clip non ci sono ancora
        (`durata_voce` torna 0) resta il solo margine, e la fase passa comunque:
        una schermata che non avanza sarebbe molto peggio di una che avanza in
        fretta."""
        return self.app.suoni.durata_voce(*slugs) + config.PARETE_ATTESA_VOCE_S

    def _vai_a_pronti(self) -> None:
        self.fase = "pronti"
        self._parla(config.PARETE_SLUG_PRONTI)

    def _comincia(self) -> None:
        self.fase = "gioca"
        self.fase_salita = "ferma"
        self._accendi_lettera()

    def _traguardo(self) -> None:
        """Venti prese: il bambino e' in cima e il programmatore lo aspetta.

        Il record si registra QUI, non solo a vite finite: Esc lo intercetta
        `main.py` prima delle scene, quindi aspettare `_finisci()` vorrebbe dire
        buttare via il punteggio di chi esce dalla schermata della sfida.
        """
        self.vette += 1
        self.punteggio += config.PARETE_BONUS_VETTA
        self.fase = "vetta"
        self.battuta = 0
        self.carattere = None
        self.eta = 0.0
        self._salva_record()
        self._parla(self._slug_battuta())

    def _vai_a_sfida(self) -> None:
        self.fase = "sfida"
        self._parla(config.PARETE_SLUG_SFIDA)

    def _riparti(self) -> None:
        """Nuova salita, un gradino piu' veloce: il bambino torna a terra,
        punteggio e vite no.

        La salita e' un GRADINO DELLA SCALA (lento -> medio -> veloce), non una
        limatura percentuale: cosi' si sente e soprattutto SI VEDE, perche' il
        pulsante acceso si sposta e la voce dice la velocita' nuova. E' il modello
        di lupo, Silvia e pastore. Arrivati alla velocita' piu' alta la scala
        finisce ma le tornate no.

        La salita NON si persiste: sta in `self.velocita`, dentro la partita.
        """
        prossima = self._prossima_velocita()
        if prossima is not None:
            self.velocita = prossima
            self.app.suoni.annuncia(prossima, fallback="cambio_schermata")
        self.presa = 0
        self.da_presa = 0
        self.a_presa = 0
        self.scende = False
        self.fase = "gioca"
        self.fase_salita = "ferma"
        self._accendi_lettera()

    def _salva_record(self) -> None:
        """Il punteggio nel profilo. Idempotente: `registra_record_gioco` aggiorna
        solo se il punteggio e' maggiore, quindi chiamarla a ogni vetta E a fine
        partita e' sicuro."""
        if self.app.profilo_attivo is None:
            return
        if profili.registra_record_gioco(
            self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
        ):
            self.record_battuto = True
        self.app.salva_profilo_attivo()

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.carattere = None
        self._salva_record()
        self.annuncia_fine()

    # --- aggiornamento ----------------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase == "finito":
            return
        if self.fase in ("intro", "vetta"):
            # Le battute passano da sole quando la voce ha finito. La scena sotto
            # resta FERMA: non c'e' niente da aggiornare.
            self.t_fase += dt
            if self.t_fase >= self._attesa_voce(self._slug_battuta()):
                self._avanza_battuta()
            return
        if self.fase != "gioca":
            # "pronti" e "sfida": la schermata resta ferma finche' non si preme la
            # barra spaziatrice.
            return
        if self.fase_salita == "muove":
            self.t_salita += dt
            if self.t_salita >= config.PARETE_SALITA_S:
                self._fine_movimento()
            return
        if self.carattere is None:
            return
        self.eta += dt
        if self.eta >= self._preset()["tempo_visibile_s"]:
            self._scaduto()

    # --- disegno -----------------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        P = tema.PALETTE_GIOCO
        superficie.fill(P["sfondo"])
        self._prepara_asset(superficie.get_size())
        if self.fase == "finito":
            self._disegna_finito(superficie)
            return
        if self.fase == "intro":
            self._disegna_intro(superficie)
            return
        self._disegna_header(superficie)
        campo = self._campo(superficie.get_size())
        raggio = max(6, int(campo.height * 0.04))
        # Il fondo del campo e' la ROCCIA e non il cielo degli altri sette: qui a
        # riempire l'inquadratura e' la parete, e negli angoli arrotondati
        # resterebbe scoperto un filo di `sfondo`.
        pygame.draw.rect(superficie, P["parete"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        if self.sulla_cima():
            self._disegna_cima(superficie, campo)
        else:
            self._disegna_parete(superficie, campo)
            self._disegna_appigli(superficie, campo)
            self._disegna_programmatore(superficie, campo)
            self._disegna_bambino(superficie, campo)
            self._disegna_cartello(superficie, campo)
        if self.fase == "vetta":
            self._disegna_fumetto(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.PARETE_ISTRUZIONI_PRONTI)
        elif self.fase == "sfida":
            self._disegna_sfida(superficie, campo)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        font, titolo, badge = self.intestazione((larghezza, altezza))
        widget.disegna_testo(superficie, TITOLO_GIOCO.upper(), font, P["testo"],
                             titolo.topleft)
        img = self.app.font_corpo.render(f"PUNTI {self.punteggio}", True,
                                         P["testo_accento"])
        pad = int(altezza * 0.012)
        pygame.draw.rect(superficie, P["accento"], badge, border_radius=badge.height // 2)
        pygame.draw.rect(superficie, P["bordo"], badge, width=max(3, pad // 2),
                         border_radius=badge.height // 2)
        superficie.blit(img, img.get_rect(center=badge.center))

    def intestazione(self, size) -> tuple[pygame.font.Font, pygame.Rect, pygame.Rect]:
        """Corpo e rettangolo del titolo, e rettangolo del badge PUNTI.

        Il titolo parte da 0,24 della larghezza come negli altri nove giochi, ma
        "IL PICCOLO ARRAMPICATORE" e' il piu' lungo dei dieci: a 4:3, o con
        Luciole e DejaVu che sono piu' larghi, finiva sotto il badge (gia' col
        titolo di prima, che era piu' lungo ancora). Quindi tiene il corpo di
        sempre finche' ci sta, e se no scende di un pixel alla volta finche' non
        si ferma prima del badge, restando centrato sulla riga di sempre.
        Pubblico perche' lo usano il disegno e il test: una formula sola.
        """
        larghezza, altezza = size
        pad = int(altezza * 0.012)
        badge = pygame.Rect((0, 0), self.app.font_corpo.size(f"PUNTI {self.punteggio}"))
        badge.inflate_ip(pad * 4, pad * 2)
        badge.topright = (int(larghezza * 0.97), int(altezza * 0.018))
        sinistra = int(larghezza * 0.24)
        spazio = badge.left - pad * 2 - sinistra
        testo = TITOLO_GIOCO.upper()
        font = self.app.font_corpo
        px = tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO)
        while font.size(testo)[0] > spazio and px > 8:
            px -= 1
            font = tema.crea_font(px)
        alto = (int(altezza * 0.022)
                + (self.app.font_corpo.get_height() - font.get_height()) // 2)
        titolo = pygame.Rect((sinistra, alto), font.size(testo))
        return font, titolo, badge

    def _disegna_parete(self, superficie, campo: pygame.Rect) -> None:
        """I quattro fogli impilati, piu' una cengia su ognuna delle tre giunture.

        Si disegna solo cio' che tocca il campo: la parete e' alta ~3,9 larghezze
        e a schermo se ne vede meno di un terzo.
        """
        cima = self.scorrimento_ora(campo)
        unita = self.unita(campo)
        for nome in config.PARETE_FOGLI:
            img = self._pezzi[nome]
            y = campo.top + int((cima_foglio(nome) - cima) * unita)
            if y > campo.bottom or y + img.get_height() < campo.top:
                continue
            # centrato: con l'inquadratura avvicinata il foglio e' piu' largo del
            # campo, e il ritaglio ne taglia una fascia uguale per lato
            superficie.blit(img, (campo.centerx - img.get_width() // 2, y))
        for nome, quota in zip(_CENGE, giunture()):
            img = self._pezzi[nome]
            rect = img.get_rect()
            rect.centerx = campo.centerx
            rect.centery = campo.top + int((quota - cima) * unita)
            if rect.bottom < campo.top or rect.top > campo.bottom:
                continue
            superficie.blit(img, rect.topleft)

    def _disegna_cima(self, superficie, campo: pygame.Rect) -> None:
        """La scena finale: la piattaforma, il bambino appena risalito e il
        programmatore che lo aspettava.

        Il bambino e' nella posa del TRIONFO, braccia alzate: e' la stessa della
        card, ed e' l'unica delle sette che dice "ce l'ha fatta" senza parole.
        """
        superficie.blit(self._pezzi["cima"], self.cima_rect(campo).topleft)
        superficie.blit(self._pezzi["cima_bambino"],
                        self.cima_bambino_rect(campo).topleft)
        superficie.blit(self._pezzi["cima_programmatore"],
                        self.programmatore_rect(campo).topleft)

    def _disegna_appigli(self, superficie, campo: pygame.Rect) -> None:
        for presa in self.prese_visibili(campo):
            img = self._pezzi[self._nome_appiglio(presa)]
            superficie.blit(img, self.presa_rect(campo, presa).topleft)

    def _disegna_programmatore(self, superficie, campo: pygame.Rect) -> None:
        rect = self.programmatore_rect(campo)
        if rect.bottom < campo.top or rect.top > campo.bottom:
            return
        superficie.blit(self._pezzi["programmatore"], rect.topleft)

    def _disegna_bambino(self, superficie, campo: pygame.Rect) -> None:
        superficie.blit(self._pezzi[self._posa_bambino()],
                        self.bambino_rect(campo).topleft)

    def presa_bersaglio(self) -> int:
        """La presa su cui sta la lettera: quella che deve ancora afferrare."""
        return min(config.PARETE_PRESE_PER_VETTA, self.presa + 1)

    @staticmethod
    def aria_dal_bambino(cartello: pygame.Rect, bambino: pygame.Rect) -> int:
        """Quanta aria orizzontale c'e' fra il cartellino e il bambino.

        Negativa se si accavallano. Se i due non si sovrappongono nemmeno in
        verticale non possono toccarsi comunque, e la distanza orizzontale non
        vuol dire niente: torna un numero grande, cosi' il confronto fra i due
        lati non sceglie in base a una misura che non conta.
        """
        if cartello.bottom <= bambino.top or cartello.top >= bambino.bottom:
            return _ARIA_LARGA
        return max(bambino.left - cartello.right, cartello.left - bambino.right)

    def _cartello_al_lato(self, cartello: pygame.Rect, appiglio: pygame.Rect,
                          campo: pygame.Rect, stacco: int, punta: int,
                          a_destra: bool) -> pygame.Rect:
        """Il cartellino posato a destra o a sinistra dell'appiglio, gia' rientrato
        dentro i bordi del campo."""
        rect = cartello.copy()
        if a_destra:
            rect.left = appiglio.right + stacco
        else:
            rect.right = appiglio.left - stacco
        bordo = self._bordo(campo)
        rect.left = max(campo.left + bordo + punta,
                        min(rect.left, campo.right - bordo - punta - rect.width))
        return rect

    def _allontana(self, rect: pygame.Rect, bambino: pygame.Rect,
                   campo: pygame.Rect, punta: int, aria: int) -> pygame.Rect:
        """Scosta il cartellino dal bambino, nel verso in cui gia' sta.

        Serve al solo caso in cui nessuno dei due lati e' "opposto" al bambino,
        cioe' a terra, dove lui aspetta esattamente sotto la prima presa: li' i
        due lati sono simmetrici e quello scelto puo' restare corto di qualche
        pixel. Lo spostamento resta dentro i bordi del campo, quindi non e' una
        garanzia -- e non serve che lo sia: la punta del cartellino continua a
        puntare l'appiglio comunque, perche' `_disegna_cartello` blocca il
        vertice dentro il rettangolo dell'appiglio.
        """
        manca = aria - self.aria_dal_bambino(rect, bambino)
        if manca <= 0:
            return rect
        bordo = self._bordo(campo)
        rect = rect.move(manca if rect.centerx >= bambino.centerx else -manca, 0)
        rect.left = max(campo.left + bordo + punta,
                        min(rect.left, campo.right - bordo - punta - rect.width))
        return rect

    def cartello_rect(self, campo: pygame.Rect):
        """Il cartellino con la lettera, ACCANTO alla presa da afferrare.

        Accanto e non sopra come in tutti gli altri giochi, e non e' un capriccio:
        sopra non ci sta a nessuna proporzione (vedi la nota in `config.py`).

        Il lato si sceglie rispetto al BAMBINO, non al campo: va dalla parte
        opposta a lui. La prima versione andava "verso il centro del campo", e
        funzionava finche' la presa da prendere stava a destra di quella tenuta;
        quando sta a sinistra -- 2->3, 5->6, 10->11, 15->16, cioe' un quarto
        della salita -- il centro del campo E' il bambino, e il cartellino gli
        finiva addosso (segnalato da Riccardo l'8 settembre 2026 con le rese
        alle prese 5 e 10). Le ascisse delle prese non c'entrano ed e' giusto
        che restino il loro zigzag.

        Se il lato scelto non lascia `PARETE_CARTELLO_ARIA`, si prova l'altro e
        si tiene quello che ne lascia di piu': puo' succedere quando i due
        stanno sulla stessa ascissa (a terra, dove il bambino aspetta proprio
        sotto la prima presa) e nessuno dei due lati e' "opposto".

        Torna (rettangolo, immagine del carattere, sporgenza della punta), oppure
        None se in questo momento non c'e' nessuna lettera da mostrare.
        """
        if (self.carattere is None or self.fase_salita != "ferma"
                or self._font_lettera is None):
            return None
        P = tema.PALETTE_GIOCO
        appiglio = self.presa_rect(campo, self.presa_bersaglio())
        img = self._font_lettera.render(self.carattere, True, P["testo_accento"])
        pad = max(6, int(img.get_height() * config.PARETE_CARTELLO_MARGINE))
        cartello = img.get_rect().inflate(pad * 2, pad)
        punta = max(4, int(campo.height * config.PARETE_CARTELLO_PUNTA))
        stacco = max(punta, int(campo.width * config.PARETE_CARTELLO_ACCANTO))
        cartello.centery = appiglio.centery

        bambino = self.bambino_rect(campo)
        a_destra = bambino.centerx <= appiglio.centerx
        rect = self._cartello_al_lato(cartello, appiglio, campo, stacco, punta,
                                      a_destra)
        aria = max(punta, int(campo.width * config.PARETE_CARTELLO_ARIA))
        if self.aria_dal_bambino(rect, bambino) < aria:
            altro = self._cartello_al_lato(cartello, appiglio, campo, stacco,
                                           punta, not a_destra)
            if (self.aria_dal_bambino(altro, bambino)
                    > self.aria_dal_bambino(rect, bambino)):
                rect = altro
        rect = self._allontana(rect, bambino, campo, punta, aria)

        bordo = self._bordo(campo)
        rect.top = max(campo.top + bordo,
                       min(rect.top, campo.bottom - bordo - rect.height))
        return rect, img, punta

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        """Si accende solo a bambino fermo e si spegne appena qualcosa si muove:
        non lo si vede mai spostarsi."""
        misure = self.cartello_rect(campo)
        if misure is None:
            return
        P = tema.PALETTE_GIOCO
        cartello, img, punta = misure
        appiglio = self.presa_rect(campo, self.presa_bersaglio())
        pad = max(6, int(img.get_height() * config.PARETE_CARTELLO_MARGINE))
        raggio = max(6, pad)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        # La punta e' ORIZZONTALE, verso l'appiglio: il cartellino sta di fianco,
        # e una coda che scende punterebbe al vuoto.
        verso_sinistra = cartello.centerx > appiglio.centerx
        base = cartello.left if verso_sinistra else cartello.right
        vetta = base + (-punta * 2 if verso_sinistra else punta * 2)
        vetta = max(min(vetta, appiglio.right), appiglio.left)
        pygame.draw.polygon(superficie, P["cartello"], [
            (base, cartello.centery - punta),
            (base, cartello.centery + punta),
            (vetta, cartello.centery),
        ])
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        superficie.blit(img, img.get_rect(center=cartello.center))

    # --- i pannelli parlati ------------------------------------------------------------
    def riquadro_pannello(self, riferimento: pygame.Rect, centro, misura
                          ) -> pygame.Rect:
        """Lo spazio in cui un pannello deve stare, in frazioni del riferimento.

        E' anche lo spazio in cui si MISURA il corpo del carattere, quindi decide
        quanto diventa grande il pannello.
        """
        rect = pygame.Rect(0, 0, int(riferimento.width * misura[0]),
                           int(riferimento.height * misura[1]))
        rect.center = (riferimento.left + int(riferimento.width * centro[0]),
                       riferimento.top + int(riferimento.height * centro[1]))
        return rect

    def fumetto_riquadro(self, riferimento: pygame.Rect) -> pygame.Rect:
        """Dove sta il fumetto della battuta in corso.

        Nell'intro e' in alto e al CENTRO, fra le due teste: al centro e non dalla
        parte di chi parla, perche' le battute se le scambiano tre volte di fila e
        un pannello che saltasse da destra a sinistra costringerebbe a ricercarlo
        a ogni giro.

        In cima invece e' spostato a sinistra e piu' stretto: li' il
        programmatore e' in piedi sul bordo a destra, ed e' il premio di venti
        prese -- un pannello centrato gli lascerebbe fuori solo gli scarponi.
        Pubblica perche' la collauda un test, a piu' proporzioni.
        """
        if self.fase == "vetta":
            return self.riquadro_pannello(
                riferimento, config.PARETE_FUMETTO_VETTA_CENTRO,
                (config.PARETE_FUMETTO_VETTA_LARGHEZZA,
                 config.PARETE_FUMETTO_VETTA_ALTEZZA))
        return self.riquadro_pannello(
            riferimento, config.PARETE_FUMETTO_CENTRO,
            (config.PARETE_FUMETTO_LARGHEZZA, config.PARETE_FUMETTO_ALTEZZA))

    def fumetto_pannello(self, riferimento: pygame.Rect) -> pygame.Rect | None:
        """Il pannello del fumetto come viene DAVVERO, non il riquadro di misura.

        Il riquadro e' molto piu' largo del pannello (dentro ci si misura il
        corpo del carattere, e piu' e' largo piu' la scritta viene grande):
        chiedersi se il fumetto copre il programmatore guardando il riquadro da'
        la risposta sbagliata. Pubblica perche' e' quello che collauda il test.
        """
        corrente = self.battuta_corrente()
        if corrente is None:
            return None
        testo = corrente[0]
        riquadro = self.fumetto_riquadro(riferimento)
        return rettangolo_pannello(testo, riquadro.center,
                                   font=font_righe(riquadro, testo))

    def sfida_riquadro(self, campo: pygame.Rect) -> pygame.Rect:
        """L'invito alla sfida: lo stesso riquadro grande della fase "pronti".

        Fino all'8 settembre 2026 era un pannello suo, piccolo e in basso a
        sinistra, per non coprire la cima appena raggiunta col programmatore --
        il premio di venti prese. Riccardo ha deciso il contrario guardando
        l'app: la ragione vale finche' la scritta si legge, e li' era piu'
        piccola di tutte le altre dei dieci giochi. Adesso e' `disegna_pronti`,
        cioe' il pannello centrato nel campo con il corpo misurato dentro di
        lui, identico a quello della fase "pronti" e a quello di Elena.

        Pubblico perche' lo collauda un test: e' il riquadro in cui si MISURA il
        corpo, non il pannello che ne esce.
        """
        pad = int(campo.height * config.GIOCO_PRONTI_MARGINE)
        return campo.inflate(-2 * pad, -2 * pad)

    def _disegna_sfida(self, superficie, campo: pygame.Rect) -> None:
        disegna_pronti(superficie, campo, config.PARETE_ISTRUZIONI_SFIDA)

    def chi_parla_x(self, riferimento: pygame.Rect) -> int | None:
        """L'ascissa a schermo di chi sta dicendo la battuta in corso.

        Serve alla coda del fumetto, e non e' un lato fisso: nell'intro il
        bambino sta a sinistra e il programmatore a destra, sulla cima e'
        l'opposto (il pannello va a sinistra per non coprirli, e tutti e due
        finiscono alla sua destra). Una coda agganciata al lato invece che alla
        persona puntava una nuvola.
        """
        corrente = self.battuta_corrente()
        if corrente is None:
            return None
        chi = corrente[2]
        if self.sulla_cima():
            rect = (self.cima_bambino_rect(riferimento) if chi == "bambino"
                    else self.programmatore_rect(riferimento))
            return rect.centerx
        size = (riferimento.width, riferimento.height)
        return self.intro_rect(size, chi).centerx

    def coda_fumetto(self, riferimento: pygame.Rect):
        """Base e verso della coda del fumetto per la battuta in corso.

        Pubblica (e non un dettaglio dentro `_disegna_fumetto`) perche' e'
        quello che un test deve poter interrogare senza rifare a mano il
        conto -- un test che ricalcola la formula collauda se stesso.

        Torna `(base_x, verso_destra)`, o `None` se non c'e' nessuna battuta.
        La base SEGUE l'ascissa vera di chi parla (bloccata dentro il
        pannello, coi margini di sempre), non solo il suo LATO: con l'attacco
        fisso a un angolo del pannello le due battute della vetta sono
        indistinguibili -- bambino (0,40 di campo) e programmatore (0,70)
        stanno tutti e due a destra del fumetto (0,33), quindi "verso_destra"
        era vero in entrambi i casi e la coda finiva sempre nello stesso
        punto, come se dicesse sempre la stessa cosa (segnalato da Riccardo,
        2 settembre 2026). Quando l'ascissa cade dentro il pannello (l'intro,
        dove i due sono ai lati opposti) il comportamento resta quello di
        sempre.
        """
        pannello = self.fumetto_pannello(riferimento)
        if pannello is None:
            return None
        punta = max(4, int(riferimento.height * config.PARETE_CARTELLO_PUNTA))
        margine = punta * 3
        parlante = self.chi_parla_x(riferimento)
        verso_destra = parlante is not None and parlante > pannello.centerx
        if parlante is None:
            base = pannello.centerx
        else:
            base = max(pannello.left + margine, min(pannello.right - margine, parlante))
        return base, verso_destra

    def _disegna_fumetto(self, superficie, riferimento: pygame.Rect) -> None:
        """La battuta in corso, in un pannello con la punta rivolta a chi parla."""
        corrente = self.battuta_corrente()
        if corrente is None:
            return
        testo = corrente[0]
        riquadro = self.fumetto_riquadro(riferimento)
        pannello = disegna_pannello_istruzioni(
            superficie, testo, riquadro.center, font=font_righe(riquadro, testo))
        # La punta e' un MONCONE corto inclinato verso chi parla, non una linea
        # che lo raggiunge: un triangolo lungo mezzo schermo non si legge come la
        # coda di un fumetto, si legge come un graffio (lezione del pastore).
        P = tema.PALETTE_GIOCO
        punta = max(4, int(riferimento.height * config.PARETE_CARTELLO_PUNTA))
        margine = punta * 3
        base, verso_destra = self.coda_fumetto(riferimento)
        obliquo = base + (margine if verso_destra else -margine)
        vertici = [(base - punta, pannello.bottom - 1),
                   (base + punta, pannello.bottom - 1),
                   (obliquo, pannello.bottom + margine)]
        pygame.draw.polygon(superficie, P["cartello"], vertici)
        spesso = max(3, punta // 3)
        pygame.draw.line(superficie, P["bordo"], vertici[0], vertici[2], spesso)
        pygame.draw.line(superficie, P["bordo"], vertici[1], vertici[2], spesso)

    def intro_rect(self, size, chi: str) -> pygame.Rect:
        """Dove stanno i due personaggi nella schermata d'ingresso.

        Il bambino a sinistra guarda verso destra (il ricalco lo disegna cosi'):
        e' rivolto verso il programmatore, che e' esattamente quello che serve in
        un dialogo. Nessuno dei due va specchiato.
        """
        img = self._pezzi["intro_bambino" if chi == "bambino"
                          else "intro_programmatore"]
        centro = (config.PARETE_INTRO_BAMBINO if chi == "bambino"
                  else config.PARETE_INTRO_PROGRAMMATORE)
        rect = img.get_rect()
        rect.centerx = int(size[0] * centro[0])
        rect.bottom = int(size[1] * centro[1])
        return rect

    def _disegna_intro(self, superficie) -> None:
        """Il dialogo d'apertura: i due su fondo pieno, una battuta alla volta.

        Qui il bambino non fa altro: nessun focus, nessun pulsante, nessuna voce
        di menu. L'unica cosa che si puo' fare e' la barra spaziatrice.
        """
        size = superficie.get_size()
        superficie.blit(self._pezzi["intro_bambino"],
                        self.intro_rect(size, "bambino").topleft)
        superficie.blit(self._pezzi["intro_programmatore"],
                        self.intro_rect(size, "programmatore").topleft)
        schermo = pygame.Rect(0, 0, *size)
        self._disegna_fumetto(superficie, schermo)

    # --- barra delle vite e pulsanti ----------------------------------------------------
    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite: bambini rimasti + il conto (mai il solo colore)."""
        P = tema.PALETTE_GIOCO
        size = superficie.get_size()
        barra = self._barra_vite(size)
        raggio = max(6, barra.height // 3)
        pygame.draw.rect(superficie, P["barra"], barra, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], barra,
                         width=max(3, int(size[1] * 0.005)), border_radius=raggio)
        widget.disegna_testo_centrato(
            superficie, "VITE", self.app.font_piccolo, P["testo_accento"],
            (barra.left + int(size[0] * 0.045), barra.centery))
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.PARETE_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                # Vita gia' persa: distinta anche per FORMA (cerchio cavo contro
                # sagoma piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_height() * 0.34),
                                   width=max(3, icona.get_height() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta davvero fra le sagome e il bordo
        destro della barra: qui il testo porta due conti, come nel pastore, ed e'
        piu' lungo che negli altri giochi. Pubblica perche' la collauda un test.
        """
        barra = self._barra_vite(size)
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.PARETE_VITE * passo + passo // 3)
        testo = (f"{self.vite} su {config.PARETE_VITE}   PRESE "
                 f"{self.presa}/{config.PARETE_PRESE_PER_VETTA}")
        resto = pygame.Rect(sinistra, barra.top,
                            max(1, barra.right - int(size[0] * 0.012) - sinistra),
                            barra.height)
        font = self.app.font_piccolo
        if font.size(testo)[0] > resto.width:
            font = widget.font_nel_riquadro(resto, testo, frazione=0.86)
        return testo, font, sinistra, resto

    def _disegna_velocita(self, superficie) -> None:
        """Tre pulsanti Lento/Medio/Veloce (controllo educatrice); testo+colore."""
        P = tema.PALETTE_GIOCO
        corrente = self._nome_velocita()
        for rect, i in self._zone_velocita(superficie.get_size()):
            nome = _VELOCITA_ORDINE[i]
            attivo = nome == corrente
            colore = P["accento"] if attivo else P["testo"]
            pygame.draw.rect(superficie, colore, rect, width=3, border_radius=6)
            if i == self._hover_vel or i == self._focus_vel:
                widget.disegna_focus(superficie, rect, raggio=8, colore=P["accento"])
            widget.disegna_testo_centrato(superficie, _VELOCITA_ETICHETTE[nome],
                                          self.app.font_piccolo, colore, rect.center)

    def _disegna_finito(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        record = self.punteggio
        if self.app.profilo_attivo is not None:
            record = self.app.profilo_attivo.record_massimo(NOME_GIOCO)
        img = self._pezzi["finale"]
        superficie.blit(img, img.get_rect(midtop=(larghezza // 2, int(altezza * 0.11))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo, P["accento"],
                                      (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Prese afferrate: {self.prese_totali}",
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
