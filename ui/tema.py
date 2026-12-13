"""Tema visivo: palette ad alto contrasto intercambiabili + gestione font.

REDLINE: qui vivono TUTTI i colori dell'app. Solo tinte piene (niente gradienti,
trasparenze, ombre, texture). Le scene non definiscono mai colori propri: leggono
le costanti COLORE_* di questo modulo AD OGNI FRAME, quindi cambiare palette a
runtime (schermata Opzioni dell'educatrice) aggiorna l'intera app senza toccare
le scene.

Le palette servono ad adattare il contrasto al residuo visivo del singolo bambino
(FASE-2 §13; RICERCA-BEST-PRACTICE): colori vivaci per chi distingue le tinte,
modalita' monocromatiche ad altissimo contrasto per chi no.
"""
from __future__ import annotations

import functools

import pygame

import config

# --- Definizione delle palette ------------------------------------------------
# Ogni palette assegna un colore a ciascun "ruolo". Le modalita' monocromatiche
# ripiegano i ruoli cromatici sul colore primario (il colore non porta piu'
# informazione: la ridondanza resta garantita da testo + audio + posizione).
PALETTE: dict[str, dict] = {
    "colori": {
        # Rosso su nero: un rosso schiarito (255,100,100) per rispettare il
        # contrasto >= 7:1 su nero (il rosso pieno si ferma a ~5:1). Monocromatica.
        "nome": "Rosso su nero",
        "sfondo": (0, 0, 0),
        "primario": (255, 100, 100),        # rosso (contrasto ~7.3:1 su nero)
        "fatto": (255, 100, 100),
        "errore": (255, 100, 100),
        "evidenza": (255, 255, 255),        # accento bianco per il focus
        "focus": (255, 255, 255),           # bianco su nero: 21:1
        "bloccato": (130, 130, 130),        # grigio
        "digitato": (255, 255, 255),        # qui il primario e' GIA' quel rosso
    },
    "giallo_nero": {
        # L'UNICA palette davvero monocromatica: qui anche le illustrazioni SVG
        # perdono i colori pieni (vedi palette_illustrazione). Serve ai bambini
        # per cui la tinta non porta informazione e conta solo il contrasto.
        "nome": "Monocromatica giallo su nero",
        "sfondo": (0, 0, 0),
        "primario": (255, 215, 0),
        "fatto": (255, 215, 0),
        "errore": (255, 215, 0),
        "evidenza": (255, 215, 0),
        # L'UNICA palette in cui il focus NON prende una tinta a contrasto
        # (decisione di Riccardo, 22 agosto 2026): qui il colore non deve mai
        # portare informazione. Il focus si riconosce dalla FORMA -- una seconda
        # cornice, piu' spessa, fuori dal pulsante.
        "focus": (255, 215, 0),
        "bloccato": (120, 120, 120),
        "digitato": (255, 215, 0),          # = primario: qui comanda la barra
        "illustrazioni_mono": True,
    },
    "bianco_nero": {
        "nome": "Bianco su nero",
        "sfondo": (0, 0, 0),
        "primario": (255, 255, 255),
        "fatto": (255, 255, 255),
        "errore": (255, 255, 255),
        "evidenza": (255, 255, 255),
        "focus": (255, 100, 100),           # rosso, 7.3:1 su nero
        "bloccato": (120, 120, 120),
        "digitato": (255, 100, 100),        # rosso, 7.3:1 su nero
    },
    "nero_bianco": {
        "nome": "Nero su bianco",
        "sfondo": (255, 255, 255),
        "primario": (0, 0, 0),
        "fatto": (0, 0, 0),
        "errore": (0, 0, 0),
        "evidenza": (0, 0, 0),
        # Il GIALLO qui non si puo' fare, ed e' misurato: su fondo bianco fa
        # 1,4:1, cioe' una cornice invisibile -- l'opposto dello scopo. Il giallo
        # e' un colore chiaro e su bianco non stacca comunque lo si disegni.
        # Riccardo ha scelto il rosso scuro, che e' gia' il "digitato" di questa
        # palette (decisione del 22 agosto 2026).
        "focus": (170, 0, 0),               # rosso scuro, 7.8:1 su bianco
        "bloccato": (140, 140, 140),
        "digitato": (170, 0, 0),            # rosso scuro, 7.7:1 su bianco
    },
    "bianco_blu": {
        "nome": "Bianco su blu",
        "sfondo": (0, 0, 139),
        "primario": (255, 255, 255),
        "fatto": (255, 255, 255),
        "errore": (255, 255, 255),
        "evidenza": (255, 215, 0),          # accento giallo per il focus
        "focus": (255, 215, 0),             # giallo, 10.9:1 su blu scuro
        "bloccato": (150, 150, 190),
        "digitato": (255, 150, 150),        # rosso chiaro, 7.3:1 su blu scuro
    },
}

# Ordine di presentazione nella scena Opzioni.
# La monocromatica sta in fondo: e' l'opzione speciale, non una delle tinte.
PALETTE_IDS: list[str] = ["colori", "bianco_nero", "nero_bianco", "bianco_blu", "giallo_nero"]

