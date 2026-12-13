"""Gioco "Il salto del salmone" (Fase 3, tema montagna) — sesto minigioco.

Un orso siede su un masso in mezzo alla cascatella, con la canna da pesca. Sotto
di lui, nel laghetto, salta fuori dall'acqua UN salmone alla volta in uno dei
`config.PESCA_PUNTI_X` punti fissi, con una lettera sul cartellino sopra la
testa. Digitarla fa alzare la canna all'orso, che si ritrova il pesce in bocca;
sbagliando si perde una vita ma la lettera RESTA (si puo' riprovare, come nel
lupo e nell'aquila); scaduto il tempo il salmone si rituffa e la vita si perde
comunque. La partita finisce quando finiscono le vite: non c'e' un traguardo, ed
e' quello che Riccardo ha chiesto il 31 agosto 2026.

**Bersaglio FERMO.** Il salmone esce con un salto breve
(`config.PESCA_SALTO_S`, dentro `DURATA_ANIMAZIONE_MS`) e poi resta immobile per
tutto il tempo in cui la lettera e' leggibile. E' la lezione dell'aquila: la
versione con un bersaglio che attraversava il campo l'educatrice l'ha bocciata
(leggere una lettera che si sposta e' molto piu' difficile per un ipovedente), e
la richiesta di Riccardo diceva la stessa cosa con parole sue -- "la lettera
rimane fissa finche' il salmone non torna sott'acqua". Il cartellino compare
quando il salto e' finito e sparisce quando comincia il tuffo: non sale e non
scende mai insieme al pesce.

**Tempo che resta: NESSUN indicatore visivo.** Come marmotte e aquila, e per la
ragione con cui Riccardo aveva corretto l'aquila il 30 agosto 2026: far sfumare
il cartellino peggiorerebbe la leggibilita' proprio dove serve di piu'. Il
cartellino resta a piena leggibilita' per tutta la sua durata e poi il salmone si
rituffa di colpo.

**Le tre espressioni dell'orso** (richiesta di Riccardo) sono tre pose intere e
non tre facce: `calmo` con la canna abbassata, `preso` con la canna alzata e il
salmone in bocca, `affamato` con la bocca aperta quando la lettera e' sbagliata o
scaduta. Sono un'aggiunta al segnale, mai il segnale: la presa si sente (suono) e
si vede (PUNTI), l'errore si sente e si vede (una vita in meno sulla barra).

**La lenza non e' disegnata negli asset**: dalla punta della canna
(`config.PESCA_PUNTA_CANNA`, misurata sul raster) al galleggiante la tira
`pygame` con una riga. Cotta dentro l'SVG, il ritaglio dell'orso sarebbe
diventato un rettangolo altissimo e quasi vuoto, e la lunghezza del filo sarebbe
rimasta congelata a una risoluzione sola. Con la canna alzata (posa `preso`) la
lenza non si disegna: l'orso ha appena tirato su.

**Nessun movimento continuo.** La scena e' ferma: si muovono soltanto il salmone
che salta e si rituffa -- meno di `DURATA_ANIMAZIONE_MS` -- e le tre pose
dell'orso, che sono stati e non animazioni. C'era una schiuma che scorreva ai
piedi della cascata, chiesta da Riccardo e poi fatta togliere da lui lo stesso
giorno (*"animazione cascata e confondente e brutta a livello grafico"*): il
codice, e soprattutto le misure che ci stanno dietro, sono in
`archivio/pesca_schiuma.py`.

**Lo spruzzo, non l'anello.** Il salmone esce da uno spruzzo bianco che resta
acceso per tutto il tempo in cui il pesce e' fuori. Fa due mestieri: dice che il
pesce sta uscendo dall'acqua, e nasconde il taglio netto della sagoma sul pelo
dell'acqua (il salmone si disegna ritagliato sopra la linea d'acqua). Al suo
posto c'era un anello di increspatura concentrico, tolto su richiesta di Riccardo
-- *"confonde, lascia solo effetto splash"* -- e archiviato con la schiuma.

Grafica: tre ricalchi del 31 agosto 2026 -- `fiume.svg` (la scena, senza figure,
rifatta il 30 ottobre 2026 "solo prato": vedi `_RUOLI_SCENA`),
`orso_pesca.svg` (le tre pose) e `salmoni.svg` (salmone, galleggiante, spruzzo).
Tenere le figure fuori dallo sfondo non e' una comodita': un ricalco di Inkscape
e' a livelli annidati, e un soggetto disegnato dentro la scena non si potrebbe
piu' staccare (vedi CLAUDE.md).
"""
from __future__ import annotations

