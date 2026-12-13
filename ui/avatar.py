"""Avatar: 6 animali di montagna + la guida + il programmatore (FASE-2 §4.2,
grafica rifatta in Fase 3, ottavo avatar il 29 agosto 2026).

Il bambino ne sceglie solo i sei animali (`AVATAR_SCELTA`): la guida e il
programmatore sono usciti dalla scelta il 24 ottobre 2026 e restano disegni dei
giochi (`AVATAR_DISEGNI`).

I sei animali vengono da un unico ricalco a tinte piatte, `assets/grafica/avatar.svg`,
ricolorato per ruolo da ui/grafica.py come la home e il minigioco. Prima erano
silhouette disegnate qui a `pygame.draw`: un ripiego della Fase 2 che stonava con
il resto dell'app illustrata.

Il soggetto resta riconoscibile dalla SUA SAGOMA e dai tratti caratteristici (corna,
palchi, ali, orecchie; per la guida bandana, zaino e bastoncino; per il
programmatore testa calva, barba e fotocamera), non dal colore: i sei animali
condividono una tavolozza naturalistica corta, e nella palette monocromatica tutti
e otto perdono comunque ogni tinta.

La guida e il programmatore stanno ciascuno in un FOGLIO SUO (`avatar_guida.svg`,
`avatar_programmatore.svg`) invece che nel character sheet degli animali: i sei
ritagli qui sotto sono tarati al pixel su quel ricalco, e rifarlo con altri soggetti
li sposterebbe tutti.

REDLINE: i colori arrivano SEMPRE da ui.tema (palette_illustrazione per gli animali,
palette_guida/palette_programmatore per i due ritratti), mai da qui.
"""
from __future__ import annotations

import pygame

import config
from ui import grafica, tema

# Due elenchi, perche' i mestieri sono due (24 ottobre 2026, E8 e D5 del piano di
# ottobre). Fino ad allora erano un elenco solo, e togliere la guida dalla scelta
# del bambino avrebbe tolto anche il disegno al gioco dello zaino.
#
# AVATAR_SCELTA: fra cosa sceglie il bambino quando crea il profilo, nell'ordine in
# cui li sfoglia. Sono i sei animali, e l'elenco vero sta in config perche' lo
# legge anche core/profili.py (un profilo con un avatar che non c'e' piu' si legge
# come marmotta).
AVATAR_SCELTA: list[str] = list(config.AVATAR_PROFILI)
# AVATAR_DISEGNI: tutto quello che questo modulo sa disegnare. In piu' dei sei ci
# sono la guida (il gioco dello zaino, la pagina della lezione) e il rifugista (la
# parete), che non sono piu' avatar da scegliere ma restano personaggi dei giochi.
AVATAR_DISEGNI: list[str] = AVATAR_SCELTA + ["guida", "programmatore"]

NOMI_AVATAR: dict[str, str] = {
    "marmotta": "marmotta",
    "stambecco": "stambecco",
    "aquila": "aquila",
    "orso": "orso",
    "lupo": "lupo",
    "cervo": "cervo",
    "guida": "la guida",
    # "il programmatore" fino al 3 settembre 2026 (richiesta di Riccardo): il
    # personaggio e l'asset (avatar_programmatore.svg, id "programmatore" in
    # AVATAR_DISEGNI) restano quelli, cambia solo il nome che sente/legge chi gioca.
    "programmatore": "il rifugista",
}


def nome_avatar(id_avatar: str) -> str:
    return NOMI_AVATAR.get(id_avatar, id_avatar)