# --- Ruoli delle illustrazioni SVG (fuori dal minigioco) ----------------------
# Gli asset di `assets/grafica/` sono ricalchi a tinte piatte: ui/grafica.py
# sostituisce i loro codici colore con il colore del RUOLO corrispondente. Qui
# vivono i ruoli usati dalle SCHERMATE (il minigioco ha la sua PALETTE_GIOCO).
#
# Le illustrazioni restano a colori pieni in QUATTRO palette su cinque: li'
# cambiano solo scritte, bordi e sfondo. L'unica eccezione e' la palette che
# dichiara `illustrazioni_mono` ("Monocromatica giallo su nero"), dove ogni
# campitura diventa il colore primario e il contorno diventa il colore di
# sfondo, cosi' il tratto agisce da "taglio" dentro la sagoma piena e il disegno
# torna a leggersi come le vecchie silhouette. Il primo assetto legava i colori
# alla palette "Rosso su nero": nascondeva i disegni dietro un'opzione che non li
# nominava, e nessuno li trovava.
#
# Il testo non finisce MAI sopra il pannello "fondo_tessera": resta sul fondo
# della palette attiva, con il suo contrasto >= 7:1. Le illustrazioni si staccano
# dal pannello grazie al contorno nero spesso, non alla luminanza.
#
# Vincolo del ricalco: un ruolo = un codice esadecimale. Due elementi POSSONO
# condividere un ruolo, purche' non debbano mai avere colori diversi: qui lo
# zaino della marmotta e le punte del segnavia stanno entrambi su "accento", e
# va bene perche' li voglio rossi tutti e due. Il vincolo morde solo quando
# servirebbero separati (i monti verdi e le buche marroni del gioco, che nel
# ricalco condividevano i marroni e hanno richiesto due rasterizzazioni).
PALETTE_ILLUSTRAZIONE = {
    "tratto": (17, 17, 17),             # contorno nero spesso di ogni forma
    "pelo": (176, 104, 46),             # pelo di marmotta, orso, aquila, cervo
    "pelo_chiaro": (232, 189, 138),     # ventri, musi, orecchie, stambecco, corna, palchi
    "pelo_grigio": (141, 154, 165),     # pelo del lupo
    "accento": (192, 57, 43),           # rosso: zaino, punte del segnavia, spicchio rosso
    "legno": (95, 111, 122),            # grigio-azzurro: palo del segnavia
    "bianco": (255, 255, 255),          # occhi, denti, faccia dei cartelli, spicchio bianco
    "fondo_tessera": (198, 226, 240),   # pannello chiaro su cui posa l'illustrazione
    # Due tinte che finora non servivano: le porta la ruota dei colori della
    # schermata Impostazioni, che di spicchi ne ha cinque. Il rosso e' "accento"
    # e il nero (anello esterno + spicchio nero) e' "tratto": nessuno dei due
    # deve mai avere un colore diverso da quello con cui divide il ruolo.
    # I ruoli sono semantici, e nessun disegno e' obbligato a usarli tutti.
    "giallo": (247, 199, 2),
    "blu": (32, 65, 149),
    # Tre grigi che porta la tastiera della schermata Impostazioni. Sono tre e
    # non uno perche' il disegno e' in prospettiva: senza lo scarto fra il piano
    # del corpo, la faccia del tasto e il suo fianco la tastiera diventa una
    # macchia sola. Non riusano `pelo_grigio` (il lupo) ne' `legno` (il palo del
    # segnavia): li' il vincolo morderebbe, perche' un oggetto di plastica e un
    # animale possono benissimo dover cambiare colore uno senza l'altro.
    "tastiera_corpo": (156, 166, 176),
    "tastiera_tasto": (104, 118, 130),
    "tastiera_tasto_scuro": (62, 72, 80),
    # Quattro tinte che porta la BANDIERA DELLA PACE sulla vetta della schermata
    # "Scegli il gioco". Con quelle che c'erano gia' -- "accento" (rosso),
    # "giallo" e "blu" -- fanno le sette strisce. Non e' un capriccio del
    # disegno: una bandiera arcobaleno con due strisce dello stesso colore non e'
    # piu' quella bandiera, quindi qui il vincolo "un esadecimale per ruolo"
    # morde davvero e i ruoli devono essere sette.
    "arancio": (230, 126, 34),
    "verde": (39, 174, 96),
    "azzurro": (52, 152, 219),
    "viola": (142, 68, 173),
    # Due legni scuri che porta il RIFUGIO della stessa schermata. "pelo" fa le
    # pareti, "pelo_chiaro" le assi del ballatoio; questi sono le travi del tetto
    # e la porta, che nel disegno stanno una dentro l'altra -- sullo stesso ruolo
    # la porta sparirebbe nel proprio stipite.
    "bruno": (124, 84, 50),
    "bruno_scuro": (86, 58, 38),
    # L'aquila in volo col verme, SOLO per la card "Il nido dell'aquila" nella
    # schermata Scegli il gioco (30 agosto 2026 pomeriggio, richiesta di
    # Riccardo): un'illustrazione dedicata, non l'avatar condiviso -- le altre
    # nove card restano con l'avatar semplice, l'avatar "aquila" delle tessere
    # profilo resta invariato. Stessi valori di `PALETTE_GIOCO` (e' lo stesso
    # ricalco, `aquila_nido.svg`), ma ruoli PROPRI: `pelo` qui sopra e' anche
    # il piumaggio semplificato dell'avatar aquila, e i due disegni non devono
    # essere costretti a cambiare insieme.
    "aquila_piuma": (83, 46, 21),
    "aquila_piuma_scura": (79, 51, 38),
    "aquila_piuma_chiara": (120, 70, 37),
    "aquila_testa": (171, 154, 139),
    "aquila_becco": (239, 180, 43),
    "aquila_becco_chiaro": (225, 179, 93),
    "aquila_verme": (218, 86, 81),
    "aquila_verme_scuro": (156, 93, 84),
    # Il salmone che salta, SOLO per la card "Il salto del salmone" (31 agosto
    # 2026). Stessa ragione dell'aquila qui sopra, piu' una: il sesto gioco ha
    # per protagonista l'ORSO, che e' gia' l'avatar del secondo, e due card con
    # lo stesso animale sono indistinguibili per chi il titolo non lo legge
    # ancora. Stessi valori di `PALETTE_GIOCO` (e' lo stesso ricalco,
    # `salmoni.svg`) ma ruoli propri, cosi' il pesce della card e quello in
    # gioco non sono costretti a cambiare insieme.
    "salmone_card": (81, 103, 112),
    "salmone_card_chiaro": (199, 210, 217),
    "salmone_card_striscia": (215, 134, 142),
    "salmone_card_pinna": (158, 157, 158),
    # La pecora intera, SOLO per la card "Il maglione del pastore" (1 settembre
    # 2026). Stessa ragione dell'aquila e del salmone: ruoli propri anche se i
    # valori coincidono con quelli di `PALETTE_GIOCO` (e' lo stesso ricalco,
    # `pecore.svg`), cosi' la pecora della card e quella in gioco non sono
    # costrette a cambiare insieme.
    #
    # I due rosa della pecora TOSATA ci sono anche se la card ritaglia solo la
    # pecora intera: sono `fill` dichiarati nel foglio, e un fill senza ruolo
    # tiene il colore del disegno e in monocromatica diventa una macchia
    # colorata. E' la trappola gia' annotata sul galleggiante dei salmoni.
    "pecora_lana": (247, 244, 236),
    "pecora_lana_ombra": (215, 206, 187),
    "pecora_pelle": (232, 182, 164),
    "pecora_pelle_ombra": (209, 145, 124),
    # Il bambino con le braccia alzate, SOLO per la card "Il piccolo
    # arrampicatore" (2 settembre 2026, ridisegnato il 30 ottobre). Stessa
    # ragione dell'aquila, del salmone e della pecora: ruoli propri anche se i
    # valori coincidono con quelli di `PALETTE_GIOCO` (e' lo stesso ricalco,
    # `arrampicatore.svg`), cosi' il bambino della card e quello in parete non
    # sono costretti a cambiare insieme.
    #
    # Qui l'ottavo gioco e' nel caso del settimo: il protagonista e' un bambino,
    # e fra gli otto avatar non ce n'e' uno che gli somigli. La card dedicata non
    # serve a distinguere due giochi con lo stesso animale, serve perche'
    # l'avatar non saprebbe cosa mostrare.
    "arrampicatore_card_pelle": (233, 172, 133),
    "arrampicatore_card_maglietta": (240, 193, 47),
    "arrampicatore_card_pantaloni": (46, 89, 143),
    "arrampicatore_card_casco": (166, 63, 47),
    "arrampicatore_card_capelli": (90, 58, 34),
    "arrampicatore_card_sacchetto": (160, 154, 149),
    "arrampicatore_card_sacchetto_ombra": (98, 90, 88),
    # La luna piena con la sagoma del lupo che ulula, SOLO per la card "L'ululato
    # del lupo" (nono gioco, 6 settembre 2026). Stessa ragione dell'aquila e del
    # salmone: il gioco riusa l'avatar "lupo", gia' del terzo gioco (Le tracce del
    # lupo), quindi serve una card dedicata perche' le due non siano
    # indistinguibili. La sagoma nera del lupo e il contorno condividono "tratto"
    # (stesso quasi-nero del ricalco, `#060503`): non serve un ruolo a parte.
    # Famiglia dei crateri: `#d8c6a5` ancora, `#ccbd9b` a 18,0 di distanza (sopra
    # i 12, ruolo suo); `#9e9075` isolato (1,6%) e' l'orlo in ombra del disco.
    "lupo_luna_card": (240, 228, 205),
    "lupo_luna_card_cratere": (216, 198, 165),
    "lupo_luna_card_cratere_scuro": (204, 189, 155),
    "lupo_luna_card_orlo": (158, 144, 117),
    # Elena con sacchetto e lattina in mano, SOLO per la card "Pulisci il bosco"
    # (decimo gioco, 7 settembre 2026). Stessa ragione di pastore/arrampicatore:
    # protagonista umana, fra i sei animali nessuno le somiglia -- la card
    # dedicata non distingue due giochi con lo stesso animale, serve perche'
    # l'avatar non saprebbe cosa mostrare. Ruoli propri anche se i valori
    # coincidono con quelli di `PALETTE_GIOCO` (e' lo stesso ricalco, `elena.svg`),
    # cosi' l'Elena della card e quella in gioco non sono costrette a cambiare
    # insieme.
    "elena_card_pelle": (230, 166, 114),
    "elena_card_pelle_chiara": (225, 177, 140),
    "elena_card_capelli": (71, 22, 16),
    "elena_card_capelli_scuro": (48, 17, 10),
    "elena_card_canottiera": (239, 116, 19),
    "elena_card_gonnellina": (75, 143, 81),
    "elena_card_accessori": (122, 76, 39),
    "elena_card_accento": (201, 30, 31),
    # Il MONITOR della quinta tessera di Impostazioni ("Schermo", 11 settembre
    # 2026). Quattro grigi, piu' "bianco" per la faccia accesa e "tratto" per il
    # contorno: il ricalco ne ha sei in tutto.
    #
    # Non riusano i tre `tastiera_*` qui sopra, e la ragione e' la stessa che
    # tenne la tastiera lontana da `pelo_grigio` e `legno`: il vincolo
    # morderebbe. Monitor e tastiera sono due oggetti diversi nello stesso hub, e
    # ritoccare il grigio di uno non deve spostare l'altro -- per di piu' sono
    # due tessere della stessa schermata, che devono restare distinguibili.
    #
    # I quattro sono quattro e non uno perche' il foglio a contatto li mostra su
    # elementi diversi: la scocca col piede, la lumeggiatura chiara lungo il
    # bordo alto, il bordo scuro sotto la cornice, e l'ellisse d'ombra a terra.
    # Su un ruolo solo il monitor diventerebbe una macchia. L'ombra e' una TINTA
    # PIENA e non una sfumatura, quindi sta dentro la redline.
    # L'ombra si RICAVA dalla scocca sommando il delta del ricalco (+52,+38,+25),
    # non si sceglie a occhio: il primo tentativo l'aveva messa a 46 di distanza
    # dalla scocca contro i 115 del disegno, e il piede ci sarebbe sprofondato
    # dentro. E' la stessa regola delle famiglie, applicata al contrario --
    # li' si evita di ALLARGARE una coppia, qui di STRINGERLA.
    "schermo_scocca": (120, 134, 140),
    "schermo_scocca_chiara": (196, 206, 210),
    "schermo_scocca_scura": (58, 68, 74),
    "schermo_ombra": (172, 172, 165),
}

# Ruoli che nella palette monocromatica vanno sul colore di SFONDO invece che sul
# primario: contorno e pannello devono sparire dentro il fondo.
_RUOLI_SU_SFONDO = {"tratto", "fondo_tessera"}


def palette_illustrazione() -> dict:
    """Ruolo -> colore per gli asset SVG delle schermate.

    Unico punto da cui passano i colori delle illustrazioni.
    """
    if not ILLUSTRAZIONI_MONO:
        return dict(PALETTE_ILLUSTRAZIONE)
    # Il colore non porta piu' informazione: la ridondanza resta garantita da
    # sagoma, testo e audio.
    return {
        ruolo: (COLORE_SFONDO if ruolo in _RUOLI_SU_SFONDO else COLORE_PRIMARIO)
        for ruolo in PALETTE_ILLUSTRAZIONE
    }


def chiave_illustrazione() -> str:
    """Identifica la combinazione di colori delle illustrazioni, per la cache.

    Le quattro palette a colori condividono lo stesso ricalco, quindi la stessa
    chiave: si rasterizza una volta sola per tutte e quattro.
    """
    return f"mono-{PALETTE_CORRENTE}" if ILLUSTRAZIONI_MONO else "colori"


# --- L'avatar "la guida": colori suoi, non ruoli condivisi -------------------
# ECCEZIONE VOLUTA (decisione di Riccardo, 12 agosto 2026): la guida e' il
# ritratto dell'educatrice del progetto, ed e' un tributo. I suoi colori sono
# QUELLI DEL DISEGNO ORIGINALE e non passano dai ruoli di PALETTE_ILLUSTRAZIONE,
# che li avrebbero riportati sulla tavolozza naturalistica degli animali: la
# bandana e' ROSA, non il rosso di "accento", e lo zaino e' QUEL blu, non il
# grigio-azzurro di "legno". E' l'unico avatar che non condivide le tinte con
# gli altri sei, ed e' voluto.
#
# Restano qui e non nel file SVG perche' la redline vale lo stesso: tutti i
# colori dell'app si leggono in ui/tema.py. Il ricalco porta le forme, non le
# tinte.
PALETTE_GUIDA = {
    "linea": (13, 8, 7),          # contorno di ogni forma + lenti degli occhiali
    "pelle": (227, 170, 116),
    "pelle_ombra": (221, 178, 141),
    "bandana": (197, 82, 116),    # rosa
    "zaino": (59, 122, 163),      # blu dello zaino e del bastoncino
    # Il corpo dello zaino nella posa di spalle, che nel ricalco e' di un blu
    # staccato da quello di spalline e bastoncini. Visto da davanti lo zaino si
    # intravede appena e una tinta bastava; visto da dietro e' meta' della sagoma,
    # e con un colore solo diventava una macchia unica.
    "zaino_scuro": (42, 96, 132),
    "capelli": (79, 51, 28),      # capelli e scarponi
    "pantaloni": (60, 70, 72),
    "canottiera": (255, 255, 255),  # area chiusa trasparente, la riempie chiudi_fori
}


