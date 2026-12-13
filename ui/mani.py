"""Le due mani sopra la tastiera (Fase 3, rifacimento dell'esercizio Tasti).

Le mani stanno SOPRA la tastiera, non in un riquadro a parte sotto di essa. Tre
scelte reggono tutto il modulo.

**Due vesti, una sola geometria** (config.MANI_TRASPARENTI). Di default le mani
sono sagome piene SEMITRASPARENTI, come nel riferimento: e' una deroga voluta alla
redline "niente trasparenze", decisa da Riccardo dopo aver visto a confronto la
versione cava -- solo contorno, interno ritagliato -- che teneva i tasti leggibili
al 100% ma faceva confusione, con nove contorni sovrapposti al reticolo della
tastiera. La versione cava resta disponibile mettendo la costante a False.

In tutte e due, le mani prendono il COLORE_PRIMARIO della palette: non passano da
palette_illustrazione() ma da tema.palette_mani(), perche' li' il ruolo "tratto"
finirebbe sul colore di sfondo nella monocromatica e le mani sparirebbero.

**Le mani non si muovono: si muove il dito.** E' la dattilografia a 10 dita vera.
I dorsi restano ancorati sotto la fila base e il solo dito che deve premere si
allunga e ruota verso il tasto, poi torna. Col MAIUSC le dita sono due e vanno
in SEQUENZA -- prima il mignolo sul modificatore, che poi lo tiene premuto, e
solo dopo la lettera: e' l'ordine da insegnare, e mostrarlo simultaneo lo
nascondeva. Il tempo lo governa `avanzamento()`, le fasi `_avanzamento_fase`.

**Ogni dito ha le sue misure** (config.FRAZIONE_LUNGHEZZA_DITO / _LARGHEZZA_ /
ANGOLO_RIPOSO_DITO, tre dizionari e non piu' tre scalari). Con misure uguali le
dita venivano quattro barre identiche e parallele, con le nocche in fila su una
retta: e' quello che faceva sembrare la mano un guanto, e nessun disegno poteva
correggerlo perche' il difetto nasceva nel montaggio. Le lunghezze differenziate
producono l'arco delle nocche, gli angoli la divergenza a ventaglio.

Codifica ridondante, come la tastiera: il dito che deve premere e' l'unico OPACO e
riempito di EVIDENZA -- quindi si distingue per opacita' e per colore, non solo per
colore -- e il collegamento e' comunque triplo, col tasto acceso e col nome del
dito scritto nella riga informativa. Nessun lampeggio.

Le mani si agganciano ai RETTANGOLI DEI TASTI (widget_tastiera.rettangoli), non a
un riquadro proprio: seguono la tastiera da sole a ogni risoluzione. Il modulo non
importa widget_tastiera, cosi' si prova con rettangoli finti.
"""
from __future__ import annotations

import math

import pygame

import config
from core import dita
from ui import grafica, tema

# --- asset ---------------------------------------------------------------------
# Foglio unico: una MANO SINISTRA smontata in cinque pezzi -- quattro dita in
# celle da 240x640 e il dorso (pollice incluso) sotto -- in line art chiusa, che
# chiudi_fori(pezzo) sa riempire. La mano destra e' lo specchio orizzontale della
# sinistra, fatto dal codice. La mano va smontata perche' si muove il solo dito:
# attaccato al dorso non lo si potrebbe scalare e ruotare.
_FILE_FOGLIO = "mani.svg"
_FOGLIO = (1300, 1200)
_RITAGLI = {
    "mignolo": (0, 0, 240, 640),
    "anulare": (240, 0, 240, 640),
    "medio": (480, 0, 240, 640),
    "indice": (720, 0, 240, 640),
    "pollice": (960, 0, 340, 640),
    "dorso": (0, 640, 960, 560),
}
_RUOLI = {"#111111": "linea"}

# Centro della cella di ogni dito, in coordinate del foglio: e' anche la colonna
# su cui il dorso disegnato porta la propria nocca. Serve ad ancorare il dorso ai
# tasti -- si scala perche' la distanza fra la colonna del mignolo e quella
# dell'indice coincida con quella dei rispettivi tasti di riposo.
_COLONNA_MIGNOLO = 120
_COLONNA_INDICE = 840

