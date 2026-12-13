"""Primitivi di disegno ad alto contrasto: testo centrato, a capo, pulsanti giganti.

Tutto il testo e' reso con anti-aliasing (render(testo, True, colore)). Nessun
elemento lampeggia. I colori arrivano sempre da ui.tema.
"""
from __future__ import annotations

import pygame

from ui import tema


def riquadro(frazioni, size) -> pygame.Rect:
    """(x, y, larghezza, altezza) in frazioni dello schermo -> rettangolo in pixel.

    Le frazioni vivono in config.py (REDLINE: mai numeri di layout nelle scene).
    """
    fx, fy, fw, fh = frazioni
    larghezza, altezza = size
    return pygame.Rect(int(larghezza * fx), int(altezza * fy),
                       int(larghezza * fw), int(altezza * fh))


# Corpi gia' misurati: (font corrente, dimensione del riquadro, testo, frazione) -> px.
# La misura costa qualche chiamata a font.size() e non puo' girare a ogni
# fotogramma; il font vero lo tiene poi la cache di tema.crea_font.
# Il font sta NELLA CHIAVE e non si svuota niente al suo cambio: stesso schema dei
# glifi della tastiera, ed e' una cosa in meno da ricordarsi (un corpo misurato su
# Atkinson e riusato su Liberation e' un testo che sfonda il suo riquadro).
_CORPI_MISURATI: dict[tuple, int] = {}


def font_nel_riquadro(
    rect: pygame.Rect,
    testo: str,
    *,
    frazione: float = 0.92,
    px_min: int = 8,
    id_font: str | None = None,
) -> pygame.font.Font:
    """Il corpo piu' grande con cui `testo` sta dentro `rect`, lasciando margine.

    Il corpo lo decide l'ALTEZZA del riquadro, non il glifo: `font.get_height()`
    vale lo stesso per 'a', 'A' e 'à', quindi la lettera dell'esercizio Tasti non
    cambia misura da un carattere all'altro (una lettera che "respira" a ogni
    battuta sarebbe illeggibile). La larghezza fa solo da guardia, e morde solo
    sulle stringhe lunghe -- il titolo della home alle risoluzioni piccole.

    Sostituisce il calcolo "corpo = altezza * frazione" fatto a occhio: li' la
    frazione doveva stare bassa per prudenza, e il testo galleggiava nel vuoto.

    `id_font` misura un font PRECISO invece di quello corrente: serve alla
    schermata Carattere, dove ogni riga si scrive nel font che rappresenta.
    """
    effettivo = id_font or tema.FONT_CORRENTE
    fai = (lambda px: tema.crea_font_di(effettivo, px)) if id_font else tema.crea_font
    chiave = (effettivo, rect.width, rect.height, testo, frazione)
    px = _CORPI_MISURATI.get(chiave)
    if px is None:
        alt_max = rect.height * frazione
        larg_max = rect.width * frazione
        px = max(px_min, int(alt_max))
        while px > px_min:
            font = fai(px)
            if font.get_height() <= alt_max and font.size(testo)[0] <= larg_max:
                break
            px -= 2
        _CORPI_MISURATI[chiave] = px
    return fai(px)


def disegna_testo_centrato(
    superficie: pygame.Surface,
    testo: str,
    font: pygame.font.Font,
    colore,
    centro: tuple[int, int],
) -> pygame.Rect:
    img = font.render(testo, True, colore)
    rect = img.get_rect(center=centro)
    superficie.blit(img, rect)
    return rect


def disegna_testo(
    superficie: pygame.Surface,
    testo: str,
    font: pygame.font.Font,
    colore,
    topleft: tuple[int, int],
) -> pygame.Rect:
    img = font.render(testo, True, colore)
    rect = img.get_rect(topleft=topleft)
    superficie.blit(img, rect)
    return rect