def palette_guida() -> dict:
    """Ruolo -> colore dell'avatar "la guida".

    Nella palette MONOCROMATICA i colori se ne vanno come per tutte le altre
    illustrazioni: li' il colore non deve portare informazione, ed e' la modalita'
    di un bambino che i colori non li distingue. Lasciare un solo disegno a colori
    proprio dove tutti gli altri li perdono sarebbe un difetto, non un tributo.
    """
    if not ILLUSTRAZIONI_MONO:
        return dict(PALETTE_GUIDA)
    return {
        ruolo: (COLORE_SFONDO if ruolo == "linea" else COLORE_PRIMARIO)
        for ruolo in PALETTE_GUIDA
    }


def chiave_guida() -> str:
    """Chiave di cache del foglio della guida (vedi chiave_illustrazione)."""
    return f"mono-{PALETTE_CORRENTE}" if ILLUSTRAZIONI_MONO else "colori"


# --- L'avatar "il programmatore": stessa eccezione della guida ---------------
# Ottavo avatar (29 agosto 2026), ricalco di un disegno generato per l'occasione,
# semplificato e alleggerito da Riccardo il 1 settembre 2026 (555 KB, era
# 2,15 MB). Stessa eccezione voluta della guida: e' un ritratto, e tiene i
# colori del disegno originale invece dei ruoli condivisi di
# PALETTE_ILLUSTRAZIONE. I valori vengono presi dal ricalco cosi' come sono
# (nessun ritaraggio): le tinte quasi gemelle della stessa zona (pelle/pelle
# in luce, maglietta/maglietta in ombra, grigio/grigio in ombra, che qui e'
# anche il grigio della barba) sono gia' state fuse su un ruolo solo a monte,
# in `ui/avatar.py::_RUOLI_PROGRAMMATORE` -- qui ogni ruolo ha un valore suo,
# mai condiviso con un altro che dovesse poter cambiare per conto proprio.
PALETTE_PROGRAMMATORE = {
    "linea": (19, 12, 8),
    "pelle": (237, 155, 118),
    "pelle_luce": (229, 168, 140),    # riflesso sulla testa calva, sulle mani
    "maglietta": (70, 113, 69),
    "maglietta_ombra": (74, 96, 59),  # pieghe della maglietta, iride degli occhi
    "grigio": (122, 120, 116),        # barba, fibbie, corpo della fotocamera
    "grigio_ombra": (138, 116, 106),  # ombra delle fibbie, obiettivo della fotocamera
    "marrone": (75, 45, 34),          # scarponi
    "zaino": (167, 24, 24),
    "pantaloncini": (179, 149, 114),
    "argento": (159, 152, 146),       # suola degli scarponi
    "bianco": (255, 255, 255),        # cinghie chiare, bianco degli occhi: aree chiuse, le riempie chiudi_fori
}


def palette_programmatore() -> dict:
    """Ruolo -> colore dell'avatar "il programmatore" (vedi palette_guida)."""
    if not ILLUSTRAZIONI_MONO:
        return dict(PALETTE_PROGRAMMATORE)
    return {
        ruolo: (COLORE_SFONDO if ruolo == "linea" else COLORE_PRIMARIO)
        for ruolo in PALETTE_PROGRAMMATORE
    }


def chiave_programmatore() -> str:
    """Chiave di cache del foglio del programmatore (vedi chiave_illustrazione)."""
    return f"mono-{PALETTE_CORRENTE}" if ILLUSTRAZIONI_MONO else "colori"


# --- Mani sopra la tastiera: line art, non illustrazione ----------------------
# Le mani NON passano da palette_illustrazione(): quella manda il ruolo "tratto"
# sul COLORE_SFONDO nella monocromatica, perche' li' i soggetti sono sagome piene
# e il contorno taglia dentro. Le mani sono cave (i tasti sotto devono restare
# leggibili), quindi il contorno E' il disegno: mandarlo sul fondo lo farebbe
# sparire. Sono elementi di interfaccia, come la tastiera, e seguono i suoi colori.
def palette_mani() -> dict:
    """Ruolo -> colore del foglio delle mani (un ruolo solo: la linea)."""
    return {"linea": COLORE_PRIMARIO}


def chiave_mani() -> str:
    """Chiave di cache del foglio delle mani.

    Sull'id della palette e non sull'esadecimale del primario: bianco_nero e
    bianco_blu hanno lo stesso primario ma evidenza diversa (bianco contro oro),
    e la variante col dito acceso dipende dall'evidenza.
    """
    return f"mani-{PALETTE_CORRENTE}"


# --- Le orme del sentiero (ui/scena_scelta_gioco.py) --------------------------
# STESSA REGOLA DELLE MANI, e per la stessa ragione: le orme posano sul FONDO
# NUDO, senza il pannello chiaro che le altre illustrazioni hanno sotto. Se
# passassero da palette_illustrazione() il loro contorno finirebbe su "tratto",
# che nella monocromatica vale il colore di SFONDO, e le campiture grigie
# scenderebbero sotto il 7:1 nelle palette a fondo chiaro. Un ruolo solo, sul
# primario: contrasto massimo garantito in tutte e cinque, senza casi speciali.
def palette_orme() -> dict:
    """Ruolo -> colore del foglio delle orme (un ruolo solo: la linea)."""
    return {"linea": COLORE_PRIMARIO}


def chiave_orme() -> str:
    """Chiave di cache del foglio delle orme (sull'id della palette, come le mani)."""
    return f"orme-{PALETTE_CORRENTE}"