_DITA_MOBILI = ("mignolo", "anulare", "medio", "indice", "pollice")

# Le QUATTRO dita lunghe di ciascuna mano, dal bordo esterno verso il centro: e'
# la sequenza su cui si ancora il dorso (mignolo e indice sono gli estremi).
_DITA_SX = ("mignolo_sx", "anulare_sx", "medio_sx", "indice_sx")
_DITA_DX = ("indice_dx", "medio_dx", "anulare_dx", "mignolo_dx")
# I pollici si disegnano sempre come le altre dita, ma non entrano nella campata
# del dorso: riposano sulla barra spaziatrice, non sulla fila base.
_POLLICI = ("pollice_sx", "pollice_dx")
_TUTTE_SX = (*_DITA_SX, "pollice_sx")
_TUTTE_DX = (*_DITA_DX, "pollice_dx")
_PEZZO_DI_DITO = {
    "mignolo_sx": "mignolo", "anulare_sx": "anulare",
    "medio_sx": "medio", "indice_sx": "indice",
    "indice_dx": "indice", "medio_dx": "medio",
    "anulare_dx": "anulare", "mignolo_dx": "mignolo",
    "pollice_sx": "pollice", "pollice_dx": "pollice",
}

# Cache dei pezzi scalati, chiave (lato del tasto, palette corrente).
_scalati: dict[tuple[int, str], dict[str, pygame.Surface]] = {}
# Cache delle dita gia' scalate E ruotate: le sette ferme escono identiche a ogni
# fotogramma, e rifarle costava da sole quasi tutto il budget dei 16 ms.
_trasformati: dict[tuple, pygame.Surface] = {}
# Cache dei dorsi scalati (il disegno e' grande: riscalarlo per fotogramma costava
# piu' di tutte le dita messe insieme).
_dorsi: dict[tuple, pygame.Surface] = {}
# Ancoraggio del dorso, ricavato una volta dal foglio rasterizzato:
# (colonna del mignolo dentro il ritaglio, distanza mignolo-indice, proporzione).
_ancore_dorso: tuple[float, float, float] | None = None


# --- pezzi ---------------------------------------------------------------------
def _solo_inchiostro(pezzo: pygame.Surface) -> tuple[pygame.Surface, pygame.Rect]:
    """Ritaglia il pezzo sul disegno, buttando il margine trasparente della cella.

    Le celle del foglio sono tutte 240x640, ma il mignolo dentro la sua e' largo
    102 px e il medio 122: senza questo ritaglio le larghezze per dito
    (config.FRAZIONE_LARGHEZZA_DITO) si applicherebbero alla CELLA e tutte le dita
    verrebbero della stessa larghezza, oltre che sottilissime.
    """
    riquadro = pezzo.get_bounding_rect()
    if not riquadro.width or not riquadro.height:
        return pezzo, pezzo.get_rect()
    return pezzo.subsurface(riquadro).copy(), riquadro


def _velo(pezzo: pygame.Surface) -> pygame.Surface:
    """Sagoma piena e semitrasparente: la mano "vera" del riferimento.

    Il contorno sparisce dentro il riempimento (chiudi_fori riempie con lo stesso
    colore del tratto), quindi resta una macchia uniforme. Dove due pezzi si
    accavallano -- le dita sul dorso -- l'alfa si somma e la sovrapposizione si
    legge da sola: e' quello che segna le nocche.
    """
    sagoma = grafica.chiudi_fori(pezzo, tema.COLORE_PRIMARIO)
    sagoma.fill((255, 255, 255, config.ALFA_MANI), special_flags=pygame.BLEND_RGBA_MULT)
    return sagoma