import random

import pygame

import config
from audio.suoni import slugs_lettera
from core import profili
from giochi.gioco_base import GiocoBase, disegna_pronti
from ui import grafica, tema, widget

# Nome sotto cui il record di questo gioco sta nel profilo (vedi core/profili.py).
NOME_GIOCO = "pesca"
# Titolo leggibile: pagina Record giochi, card della schermata di scelta e testo
# della sua clip vocale. Non nomina l'orso apposta: "Il pranzo dell'orso" esiste
# gia' (secondo gioco) e due titoli con la stessa parola, letti a voce, si
# confondono. Qui il bersaglio e' il salmone, ed e' il salmone che da' il nome.
TITOLO_GIOCO = "Il salto del salmone"
# Animale protagonista. E' l'orso, come nel secondo gioco: la card pero' NON
# mostra l'avatar (mostrerebbe due volte lo stesso animale e le due card
# diventerebbero indistinguibili), mostra l'illustrazione dedicata dichiarata
# qui sotto. Vedi `ui/scena_scelta_gioco.py::_CARD_DEDICATE`.
AVATAR_GIOCO = "orso"
# Illustrazione dedicata della card, al posto dell'avatar semplice: il salmone
# che salta, che e' anche il bersaglio del gioco.
CARD_GIOCO = "salmone"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset: la scena -----------------------------------------------------------
# Un foglio unico a scena intera, come i due di Silvia: prato, tre abeti, rive,
# fiume, cascata, laghetto e il masso VUOTO su cui si siede l'orso. Nessun
# soggetto da ritagliare, quindi il ritaglio e' tutto il foglio.
# Dal 30 ottobre 2026 e' "solo prato" (E23 del piano di ottobre: "meno sfondo,
# magari lasciare solo il prato"): via cielo, nuvole, sole, montagne e colline, e
# i tre abeti restano (Riccardo). Non e' un ricalco di Gemini nuovo ma il foglio
# di prima ripulito pixel per pixel e RICALCATO da Riccardo in Inkscape
# (`Mock Giochi/Prototipi Pesca/solo_prato.py`, sorgente in
# `sorgenti/grafica/orso e salmoni/sfondo-solo-prato.*`): per questo masso,
# cascata, punti del salmone e punta della canna sono rimasti dove erano.
_FOGLIO_SCENA = "fiume.svg"
_FOGLIO_SCENA_MISURA = (2752, 1536)
_RITAGLI_SCENA = {"scena": (0, 0, 2752, 1536)}
# Dieci tinte, le nove di prima spostate di un'unita' dal ricalco nuovo, piu' il
# bianco. I ruoli e la palette non sono cambiati, e le due coppie RICAVATE tengono
# lo stesso delta di prima (lo verifica `tests/test_pesca.py`):
#  - `#6f6c67` era il monte lontano; ora le montagne non ci sono e resta solo
#    come frangia lungo i contorni (0,23 %), ma il suo valore resta ricavato da
#    `roccia` + il delta del ricalco, perche' le frange stanno dentro la roccia;
#  - `#569f52` (il prato) e `#3d9362` (gli abeti) distano 32 come prima: `riva` e'
#    ricavata da `abete`. Mandare il prato su `terra` (87,191,114) li porterebbe
#    a 78 -- e' la macchia del 29 agosto 2026 daccapo;
#  - `#8ac7e0` ora e' solo i riflessi chiari sul fiume (il cielo non c'e' piu').
# Il bianco (schiuma e cascata) prima era un BUCO riempito da `chiudi_fori`;
# nel ricalco nuovo e' un tracciato vero, `#fefefe`. `con_fori` resta, a costo
# zero, nel caso un ricalco futuro lo lasci di nuovo trasparente.
_RUOLI_SCENA = {
    "#040a09": "tratto",
    "#3181af": "acqua",
    "#8ac7e0": "fiume_cielo",
    "#8b848a": "roccia",
    "#6f6c67": "monte_lontano",
    "#3d9362": "abete",
    "#569f52": "riva",
    "#cca554": "masso",
    "#91764a": "masso_scuro",
    "#fefefe": "neve",
}