# --- Palette dedicata del gioco "Marmotte in montagna" ------------------------
# ECCEZIONE VOLUTA (decisione educatrice/Riccardo): il minigioco usa una sua
# palette montagna a piu' colori, FISSA e indipendente dalle palette adattive del
# resto dell'app (non viene toccata da applica_palette). Resta a tinte piene ad
# alto contrasto. Il gioco legge da qui invece che dai COLORE_* globali.
# Rifatta in Fase 3 sugli asset illustrati (vedi ui/grafica.py): ogni voce e' un
# RUOLO, non una tinta. Due elementi con significato diverso non condividono mai
# la stessa voce, altrimenti diventa impossibile separarli ricolorando.
# Tutto il TESTO resta su fondi scuri (fascia superiore, cartello, barra) con
# contrasto >= 7:1; il cielo chiaro fa solo da sfondo alle illustrazioni, che si
# staccano grazie al contorno nero spesso.
PALETTE_GIOCO = {
    "sfondo": (18, 63, 82),         # fuori dal campo (fascia titolo e cornice)
    "intestazione": (14, 48, 64),   # barra del titolo
    "cielo": (31, 111, 139),        # cielo dentro il campo di gioco
    "tratto": (17, 17, 17),         # contorno nero di TUTTE le illustrazioni
    "bordo": (17, 17, 17),          # cornice del campo e dei riquadri
    "testo": (255, 255, 255),       # testo su fondo scuro
    "accento": (255, 204, 41),      # giallo: badge PUNTI, sole
    "testo_accento": (17, 17, 17),  # testo scuro dentro il giallo
    "monte_scuro": (38, 128, 85),   # verde monti sullo sfondo / abeti
    "terra": (87, 191, 114),        # verde del terreno
    "neve": (255, 255, 255),        # cuspidi innevate, denti, occhi, nuvola
    "marmotta": (176, 104, 46),     # pelo della marmotta
    "marmotta_chiaro": (232, 189, 138),  # ventre e muso della marmotta
    "buca_bordo": (169, 113, 60),   # bordo di terra della buca (parte chiara)
    "buca_bordo_scuro": (124, 79, 42),   # bordo di terra della buca (parte in ombra)
    "foro": (43, 29, 18),           # interno della buca
    "cartello": (255, 248, 225),    # cartellino della lettera
    "barra": (247, 251, 255),       # fondo della barra delle vite, in tutti i giochi
    # --- "Il pranzo dell'orso" (secondo minigioco) ---------------------------
    # Sfondo, cielo, terra, tratto e barra restano gli stessi: i due giochi
    # devono leggersi come una famiglia. Qui ci sono solo i soggetti propri.
    "orso": (139, 90, 43),          # pelo dell'orso
    "orso_chiaro": (206, 160, 106),  # muso, ventre e orecchie dell'orso
    "chioma": (46, 138, 74),        # fogliame del melo, parte in luce
    "chioma_scura": (32, 105, 57),  # fogliame del melo, parte in ombra
    "tronco": (124, 79, 42),        # tronco e rami del melo
    # La mela e' ROSSA (voluta da Riccardo), ma la lettera NON ci va sopra: nero
    # su questo rosso si ferma a 4,2:1, molto sotto il 7:1 della redline. La
    # lettera va sulla zona chiara al centro della mela -- il riflesso piatto che
    # hanno le mele illustrate -- dove fa 15:1. Sono due ruoli perche' devono
    # poter avere colori diversi: e' esattamente il caso in cui il vincolo morde.
    "mela": (192, 57, 43),
    "mela_chiara": (247, 226, 176),  # zona centrale su cui si stampa la lettera
    "foglia": (76, 165, 63),        # foglia attaccata al picciolo della mela
    "fiore": (242, 169, 192),       # petali dei fiori del prato
    "vita_vuota": (176, 189, 199),  # segnaposto di una vita gia' persa
    # --- "Le tracce del lupo" (terzo minigioco) ------------------------------
    # Il cielo resta quello degli altri due: un cielo invernale chiaro renderebbe
    # invisibili i fiocchi bianchi E appiattirebbe il campo (chiaro sopra, chiaro
    # sotto). Anche `neve` resta com'e' -- occhi del lupo, cappucci di cresta e
    # abeti -- e non va confuso col MANTO, che e' il terreno: sono due ruoli
    # perche' devono poter avere colori diversi, ed e' il vincolo di sempre.
    # In questa scena finiscono tre bianchi vicini (manto, sentiero, fiocchi):
    # solo due possono stare sul bianco puro, il terzo deve staccarsi.
    "manto": (226, 236, 244),        # il terreno innevato, appena azzurrato
    "manto_ombra": (188, 208, 224),  # la fascia di neve battuta del sentiero
    # Il bordo della fascia. Non e' decorazione: neve battuta su neve fresca sono
    # due bianchi vicini, e senza una riga che li separi il sentiero non si legge
    # come sentiero -- e' la prima cosa vista nella resa di controllo.
    "manto_bordo": (146, 173, 199),
    "orma": (38, 48, 57),            # incavo dell'orma: scuro, e' il segnale
    "orma_scura": (24, 32, 40),      # la parte in ombra dell'incavo
    # Bordo di neve smossa intorno all'impronta. Fino al giro scorso questo ruolo
    # era la "zona chiara" su cui si stampava la lettera dentro l'orma; le
    # impronte nuove sono piccole e piene, e la lettera e' salita SOPRA il gruppo,
    # sulla neve, dove fa 16,8:1 invece di 15:1. Il ruolo resta ma cambia mestiere.
    "orma_chiara": (247, 250, 253),
    # Il pelo del lupo e' molto piu' scuro del `pelo_grigio` (141,154,165) degli
    # avatar: quello e' tarato su un pannello chiaro, qui il fondo e' un manto
    # quasi bianco e verrebbe slavato. Cosi' fa 8,2:1 sulla neve.
    "lupo": (62, 72, 82),
    "lupo_chiaro": (150, 162, 172),  # muso, ventre, interno delle orecchie
    # Gli alberi sono un foglio a se' (`alberi.svg`, tre sagome x con/senza neve) e
    # non riusano `chioma`/`chioma_scura` dell'orso: quelle sono il fogliame di un
    # melo in primavera, questi sono conifere sotto la neve, e non devono essere
    # costretti allo stesso verde. Il tronco invece divide `tronco` col melo: un
    # tronco e' un tronco, e non c'e' motivo perche' debbano differire.
    # I verdi sono QUATTRO perche' il ricalco ne porta quattro: ogni sagoma ha il
    # suo, e la terza (quella tonda) ne usa due per l'ombra. Averli separati e'
    # quello che rende un bosco fitto un bosco e non una macchia sola.
    "abete_chiaro": (74, 158, 92),
    "abete": (46, 138, 74),
    "abete_medio": (36, 112, 62),
    "abete_scuro": (26, 87, 47),
    # --- "Il nido dell'aquila" (quarto minigioco) ----------------------------
    # Cielo, terra, tratto, cartello e barre restano quelli degli altri tre: i
    # quattro giochi devono leggersi come una famiglia. Qui ci sono solo i
    # soggetti propri. Il bosco riusa i quattro verdi degli abeti e `tronco`:
    # sono la stessa famiglia semantica -- fogliame di conifera e legno -- e non
    # devono mai avere colori diversi fra loro.
    #
    # Ricalco rev3 del 30 agosto 2026 (pomeriggio): l'aquila madre col verme
    # rosso, sostituisce il ricalco della mattina. Qui i valori restano vicini
    # all'ORIGINALE del ricalco (bruni naturali, non schiariti): la ragione e'
    # opposta a quella della prima versione (sotto, per l'archivio) -- li' il
    # bruno andava schiarito per staccarsi dal `cielo` scuro condiviso, qui
    # l'aquila sta sopra il cielo CHIARO dedicato di questo gioco
    # (`nido_cielo`, vedi sotto: la stessa tinta ora unica di tutto il cielo
    # della scena), dove un bruno piu' scuro e naturale contrasta meglio.
    # Misurato con `controlla_ricalco.py` + un render coi colori isolati uno a
    # uno (non "a occhio" sul disegno intero): dieci tinte, una sola famiglia
    # -- `#4f3326` dista 18,2 da `#532e15` (il puntinato scuro del petto) e
    # prende `aquila_scura` = `aquila` + il delta del ricalco (-4, +5, +17),
    # le altre otto sono isolate e hanno ognuna il proprio ruolo.
    "aquila": (83, 46, 21),          # piumaggio principale (ali, dorso, petto)
    "aquila_scura": (79, 51, 38),    # puntinato scuro del petto, = aquila + delta
    "aquila_chiara": (120, 70, 37),  # macchie piu' chiare su ali e collo
    "aquila_testa": (171, 154, 139),  # testa grigia
    "becco": (239, 180, 43),         # becco e artigli
    "becco_chiaro": (225, 179, 93),  # riflesso chiaro di becco e artigli
    # Il verme: prima non si notava (segnalazione dell'educatrice), ora e'
    # rosso e ben distinto sia dal becco dorato sia dal piumaggio bruno.
    "verme": (218, 86, 81),          # corpo del verme
    "verme_scuro": (156, 93, 84),    # segmenti del verme
    # `preda`/`preda_chiara`/`lepre` servivano stambecco, cervo e lepre della
    # traversata orizzontale bocciata dall'educatrice il 30 agosto 2026 (vedi
    # `archivio/aquila_traversata.py`): restano qui SOLO per l'archivio, il gioco
    # vivo non li disegna piu'. Non si tolgono: se un giorno si riattacca il
    # vecchio gioco, deve ritrovare gli stessi colori senza doverli reinventare.
    # Le stesse chiavi `aquila`/`aquila_scura`/`becco` di sopra le servivano
    # anche a lui (stesso uccello, ricalco vecchio, valori piu' chiari --
    # non piu' quelli attuali): se il vecchio gioco tornasse, andrebbero
    # ritarati sul ricalco vecchio, non riletti da qui.
    "preda": (176, 104, 46),
    "preda_chiara": (232, 189, 138),
    "lepre": (178, 141, 105),
    # --- Rifacimento "Il nido dell'aquila": nido fisso (Fase 3, 30 agosto 2026) --
    # La scena del nido (`nido_pulcini.svg`) e' un disegno UNICO che copre tutto
    # il foglio -- cielo, nuvole dipinte e nido sono un solo tracciato connesso,
    # non soggetti separabili con un ritaglio.
    #
    # Revisione pomeridiana (stesso giorno): il primo giro mandava le tre tinte
    # del cielo dipinto su DUE ruoli diversi (uno fuso col `cielo` scuro
    # condiviso, l'altro piu' chiaro), e il risultato in resa erano due bande
    # visibili, non un cielo unito. Riccardo ha chiesto un cielo a TINTA UNICA,
    # piu' chiaro di quello condiviso -- campionato sul suo mock, la banda
    # chiara indicata era gia' quasi esattamente questa tinta. Ora le tre tinte
    # del cielo dipinto vanno TUTTE su questo unico ruolo, tenuto separato dal
    # `cielo` scuro condiviso con marmotte/orso/lupo (che qui non si usa piu':
    # il rettangolo piatto del campo, per questo solo gioco, si dipinge con
    # `nido_cielo` invece di `cielo` -- vedi `giochi/aquila.py::disegna`).
    "nido_cielo": (146, 199, 224),
    # Il nido: due tinte di rametto isolate, piu' una famiglia di due (l'ancora
    # e il suo riflesso, che nel ricalco distano 14,8 e non si fondono).
    "nido": (146, 96, 45),
    "nido_scuro": (96, 62, 28),
    "nido_chiaro": (196, 148, 74),
    "nido_riflesso": (184, 143, 81),        # = nido_chiaro + delta ricalco (-12,-5,7)
    "pulcino": (247, 196, 56),
    # La lacrima del pulcino triste (`pulcini_facce.svg`, 30 agosto 2026). Il
    # valore resta quello del ricalco: quella tinta nel file non e' solo la
    # goccia, e' anche la frangia di antialiasing lungo i contorni della faccia
    # (411 frammenti dentro il solo pulcino triste, quasi tutti righe da un
    # pixel). Finche' resta li' dov'e' non si vede nessuno; spostarla su un
    # azzurro piu' deciso le accenderebbe tutte intorno agli occhi -- e' la
    # stessa trappola delle macchie del 29 agosto, vista prima invece che dopo.
    # La goccia non ha bisogno di piu' colore: a staccarla dal giallo e' il
    # contorno nero, come in ogni altra illustrazione del progetto.
    "lacrima": (183, 218, 230),

    # --- Quinto gioco: "Lo zaino di Silvia" ----------------------------------
    # Due fogli a scena intera (sentiero.svg, rifugio.svg), i primi del progetto
    # che si disegnano interi invece che a ritagli. Sono i RICALCHI NUOVI del 29
    # agosto 2026, disegnati con meno fiori: il tentativo di diradarli sul ricalco
    # vecchio era stato bocciato, e la strada buona era rifare il disegno (vedi
    # note/giochi.md). Portano 17 e 29 tinte, ma piu' della meta' si appoggia sui
    # ruoli che c'erano gia': cielo, neve (nuvole, cime innevate, canottiera e
    # petali, che nel ricalco sono BUCHI e non tinte), tratto, terra, i verdi.
    #
    # Il PRATO in luce dei due fogli dello zaino: fino al 30 ottobre 2026 stava
    # su `terra`, il verde condiviso con marmotte, orso, parete e pastore. Poi
    # l'educatrice l'ha chiesto "un po' piu' chiaro" (E26 del piano di ottobre) e
    # solo qui: e' `terra` (87, 191, 114) piu' (16, 15, 16), +20 % di luminosita'.
    # Lo stesso delta va anche su `terra_ombra` e `cespuglio_scuro`, che sono la
    # sua famiglia: schiarirne uno solo allargherebbe le distanze e accenderebbe
    # le schegge (regola qui sotto).
    "prato_zaino": (103, 206, 130),
    # Il verde in ombra dei versanti: e' il secondo verde per estensione del
    # sentiero e non e' fogliame, quindi non puo' prendersi un ruolo `abete`.
    # Era (58, 143, 82): + (16, 15, 16) col prato, il 30 ottobre 2026.
    "terra_ombra": (74, 158, 98),
    # Il sentiero di terra battuta su cui cammina Silvia. E' il soggetto della
    # scena -- e' letteralmente "il sentiero delle dita" -- e va staccato dal
    # verde: qui il contrasto col prato conta piu' del realismo.
    "terra_battuta": (198, 154, 96),
    # --- I valori qui sotto sono RICAVATI, non scelti ------------------------
    # Regola nata il 29 agosto 2026 dalle "macchie" comparse sulla faccia di
    # Silvia e sul prato (vedi note/giochi.md). Un ricalco di Inkscape porta
    # centinaia di schegge minuscole: nel disegno non si vedono perche' hanno un
    # colore quasi identico a quello su cui poggiano. Mandare quelle due tinte su
    # due ruoli che nella palette stanno LONTANI le accende tutte -- il prato e i
    # suoi ciuffi distavano 7 nel ricalco e 42 qui dentro, sei volte tanto.
    #
    # Quindi, per ogni FAMIGLIA di tinte di un ricalco: si ancora la tinta
    # dominante (quella che copre piu' area) al ruolo che le spetta, e gli altri
    # passi si ricavano sommando il DELTA DEL RICALCO. Chi nel ricalco dista meno
    # di 12 non prende un ruolo suo: si fonde sull'ancora. Ritoccare uno di questi
    # valori a occhio rimette le macchie.
    #
    # Le rocce sono ancorate a `roccia_scura` (#6f7192 del sentiero, la faccia in
    # ombra del massiccio). Non possono riusare `monte` / `monte_scuro`, che nelle
    # marmotte sono VERDI: qui sono cime rocciose e un monte verde con la neve in
    # cima non si legge. Sono quattro: la quinta tinta del ricalco dell'arrivo
    # (#897d95) dista 10 da #8e8599 e si fonde su `roccia_chiara`.
    "roccia_lontana": (175, 172, 206),
    "roccia_chiara": (153, 147, 157),
    "roccia": (125, 136, 160),
    "roccia_scura": (116, 118, 151),
    # Il verde piu' scuro del ricalco dell'arrivo: le macchie di bosco in ombra.
    # Ricavato da `terra_ombra`, a cui si fondono anche i due verdi dei cespugli
    # (nel ricalco distano 6 e 11). NON riusa gli `abete_*`, che sono le conifere
    # del gioco del lupo: quelli stanno su un'altra scala e riaccenderebbero le
    # schegge. Era (46, 139, 74): + (16, 15, 16) col prato, il 30 ottobre 2026.
    "cespuglio_scuro": (62, 154, 90),
    # Il rifugio: i legni, l'intonaco, la pietra e la lamiera del tetto. I legni
    # sono ancorati a `legno_scuro` (#744927, i tronchi della baita, che sono anche
    # i capelli di Silvia). `legno_medio` e `legno_notte` sono nati col ricalco
    # nuovo: il primo era su `tronco`, che pero' e' il melo dell'orso e gli alberi
    # del lupo e non poteva seguire questa scala; il secondo sono gli stipiti e la
    # porta, che dentro la propria cornice sparirebbero.
    "legno_chiaro": (138, 106, 93),
    "legno_medio": (143, 101, 73),
    "legno_scuro": (110, 77, 54),
    "legno_ombra": (74, 53, 49),
    "legno_notte": (36, 21, 22),
    "tetto": (97, 94, 85),
    # Pelle di Silvia e pietre del rifugio: nel ricalco sono lo stesso tracciato.
    # Ancorate a `pietra`.
    "pietra": (209, 151, 109),
    "pietra_ombra": (205, 140, 98),
    "intonaco": (207, 155, 132),
    # Silvia e' DISEGNATA DENTRO il foglio dell'arrivo, e il ricalco a livelli
    # annidati le fa condividere quasi tutte le tinte con la scena: la pelle sta
    # sullo stesso tracciato della pietra, i capelli su quello dei tronchi, le
    # spalline dello zaino su quello della roccia. Solo due tinte sono soltanto
    # sue, e prendono i valori di PALETTE_GUIDA cosi' che la guida che saluta
    # all'arrivo sia della stessa bandana e degli stessi pantaloni della guida
    # che cammina, che invece e' un foglio suo.
    "bandana": (197, 82, 116),
    "pantaloni": (60, 70, 72),
    # I pannelli con le istruzioni e con l'invito a ripartire non hanno un ruolo
    # loro: stanno su `cartello`, cioe' la stessa carta crema del cartellino delle
    # parole e del fumetto della guida (richiesta di Riccardo, 29 agosto 2026 --
    # "tutto color crema"). Erano su `accento`, il giallo del badge PUNTI: nero su
    # giallo fa 13,0:1, nero sulla carta crema 18,4:1.
    # La parte di parola gia' digitata, sul cartellino (255, 248, 225). Rosso
    # scuro, MISURATO e non scelto a occhio: fa 8,3:1 sul cartellino, contro i
    # 17,8:1 del nero delle lettere ancora da battere. Il rosso piu' vivo che
    # avevo messo prima (168, 24, 24) si fermava a 7,04:1 -- passava la redline
    # per quattro centesimi, che non e' un margine. E sotto c'e' comunque la barra
    # piena: il colore da solo non porta mai l'informazione.
    "parola_fatta": (150, 18, 18),

    # --- Sesto gioco: "Il salto del salmone" ---------------------------------
    # Tre ricalchi del 31 agosto 2026 (`fiume.svg`, `orso_pesca.svg`,
    # `salmoni.svg`). Come per Silvia, i valori qui sotto NON sono scelti a
    # occhio: dove due tinte del ricalco hanno schegge in comune, la seconda si
    # RICAVA sommando all'ancora il delta del ricalco. Le schegge le ha contate
    # `controlla_ricalco.py` piu' una passata di `get_bounding_rects` per tinta.
    #
    # L'acqua. Un solo azzurro pieno per fiume, cascata e laghetto: le correnti
    # e le increspature nel ricalco sono LINEE NERE sopra la campitura, non un
    # secondo blu -- e' cosi' che l'acqua resta una tinta sola.
    "acqua": (50, 130, 176),
    # Il cielo di questo gioco, che nel ricalco e' la stessa tinta dei riflessi
    # chiari sul fiume. Restano insieme apposta: sono lo stesso azzurro chiaro e
    # non devono poter divergere. NON riusa `nido_cielo` (l'aquila), che ha
    # quasi lo stesso valore ma e' il cielo di un altro gioco: legarli
    # costringerebbe due scene diverse a cambiare insieme.
    "fiume_cielo": (139, 200, 225),
    # Il masso su cui siede l'orso, e la sua faccia in ombra. Sono le due tinte
    # piu' pulite del foglio (5 e 14 frammenti in tutto): tengono i valori del
    # ricalco, che gia' li separa di 76. Nel ricalco vecchio il chiaro era anche
    # il SOLE, che dal 30 ottobre 2026 non c'e' piu' (la scena "solo prato").
    "masso": (205, 166, 85),
    "masso_scuro": (146, 119, 75),
    # La roccia delle pareti e il monte lontano. Il monte porta 2501 schegge
    # dentro il campo della roccia: nel ricalco distano 51, e la palette li
    # tiene alla stessa distanza (valore RICAVATO, = roccia + il delta del
    # ricalco). Accenderli sarebbe la macchia del 29 agosto 2026 daccapo.
    "monte_lontano": (97, 112, 125),
    # L'erba delle rive, e dal 30 ottobre 2026 tutto il prato sopra il fiume.
    # Ricavata da `abete`, che nel ricalco era la stessa tinta dei versanti verdi
    # e delle conifere (oggi solo dei tre abeti): 313 schegge del verde scuro stanno
    # dentro il verde chiaro, e nel ricalco i due distano 32. Mandare l'erba su
    # `terra` (87, 191, 114) li avrebbe portati a 78, e le avrebbe accese tutte.
    "riva": (71, 150, 58),
    # L'orso pescatore. Il pelo e il ventre coincidono col ricalco del melo
    # (distano 5 e 5 dai valori di `orso`/`orso_chiaro`): e' lo stesso orso, e
    # deve restare lo stesso marrone del secondo gioco. Le altre due tinte sono
    # sue e si RICAVANO dall'ancora: la canna e' una famiglia dichiarata dallo
    # script (dista 27,7 dal pelo, 658 frammenti), il bruno scuro delle orecchie
    # e del muso e' isolato ma tiene comunque il delta del ricalco.
    "canna": (114, 82, 52),
    "orso_scuro": (80, 54, 31),
    # Il salmone. `salmone` e' anche il pesce che l'orso tiene in bocca nella
    # posa della presa (nel foglio degli orsi e' una tinta a se'): e' lo stesso
    # pesce, deve avere lo stesso grigio.
    "salmone": (81, 103, 112),
    "salmone_chiaro": (199, 210, 217),
    "salmone_striscia": (215, 134, 142),
    "salmone_pinna": (158, 157, 158),
    # Il galleggiante. Due ruoli propri e non `mela`/`accento`, che pure hanno
    # valori vicini: il rosso della mela e il giallo del badge PUNTI sono altre
    # due cose, e un galleggiante non deve essere costretto a cambiare con loro.
    "galleggiante": (180, 53, 40),
    "galleggiante_giallo": (244, 195, 44),
    # --- Settimo gioco: "Il maglione del pastore" ----------------------------
    # Tre ricalchi del 1 settembre 2026: `pascolo.svg` (la scena), `pastore.svg`
    # (il pastore in canottiera e col maglione) e `pecore.svg` (la pecora intera
    # e quella tosata).
    #
    # I QUATTRO VERDI del pascolo sono legati fra loro da coppie strette -- 10,
    # 15, 19 e 28 di distanza nel ricalco -- e sono quindi il caso che accende le
    # schegge se si sceglie un ruolo per volta guardando il nome. Qui non se ne
    # sceglie nessuno: si ancora il verde dominante (#55ab67, il prato in primo
    # piano, un quarto dell'inchiostro) al ruolo `terra` che esiste gia', e tutti
    # gli altri si RICAVANO traslando del vettore che porta l'ancora sull'ancora,
    # cioe' (+2, +20, +11). Una traslazione conserva TUTTE le distanze, non solo
    # quelle vincolate: le sei coppie sotto 30 restano identiche al ricalco.
    #
    # La stessa traslazione va anche a cresta e cespugli, che confinano coi verdi
    # (32 e 39 di distanza): trattarli a parte li avrebbe staccati dal prato.
    # Il cielo invece prende il ruolo `cielo` degli altri sei giochi -- nel
    # ricalco dista 68 da tutto, quindi non e' vincolato da nessuno, e cosi' il
    # settimo gioco resta in famiglia con gli altri.
    #
    # Il pastore NON passa da `palette_guida()` come Silvia, che pure e' un
    # personaggio umano su un foglio suo: quella palette e' ADATTIVA e in
    # monocromatica lui diventerebbe l'unica figura mono di una scena a colori.
    # I giochi hanno una palette fissa, e i suoi ruoli stanno qui.
    "pastore_cresta": (43, 106, 102),        # le creste scure dietro i monti
    "pastore_collina": (68, 171, 109),       # terra + (-19, -20, -5)
    "pastore_monte": (61, 156, 118),         # terra + (-26, -35, +4)
    "pastore_monte_erba": (62, 164, 105),    # terra + (-25, -27, -9)
    "pastore_cespuglio": (83, 125, 63),      # macchie di verde scuro sul versante
    "pastore_cespuglio_scuro": (80, 113, 93),
    # Il grigio della pietra: il tetto della baita e i sassi sparsi nel prato.
    # Un ruolo solo per due cose che sono la stessa cosa (roccia), e che non
    # devono mai poter divergere.
    "pastore_pietra": (152, 153, 152),
    # Le pareti di legno della baita e le sue travi scure. Due ruoli e non uno:
    # nel disegno la porta sta DENTRO il suo stipite, e sullo stesso ruolo
    # sparirebbe. E' la stessa ragione di `bruno`/`bruno_scuro` del rifugio.
    "pastore_baita": (146, 97, 56),
    "pastore_legno_scuro": (99, 59, 29),
    # Il pastore. `pastore_sgabello` e' RICAVATO (= maglione + il delta del
    # ricalco): le due tinte distano 15 e lo sgabello porta 271 frammenti dentro
    # il campo del maglione. La barba, i capelli e la canottiera non sono qui:
    # nel ricalco sono aree chiuse trasparenti, e le riempie `chiudi_fori` col
    # bianco di `neve`.
    "pastore_pelle": (224, 164, 111),
    "pastore_pantaloni": (68, 58, 47),
    "pastore_sciarpa": (183, 54, 40),        # rosso proprio, non `mela`: una
                                             # sciarpa e una mela sono due cose
    "pastore_forbici": (154, 158, 161),
    "pastore_maglione": (150, 96, 48),
    "pastore_sgabello": (136, 91, 50),       # = maglione + (-14, -5, +2)
    # Le pecore. La lana e' bianco SPORCO e non `neve`: gli occhi sono fori
    # riempiti di bianco pieno, e su un bianco identico sparirebbero dentro il
    # vello. Il terzo rosa del ricalco (#e5b19d) non ha un ruolo suo: dista 5,9
    # dalla pelle tosata, cioe' nel disegno non si distingue, e va fuso.
    "pastore_lana": (247, 244, 236),
    "pastore_lana_ombra": (215, 206, 187),
    "pastore_tosata": (232, 182, 164),
    "pastore_tosata_ombra": (209, 145, 124),
    # --- Ottavo gioco: "Il piccolo arrampicatore" ----------------------------
    # Sette ricalchi del 2 settembre 2026. La roccia arriva da SEI fogli diversi
    # (`parete_1/2/3/4`, `cengia`, `appigli`), e questo e' il primo gioco in cui
    # dei fogli distinti devono combaciare fra loro: si attaccano uno sopra
    # l'altro mentre il mondo scorre in verticale.
    #
    # Cio' che rende invisibili le tre giunture e' tutto qui: la roccia dominante
    # dei sei fogli sta a #827a6d, #857e70, #837b6e, #878074, #867e71, #878174 --
    # sei valori entro ~7 l'uno dall'altro -- e vanno TUTTI su `parete`. Dopo la
    # ricolorazione sono lo stesso identico grigio, quindi il punto in cui un
    # foglio finisce e comincia il successivo non ha nessun gradino di tinta.
    # Se qualcuno un giorno spezza questa regola dando a un foglio un grigio suo,
    # le giunture si accendono e non fa cadere niente: c'e' un test apposta
    # (`tests/test_parete.py`).
    #
    # Gli altri passi NON si scelgono, si RICAVANO col delta del ricalco, ed e'
    # la ragione per cui i ruoli sono nove invece di tre. Fondere sull'ancora
    # tutto cio' che sta sopra i 12 sarebbe stato piu' corto e SBAGLIATO: fondere
    # azzera una distanza ma puo' allargarne un'altra, ed e' successo davvero in
    # prova -- fondendo #9b9385 su `parete_chiara`, la sua distanza dalla costola
    # del foglio 1 passava da 25 a 41 e accendeva le schegge dell'una dentro
    # l'altra. Una traslazione conserva ogni distanza, una fusione no.
    "parete": (133, 126, 113),           # la roccia, l'ancora dei sei fogli
    "parete_chiara": (167, 159, 145),    # le placche in luce e i piani illuminati
    "parete_costola": (141, 137, 125),   # la costola verticale del foglio 1
    "parete_chiara_scura": (154, 146, 132),   # l'ombra dentro la placca chiara
    "parete_placca": (176, 167, 153),    # la placca alta del foglio 2
    "parete_scura": (90, 82, 71),        # fessure e ombre, il valore condiviso
    # Due fessure con un ruolo proprio, e non e' pedanteria: nel foglio 1 la
    # crepa e' un taglio profondo (#4f483e) e nel foglio 2 e' l'ombra di un
    # diedro (#625c4f), cioe' due cose diverse e distanti 24 nel ricalco. Sullo
    # stesso ruolo una delle due si sarebbe allontanata dalla propria roccia di
    # 17 punti piu' del disegno, che e' esattamente cio' che la regola vieta.
    "parete_crepa": (79, 72, 62),
    "parete_diedro": (98, 92, 79),
    "parete_ombra": (56, 45, 34),        # l'ombra sotto lo strapiombo, foglio 3
    # Il bambino, ridisegnato il 30 ottobre 2026 (E7 + D6 del piano di ottobre).
    # I valori sono i codici chiesti a Gemini -- quelli del bambino di prima per
    # pelle, maglietta, pantaloni e rosso -- e non quelli un po' spenti usciti dal
    # ricalco: nel ricalco nessuna tinta del bambino e' vicina a un'altra (la piu'
    # vicina al tratto, i capelli, sta a 66), quindi spostarle non accende
    # schegge. Il rosso fa caschetto, imbrago e scarpette insieme (un tracciato
    # solo). I capelli restano scuri perche' lo stesso marrone corre in un filo
    # sottile lungo tutti i contorni. I denti del trionfo sono un'area chiusa
    # trasparente e li riempie `chiudi_fori` col bianco di `neve`: il bianco non
    # consuma un ruolo.
    "arrampicatore_pelle": (233, 172, 133),
    "arrampicatore_maglietta": (240, 193, 47),
    "arrampicatore_pantaloni": (46, 89, 143),
    "arrampicatore_casco": (166, 63, 47),
    "arrampicatore_capelli": (90, 58, 34),
    "arrampicatore_sacchetto": (160, 154, 149),
    "arrampicatore_sacchetto_ombra": (98, 90, 88),
    # --- "L'ululato del lupo" (nono minigioco) --------------------------------
    # Scena notturna: NON riusa il cielo chiaro di marmotte/orso/lupo/aquila ne'
    # i verdi alpini di `monte`/`monte_scuro`/`abete_*` (quelli sono tarati su un
    # giorno d'estate) -- di notte il cielo e' blu scuro e i monti sono grigi
    # innevati al chiaro di luna, un'altra famiglia di colori.
    # Il cielo, un blu solo dal secondo ricalco (30 ottobre 2026). Il 6 settembre
    # era stato schiarito a (20, 68, 125) perche' il lupo se ne staccasse, e aveva
    # ottenuto il contrario: stessa luminosita' del suo corpo, 1,05:1. Il 30
    # ottobre (E24 del piano di ottobre, l'educatrice: "piu' contrasto fra il lupo
    # e lo sfondo") va nel verso giusto, molto piu' scuro, insieme al corpo del
    # lupo un po' piu' chiaro: lupo/cielo 3,08:1, e luna, stelle e cartellino
    # passano da 8-10:1 a 15-18:1. Misure e scelta di Riccardo fra tre varianti:
    # `note/giochi/luna.md`.
    "cielo_notte": (6, 18, 46),
    # Il CORPO del lupo che ulula non ha piu' un ruolo suo: dal 7 novembre 2026
    # (terzo ricalco) e' BIANCO e sta nel tracciato di `neve`, 18,5:1 sul cielo.
    # Era `lupo_notte`, (90, 100, 112), 3,08:1, tolto con lui. Il pelo chiaro e'
    # `lupo_notte_pelo`, piu' sotto.
    # La NEVE dei versanti al chiaro di luna (`#bbc3cb`, 9,0% dell'inchiostro).
    # Non e' `neve`: il ricalco ha TRE passi di bianco -- le cuspidi e le stelle
    # (aree chiuse trasparenti, che `chiudi_fori` riempie di `neve` puro), questa
    # neve appena in ombra, e il grigio dei versanti (`monte_notte`). Mandarla su
    # `neve` come si era fatto il 6 settembre 2026 ne fondeva due in uno e
    # appiattiva i monti in una macchia bianca: il difetto che Riccardo ha
    # descritto come "colori delle montagne fatti male". Il valore e' quello del
    # ricalco, cosi' il rapporto con i vicini resta quello del disegno.
    "neve_notte": (187, 195, 203),
    # Il grigio dei versanti in ombra e della cengia sotto il lupo (`#949da4`,
    # 12,3%: l'ancora della sua famiglia, col valore del ricalco).
    "monte_notte": (148, 157, 164),
    # Gli abeti: il corpo (`#889c93`, 9,25% -- e' il secondo passo della famiglia
    # dei monti, valore = ancora + il delta del ricalco) e il loro fianco in
    # ombra (`#788983`, 2,96%). La frangia `#76887e` (0,26%) non fa un terzo
    # albero: la manda sullo scuro `giochi/luna.py::_RUOLI_NOTTE`.
    # NOMI CORRETTI il 6 settembre 2026: `#889c93` disegna gli ABETI, non i
    # monti, e stava su un ruolo che si chiamava `monte_notte_scuro`. Il colore
    # non cambia di un punto, il nome invece si': un ruolo e' semantico, e col nome
    # sbagliato la prossima taratura avrebbe schiarito i monti muovendo i pini.
    "abete_notte": (136, 156, 147),
    "abete_notte_scuro": (120, 137, 131),
    # L'OMBRA della roccia su cui e' seduto il lupo (`#747c82`, 2,3%, nella
    # famiglia degli abeti in ombra a 12,4). Fino al 7 novembre 2026 era la
    # stessa tinta del pelo chiaro del lupo e si chiamava `lupo_notte_chiaro`;
    # dal terzo ricalco il pelo ha un tracciato suo e questa e' solo roccia.
    "roccia_notte_ombra": (117, 125, 131),
    # Il pelo CHIARO del lupo (collo, petto, muso: `#ccd1d6`, 0,97%), scelto da
    # Riccardo il 7 novembre 2026: grigio chiarissimo sul corpo bianco, 12,2:1
    # sul cielo. Nella famiglia della neve dei versanti (`neve_notte`) a 26,3:
    # sopra i 12, ruolo suo, e il valore e' quello chiesto, non il delta del
    # ricalco (+18, +15, +12 darebbe (205, 210, 215): lo stesso numero).
    # Il nome NON e' `lupo_chiaro`: quello e' il muso del lupo diurno del terzo
    # gioco, e riusarlo riscriverebbe zitto zitto la sua voce.
    "lupo_notte_pelo": (205, 210, 215),
    # Il disco lunare (`lupo_luna_disco.svg`): base panna, poi due crateri (una
    # famiglia: `#d6c5a7` ancora 13,6%, `#ccbd9d` a 16,2 di distanza -- sopra i
    # 12, quindi ruolo suo per la regola normale, non fuso) e una terza tinta
    # isolata (`#a09277`, 4,4%) che nel disegno e' l'orlo in ombra del disco, non
    # un cratere: ruolo a parte.
    "luna": (240, 229, 209),
    "cratere_luna": (214, 197, 167),
    "cratere_luna_scuro": (204, 189, 157),
    "luna_orlo": (160, 146, 119),
    # --- "Pulisci il bosco" (decimo minigioco) --------------------------------
    # Elena e' DENTRO il bosco, non lo guarda da lontano come negli altri nove.
    # Il bosco NON e' costruito con dei ruoli: e' una scena intera ricalcata
    # (`bosco_elena.svg`), e i ruoli qui sotto sono i suoi colori. Fino
    # all'8 settembre 2026 il fondo era invece un terreno disegnato a fasce piu'
    # un corridoio di tronchi seminati lungo un mondo che scorreva: bocciato da
    # Riccardo, vedi `note/giochi/elena.md`.
    #
    # `sottobosco` resta e non e' un residuo: e' il verde scuro pieno sotto gli
    # angoli arrotondati del campo, cioe' quello che si vede negli spicchi che la
    # scena rettangolare non copre.
    "sottobosco": (24, 58, 38),
    # La scena intera (`bosco_elena.svg`). I valori sono quelli del ricalco: una
    # traslazione IDENTITA' conserva tutte le distanze fra le tinte, quindi
    # nessuna delle schegge del ricalco si accende. Non si trasla su `terra` come
    # fa il pascolo del pastore perche' qui i TRONCHI distano 37 dal fogliame --
    # sono dentro il vincolo, andrebbero traslati con lui, e la traslazione dei
    # verdi (-43, +42, +44) li porterebbe da marroni a verde acqua.
    "bosco_cielo": (153, 208, 236),
    "bosco_terra": (184, 142, 94),
    "bosco_terra_scura": (149, 116, 81),
    "bosco_prato": (130, 149, 70),
    "bosco_verde_ombra": (101, 118, 56),
    "bosco_corteccia": (105, 77, 50),
    "bosco_corteccia_scura": (86, 60, 45),     # = bosco_corteccia + (-19, -17, -5)
    "bosco_chioma": (76, 100, 56),
    "bosco_chioma_scura": (60, 78, 49),        # = bosco_chioma + (-16, -22, -7)
    # Elena stessa (`elena.svg`, foglio pose): pelle, capelli, canottiera
    # arancione, gonnellina verde, e un ruolo unico per stivali/sacco/impugnatura
    # del bastone raccoglitore -- nel ricalco condividono lo stesso bruno
    # (`#7a4c27`/`#83522b`, a 11,5 di distanza: sotto la soglia dei 12, si
    # fondono sull'ancora).
    "elena_pelle": (230, 166, 114),
    "elena_pelle_chiara": (225, 177, 140),
    "elena_capelli": (71, 22, 16),
    "elena_capelli_scuro": (48, 17, 10),   # = elena_capelli + il delta del ricalco
    "elena_canottiera": (239, 116, 19),
    "elena_gonnellina": (75, 143, 81),
    "elena_accessori": (122, 76, 39),
    "elena_accento": (201, 30, 31),   # dettaglio rosso sulla lattina che tiene in mano
    # I quattro rifiuti a terra (`rifiuti_bosco.svg`): lattina, cartaccia,
    # bottiglia di plastica e sacchetto. Bottiglia e sacchetto condividono la
    # stessa plastica (`plastica`/`plastica_chiara`/`plastica_piega`); l'ombra di
    # contatto e' UNICA e condivisa da tutti e quattro gli oggetti.
    "plastica": (162, 210, 200),
    "plastica_chiara": (170, 185, 192),
    "plastica_piega": (113, 179, 168),
    "carta": (222, 209, 179),
    "carta_chiara": (204, 189, 156),
    "lattina_corpo": (181, 48, 48),
    "lattina_etichetta": (203, 64, 62),
    "lattina_metallo": (204, 239, 232),
    "ombra_rifiuto": (85, 81, 72),
}