def _pezzi(lato: int) -> dict[str, pygame.Surface]:
    """I pezzi scalati sul lato del tasto, nelle tre vesti che servono.

    Chiavi: "<pezzo>" contorno cavo, "<pezzo>_pieno" acceso (opaco),
    "<pezzo>_velo" sagoma semitrasparente.
    """
    global _ancore_dorso
    chiave = (lato, tema.PALETTE_CORRENTE)
    if chiave in _scalati:
        return _scalati[chiave]
    _trasformati.clear()
    _dorsi.clear()

    # Una sola chiamata: grafica._CACHE non indicizza con_fori/colore_fori, quindi
    # chiedere qui anche le varianti piene restituirebbe la stessa cosa.
    originali = grafica.foglio(
        _FILE_FOGLIO, _RUOLI, tema.palette_mani(), _RITAGLI, _FOGLIO,
        chiave_palette=tema.chiave_mani(),
    )

    pezzi: dict[str, pygame.Surface] = {}
    for nome in _DITA_MOBILI:
        disegno, _ = _solo_inchiostro(originali[nome])
        largh = max(1, round(config.FRAZIONE_LARGHEZZA_DITO[nome] * lato))
        contorno = grafica.scala_a_larghezza(disegno, largh)
        pezzi[nome] = contorno
        pezzi[nome + "_pieno"] = grafica.chiudi_fori(contorno, tema.COLORE_EVIDENZA)
        pezzi[nome + "_velo"] = _velo(contorno)

    dorso, riquadro = _solo_inchiostro(originali["dorso"])
    pezzi["dorso"] = dorso
    pezzi["dorso_velo"] = _velo(dorso)
    # Dove cadono le due colonne estreme dentro il ritaglio del dorso, e quanto e'
    # alto rispetto alla sua larghezza: bastano questi tre numeri per appoggiare
    # il dorso sulle colonne dei tasti a qualsiasi risoluzione.
    _ancore_dorso = (
        _COLONNA_MIGNOLO - riquadro.left,      # colonna del mignolo dentro il ritaglio
        _COLONNA_INDICE - _COLONNA_MIGNOLO,    # campata mignolo-indice nel foglio
        riquadro.height / riquadro.width,      # proporzione del ritaglio
        riquadro.width,                        # larghezza del ritaglio nel foglio
    )

    _scalati[chiave] = pezzi
    return pezzi


# --- geometria -----------------------------------------------------------------
def _lato(tasti: dict[str, pygame.Rect]) -> int:
    """Lato del tasto quadrato (i tasti larghi non fanno testo)."""
    return tasti[dita.TASTO_RIPOSO["indice_sx"]].height


def _colonna(id_dito: str, tasti: dict[str, pygame.Rect]) -> float:
    """Ascissa su cui il dito e' incolonnato: il centro del suo tasto di riposo.

    Non per i pollici: riposano su punti precisi della barra spaziatrice, che e'
    larga 6.25 lati di tasto, quindi il suo centro non e' il punto giusto per
    nessuno dei due (ci si appoggiano a circa un terzo e due terzi).
    """
    base = tasti[dita.TASTO_RIPOSO[id_dito]]
    frazione = dita.frazione_riposo(id_dito)
    # Il centro si prende dal rettangolo, non si ricalcola: `left + width / 2` su
    # una larghezza dispari cade mezzo pixel piu' in la' di `centerx`, e mezzo
    # pixel basta a far risultare "spostato" un dito che sta sul proprio tasto.
    if frazione == 0.5:
        return base.centerx
    return base.left + base.width * frazione


def _nocche(tasti: dict[str, pygame.Rect]) -> dict[str, tuple[float, float]]:
    """Punto fisso da cui parte ogni dito: sotto il proprio tasto di riposo.

    Una nocca per dito e a quote diverse, non una sola linea per mano: la
    lunghezza visibile di un dito appoggiato dipende da quanto e' flesso, e le
    quattro nocche stanno su un arco, non su una retta. Il pollice ha la sua,
    molto piu' in basso, perche' parte dalla barra spaziatrice.
    """
    lato = _lato(tasti)
    nocche: dict[str, tuple[float, float]] = {}
    for id_dito in (*_TUTTE_SX, *_TUTTE_DX):
        base = tasti[dita.TASTO_RIPOSO[id_dito]]
        sporgenza = config.FRAZIONE_LUNGHEZZA_DITO[_PEZZO_DI_DITO[id_dito]] * lato
        nocche[id_dito] = (_colonna(id_dito, tasti), base.centery + sporgenza)
    return nocche