# --- Asset: le tre pose dell'orso ----------------------------------------------
# I tre ritagli hanno la STESSA linea di base (tutti finiscono a y 1414 sul
# foglio): la posa `preso` e' piu' alta solo perche' la canna e' alzata. Per
# questo si scalano tutte alla stessa LARGHEZZA e si ancorano in BASSO -- con
# l'ancoraggio in alto l'orso sobbalzerebbe a ogni cambio di espressione.
_FOGLIO_ORSO = "orso_pesca.svg"
_FOGLIO_ORSO_MISURA = (2816, 1536)
_RITAGLI_ORSO = {
    "calmo": (74, 330, 904, 1084),
    "preso": (962, 85, 911, 1329),
    "affamato": (1852, 330, 906, 1084),
}
# Sei tinte. `#8b5826` e `#cb9e66` distano 5 dai valori di `orso`/`orso_chiaro`
# del secondo gioco: e' lo stesso orso e tiene lo stesso marrone. `#72502f` e'
# una famiglia dichiarata dallo script (dista 27,7 dal pelo, 658 frammenti) e
# `canna` vale pelo + il delta del ricalco; `#50341a` e' isolata ma tiene
# comunque il delta, per la stessa ragione. `#5a5f5f` e' il salmone che l'orso
# tiene in bocca: va sul ruolo `salmone` del foglio dei pesci, perche' e' lo
# stesso pesce. Il bianco di occhi, denti e artigli e' un buco.
_RUOLI_ORSO = {
    "#080301": "tratto",
    "#8b5826": "orso",
    "#cb9e66": "orso_chiaro",
    "#72502f": "canna",
    "#50341a": "orso_scuro",
    "#5a5f5f": "salmone",
}

# --- Asset: il salmone e l'acqua ------------------------------------------------
# Il foglio porta otto soggetti; qui se ne ritagliano quattro. Le tre strisce di
# schiuma e l'anello di increspatura restano fuori: erano l'animazione della
# cascata e il cerchio sotto il salmone, tolti tutti e due il 31 agosto 2026 su
# richiesta di Riccardo. Il ricalco non e' stato toccato -- sono ancora disegnati
# nel foglio, semplicemente non si ritagliano piu' (vedi
# `archivio/pesca_schiuma.py`, che tiene anche i loro rettangoli).
_FOGLIO_PESCI = "salmoni.svg"
_FOGLIO_PESCI_MISURA = (2816, 1536)
_RITAGLI_PESCI = {
    "salta": (116, 117, 639, 757),        # il salmone arcuato, il bersaglio
    "dritto": (892, 106, 1014, 398),      # il salmone in posa neutra: icona vita
    "galleggiante": (2204, 104, 326, 370),
    "spruzzo": (126, 1091, 614, 341),
}
# Tutti e quattro hanno aree bianche interne che il ricalco ha lasciato
# trasparenti (occhi, ventre, goccioline): le riempie `chiudi_fori`.
_CON_FORI_PESCI = tuple(_RITAGLI_PESCI)
_RUOLI_PESCI = {
    "#050606": "tratto",
    "#516770": "salmone",
    "#c7d2d9": "salmone_chiaro",
    "#d7868e": "salmone_striscia",
    "#9e9d9e": "salmone_pinna",
    "#b43528": "galleggiante",
    "#f4c32c": "galleggiante_giallo",
}