# --- Metriche visive (indipendenti dalla palette) -----------------------------
# La cornice di focus ha DUE misure distinte, perche' fanno due mestieri diversi:
# lo SPESSORE e' quanto si vede, la SPORGENZA e' quanto spazio serve intorno al
# pulsante. Tenerle legate (la sporgenza era FOCUS_BORDO_PX*2) voleva dire che
# ingrossare la riga spingeva la cornice piu' in fuori, e a 1280x720 lo spazio
# intorno ai pulsanti e' contato.
FOCUS_BORDO_PX = 9       # WCAG 2.4.13: bordo di focus spesso e ad alto contrasto
FOCUS_SPORGENZA_PX = 12  # di quanto la cornice sta fuori dal pulsante, per lato
INTERLINEA = config.INTERLINEA

# --- Stato corrente (popolato da applica_palette) -----------------------------
PALETTE_CORRENTE = "colori"
ILLUSTRAZIONI_MONO = False
COLORE_SFONDO = (0, 0, 0)
COLORE_PRIMARIO = (255, 215, 0)
COLORE_FATTO = (0, 230, 118)
COLORE_ERRORE = (255, 23, 68)
COLORE_EVIDENZA = (64, 196, 255)
# La cornice che dice "sei qui". E' un ruolo A SE' e non un riuso di "evidenza",
# che fa gia' troppi mestieri (riempimento dei tasti accesi sulla tastiera,
# intestazioni, tasti nuovi del Percorso): li' serve un colore che stia bene
# come CAMPITURA, qui uno che stacchi dal fondo E dal primario. Su richiesta
# dell'educatrice (22 agosto 2026) e' una tinta DIVERSA dal primario in tutte le
# palette a colori -- prima era quasi sempre uguale al primario, e la selezione
# si distingueva solo per la seconda cornice.
COLORE_FOCUS = (255, 255, 255)
COLORE_BLOCCATO = (130, 130, 130)
# Parte di frase GIA' DIGITATA nell'esercizio Frasi (Fase 3). E' un ruolo a se' e
# non un riuso di "fatto" perche' ha il vincolo opposto: deve staccarsi dal TESTO
# primario, non dal fondo -- e "fatto" e' uguale al primario in tutte e cinque le
# palette (barre e titoli lo usano proprio per stare sul fondo). Dov'e' possibile
# e' rosso, come chiesto; dove il primario e' gia' rosso passa al bianco, e nella
# monocromatica torna sul primario perche' li' il colore non porta informazione:
# il progresso lo dice la BARRA piena sotto il testo (ui/widget.py::disegna_frase),
# che e' anche l'unico modo di vedere uno SPAZIO digitato.
COLORE_DIGITATO = (255, 100, 100)