def avvolgi(testo: str, font: pygame.font.Font, larghezza_max: int) -> list[str]:
    """Manda a capo `testo` per parole entro `larghezza_max` pixel."""
    parole = testo.split(" ")
    righe: list[str] = []
    corrente = ""
    for parola in parole:
        prova = parola if not corrente else corrente + " " + parola
        if font.size(prova)[0] <= larghezza_max or not corrente:
            corrente = prova
        else:
            righe.append(corrente)
            corrente = parola
    if corrente:
        righe.append(corrente)
    return righe or [""]


def disegna_paragrafo(
    superficie: pygame.Surface,
    righe: list[str],
    font: pygame.font.Font,
    colore,
    centro_x: int,
    y_inizio: int,
    interlinea: float = tema.INTERLINEA,
) -> int:
    """Disegna righe centrate orizzontalmente. Ritorna la y dopo l'ultima riga."""
    passo = int(font.get_height() * interlinea)
    y = y_inizio
    for riga in righe:
        disegna_testo_centrato(superficie, riga, font, colore, (centro_x, y))
        y += passo
    return y


def font_nel_riquadro_avvolto(
    rect: pygame.Rect,
    testo: str,
    *,
    righe_max: int = 2,
    frazione: float = 0.92,
    px_min: int = 8,
    interlinea: float = tema.INTERLINEA,
) -> pygame.font.Font:
    """Come `font_nel_riquadro`, ma per un testo che puo' ANDARE A CAPO.

    `font_nel_riquadro` misura una riga sola: su "Marmotte in montagna" dentro una
    card larga un terzo di schermo darebbe un corpo minuscolo, perche' per stare
    su una riga deve stringersi fino alla larghezza. Qui il testo si manda a capo
    fino a `righe_max` righe e il corpo cresce di conseguenza.

    Il vincolo e' triplo e serve tutto: le righe non devono essere piu' di
    `righe_max`, il blocco non deve sfondare l'altezza, e nessuna riga deve
    sfondare la larghezza -- quest'ultimo perche' `avvolgi` mette una parola piu'
    larga del riquadro su una riga sua comunque, invece di spezzarla.

    L'altezza del blocco si conta come in `disegna_paragrafo`, che disegna ogni
    riga centrata su una y che avanza di `get_height() * interlinea`: quindi
    (n-1) passi piu' una riga intera, non n passi.
    """
    chiave = ("avvolto", tema.FONT_CORRENTE, rect.width, rect.height, testo,
              frazione, righe_max, interlinea)
    px = _CORPI_MISURATI.get(chiave)
    if px is None:
        alt_max = rect.height * frazione
        larg_max = int(rect.width * frazione)
        px = max(px_min, int(alt_max))
        while px > px_min:
            font = tema.crea_font(px)
            righe = avvolgi(testo, font, larg_max)
            alta = (len(righe) - 1) * int(font.get_height() * interlinea)                 + font.get_height()
            if (len(righe) <= righe_max and alta <= alt_max
                    and max(font.size(r)[0] for r in righe) <= larg_max):
                break
            px -= 2
        _CORPI_MISURATI[chiave] = px
    return tema.crea_font(px)


def _larghezza_parola(parola, font: pygame.font.Font) -> int:
    return sum(font.size(g)[0] for g, _ in parola)


def righe_frase(
    glifi: list[tuple[str, tuple]],
    font: pygame.font.Font,
    larghezza_max: int,
) -> list[list[list[tuple[str, tuple]]]]:
    """Impagina i glifi in righe di parole (word wrap), senza disegnare nulla.

    Estratta da `disegna_frase` perche' la scena delle Frasi deve poter SAPERE
    quante righe verranno prima di disegnarle: il corpo del carattere e' scelto
    per frase (il piu' grande che sta nella fascia), e ricalcolare l'a-capo con
    un algoritmo diverso da quello del disegno darebbe conti sbagliati.

    Lo spazio " " e' separatore e opportunita' di a-capo: nelle righe non compare,
    ma resta contato dagli indici dei glifi (vedi `disegna_frase`).
    """
    parole: list[list[tuple[str, tuple]]] = []
    corrente: list[tuple[str, tuple]] = []
    for glifo, colore in glifi:
        if glifo == " ":
            parole.append(corrente)
            corrente = []
        else:
            corrente.append((glifo, colore))
    parole.append(corrente)

    larg_spazio = font.size(" ")[0]
    righe: list[list] = []
    riga: list = []
    larg = 0
    for parola in parole:
        w = _larghezza_parola(parola, font)
        aggiunta = w if not riga else w + larg_spazio
        if riga and larg + aggiunta > larghezza_max:
            righe.append(riga)
            riga = [parola]
            larg = w
        else:
            riga.append(parola)
            larg += aggiunta
    if riga:
        righe.append(riga)
    return righe