class PescaOrso(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.punto: int | None = None       # indice 0..3 del punto d'acqua attivo
        self.carattere: str | None = None
        self.eta_pesce = 0.0                # secondi da quando la lettera e' leggibile
        self.ultimo_punto: int | None = None
        # Fase del salmone, indipendente da quella della partita.
        self.fase_pesce = "sotto"           # "sotto" | "salta" | "fuori" | "tuffa"
        self.t_pesce = 0.0
        # Posa dell'orso accesa in questo momento e i secondi che le restano.
        self.posa = "calmo"
        self.posa_t = 0.0
        self.prese = 0
        self.punteggio = 0
        self.vite = config.PESCA_VITE
        self.fase = "pronti"                # "pronti" | "gioca" | "finito"
        self.tempo_spawn = 0.0
        self.tempo = 0.0                    # tempo di gioco
        self.record_battuto = False
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        self._font_lettera: pygame.font.Font | None = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            self.app.suoni.annuncia(config.PESCA_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' -------------------------------------------------------------
    def _nome_velocita(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.PESCA_VELOCITA else config.PESCA_VELOCITA_DEFAULT

    def _preset(self) -> dict:
        return config.PESCA_VELOCITA[self._nome_velocita()]

    def _punti_presa(self) -> int:
        return config.PESCA_PUNTI_PRESA.get(
            self._nome_velocita(),
            config.PESCA_PUNTI_PRESA[config.PESCA_VELOCITA_DEFAULT],
        )

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.app.impostazioni.velocita_gioco:
            return
        self.salva_velocita(nome)

    # --- geometria ---------------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.PESCA_FRAZIONE_CAMPO, size)

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _corpo_lettera(self, size) -> int:
        return tema.px_da_frazione(size[1], config.FRAZIONE_FONT_PESCA_LETTERA)

    def scena_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Rettangolo della scena del fiume, scalata alla LARGHEZZA del campo.

        Puramente geometrico (non dipende dagli asset gia' caricati): la scena e'
        piu' "quadrata" del campo (aspetto 1,79 contro ~2,29), quindi scalata
        alla larghezza risulta piu' ALTA del campo. Ancorata in BASSO, la parte
        alta sborda oltre il bordo superiore e il ritaglio del campo la taglia
        via -- ed e' voluto due volte: e' prato vuoto (fino al 30 ottobre 2026 era
        cielo), e toglierlo fa crescere in proporzione la fascia d'acqua libera in
        cui nuotano i salmoni, che nel foglio e' solo il 21% dell'altezza.
        A 4:3 succede il contrario: la scena scalata e' piu' BASSA del campo e
        sopra resta una fascia, che `disegna` dipinge col colore del prato.
        """
        largo, alto = _FOGLIO_SCENA_MISURA
        altezza_scalata = int(campo.width * alto / largo)
        return pygame.Rect(campo.left, campo.bottom - altezza_scalata,
                           campo.width, altezza_scalata)

    def _punto_scena(self, scena: pygame.Rect, fx: float, fy: float) -> tuple[int, int]:
        return (scena.left + int(fx * scena.width), scena.top + int(fy * scena.height))

    def punti_acqua(self, campo: pygame.Rect) -> list[tuple[int, int]]:
        """I quattro punti da cui esce il salmone, in pixel di schermo."""
        scena = self.scena_rect(campo)
        return [self._punto_scena(scena, fx, config.PESCA_PUNTO_Y)
                for fx in config.PESCA_PUNTI_X]

    def _orso_rect(self, campo: pygame.Rect, posa: str) -> pygame.Rect:
        """Dove va posata una posa dell'orso: stessa larghezza per tutte e tre,
        ancorate in BASSO sul masso (le tre hanno la stessa linea di base)."""
        scena = self.scena_rect(campo)
        img = self._pezzi[posa]
        rect = img.get_rect()
        rect.centerx = scena.left + int(config.PESCA_ORSO_X * scena.width)
        rect.bottom = scena.top + int(config.PESCA_ORSO_BASE_Y * scena.height)
        return rect

    def _punta_canna(self, campo: pygame.Rect, posa: str) -> tuple[int, int]:
        rect = self._orso_rect(campo, posa)
        fx, fy = config.PESCA_PUNTA_CANNA
        if posa == "preso":
            # La canna e' alzata: la punta sta in cima al ritaglio, non a meta'.
            fx, fy = 0.996, 0.001
        return (rect.left + int(fx * rect.width), rect.top + int(fy * rect.height))

    def _galleggiante_centro(self, campo: pygame.Rect) -> tuple[int, int]:
        return self._punto_scena(self.scena_rect(campo), *config.PESCA_GALLEGGIANTE)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap).

        Barra delle vite e pulsanti della velocita' stanno sulla STESSA riga,
        come negli altri cinque giochi."""
        larghezza, altezza = size
        banda = widget.riquadro(config.PESCA_FRAZIONE_BARRA_VITE, size)
        piu_lunga = max(self.app.font_piccolo.size(e)[0]
                        for e in _VELOCITA_ETICHETTE.values())
        larg = piu_lunga + int(larghezza * 0.018)
        gap = int(larghezza * 0.01)
        x0 = larghezza - int(larghezza * 0.03) - (larg * 3 + gap * 2)
        return banda, x0, larg, gap

    def _barra_vite(self, size) -> pygame.Rect:
        """Barra delle vite, col bordo destro BLOCCATO contro i pulsanti."""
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

    # --- asset ---------------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        scena_pezzi = grafica.foglio(
            _FOGLIO_SCENA, _RUOLI_SCENA, P, _RITAGLI_SCENA, _FOGLIO_SCENA_MISURA,
            chiave_palette="pesca-scena", con_fori=("scena",), colore_fori=P["neve"],
        )
        orso_pezzi = grafica.foglio(
            _FOGLIO_ORSO, _RUOLI_ORSO, P, _RITAGLI_ORSO, _FOGLIO_ORSO_MISURA,
            chiave_palette="pesca-orso", con_fori=tuple(_RITAGLI_ORSO),
            colore_fori=P["neve"],
        )
        pesci = grafica.foglio(
            _FOGLIO_PESCI, _RUOLI_PESCI, P, _RITAGLI_PESCI, _FOGLIO_PESCI_MISURA,
            chiave_palette="pesca-pesci", con_fori=_CON_FORI_PESCI,
            colore_fori=P["neve"],
        )
        campo = self._campo(size)
        scena = self.scena_rect(campo)
        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        largo_orso = max(4, int(scena.width * config.PESCA_FRAZIONE_ORSO))
        pezzi = {
            posa: grafica.scala_a_larghezza(orso_pezzi[posa], largo_orso).convert_alpha()
            for posa in _RITAGLI_ORSO
        }
        pezzi["scena"] = grafica.scala_a_larghezza(
            scena_pezzi["scena"], scena.width).convert_alpha()
        pezzi["salta"] = grafica.scala_a_larghezza(
            pesci["salta"],
            max(4, int(scena.width * config.PESCA_FRAZIONE_SALMONE))).convert_alpha()
        pezzi["spruzzo"] = grafica.scala_a_larghezza(
            pesci["spruzzo"],
            max(4, int(scena.width * config.PESCA_FRAZIONE_SPRUZZO))).convert_alpha()
        pezzi["galleggiante"] = grafica.scala_a_larghezza(
            pesci["galleggiante"],
            max(4, int(scena.width * config.PESCA_FRAZIONE_GALLEGGIANTE))).convert_alpha()
        pezzi["vita"] = grafica.scala_per_contenere(
            pesci["dritto"],
            int(size[1] * config.PESCA_FRAZIONE_BARRA_VITE[3] * 0.80)).convert_alpha()
        # Il salmone della schermata finale si scala sull'ALTEZZA: il suo
        # ritaglio e' piu' alto che largo, e sulla larghezza sfondava sotto fino
        # a coprire le scritte (vedi `config.PESCA_ALTEZZA_FINALE`).
        pezzi["finale"] = grafica.scala_ad_altezza(
            pesci["salta"],
            max(4, int(size[1] * config.PESCA_ALTEZZA_FINALE))).convert_alpha()
        self._pezzi = pezzi
        self._misura = size

    # --- eventi --------------------------------------------------------------------
    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): il carattere da battere adesso."""
        return self.carattere

    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "finito":
            self.gestisci_evento_fine(evento)
            return
        if (self.fase == "pronti" and evento.type == pygame.KEYDOWN
                and evento.key == pygame.K_SPACE):
            self.fase = "gioca"
            return
        if self.fase != "gioca":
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
            # questo scarto verrebbe letta come una lettera sbagliata.
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase != "gioca" or self.fase_pesce != "fuori":
            # Mentre il salmone salta o si rituffa non c'e' niente da prendere,
            # e un tasto premuto li' non toglie ne' assegna nulla.
            return
        # Confronto ESATTO, maiuscola compresa (decisione di Riccardo, 29 agosto
        # 2026, valida per tutti i giochi). Una lettera maiuscola e' un tasto che
        # si preme col MAIUSC: se il bersaglio e' "A", premere "a" e' un errore,
        # e viceversa.
        if carattere != self.carattere:
            self._sbaglia()
            return
        self._presa()

    def _sbaglia(self) -> None:
        """Lettera sbagliata: suono d'errore, vita persa, MA la lettera resta --
        il bersaglio e' fermo e non c'e' nulla da cui possa fuggire (stesso
        comportamento di `TracceLupo._sbaglia` e di `VoloAquila._sbaglia`)."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._mostra_posa("affamato")
        if config.PESCA_VITA_SU_ERRORE:
            self._perdi_vita()

    def _mostra_posa(self, posa: str) -> None:
        self.posa = posa
        self.posa_t = config.PESCA_FACCIA_S

    def _scaduto(self) -> None:
        """Il tempo invisibile e' scaduto: il salmone si rituffa e la vita si
        perde comunque."""
        self._mostra_posa("affamato")
        self._tuffa()
        self.app.suoni.riproduci("gioco_sbagliato")
        self._perdi_vita()

    def _tuffa(self) -> None:
        """Rimanda giu' il salmone: la lettera sparisce con lui."""
        self.carattere = None
        self.eta_pesce = 0.0
        self.fase_pesce = "tuffa"
        self.t_pesce = 0.0
        if config.RIDUCI_MOVIMENTO:
            self._finisci_tuffo()

    def _finisci_tuffo(self) -> None:
        self.fase_pesce = "sotto"
        self.punto = None
        self.t_pesce = 0.0

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    def _presa(self) -> None:
        """Lettera giusta: l'orso alza la canna e si ritrova il pesce in bocca."""
        self.prese += 1
        self.punteggio += self._punti_presa()
        self.app.suoni.riproduci("gioco_preso")
        self._mostra_posa("preso")
        self._tuffa()

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.punto = None
        self.carattere = None
        self.fase_pesce = "sotto"
        if self.app.profilo_attivo is not None:
            self.record_battuto = profili.registra_record_gioco(
                self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
            )
            self.app.salva_profilo_attivo()
        self.annuncia_fine()

    # --- aggiornamento -------------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase == "finito":
            return
        if self.fase == "pronti":
            # La schermata resta FERMA finche' non si preme la barra
            # spaziatrice: nessun salmone.
            return
        self.tempo += dt
        if self.posa_t > 0:
            self.posa_t -= dt
            if self.posa_t <= 0:
                self.posa = "calmo"
        self._muovi_pesce(dt)
        if self.fase_pesce == "fuori":
            self.eta_pesce += dt
            if self.eta_pesce >= self._preset()["tempo_visibile_s"]:
                self._scaduto()
            self.tempo_spawn = 0.0
            return
        if self.fase_pesce != "sotto":
            self.tempo_spawn = 0.0
            return
        self.tempo_spawn += dt
        if self.tempo_spawn >= self._preset()["intervallo_spawn_s"]:
            self.tempo_spawn = 0.0
            self._genera()

    def _muovi_pesce(self, dt: float) -> None:
        if self.fase_pesce in ("sotto", "fuori"):
            return
        self.t_pesce += dt
        if self.t_pesce < config.PESCA_SALTO_S:
            return
        if self.fase_pesce == "salta":
            self.fase_pesce = "fuori"
            self.t_pesce = 0.0
            self.eta_pesce = 0.0
        else:
            self._finisci_tuffo()

    def _genera(self) -> None:
        """Sceglie un punto d'acqua (mai lo stesso due volte di fila) e una lettera."""
        scelte = [i for i in range(len(config.PESCA_PUNTI_X)) if i != self.ultimo_punto]
        self.punto = random.choice(scelte or list(range(len(config.PESCA_PUNTI_X))))
        self.ultimo_punto = self.punto
        self.carattere = self.estrai_carattere()
        self.fase_pesce = "salta"
        self.t_pesce = 0.0
        self.eta_pesce = 0.0
        if config.RIDUCI_MOVIMENTO:
            self.fase_pesce = "fuori"
        # La lettera viene anche letta a voce (richiesta educatrice): clip
        # pre-generata, nessuna sintesi vocale a runtime.
        slugs = slugs_lettera(self.carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    def quota_pesce(self) -> float:
        """Quanto e' uscito il salmone, da 0 (sott'acqua) a 1 (fuori del tutto).

        La salita rallenta e il rituffo accelera: sono due gesti diversi, e la
        stessa interpolazione lineare li appiattirebbe (stessa scelta della
        discesa e della risalita dell'aquila).
        """
        if self.fase_pesce == "fuori":
            return 1.0
        if self.fase_pesce == "sotto":
            return 0.0
        durata = config.PESCA_SALTO_S
        t = 1.0 if durata <= 0 else min(1.0, self.t_pesce / durata)
        if self.fase_pesce == "salta":
            return 1.0 - (1.0 - t) * (1.0 - t)
        return (1.0 - t) * (1.0 - t)

    # --- disegno ---------------------------------------------------------------------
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
        # Il fondo del campo e' il PRATO: si vede solo dove la scena non arriva,
        # cioe' in cima al campo quando lo schermo e' 4:3 (la scena e' scalata
        # alla larghezza e ancorata in basso). Fino al 30 ottobre 2026 era
        # l'acqua, e sopra il cielo del disegno vecchio la fascia blu passava
        # quasi inosservata; sopra il prato di oggi stonerebbe.
        pygame.draw.rect(superficie, P["riva"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        self._disegna_scena(superficie, campo)
        self._disegna_pesce(superficie, campo)
        self._disegna_orso(superficie, campo)
        self._disegna_cartello(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.PESCA_ISTRUZIONI_PRONTI)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        widget.disegna_testo(
            superficie, "IL SALTO DEL SALMONE", self.app.font_corpo, P["testo"],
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

    def _disegna_scena(self, superficie, campo: pygame.Rect) -> None:
        superficie.blit(self._pezzi["scena"], self.scena_rect(campo).topleft)

    def salmone_rect(self, campo: pygame.Rect) -> pygame.Rect | None:
        """Dove sta il salmone adesso. A quota 1 la coda resta immersa di
        `config.PESCA_SALMONE_IMMERSO`: un pesce tutto fuori sembrerebbe
        appoggiato sull'acqua invece che uscirne, e il taglio della sagoma sul
        pelo dell'acqua cadrebbe sulla pinna caudale, che e' larga, invece che
        sul peduncolo, che e' stretto e si nasconde sotto lo spruzzo."""
        if self.punto is None:
            return None
        img = self._pezzi["salta"]
        rect = img.get_rect()
        x, y = self.punti_acqua(campo)[self.punto]
        rect.centerx = x
        immerso = int(rect.height * config.PESCA_SALMONE_IMMERSO)
        # Quota 0: il pesce e' tutto sotto la linea d'acqua. Quota 1: fuori,
        # meno la coda.
        rect.top = y - int(self.quota_pesce() * (rect.height - immerso))
        return rect

    def _disegna_pesce(self, superficie, campo: pygame.Rect) -> None:
        """Il salmone e il suo spruzzo.

        Il pesce si disegna RITAGLIATO sopra la linea d'acqua: sotto, sarebbe un
        pesce disegnato sull'acqua e non dentro. Lo spruzzo va SOPRA di lui e
        resta acceso per tutto il tempo in cui il pesce e' fuori: dice che sta
        uscendo dall'acqua e nasconde il taglio netto della sagoma. Prima quel
        mestiere lo faceva un anello di increspatura concentrico, tolto perche'
        confondeva (vedi la docstring del modulo).
        """
        if self.punto is None:
            return
        rect = self.salmone_rect(campo)
        x, y = self.punti_acqua(campo)[self.punto]
        precedente = superficie.get_clip()
        sopra = pygame.Rect(campo.left, campo.top, campo.width, max(0, y - campo.top))
        superficie.set_clip(sopra.clip(precedente) if precedente else sopra)
        superficie.blit(self._pezzi["salta"], rect.topleft)
        superficie.set_clip(precedente)
        spruzzo = self._pezzi["spruzzo"]
        giu = int(spruzzo.get_height() * config.PESCA_SPRUZZO_IMMERSO)
        superficie.blit(spruzzo, spruzzo.get_rect(midbottom=(x, y + giu)))

    def galleggiante_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Dove sta il galleggiante, sagoma INTERA (la parte sott'acqua
        compresa). Quanto se ne vede lo decide `_disegna_orso`."""
        img = self._pezzi["galleggiante"]
        return img.get_rect(center=self._galleggiante_centro(campo))

    def pelo_acqua_galleggiante(self, campo: pygame.Rect) -> int:
        """La riga a cui il galleggiante entra in acqua.

        Sopra questa riga si disegna, sotto no: e' cosi' che si legge mezzo
        SOMMERSO invece che appoggiato sull'acqua come una pallina (richiesta di
        Riccardo, 31 agosto 2026). Il taglio sta sotto l'equatore
        (`PESCA_GALLEGGIANTE_IMMERSO` < 0.5) apposta: tagliando a meta' resterebbe
        fuori solo la calotta rossa e il galleggiante perderebbe le sue due
        fasce, che sono quello che lo fa riconoscere.
        """
        rect = self.galleggiante_rect(campo)
        fuori = 1.0 - config.PESCA_GALLEGGIANTE_IMMERSO
        return rect.top + int(rect.height * fuori)

    def _disegna_orso(self, superficie, campo: pygame.Rect) -> None:
        """L'orso sul masso, con la lenza fino al galleggiante.

        La lenza si disegna solo quando la canna e' ABBASSATA: nella posa della
        presa l'orso ha appena tirato su, e un filo che resta in acqua
        racconterebbe il contrario di quello che si vede.
        """
        P = tema.PALETTE_GIOCO
        posa = self.posa
        rect = self._orso_rect(campo, posa)
        if posa != "preso":
            galleggiante = self._pezzi["galleggiante"]
            posto = self.galleggiante_rect(campo)
            pelo = self.pelo_acqua_galleggiante(campo)
            pygame.draw.line(superficie, P["tratto"], self._punta_canna(campo, posa),
                             (posto.centerx, posto.top), max(2, int(campo.height * 0.004)))
            precedente = superficie.get_clip()
            sopra = pygame.Rect(campo.left, campo.top, campo.width,
                                max(0, pelo - campo.top))
            superficie.set_clip(sopra.clip(precedente) if precedente else sopra)
            superficie.blit(galleggiante, posto.topleft)
            superficie.set_clip(precedente)
        superficie.blit(self._pezzi[posa], rect.topleft)

    def _rettangolo_cartello(self, campo: pygame.Rect
                             ) -> tuple[pygame.Rect, pygame.Surface, int]:
        P = tema.PALETTE_GIOCO
        img = self._font_lettera.render(self.carattere, True, P["testo_accento"])
        pad = max(6, int(img.get_height() * config.PESCA_CARTELLO_MARGINE))
        cartello = img.get_rect().inflate(pad * 2, pad)
        pesce = self.salmone_rect(campo)
        cartello.centerx = pesce.centerx
        punta = max(4, int(campo.height * config.PESCA_CARTELLO_PUNTA))
        cartello.bottom = pesce.top - int(campo.height * config.PESCA_CARTELLO_SOPRA)
        bordo = self._bordo(campo)
        cartello.top = max(cartello.top, campo.top + bordo + punta)
        cartello.left = max(campo.left + bordo, min(cartello.left, campo.right - bordo
                                                    - cartello.width))
        return cartello, img, punta

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        """Cartellino con la lettera, sopra il salmone. Compare solo a salto
        finito e sparisce quando comincia il tuffo: non si muove mai."""
        if self.carattere is None or self.fase_pesce != "fuori" or self._font_lettera is None:
            return
        P = tema.PALETTE_GIOCO
        cartello, img, punta = self._rettangolo_cartello(campo)
        pesce = self.salmone_rect(campo)
        pad = max(6, int(img.get_height() * config.PESCA_CARTELLO_MARGINE))
        raggio = max(6, pad)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        giu = min(pesce.top, cartello.bottom + punta)
        pygame.draw.polygon(superficie, P["cartello"], [
            (cartello.centerx - punta, cartello.bottom - 1),
            (cartello.centerx + punta, cartello.bottom - 1),
            (cartello.centerx, giu),
        ])
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        superficie.blit(img, img.get_rect(center=cartello.center))

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite: salmoni rimasti + testo (mai il solo colore)."""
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
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.PESCA_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                # Vita gia' persa: distinta anche per FORMA (cerchio cavo contro
                # salmone pieno), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_height() * 0.34),
                                   width=max(3, icona.get_height() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta fra le salmoni e il bordo
        destro della barra, come negli altri giochi (`giochi/marmotte.py`): a 4:3
        la barra si blocca contro i pulsanti della velocita' ed e' piu' corta, e
        col corpo fisso "PRESE" arrivava sul bordo (visto il 30 ottobre 2026).

        Pubblica perche' la collauda un test.
        """
        barra = self._barra_vite(size)
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.PESCA_VITE * passo + passo // 3)
        testo = f"{self.vite} su {config.PESCA_VITE}   PRESE {self.prese}"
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
        salmone = self._pezzi["finale"]
        superficie.blit(salmone, salmone.get_rect(midtop=(larghezza // 2, int(altezza * 0.11))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Salmoni presi: {self.prese}",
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