def applica_palette(nome: str) -> None:
    """Imposta i colori globali dalla palette `nome` (default: 'colori')."""
    global PALETTE_CORRENTE, ILLUSTRAZIONI_MONO
    global COLORE_SFONDO, COLORE_PRIMARIO, COLORE_FATTO, COLORE_ERRORE
    global COLORE_EVIDENZA, COLORE_FOCUS
    global COLORE_BLOCCATO, COLORE_DIGITATO

    p = PALETTE.get(nome, PALETTE["colori"])
    PALETTE_CORRENTE = nome if nome in PALETTE else "colori"
    COLORE_SFONDO = p["sfondo"]
    COLORE_PRIMARIO = p["primario"]
    COLORE_FATTO = p["fatto"]
    COLORE_ERRORE = p["errore"]
    COLORE_EVIDENZA = p["evidenza"]
    COLORE_FOCUS = p.get("focus", p["evidenza"])
    COLORE_BLOCCATO = p["bloccato"]
    COLORE_DIGITATO = p.get("digitato", p["primario"])
    ILLUSTRAZIONI_MONO = p.get("illustrazioni_mono", False)


def nome_palette(nome: str) -> str:
    """Etichetta leggibile di una palette."""
    return PALETTE.get(nome, PALETTE["colori"])["nome"]