def _rect_corpi(tasti: dict[str, pygame.Rect]) -> tuple[pygame.Rect, pygame.Rect]:
    """Le quattro colonne della fila base coperte da ciascuna mano.

    Non e' il disegno del dorso (quello e' _rect_dorsi): e' la campata dei tasti
    su cui la mano appoggia, e serve a sapere dove finisce una mano e comincia
    l'altra.
    """
    lato = _lato(tasti)
    margine = config.FRAZIONE_MARGINE_PALMO * lato
    top = round(min(y for _, y in _nocche(tasti).values())
                - config.FRAZIONE_SOVRAPPOSIZIONE_PALMO * lato)
    corpi = []
    for gruppo in (_DITA_SX, _DITA_DX):
        sinistra = min(tasti[dita.TASTO_RIPOSO[d]].left for d in gruppo) - margine
        destra = max(tasti[dita.TASTO_RIPOSO[d]].right for d in gruppo) + margine
        corpi.append(pygame.Rect(round(sinistra), top, round(destra - sinistra), lato))
    return corpi[0], corpi[1]


def _rect_dorsi(tasti: dict[str, pygame.Rect]) -> tuple[pygame.Rect, pygame.Rect]:
    """I due dorsi, appoggiati alle colonne dei tasti di riposo.

    Il disegno si scala perche' la distanza fra la colonna del mignolo e quella
    dell'indice combaci con quella dei rispettivi tasti: cosi' ogni dito parte
    dalla propria nocca disegnata, a qualsiasi risoluzione, senza numeri a mano.
    Il dorso sta a sinistra nel foglio; per la mano destra, che e' specchiata, si
    allinea il bordo destro.
    """
    if _ancore_dorso is None:
        _pezzi(_lato(tasti))
    offset_mignolo, passo_foglio, proporzione, larghezza_foglio = _ancore_dorso

    lato = _lato(tasti)
    top = round(min(y for _, y in _nocche(tasti).values())
                - config.FRAZIONE_SOVRAPPOSIZIONE_PALMO * lato)
    dorsi = []
    for gruppo, sinistra in ((_DITA_SX, True), (_DITA_DX, False)):
        centro_mignolo = tasti[dita.TASTO_RIPOSO[gruppo[0] if sinistra else gruppo[3]]].centerx
        centro_indice = tasti[dita.TASTO_RIPOSO[gruppo[3] if sinistra else gruppo[0]]].centerx
        scala = abs(centro_indice - centro_mignolo) / passo_foglio
        larghezza = round(larghezza_foglio * scala)
        rect = pygame.Rect(0, top, larghezza, round(larghezza * proporzione))
        if sinistra:
            rect.left = round(centro_mignolo - offset_mignolo * scala)
        else:
            rect.right = round(centro_mignolo + offset_mignolo * scala)
        dorsi.append(rect)
    return dorsi[0], dorsi[1]


def _punto_tasto(rect: pygame.Rect, scostamento: float = 0.0) -> pygame.Vector2:
    """Dove la punta del dito tocca un tasto: nella parte ALTA, non al centro.

    Le dita salgono da sotto, quindi fermarle in cima al tasto lascia scoperta la
    serigrafia in basso a sinistra, che e' il carattere da premere.
    """
    return pygame.Vector2(rect.centerx + scostamento,
                          rect.top + rect.height * config.FRAZIONE_PUNTA_SUL_TASTO)


def _punta_riposo(id_dito: str, tasti: dict[str, pygame.Rect]) -> pygame.Vector2:
    """Dove sta la punta del dito quando riposa (fila base, o barra pei pollici)."""
    base = tasti[dita.TASTO_RIPOSO[id_dito]]
    return _punto_tasto(base, _colonna(id_dito, tasti) - base.centerx)


def _angolo_max(id_dito: str) -> float:
    """Quanto quel dito puo' sdraiarsi. Il pollice e' il solo caso speciale."""
    return config.ANGOLO_MAX_POLLICE if id_dito.startswith("pollice") \
        else config.ANGOLO_MAX_DITO