def altezza_frase(
    glifi: list[tuple[str, tuple]],
    font: pygame.font.Font,
    larghezza_max: int,
    interlinea: float = tema.INTERLINEA,
) -> int:
    """Altezza in pixel che la frase occupa impaginata con quel font."""
    righe = righe_frase(glifi, font, larghezza_max)
    return len(righe) * int(font.get_height() * interlinea)


def disegna_frase(
    superficie: pygame.Surface,
    glifi: list[tuple[str, tuple]],
    font: pygame.font.Font,
    centro_x: int,
    y_inizio: int,
    larghezza_max: int,
    interlinea: float = tema.INTERLINEA,
    *,
    digitati: int = 0,
    colore_barra=None,
) -> int:
    """Disegna una frase glifo-per-glifo con colore individuale (colorazione
    progressiva dell'esercizio frasi). `glifi` = lista di (carattere, colore).
    Righe centrate. Ritorna la y dopo l'ultima riga.

    `digitati` = quanti glifi iniziali sono gia' stati battuti: sotto quelli si
    disegna una BARRA piena di `colore_barra`. La barra e' la ridondanza di forma
    del colore (redline: mai solo colore) ed e' l'unico segnale possibile per uno
    SPAZIO digitato, che di glifo non ne ha: il progresso e' sempre un prefisso,
    quindi la barra e' continua e copre gli spazi da sola.
    """
    righe = righe_frase(glifi, font, larghezza_max)
    larg_spazio = font.size(" ")[0]
    alt_glifo = font.get_height()
    passo = int(alt_glifo * interlinea)
    spessore = max(3, int(alt_glifo * 0.08))
    stacco = max(2, alt_glifo // 20)

    indice = 0  # indice del glifo nella frase, SPAZI COMPRESI
    y = y_inizio
    for n, riga in enumerate(righe):
        larg_riga = sum(_larghezza_parola(p, font) for p in riga)
        larg_riga += larg_spazio * (len(riga) - 1)
        x = centro_x - larg_riga // 2
        x0 = x
        x_barra = x0
        for i, parola in enumerate(riga):
            if i > 0:  # spazio fra due parole della stessa riga
                x += larg_spazio
                if indice < digitati:
                    x_barra = x
                indice += 1
            for glifo, colore in parola:
                img = font.render(glifo, True, colore)
                superficie.blit(img, (x, y - img.get_height() // 2))
                x += font.size(glifo)[0]
                if indice < digitati:
                    x_barra = x
                indice += 1
        if n < len(righe) - 1:
            # Lo spazio su cui la riga e' andata a capo: se e' stato digitato, la
            # barra sporge oltre l'ultima parola. E' l'unico modo di far vedere
            # che il bambino ha battuto anche quello spazio.
            if indice < digitati:
                x_barra = x + larg_spazio
            indice += 1
        if colore_barra is not None and x_barra > x0:
            pygame.draw.rect(superficie, colore_barra, pygame.Rect(
                x0, y + alt_glifo // 2 + stacco, x_barra - x0, spessore,
            ))
        y += passo
    return y


def disegna_freccia(
    superficie: pygame.Surface,
    centro: tuple[int, int],
    verso: str,
    altezza: int,
    colore,
) -> None:
    """Triangolo pieno che punta a sinistra ('sx') o destra ('dx').

    Disegnata con pygame.draw invece che con un glifo: il font Atkinson non
    include i simboli freccia (uscirebbero come riquadri vuoti).
    """
    cx, cy = centro
    h = max(8, altezza)
    w = int(h * 0.7)
    if verso == "sx":
        punti = [(cx - w // 2, cy), (cx + w // 2, cy - h // 2), (cx + w // 2, cy + h // 2)]
    else:
        punti = [(cx + w // 2, cy), (cx - w // 2, cy - h // 2), (cx - w // 2, cy + h // 2)]
    pygame.draw.polygon(superficie, colore, punti)


# Il focus da tastiera e' USCITO dalla scena: lo tiene il pulsante Indietro, che
# vive in main.py fuori da ogni scena. Finche' e' vero, nessuna scena disegna la
# propria cornice -- se no se ne vedrebbero DUE accese insieme, ed e' esattamente
# la confusione che si stava togliendo. Lo alza e lo abbassa App.disegna(), un
# fotogramma alla volta; passa da qui perche' ogni cornice dell'app passa da qui.
FOCUS_FUORI_SCENA = False


def disegna_focus(
    superficie: pygame.Surface,
    rect: pygame.Rect,
    *,
    raggio: int = 10,
    colore=None,
) -> None:
    """La cornice che dice "sei qui", intorno a `rect`.

    UNICO punto da cui passa l'aspetto del focus in tutta l'app: colore
    (tema.COLORE_FOCUS, diverso dal primario in ogni palette a colori) e
    spessore si cambiano qui e valgono ovunque. Prima erano undici copie della
    stessa coppia di righe, e ognuna andava trovata a mano.

    Si colora SOLO la cornice: testo e icone del pulsante restano sul primario
    (richiesta dell'educatrice, 22 agosto 2026 -- il pulsante Indietro tingeva
    anche la scritta e si leggeva peggio, non meglio).

    `colore` serve ai minigiochi, che hanno una palette fissa tutta loro.
    """
    if FOCUS_FUORI_SCENA:
        return
    bordo = rect.inflate(tema.FOCUS_SPORGENZA_PX * 2, tema.FOCUS_SPORGENZA_PX * 2)
    # La cornice resta SEMPRE tutta visibile: se sporge dal bordo dello schermo
    # si sposta dentro invece di farsi tagliare. Serve ai pulsanti che stanno a
    # filo (il "Ripeti frase" delle Frasi sfora di 1 px a 1280x720), e vale una
    # volta per tutte: nessun layout puo' piu' mangiarsi il segnale di focus, e
    # non c'e' da rifare il conto dei margini ogni volta che cambia lo spessore.
    # Lo scarto e' di pochi pixel, quindi la cornice resta centrata a occhio.
    schermo = superficie.get_rect()
    if not schermo.contains(bordo) and bordo.width <= schermo.width \
            and bordo.height <= schermo.height:
        bordo = bordo.clamp(schermo)
    pygame.draw.rect(
        superficie,
        tema.COLORE_FOCUS if colore is None else colore,
        bordo,
        width=tema.FOCUS_BORDO_PX,
        border_radius=raggio,
    )


def disegna_pulsante(
    superficie: pygame.Surface,
    rect: pygame.Rect,
    testo: str,
    font: pygame.font.Font,
    *,
    selezionato: bool,
) -> None:
    """Pulsante gigante ad alto contrasto.

    La selezione si vede SOLO dalla cornice di focus: un marcatore testuale '>'
    a sinistra c'era fino al 22 agosto 2026, tolto su segnalazione
    dell'educatrice ("confonde il bambino"). La cornice non e' un segnale a
    colore-solo: a differenza del testo aggiunge una forma in piu', quindi regge
    anche nella palette monocromatica, dove ha la tinta del primario.
    """
    # Riquadro pieno (bordo primario, interno sfondo).
    pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=8)
    if selezionato:
        disegna_focus(superficie, rect)
    disegna_testo_centrato(superficie, testo, font, tema.COLORE_PRIMARIO, rect.center)