# --- Font ---------------------------------------------------------------------
# Il font e' un'impostazione dell'educatrice (Fase 3) e funziona esattamente come
# la palette: uno stato globale che le scene NON leggono mai da se', perche' tutto
# passa da crea_font. Cambiarlo a runtime ridisegna l'app intera.
FONT_CORRENTE = config.FONT_IDS[0]
_percorso_font: str | None = None


def _dati_font(nome: str) -> dict:
    return config.FONT_DISPONIBILI.get(nome) or config.FONT_DISPONIBILI[config.FONT_IDS[0]]


def applica_font(nome: str) -> None:
    """Imposta il font globale dall'id `nome` (default: il primo di FONT_IDS).

    Svuota la cache di crea_font, che e' chiavata sui SOLI px: senza, il font
    vecchio resterebbe a schermo finche' non cambia la risoluzione. Le altre due
    cache che dipendono dal font -- ui/widget.py::_CORPI_MISURATI e i glifi di
    ui/widget_tastiera.py -- se ne occupano da se' portandolo nella chiave.
    """
    global FONT_CORRENTE, _percorso_font

    dati = config.FONT_DISPONIBILI.get(nome)
    if dati is None:
        nome, dati = config.FONT_IDS[0], config.FONT_DISPONIBILI[config.FONT_IDS[0]]
    FONT_CORRENTE = nome
    percorso = dati["file"]
    _percorso_font = str(percorso) if percorso.exists() else None
    crea_font.cache_clear()