def _punta_ammessa(nocca: pygame.Vector2, riposo: pygame.Vector2,
                   bersaglio: pygame.Vector2, lunghezza_riposo: float,
                   angolo_max: float = config.ANGOLO_MAX_DITO) -> pygame.Vector2:
    """Punta finale del dito: il bersaglio, oppure il riposo se non e' raggiungibile.

    Tre limiti, gli stessi per tutte le file: un dito si allunga fino a
    FRAZIONE_ALLUNGO_MAX (per la fila dei numeri), si accorcia fino a
    FRAZIONE_ACCORCIA_MIN (per piegarsi sulla fila bassa) e non si sdraia oltre
    `angolo_max`. Chi resta fuori tiene comunque il collegamento triplo col
    tasto: tasto acceso, dito pieno, nome del dito scritto.

    L'allungo CLAMPA (la punta si ferma prima del bersaglio), l'accorciamento no:
    un dito piu' corto del bersaglio non lo indicherebbe, quindi li' si resta a
    riposo.

    L'angolo si misura sulla geometria, PRIMA del ventaglio di riposo: il
    ventaglio e' l'inclinazione naturale del dito, non un modo di raggiungere.
    """
    verso = bersaglio - nocca
    lunghezza = verso.length()
    if lunghezza < lunghezza_riposo * config.FRAZIONE_ACCORCIA_MIN_DITO:
        return riposo
    if abs(math.degrees(math.atan2(verso.x, -verso.y))) > angolo_max:
        return riposo
    massima = lunghezza_riposo * config.FRAZIONE_ALLUNGO_MAX_DITO
    if lunghezza > massima:
        return nocca + verso * (massima / lunghezza)
    return bersaglio


def _disegna_dito(superficie: pygame.Surface, chiave: tuple, sprite: pygame.Surface,
                  nocca: pygame.Vector2, punta: pygame.Vector2, *,
                  specchia: bool = False, gradi_extra: float = 0.0) -> None:
    """Scala e ruota `sprite` (punta in alto) perche' vada dalla nocca alla punta.

    `gradi_extra` e' il ventaglio di riposo del dito, sommato all'angolo
    geometrico: la mano tiene le dita divergenti, non tutte verticali.
    """
    verso = punta - nocca
    lunghezza = max(1, round(verso.length()))
    gradi = math.degrees(math.atan2(verso.x, -verso.y)) + gradi_extra  # 0 = verso l'alto
    gradi = round(gradi, 1)

    memo = (*chiave, specchia, lunghezza, gradi)
    ruotata = _trasformati.get(memo)
    if ruotata is None:
        if specchia:
            sprite = pygame.transform.flip(sprite, True, False)
        scalata = pygame.transform.smoothscale(sprite, (sprite.get_width(), lunghezza))
        ruotata = pygame.transform.rotozoom(scalata, -gradi, 1.0)
        if len(_trasformati) > 600:  # solo l'animazione ne crea di nuove
            _trasformati.clear()
        # convert_alpha: senza, ogni blit riconverte il formato della superficie.
        ruotata = ruotata.convert_alpha()
        _trasformati[memo] = ruotata
    # Ancoraggio alla nocca: si ruota il vettore centro->base con lo stesso angolo.
    base = pygame.Vector2(0, lunghezza / 2).rotate(gradi)
    superficie.blit(ruotata, ruotata.get_rect(center=nocca - base))