# --- Asset -------------------------------------------------------------------
# Character sheet 3x2; i ritagli sono nello spazio del foglio rasterizzato a
# _FOGLIO (rettangoli dati da controlla_ricalco.py).
_FOGLIO = (2816, 1536)
_RITAGLI = {
    "marmotta": (50, 78, 705, 668),
    "stambecco": (1020, 26, 631, 754),
    "aquila": (1770, 104, 991, 580),
    "orso": (56, 858, 986, 642),
    "lupo": (1174, 808, 578, 714),
    "cervo": (1923, 666, 745, 844),
}
# I codici colore del ricalco non hanno significato: qui diventano ruoli. Le tinte
# sotto l'1% sono frange di antialiasing del vettorializzatore e vanno sullo stesso
# ruolo della tinta vicina, mai su un ruolo proprio.
#
# Il secondo bruno (#5d3b1d) finisce anch'esso su "pelo" invece che su un ruolo
# scuro tutto suo: nel disegno fa gli zoccoli e le zampe dell'orso, ma e' anche
# pulviscolo sparso sulle ali dell'aquila e sul dorso dell'orso. Nell'originale
# non si vede (i due bruni sono quasi identici); su un colore diverso diventerebbe
# sporco. Zoccoli e zampe restano leggibili grazie al contorno nero.
_RUOLI = {
    "#070403": "tratto", "#080402": "tratto", "#060302": "tratto",
    "#634120": "pelo", "#5d3b1d": "pelo",
    "#62401f": "pelo", "#613f1e": "pelo", "#603e1e": "pelo", "#5e3c1d": "pelo",
    "#e1bb8c": "pelo_chiaro",   # ventri, musi, stambecco, corna, palchi, becco
    "#8f969a": "pelo_grigio",   # lupo
}

# --- La guida: foglio a parte, un soggetto solo ------------------------------
# Ricalco di una foto dell'educatrice del progetto. Il foglio si rasterizza a
# meta' del formato degli animali (un soggetto solo, e la tessera piu' grande e'
# ~420 px): 650 px di soggetto sono gia' un abbondante 1,5x.
_FOGLIO_GUIDA = (1536, 768)
_RITAGLI_GUIDA = {"guida": (138, 63, 542, 650)}
# ECCEZIONE VOLUTA: i ruoli sono quelli di tema.PALETTE_GUIDA, non quelli degli
# animali. La guida e' un tributo all'educatrice e tiene i colori del disegno
# originale: bandana rosa (non il rosso di "accento") e zaino di quel blu (non il
# grigio-azzurro di "legno"). Anche le due tinte della pelle restano due: qui non
# c'e' una tavolozza corta da rispettare, c'e' un disegno da non tradire.
_RUOLI_GUIDA = {
    "#0d0807": "linea",
    "#e3aa74": "pelle",
    "#ddb28d": "pelle_ombra",
    "#c55274": "bandana",
    "#3b7aa3": "zaino",
    "#4f331c": "capelli",
    "#3c4648": "pantaloni",
}

# --- Il programmatore: foglio a parte, stessa eccezione della guida ----------
# Ricalco di un disegno generato per l'occasione (29 agosto 2026), semplificato
# e alleggerito da Riccardo il 1 settembre 2026 (era 2,15 MB, ora 555 KB: vedi
# note/schermate.md). Ritaglio dato da `controlla_ricalco.py` sul file cosi'
# come arriva da Inkscape (1536x1536, un soggetto solo): niente da ritarare, si
# usa la risoluzione con cui e' stato controllato.
_FOGLIO_PROGRAMMATORE = (1536, 1536)
_RITAGLI_PROGRAMMATORE = {"programmatore": (451, 37, 740, 1478)}
# ECCEZIONE VOLUTA, la stessa della guida: i ruoli sono quelli di
# tema.PALETTE_PROGRAMMATORE, non quelli degli animali, e i valori restano
# quelli del ricalco. Il nuovo ricalco e' molto piu' semplice del primo (11
# tinte invece di 18: niente piu' ombre separate su zaino e pantaloncini, la
# barba condivide il grigio delle fibbie/fotocamera) -- le due coppie di tinte
# quasi gemelle rimaste (pelle/pelle_luce, maglietta/maglietta_ombra,
# grigio/grigio_ombra) restano fuse su un ruolo condiviso qui sotto.
_RUOLI_PROGRAMMATORE = {
    "#130c08": "linea",
    "#ed9b76": "pelle",
    "#e5a88c": "pelle_luce",
    "#467145": "maglietta",
    "#4a603b": "maglietta_ombra",
    "#7a7874": "grigio",
    "#8a746a": "grigio_ombra",
    "#4b2d22": "marrone",
    "#a71818": "zaino",
    "#b39572": "pantaloncini",
    "#9f9892": "argento",
}

# (lato, colori correnti) -> disegni gia' scalati. Gli avatar compaiono a tre
# misure diverse (scelta avatar, tessere dei profili, intestazione del menu) e
# ognuna va scalata una volta sola, non a ogni frame.
_disegni_scalati: dict[tuple, dict[str, pygame.Surface]] = {}