def nome_font(nome: str) -> str:
    """Etichetta leggibile di un font (il nome tecnico, quello che va A SCHERMO)."""
    return _dati_font(nome)["nome"]


def voce_font(nome: str) -> str:
    """Slug della clip vocale di un font (il nome SEMPLICE, quello che si sente)."""
    return _dati_font(nome)["voce"]


@functools.lru_cache(maxsize=None)
def crea_font(px: int) -> pygame.font.Font:
    """Font corrente in grassetto alla dimensione richiesta, con cache.
    Ripiega su un sans-serif di sistema in grassetto se il file manca.
    """
    return _font_da(_percorso_font, px)


@functools.lru_cache(maxsize=None)
def crea_font_di(id_font: str, px: int) -> pygame.font.Font:
    """Un font PRECISO, indipendente da quello corrente.

    Serve alla sola schermata Carattere, dove ogni riga deve scrivere il proprio
    nome nel font che rappresenta: con l'anteprima dal vivo, disegnarle col font
    corrente le renderebbe tutte uguali proprio mentre le si confronta.
    """
    percorso = _dati_font(id_font)["file"]
    return _font_da(str(percorso) if percorso.exists() else None, px)


def _font_da(percorso: str | None, px: int) -> pygame.font.Font:
    px = max(8, int(px))
    if percorso:
        return FontRiga(percorso, px)
    return pygame.font.SysFont(None, px, bold=True)


# I caratteri che la riga di un font deve contenere TUTTI: quelli che si
# battono sulla tastiera italiana e quelli che l'app scrive -- l'ASCII, i
# simboli di Latin-1 (° § £ ...), le minuscole accentate, l'euro. Restano fuori
# le MAIUSCOLE accentate (À È ...), che dalla tastiera non escono e che l'app
# non scrive: in Luciole salgono fino a 1,06 volte il corpo, e farci stare la
# riga avrebbe rimpicciolito ogni scritta per una lettera che non compare mai.
# Se una compare lo stesso non viene tagliata: vedi FontRiga.render.
CARATTERI_DELLA_RIGA = (
    "".join(chr(c) for c in range(0x21, 0x7F))
    + "".join(chr(c) for c in range(0xA1, 0xC0) if c != 0xAD)  # 0xAD: trattino invisibile
    + "".join(chr(c) for c in range(0xDF, 0x100))
    + "€"
)


class FontRiga(pygame.font.Font):
    """Un font con una riga ONESTA: alta quanto i glifi che deve contenere.

    Nasce da Luciole (24 ottobre 2026). Il suo file dichiara un'ascesa pari
    all'asta della "d" (80 a corpo 100), ma il puntino della "i" sale a 84-87,
    "/" e "$" a 88, le accentate a 91. SDL_ttf allora fa due cose che non fanno
    cadere niente e disegnano sbagliato in silenzio:

      - una scritta che contiene un glifo piu' alto dell'ascesa viene SPOSTATA
        IN GIU' di quel tanto, tutta intera. Disegnando un carattere alla volta
        (la frase delle Frasi) la "i" scendeva di 7 px sotto le altre lettere;
      - la superficie e' alta quanto la riga piu' l'interlinea del file (122 px
        contro i 102 di `get_height`), con l'inchiostro tutto in cima: chi
        centrava la scritta in un riquadro misurato su `get_height` (la lettera
        dell'esercizio Tasti) la vedeva uscire dal bordo alto.

    La correzione: la linea di base sta SEMPRE alla stessa altezza, quella che
    contiene tutti i CARATTERI_DELLA_RIGA, e superficie, `get_height` e
    `size` dicono la stessa altezza. Per un font che li contiene gia' -- oggi
    Liberation e DejaVu Sans -- non cambia niente, nemmeno un pixel: la
    correzione scatta solo se serve (`corretto`).
    """

    def __init__(self, percorso: str, px: int):
        super().__init__(percorso, px)
        self._ascesa_sdl = super().get_ascent()
        sotto_sdl = super().get_linesize() - self._ascesa_sdl
        metriche = [m for m in super().metrics(CARATTERI_DELLA_RIGA) if m]
        tetto = max(m[3] for m in metriche)
        fondo = max(-m[2] for m in metriche)
        self.corretto = tetto > self._ascesa_sdl or fondo > sotto_sdl
        self._ascesa = max(self._ascesa_sdl, tetto)
        self._discesa = max(-super().get_descent(), fondo)

    def _tetto(self, testo: str) -> tuple[int, int]:
        """(linea di base di SDL, linea di base nostra) per questo testo. La
        nostra si alza oltre `_ascesa` solo per un glifo fuori elenco (una
        maiuscola accentata): meglio una scritta fuori riga che una tagliata."""
        alto = max((m[3] for m in super().metrics(testo) if m), default=0)
        return max(self._ascesa_sdl, alto), max(self._ascesa, alto)

    def get_height(self) -> int:
        return self._ascesa + self._discesa if self.corretto else super().get_height()

    def get_linesize(self) -> int:
        return self.get_height() if self.corretto else super().get_linesize()

    def get_ascent(self) -> int:
        return self._ascesa if self.corretto else super().get_ascent()

    def get_descent(self) -> int:
        return -self._discesa if self.corretto else super().get_descent()

    def size(self, testo):
        larghezza, altezza = super().size(testo)
        if not self.corretto or not testo:
            return larghezza, altezza
        return larghezza, self._tetto(str(testo))[1] + self._discesa

    def render(self, testo, antialias, colore, sfondo=None, wraplength=0):
        img = super().render(testo, antialias, colore, sfondo, wraplength)
        if not self.corretto or not testo or wraplength or "\n" in str(testo):
            return img
        base_sdl, base = self._tetto(str(testo))
        nuova = pygame.Surface((img.get_width(), base + self._discesa), img.get_flags(), img)
        if img.get_bitsize() == 8:  # senza antialias: superficie a tavolozza
            nuova.set_palette(img.get_palette())
        chiave = img.get_colorkey()
        if img.get_flags() & pygame.SRCALPHA:
            # Su una superficie a zero, la somma e' una copia esatta: un blit
            # normale fonderebbe i bordi sfumati col nero del fondo.
            nuova.fill((0, 0, 0, 0))
            nuova.blit(img, (0, base - base_sdl), special_flags=pygame.BLEND_RGBA_ADD)
            return nuova
        nuova.fill(chiave if chiave is not None else sfondo)
        nuova.blit(img, (0, base - base_sdl))
        if chiave is not None:
            nuova.set_colorkey(chiave)
        return nuova


def svuota_cache_font() -> None:
    """Svuota entrambe le cache dei font.

    Le fixture dei test che chiudono pygame devono farlo, se no il modulo dopo
    si ritrova Font invalidi ("font module quit since font created"): la cache e'
    di modulo e sopravvive a pygame.quit().
    """
    crea_font.cache_clear()
    crea_font_di.cache_clear()


def px_da_frazione(altezza_schermo: int, frazione: float) -> int:
    """Converte una frazione dell'altezza schermo in pixel (font nativamente grandi)."""
    return max(8, int(altezza_schermo * frazione))


# Inizializza i globali ai default.
applica_palette("colori")
applica_font(FONT_CORRENTE)