def _disegna_dorso(superficie: pygame.Surface, sprite: pygame.Surface,
                   rect: pygame.Rect, specchia: bool, meta: int) -> None:
    # Del dorso si tiene in cache solo la parte che finisce davvero a schermo: se
    # il polso esce dal bordo basso, sfumare l'alfa delle righe invisibili costa
    # piu' di tutto il resto del disegno.
    utile = max(1, superficie.get_height() - rect.top)
    memo = (rect.width, utile, tema.PALETTE_CORRENTE, specchia, config.MANI_TRASPARENTI)
    pezzo = _dorsi.get(memo)
    if pezzo is None:
        pezzo = grafica.scala_a_larghezza(sprite, rect.width)
        if specchia:
            pezzo = pygame.transform.flip(pezzo, True, False)
        if utile < pezzo.get_height():
            pezzo = pezzo.subsurface((0, 0, pezzo.get_width(), utile)).copy()
        _dorsi[memo] = pezzo.convert_alpha()
        pezzo = _dorsi[memo]
    # Ogni mano si ferma a meta' strada fra le due campate: se un giorno i due
    # pollici tornassero a sfiorarsi, si toccano invece di attraversarsi, e le due
    # meta' sono specchiate, quindi il bordo dell'una continua nell'altra.
    vecchio = superficie.get_clip()
    limite = pygame.Rect(0, 0, meta, superficie.get_height()) if not specchia \
        else pygame.Rect(meta, 0, superficie.get_width() - meta, superficie.get_height())
    superficie.set_clip(limite.clip(vecchio))
    superficie.blit(pezzo, rect.topleft)
    superficie.set_clip(vecchio)


# --- tempo ---------------------------------------------------------------------
def _dita_modificatrici(bersagli: dict[str, str]) -> set[str]:
    """Le dita che devono partire per PRIME: quelle che tengono un modificatore.

    Vuoto se il carattere ne impegna uno solo -- un dito da solo non ha una
    sequenza da mostrare, e deve partire subito.
    """
    if len(bersagli) < 2:
        return set()
    return {d for d, t in bersagli.items() if t in dita.TASTI_MODIFICATORI}


def fasi(bersagli: dict[str, str]) -> int:
    """Quanti movimenti in fila richiede il carattere: 1, oppure 2 col modificatore."""
    return 2 if _dita_modificatrici(bersagli) else 1


def avanzamento(secondi: float, bersagli: dict[str, str]) -> float:
    """Avanzamento LINEARE 0..1 sull'intera sequenza, `secondi` dalla richiesta.

    Lineare apposta: l'addolcimento sta in `disegna_mani`, che lo applica a ogni
    fase per conto suo. Addolcire qui e poi spezzare in due darebbe uno scatto a
    meta', perche' la prima fase finirebbe alla velocita' massima.

    Ogni fase dura DURATA_ANIMAZIONE_MS, quindi una maiuscola impiega il doppio
    di una lettera semplice. Con RIDUCI_MOVIMENTO le dita sono gia' arrivate.
    """
    if config.RIDUCI_MOVIMENTO:
        return 1.0
    durata = config.DURATA_ANIMAZIONE_MS / 1000.0 * fasi(bersagli)
    if durata <= 0:
        return 1.0
    return min(1.0, secondi / durata)


def _addolcisci(t: float) -> float:
    """Smoothstep: la fase parte ferma e finisce ferma."""
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _avanzamento_fase(id_dito: str, avanzamento: float,
                      modificatrici: set[str]) -> float:
    """Quanto quel dito e' arrivato, tenuto conto del proprio turno.

    Senza modificatore ogni dito prende tutta la finestra. Col modificatore la
    prima meta' e' sua e la seconda della lettera; finita la sua fase il dito del
    modificatore resta a 1, perche' MAIUSC si TIENE premuto mentre si batte.
    """
    if not modificatrici:
        return _addolcisci(avanzamento)
    quota = config.FRAZIONE_FASE_MODIFICATORE
    if id_dito in modificatrici:
        return _addolcisci(avanzamento / quota if quota > 0 else 1.0)
    resto = 1.0 - quota
    return _addolcisci((avanzamento - quota) / resto if resto > 0 else 1.0)