def _disegni(lato: int) -> dict[str, pygame.Surface]:
    chiave = (lato, tema.chiave_illustrazione())
    if chiave not in _disegni_scalati:
        P = tema.palette_illustrazione()
        pezzi = grafica.foglio(
            "avatar.svg", _RUOLI, P, _RITAGLI, _FOGLIO,
            chiave_palette=tema.chiave_illustrazione(),
            # I palchi del cervo salgono accanto alla coda dell'aquila: i due
            # rettangoli si accavallano e ognuno raccoglie una briciola dell'altro.
            ripulisci=tuple(_RITAGLI),
            # Il ricalco ha tolto il bianco ovunque: occhi, denti e testa
            # dell'aquila sono aree chiuse trasparenti da richiudere.
            con_fori=tuple(_RITAGLI), colore_fori=P["bianco"],
        )
        G = tema.palette_guida()
        guida = grafica.foglio(
            "avatar_guida.svg", _RUOLI_GUIDA, G, _RITAGLI_GUIDA, _FOGLIO_GUIDA,
            chiave_palette=tema.chiave_guida(),
            # Niente `ripulisci`: c'e' un soggetto solo, non ha vicini da cui
            # raccogliere briciole. I fori sono la canottiera e i due riflessi
            # sulle lenti, chiusi come gli occhi degli animali.
            con_fori=tuple(_RITAGLI_GUIDA), colore_fori=G["canottiera"],
        )
        R = tema.palette_programmatore()
        programmatore = grafica.foglio(
            "avatar_programmatore.svg", _RUOLI_PROGRAMMATORE, R,
            _RITAGLI_PROGRAMMATORE, _FOGLIO_PROGRAMMATORE,
            chiave_palette=tema.chiave_programmatore(),
            # Niente `ripulisci`, stesso motivo della guida: un soggetto solo.
            # I fori sono le cinghie bianche, il bianco degli occhi e i piccoli
            # riflessi (fotocamera, lacci delle scarpe): il ricalco ha tolto il
            # bianco ovunque, come sempre.
            con_fori=tuple(_RITAGLI_PROGRAMMATORE), colore_fori=R["bianco"],
        )
        # Dizionario nuovo, non `pezzi |= guida`: grafica.foglio restituisce il
        # dizionario che tiene in cache, e aggiornarlo lo inquinerebbe.
        _disegni_scalati[chiave] = {
            n: grafica.scala_per_contenere(img, lato)
            for n, img in {**pezzi, **guida, **programmatore}.items()
        }
    return _disegni_scalati[chiave]


def superficie_avatar(id_avatar: str, lato: int) -> pygame.Surface:
    """Il solo disegno di `id_avatar` (senza pannello), scalato a `lato`.

    Usata da `disegna_avatar` qui sotto e da chi deve posare l'illustrazione su
    un pannello che disegna gia' per conto suo (es. `ui/scena_percorso.py`, che
    ci mostra l'avatar scelto dal bambino al posto della guida che indica).
    """
    disegni = _disegni(lato)
    # I profili vecchi possono avere avatar che non esistono piu': si ripiega
    # sulla marmotta invece di far cadere l'app.
    return disegni[id_avatar if id_avatar in disegni else "marmotta"]


def disegna_avatar(superficie: pygame.Surface, id_avatar: str, rect: pygame.Rect) -> None:
    """Disegna l'animale `id_avatar` dentro `rect`, sul suo pannello chiaro."""
    P = tema.palette_illustrazione()
    # Pannello chiaro sotto l'illustrazione: da' al contorno nero qualcosa su cui
    # mordere quando i colori sono pieni. Nelle palette monocromatiche pannello e
    # contorno valgono il colore di sfondo, quindi spariscono da soli e resta la
    # sagoma piena di prima: nessun ramo condizionale da tenere in piedi.
    lato_pannello = int(min(rect.width, rect.height) * config.FRAZIONE_PANNELLO_AVATAR)
    pannello = pygame.Rect(0, 0, lato_pannello, lato_pannello)
    pannello.center = rect.center
    pygame.draw.rect(superficie, P["fondo_tessera"], pannello, border_radius=12)
    pygame.draw.rect(superficie, P["tratto"], pannello, width=4, border_radius=12)

    lato = int(min(rect.width, rect.height) * config.FRAZIONE_ILLUSTRAZIONE_AVATAR)
    disegno = superficie_avatar(id_avatar, lato)
    superficie.blit(disegno, disegno.get_rect(center=rect.center))