# --- disegno -------------------------------------------------------------------
def disegna_mani(
    superficie: pygame.Surface,
    tasti: dict[str, pygame.Rect],
    *,
    bersagli: dict[str, str] | None = None,
    avanzamento: float = 1.0,
) -> None:
    """Disegna le due mani sopra la tastiera descritta da `tasti`.

    `tasti` e' widget_tastiera.TastieraVirtuale.rettangoli(rect), indicizzato per
    CODICE di tasto. `bersagli` mappa id dito -> codice del tasto da raggiungere
    (core.dita.dita_per): una voce sola di norma, due quando serve MAIUSC o
    Alt Gr. `avanzamento` 0..1 LINEARE sull'intera sequenza (mani.avanzamento):
    l'addolcimento e la divisione in fasi si fanno qui, dito per dito.
    """
    bersagli = bersagli or {}
    lato = _lato(tasti)
    pezzi = _pezzi(lato)
    nocche = _nocche(tasti)
    dorso_sx, dorso_dx = _rect_dorsi(tasti)
    accesi = set(bersagli)
    modificatrici = _dita_modificatrici(bersagli)
    avanzamento = max(0.0, min(1.0, avanzamento))

    punte: dict[str, pygame.Vector2] = {}
    for id_dito in (*_TUTTE_SX, *_TUTTE_DX):
        riposo = _punta_riposo(id_dito, tasti)
        nocca = pygame.Vector2(nocche[id_dito])
        bersaglio = bersagli.get(id_dito, "")
        rect_bersaglio = tasti.get(bersaglio)
        if id_dito in accesi and rect_bersaglio is not None \
                and bersaglio != dita.TASTO_RIPOSO[id_dito]:
            # Se il bersaglio E' il tasto di riposo il dito non va da nessuna
            # parte: preme dov'e' gia'. Vale per il pollice sulla barra, che e'
            # larga 6.25 lati e il cui centro non e' la posizione di nessuno dei due.
            grezza = _punto_tasto(rect_bersaglio)
            finale = _punta_ammessa(nocca, riposo, grezza, (riposo - nocca).length(),
                                    _angolo_max(id_dito))
            quanto = _avanzamento_fase(id_dito, avanzamento, modificatrici)
            punte[id_dito] = riposo.lerp(finale, quanto)
        else:
            punte[id_dito] = riposo

    def dito(id_dito: str, suffisso: str) -> None:
        pezzo = _PEZZO_DI_DITO[id_dito]
        nome = pezzo + suffisso
        specchia = id_dito in _TUTTE_DX
        ventaglio = config.ANGOLO_RIPOSO_DITO[pezzo]
        _disegna_dito(
            superficie, (nome, lato, tema.PALETTE_CORRENTE), pezzi[nome],
            pygame.Vector2(nocche[id_dito]), punte[id_dito],
            specchia=specchia,
            gradi_extra=-ventaglio if specchia else ventaglio,
        )

    # Il DORSO va sotto e le dita sopra: e' l'ordine naturale di una mano vista
    # dall'alto, e nasconde la giunzione alla base delle dita.
    dorso = pezzi["dorso_velo" if config.MANI_TRASPARENTI else "dorso"]
    corpo_sx, corpo_dx = _rect_corpi(tasti)
    meta = (corpo_sx.right + corpo_dx.left) // 2
    _disegna_dorso(superficie, dorso, dorso_sx, specchia=False, meta=meta)
    _disegna_dorso(superficie, dorso, dorso_dx, specchia=True, meta=meta)

    # I pollici per primi: stanno SOTTO le altre dita e sotto il palmo di quelle,
    # come in una mano vista dall'alto.
    tutte = ("pollice_sx", "pollice_dx", *_DITA_SX, *_DITA_DX)
    if config.MANI_TRASPARENTI:
        # Mano piena e velata: un passaggio solo, e il dito da premere resta OPACO
        # -- e' la sua opacita', non solo il colore, a distinguerlo dagli altri.
        for id_dito in tutte:
            dito(id_dito, "_pieno" if id_dito in accesi else "_velo")
    else:
        # Mano cava: prima TUTTE le sagome piene, poi TUTTI i contorni, cosi'
        # nessun riempimento copre una linea nemmeno se due dita accese si sfiorano.
        for suffisso in ("_pieno", ""):
            for id_dito in tutte:
                if suffisso == "_pieno" and id_dito not in accesi:
                    continue
                dito(id_dito, suffisso)


def rect_ingombro(tasti: dict[str, pygame.Rect]) -> pygame.Rect:
    """Rettangolo occupato da mani e polsi.

    La scena ci mette sotto la riga informativa senza dover conoscere la
    geometria delle mani.
    """
    dorso_sx, dorso_dx = _rect_dorsi(tasti)
    return dorso_sx.union(dorso_dx)
