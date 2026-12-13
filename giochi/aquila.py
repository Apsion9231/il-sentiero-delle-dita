"""Gioco "Il nido dell'aquila" (Fase 3, tema montagna) — quarto minigioco.

**Rifatto il 30 agosto 2026.** La versione precedente (traversata orizzontale:
un animale attraversava il campo da un bordo all'altro con una lettera sopra la
testa) e' stata bocciata dall'educatrice: per un bambino ipovedente leggere un
bersaglio che SI SPOSTA e' molto piu' difficile che leggerne uno fermo. Il
codice vecchio sta in `archivio/aquila_traversata.py` (vedi il README di
`archivio/` per come si riattaccherebbe).

La scena e' un nido con TRE PULCINI FISSI (nessuno si muove mai in orizzontale).
L'aquila madre plana sempre sopra di loro con un verme nel becco, e una lettera
alla volta compare sopra la testa di UN pulcino. Digitarla manda l'aquila a
planare su quel pulcino e a dargli il verme; sbagliando si perde una vita ma la
lettera RESTA (si puo' riprovare, come nel lupo — `TracceLupo._sbaglia`, che non
abbandona la zampata); scaduto il tempo la lettera sparisce e se ne perde
comunque una.

**Tempo che resta: NESSUN indicatore visivo.** La prima proposta era far
sfumare il cartellino come le impronte del lupo, ma sul lupo a sfumare sono le
IMPRONTE e mai la lettera — farlo sulla lettera avrebbe peggiorato la
leggibilita' proprio dove serve di piu' (correzione di Riccardo). Il modello e'
quello delle marmotte (`giochi/marmotte.py`, `tempo_visibile_s`): il cartellino
resta a PIENA leggibilita', costante, per tutta la sua durata — un timer
invisibile — e poi sparisce di colpo, senza preavviso. Allora, a differenza
delle marmotte, qui la scadenza COSTAVA una vita (`AQUILA_VITA_SU_ERRORE`,
confermato da Riccardo il 30 agosto 2026; dal 30 ottobre la costa anche li'): l'aquila resta nel terzetto "difficile" insieme
a orso e lupo, dove un errore costa sempre una vita.

Grafica: due fogli. `aquila_nido.svg` (l'aquila, vista di 3/4, verme rosso nel
becco: UNA sola posa, che regge sia la planata che la discesa con una semplice
interpolazione di posizione — niente "picchiata" separata) e `nido_pulcini.svg`
(nido e tre pulcini, ritagliato — vedi sotto — dal disegno originale che
comprendeva anche un cielo dipinto). Il cielo e' a TINTA UNICA
(`P["nido_cielo"]`, un azzurro chiaro dedicato a questo gioco, diverso dal
`cielo` scuro condiviso con marmotte/orso/lupo): dipinto direttamente a
rettangolo piatto, non più nel disegno del nido. Le nuvole che si MUOVEVANO
(`scenografia.svg`, su tutto il cielo) sono state tolte il 30 ottobre 2026
(E22 del piano di ottobre: "disturbano visivamente", dice l'educatrice), e con
loro la nuvola dipinta che stava dietro l'aquila (richiesta di Riccardo): restano
le due nuvole dipinte ai lati, ferme. Il sole non c'e': la scena ha già il suo cielo, e
aggiungerlo avrebbe affollato la schermata oltre le cinque voci della redline.

**Revisione pomeridiana del 30 agosto 2026** (la stessa giornata del
rifacimento): guardando la resa vera insieme all'educatrice, Riccardo ha
chiesto una seconda passata sulla stessa schermata — vedi `note/giochi.md`
per il resoconto completo. In sintesi: barra VITE e pulsanti velocità uniti
sulla stessa riga (come già fatto su orso/marmotte il 28 agosto), campo più
alto, il foglio del nido ritagliato per lasciare più spazio al cielo, il
cielo diventato a tinta unica con le nuvole animate estese a tutta la sua
altezza, l'aquila madre sostituita con un nuovo ricalco (verme rosso, ben
visibile) e ingrandita, i cartellini delle lettere ingranditi, e via l'anello
che pulsava alla consegna del verme (il feedback resta comunque doppio:
l'aquila che scende e risale è già un'animazione visibile, insieme al suono
`gioco_preso` e all'incremento di PRESE/PUNTI).

**Le facce dei pulcini** (30 agosto 2026, richiesta di Riccardo): il pulcino
sfamato fa la faccia contenta col verme in bocca, quello che ha visto sbagliare
o scadere la sua lettera fa la faccia triste con la lacrima. Il disegno sta in
`pulcini_facce.svg` e si posa sul pulcino del nido come una TOPPA ritagliata
sulla sua sagoma (vedi `_toppe_facce`): il contorno che si vede resta quello
del nido, e i rametti che passano davanti restano davanti. E' un'aggiunta al
segnale, mai il segnale: l'errore si sente (suono) e si vede (una vita in meno)
come prima.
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
NOME_GIOCO = "aquila"
# Titolo leggibile: pagina Record giochi (ui/scena_record.py), card della
# schermata di scelta e testo della sua clip vocale. Cambiato il 30 agosto
# 2026 pomeriggio (richiesta di Riccardo, era "Il volo dell'aquila"):
# NOME_GIOCO resta invariato apposta, e' la chiave dei record gia' salvati.
TITOLO_GIOCO = "Il nido dell'aquila"
# Animale protagonista, per la card della schermata di scelta
# (ui/scena_scelta_gioco.py). E' un id di ui.avatar.AVATAR_DISEGNI: il disegno
# viene dal foglio degli avatar, gia' ricolorato per ruolo, quindi si comporta
# bene anche nella palette monocromatica.
AVATAR_GIOCO = "aquila"
# Illustrazione dedicata della card, al posto dell'avatar semplice (30 agosto
# 2026 pomeriggio, richiesta di Riccardo): l'aquila in volo col verme, cioe' lo
# stesso ricalco del minigioco. La ricetta sta in
# `ui/scena_scelta_gioco.py::_CARD_DEDICATE`.
CARD_GIOCO = "aquila"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset -------------------------------------------------------------------
# L'aquila: un solo soggetto, il foglio si rasterizza a misura naturale
# raddoppiata (viewBox nativo 1407x768), stesso motivo del lupo: cosi' ogni
# posa e' sempre una RIDUZIONE in fase di scala, mai un ingrandimento.
_FOGLIO_AQUILA = "aquila_nido.svg"
_FOGLIO_AQUILA_MISURA = (2814, 1536)
_RITAGLI_AQUILA = {"aquila_vola": (680, 94, 1461, 784)}
# Ricalco NUOVO del 30 agosto 2026 (rev3, verme colorato di rosso): dieci
# tinte contro le cinque di prima, verificate con `controlla_ricalco.py` +
# render mirato coi colori isolati uno a uno (non a occhio sul disegno intero,
# vedi note/giochi.md). Un'unica famiglia (script alla mano): `#4f3326` dista
# 18,2 da `#532e15` ed e' il puntinato scuro sul petto -- prende il ruolo
# `aquila_scura` col valore ricavato dall'ancora + il delta del ricalco
# (-4, +5, +17), non un valore scelto a occhio. Le altre otto tinte sono
# isolate (nessuna sotto la soglia di fusione 12): ognuna il suo ruolo.
# `aquila`/`aquila_scura`/`aquila_testa`/`becco` restano gli stessi nomi del
# vecchio ricalco (stesso uccello, cambia il disegno); `aquila_chiara`,
# `becco_chiaro`, `verme` e `verme_scuro` sono nuovi. `#120907`/`#645b57`
# vanno sul `tratto` condiviso: il secondo e' un rigo di rifinitura sotto
# l'1% sparso lungo i contorni (ali, becco, verme), non un soggetto suo.
_RUOLI_AQUILA = {
    "#120907": "tratto",
    "#645b57": "tratto",
    "#532e15": "aquila",          # piumaggio principale (ali, dorso, petto)
    "#4f3326": "aquila_scura",    # puntinato scuro del petto, = aquila + delta ricalco
    "#784625": "aquila_chiara",   # macchie piu' chiare su ali e collo
    "#ab9a8b": "aquila_testa",    # testa grigia
    "#efb42b": "becco",           # becco e artigli
    "#e1b35d": "becco_chiaro",    # riflesso chiaro di becco e artigli
    "#da5651": "verme",           # il verme, ora ben visibile (richiesta educatrice)
    "#9c5d54": "verme_scuro",     # segmenti del verme
}

# Il nido: cielo, nuvole dipinte, nido e tre pulcini sono un disegno unico e
# connesso -- non si puo' staccare un soggetto per colore (livelli annidati di
# Inkscape). Il ritaglio qui sotto e' pero' un semplice RETTANGOLO sul foglio
# gia' rasterizzato (nessun tracciato toccato): si ferma a 1416 px invece dei
# 1536 nativi, tagliando la striscia di rametti in eccesso sotto ai piedi dei
# pulcini (richiesta di Riccardo, 30 agosto pomeriggio -- misurato sulla linea
# rossa del suo mock). Il foglio piu' corto, scalato alla larghezza del campo,
# occupa meno pixel verticali: il nido scende ancora un po' piu' in basso nel
# campo e libera altro cielo sopra di se'. Vedi `config.AQUILA_FOGLIO_NIDO` e
# `config.AQUILA_PULCINI_Y_TESTA`, ricalcolate sullo stesso taglio.
_FOGLIO_NIDO = "nido_pulcini.svg"
# Il foglio si RASTERIZZA alla sua misura nativa (2816x1536, altrimenti
# `load_sized_svg` lo deforma): il ritaglio a 1416 px avviene DOPO, sul foglio
# gia' reso. `config.AQUILA_FOGLIO_NIDO` (2816x1416) e' un'altra cosa: e'
# l'aspetto del PEZZO ritagliato, usato per la geometria di `_nido_rect`.
_FOGLIO_NIDO_MISURA = (2816, 1536)
_RITAGLI_NIDO = {"nido": (0, 0, 2816, 1416)}
# Le tre tinte del cielo dipinto (`#77c5e9`/`#91d1ed`/`#a7daef`) vanno TUTTE
# su `nido_cielo`, un unico azzurro chiaro dedicato a questo gioco (vedi
# ui/tema.py): e' cosi' che il cielo dipinto diventa a TINTA UNICA invece
# delle due bande della prima versione. Il riflesso chiaro del nido
# (`#b78b4e`) resta una famiglia a parte, derivato da `nido_chiaro`.
_RUOLI_NIDO = {
    "#0a0402": "tratto",
    "#77c5e9": "nido_cielo",
    "#91d1ed": "nido_cielo",
    "#a7daef": "nido_cielo",
    "#9e7033": "nido",
    "#6b4b23": "nido_scuro",
    "#c39047": "nido_chiaro",
    "#b78b4e": "nido_riflesso",
    "#f9cb38": "pulcino",
}

# Le facce dei pulcini: un foglio a parte (30 agosto 2026) con lo stesso pulcino
# del nido in tre espressioni. In gioco se ne ritagliano DUE -- quella neutra e'
# gia' disegnata dentro il nido, e ridisegnarla non servirebbe a niente.
#
# La toppa non e' un ritaglio della sola faccia: e' il pulcino INTERO, che poi
# `grafica.polpa` ritaglia sulla sagoma del pulcino gia' disegnato nel nido.
# Ritagliare la faccia non si poteva: l'occhio di dietro tocca il contorno della
# testa, quindi non esiste un rettangolo che copra la faccia vecchia senza
# arrivare sul contorno -- e un contorno nuovo che non coincide col vecchio
# disegna una seconda sagoma dentro la prima. Con la maschera il problema
# sparisce da tutte e due le parti (vedi `_toppe_facce`).
_FOGLIO_FACCE = "pulcini_facce.svg"
_FOGLIO_FACCE_MISURA = (1376, 768)
# Riquadri del GIALLO di ogni pulcino sul foglio, misurati sul raster nativo. Il
# ritaglio e' il CORPO e non la faccia perche' e' il corpo che si allinea al
# corpo del pulcino del nido (stessa larghezza, stessa sommita' della testa).
# Il neutro -- (45, 142, 372, 476) -- non si ritaglia.
_CORPI_FACCE = {
    "contento": pygame.Rect(493, 142, 373, 476),
    "triste": pygame.Rect(939, 141, 374, 477),
}
# I ritagli sono i corpi ALLARGATI: se il rettangolo combaciasse col disegno, il
# giallo toccherebbe il bordo del ritaglio e `sagoma_ritirata` non saprebbe piu'
# dove finisce il soggetto. Il margine si riscala insieme al resto.
_MARGINE_FACCIA = 20
_RITAGLI_FACCE = {
    nome: tuple(corpo.inflate(_MARGINE_FACCIA * 2, _MARGINE_FACCIA * 2))
    for nome, corpo in _CORPI_FACCE.items()
}
# Undici tinte. Le scelte che contano, tutte prese per NON far comparire niente
# che nel nido non ci sia gia':
#  - il giallo chiaro `#efcc57` e' una sfumatura di corpo che il pulcino del nido
#    non ha: va su `pulcino` come il giallo pieno, cosi' la toppa resta piatta
#    come il disegno su cui cade;
#  - i quattro bruni (contorno inferiore del corpo e becco) vanno TUTTI su
#    `nido_chiaro`. `#ba872e` e `#ce982f` sono una famiglia (distano 26): fusi
#    sullo stesso ruolo non possono aprirsi, e `#ce982f` porta 573 frammenti di
#    schegge che su un ruolo suo si accenderebbero;
#  - il verme riusa `verme`/`verme_scuro`, che sono gia' quelli del verme
#    nel becco dell'aquila madre: e' lo stesso verme, deve avere lo stesso rosso;
#  - il bianco degli occhi non e' una tinta ma un BUCO, come nel nido: lo riempie
#    `chiudi_fori` (vedi `con_fori` in `_prepara_asset`).
_RUOLI_FACCE = {
    "#050200": "tratto",
    "#f9c927": "pulcino",
    "#efcc57": "pulcino",
    "#ba872e": "nido_chiaro",
    "#ce982f": "nido_chiaro",
    "#b29050": "nido_chiaro",
    "#cfa859": "nido_chiaro",
    "#69521c": "nido_scuro",
    "#a65b4b": "verme_scuro",
    "#de6d64": "verme",
    "#b7dae6": "lacrima",
}

# La nuvola dipinta al CENTRO del foglio del nido, quella che stava dietro
# l'aquila (tolta il 30 ottobre 2026, richiesta di Riccardo insieme a E22). Il
# foglio e' un ricalco a livelli annidati e la nuvola non si toglie cancellandone
# il tracciato (trappole "Asset SVG" di CLAUDE.md): si COPRE col colore del
# cielo, sul foglio gia' rasterizzato. Si puo' perche' attorno c'e' solo cielo,
# e il cielo del foglio e' a tinta unica (`nido_cielo`): misurato, l'inchiostro
# della nuvola sta in x 1068-1748, y 94-432, e nella fascia x 900-1950, y 0-700
# non c'e' nient'altro. Il rettangolo ha una trentina di pixel d'aria per lato.
# Coordinate del foglio rasterizzato a 2816x1536 (lo spazio di `_RITAGLI_NIDO`).
_NUVOLA_CENTRALE = (1040, 66, 736, 394)


def senza_nuvola_centrale(nido: pygame.Surface, palette: dict) -> pygame.Surface:
    """Il foglio del nido con la nuvola centrale coperta dal cielo.

    Lavora su una COPIA: il pezzo arriva dalla cache di `grafica.foglio`, e
    dipingerci sopra cambierebbe il foglio per chiunque lo chieda dopo.
    """
    copia = nido.copy()
    copia.fill(palette["nido_cielo"], pygame.Rect(_NUVOLA_CENTRALE))
    return copia


class VoloAquila(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.pulcino: int | None = None     # indice 0/1/2 del pulcino bersaglio
        self.carattere: str | None = None
        self.eta_pulcino = 0.0              # secondi da quando e' comparsa la lettera
        self.ultimo_pulcino: int | None = None
        # L'espressione accesa in questo momento: (indice del pulcino, stato) e
        # i secondi che le restano. Nessuno dei due sopravvive alla partita.
        self.faccia: tuple[int, str] | None = None
        self.faccia_t = 0.0
        self.prese = 0                      # pulcini sfamati
        self.punteggio = 0
        self.vite = config.AQUILA_VITE
        self.fase = "pronti"                # "pronti" | "gioca" | "finito"
        self.tempo_spawn = 0.0
        self.tempo = 0.0                    # per l'ondeggio dell'aquila
        self.record_battuto = False
        # Fase dell'aquila, indipendente da quella della partita.
        self.fase_aquila = "vola"           # "vola" | "scende" | "risale"
        self.t_aquila = 0.0
        self._da = self._volo(0.0)
        self._a = self._da
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        # (stato, indice del pulcino) -> (toppa gia' mascherata, dove va posata)
        self._facce: dict[tuple[str, int], tuple[pygame.Surface, tuple[int, int]]] = {}
        self._aquila: tuple[pygame.Surface, pygame.Surface] | None = None
        self._font_lettera: pygame.font.Font | None = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            # Letto per intero dalla voce: stessa ragione della fase "pronti"
            # di Silvia e degli altri giochi.
            self.app.suoni.annuncia(config.AQUILA_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' -------------------------------------------------------------
    def _nome_velocita(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.AQUILA_VELOCITA else config.AQUILA_VELOCITA_DEFAULT

    def _preset(self) -> dict:
        return config.AQUILA_VELOCITA[self._nome_velocita()]

    def _punti_presa(self) -> int:
        return config.AQUILA_PUNTI_PRESA.get(
            self._nome_velocita(),
            config.AQUILA_PUNTI_PRESA[config.AQUILA_VELOCITA_DEFAULT],
        )

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.app.impostazioni.velocita_gioco:
            return
        self.salva_velocita(nome)

    # --- geometria ---------------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.AQUILA_FRAZIONE_CAMPO, size)

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _corpo_lettera(self, size) -> int:
        return tema.px_da_frazione(size[1], config.FRAZIONE_FONT_AQUILA_LETTERA)

    def _nido_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Rettangolo della scena del nido, scalata alla LARGHEZZA del campo.

        Puramente geometrico (non dipende dagli asset gia' caricati): la scena
        e' piu' "quadrata" del campo (aspetto ~1,83 contro ~2,37), quindi scalata
        alla larghezza risulta piu' ALTA del campo. Ancorata in basso, la parte
        alta (il cielo dipinto) sborda oltre il bordo superiore -- il ritaglio
        del campo la taglia via, ed e' voluto (vedi ui/tema.py sul perche' non si
        vede la cucitura).
        """
        largo, alto = config.AQUILA_FOGLIO_NIDO
        altezza_scalata = int(campo.width * alto / largo)
        return pygame.Rect(campo.left, campo.bottom - altezza_scalata,
                           campo.width, altezza_scalata)

    def _pulcini_punti(self, campo: pygame.Rect) -> list[tuple[int, int]]:
        """Centro-testa dei tre pulcini, in pixel di schermo (misurato sul file,
        vedi config.AQUILA_PULCINI_X/Y_TESTA)."""
        rect = self._nido_rect(campo)
        return [
            (rect.left + int(fx * rect.width), rect.top + int(fy * rect.height))
            for fx, fy in zip(config.AQUILA_PULCINI_X, config.AQUILA_PULCINI_Y_TESTA)
        ]

    def _pulcino_frac(self, indice: int, campo: pygame.Rect) -> tuple[float, float]:
        """Dove deve fermarsi l'aquila per dare il verme al pulcino `indice`,
        in frazioni di campo (stesso spazio di `posto_aquila`/`_volo`)."""
        x, y = self._pulcini_punti(campo)[indice]
        fx = (x - campo.left) / campo.width
        fy = (y - campo.top) / campo.height - config.AQUILA_ALZATA_PULCINO
        return (fx, fy)

    def _punto(self, campo: pygame.Rect, posto: tuple[float, float]) -> tuple[int, int]:
        return (campo.left + int(posto[0] * campo.width),
                campo.top + int(posto[1] * campo.height))

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap).

        Barra delle vite e pulsanti della velocita' stanno sulla STESSA riga
        (stesso intervento gia' fatto su orso/marmotte il 28 agosto 2026,
        applicato qui il 30 pomeriggio): prima ne occupavano due, e quella riga
        in meno e' quello che allunga il campo di gioco e libera cielo sopra il
        nido.
        """
        larghezza, altezza = size
        banda = widget.riquadro(config.AQUILA_FRAZIONE_BARRA_VITE, size)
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
        """Tre pulsanti Lento/Medio/Veloce, sulla riga della barra vite."""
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

    # --- il volo dell'aquila -----------------------------------------------------
    def _volo(self, tempo: float) -> tuple[float, float]:
        """Dove sta l'aquila mentre plana, in coordinate di campo.

        Due seni di periodo DIVERSO: con lo stesso periodo le due oscillazioni
        comporrebbero un cerchio, che si legge come un giro meccanico e non come
        un veleggio. Con `RIDUCI_MOVIMENTO` l'aquila sta ferma al centro.
        """
        if config.RIDUCI_MOVIMENTO:
            return (0.5, config.AQUILA_QUOTA_VOLO)
        return (
            0.5 + config.AQUILA_ONDA_X
            * math.sin(tempo * 2.0 * math.pi / config.AQUILA_ONDA_PERIODO_X),
            config.AQUILA_QUOTA_VOLO + config.AQUILA_ONDA_Y
            * math.sin(tempo * 2.0 * math.pi / config.AQUILA_ONDA_PERIODO_Y),
        )

    def posto_aquila(self) -> tuple[float, float]:
        """Posizione dell'aquila adesso, qualunque sia la sua fase."""
        if self.fase_aquila == "vola":
            return self._volo(self.tempo)
        durata = (config.AQUILA_DISCESA_S if self.fase_aquila == "scende"
                  else config.AQUILA_RISALITA_S)
        t = 1.0 if durata <= 0 else min(1.0, self.t_aquila / durata)
        # La discesa accelera (e' un affondo verso il pulcino), la risalita
        # rallenta: sono due gesti diversi e la stessa interpolazione lineare li
        # appiattirebbe.
        q = t * t if self.fase_aquila == "scende" else 1.0 - (1.0 - t) * (1.0 - t)
        return (self._da[0] + (self._a[0] - self._da[0]) * q,
                self._da[1] + (self._a[1] - self._da[1]) * q)

    # --- asset ---------------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        aquila_pezzi = grafica.foglio(
            _FOGLIO_AQUILA, _RUOLI_AQUILA, P, _RITAGLI_AQUILA, _FOGLIO_AQUILA_MISURA,
            chiave_palette="aquila", con_fori=("aquila_vola",), colore_fori=P["neve"],
        )
        nido_pezzi = grafica.foglio(
            _FOGLIO_NIDO, _RUOLI_NIDO, P, _RITAGLI_NIDO, _FOGLIO_NIDO_MISURA,
            chiave_palette="aquila-nido", con_fori=("nido",), colore_fori=P["neve"],
        )
        facce_pezzi = grafica.foglio(
            _FOGLIO_FACCE, _RUOLI_FACCE, P, _RITAGLI_FACCE, _FOGLIO_FACCE_MISURA,
            chiave_palette="aquila-facce", con_fori=tuple(_RITAGLI_FACCE),
            colore_fori=P["neve"],
        )
        campo = self._campo(size)
        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        larg_aquila = max(4, int(campo.width * config.AQUILA_FRAZIONE_POSA))
        destra = grafica.scala_a_larghezza(
            aquila_pezzi["aquila_vola"], larg_aquila).convert_alpha()
        sinistra = pygame.transform.flip(destra, True, False).convert_alpha()
        self._aquila = (destra, sinistra)
        self._pezzi = {
            "nido": grafica.scala_a_larghezza(
                senza_nuvola_centrale(nido_pezzi["nido"], P), campo.width).convert_alpha(),
            "vita": grafica.scala_per_contenere(
                aquila_pezzi["aquila_vola"],
                int(size[1] * config.AQUILA_FRAZIONE_BARRA_VITE[3] * 0.80)).convert_alpha(),
            "finale": grafica.scala_a_larghezza(
                aquila_pezzi["aquila_vola"],
                max(4, int(size[0] * config.AQUILA_FRAZIONE_FINALE))).convert_alpha(),
        }
        self._facce = self._toppe_facce(self._pezzi["nido"], facce_pezzi)
        self._misura = size

    def _corpo_pulcino(self, indice: int, nido: pygame.Surface) -> pygame.Rect:
        """Riquadro del corpo di un pulcino DENTRO la scena del nido gia'
        scalata (vedi config.AQUILA_PULCINI_CORPO)."""
        return widget.riquadro(config.AQUILA_PULCINI_CORPO[indice], nido.get_size())

    def _toppe_facce(self, nido: pygame.Surface, disegni: dict) -> dict:
        """Prepara le toppe: la faccia nuova ritagliata sul pulcino del nido.

        Due maschere, una per parte, ed e' l'unico modo che regge:

        - `sagoma_ritirata` toglie alla toppa il SUO contorno. Il pulcino nuovo
          non ha la stessa sagoma di quello del nido (misurato: fino a 69 px di
          scarto su un corpo largo 315), quindi il suo contorno finirebbe a
          disegnare una seconda sagoma dentro la prima;
        - `polpa` tiene la toppa dentro il contorno di quello VECCHIO, che resta
          quello che si vede -- e con lui restano davanti i rametti del nido che
          gli passano sopra, che la maschera non prende.

        Delle due, `polpa` e' quella che si vede: toglierla stende la toppa sul
        rettangolo del pulcino e copre il rametto che passa davanti a quello di
        mezzo (2267 pixel di rametto su 12315, misurati -- e' il test
        `test_la_toppa_resta_dentro_il_pulcino_di_mezzo`). `sagoma_ritirata`
        invece lavora al pelo: senza, il bordo della toppa passa dal 16% al 27%
        di pixel neri e in resa resta un capello piu' chiaro dentro il contorno
        della testa. Non c'e' un test di scena che sappia distinguerla da una
        riga legittima del disegno nuovo; a proteggerla e' il test del suo
        aiutante in `tests/test_grafica.py`.

        Scala UNIFORME sulla larghezza e allineamento in ALTO: l'altezza del
        riquadro non si puo' usare, perche' il pulcino di mezzo e' piu' affondato
        nel nido e il suo riquadro giallo e' piu' corto (325 px contro 374) --
        scalare su quello schiaccerebbe la sua faccia rispetto alle altre due.
        La sommita' della testa, invece, e' lo stesso punto in tutti e tre.
        """
        P = tema.PALETTE_GIOCO
        spessore = max(2, round(nido.get_width() * config.AQUILA_CONTORNO_PULCINO))
        toppe: dict[tuple[str, int], tuple[pygame.Surface, tuple[int, int]]] = {}
        for indice in range(len(config.AQUILA_PULCINI_CORPO)):
            corpo = self._corpo_pulcino(indice, nido)
            largo = 2 * (spessore * 2 + 4)
            zona = corpo.inflate(largo, largo).clip(nido.get_rect())
            dentro = grafica.polpa(nido.subsurface(zona).copy(), P["tratto"], spessore)
            for stato, sorgente in _CORPI_FACCE.items():
                scala = corpo.width / sorgente.width
                bordo = round(_MARGINE_FACCIA * scala)
                posa = pygame.Rect(
                    corpo.left - bordo, corpo.top - bordo,
                    round((sorgente.width + 2 * _MARGINE_FACCIA) * scala),
                    round((sorgente.height + 2 * _MARGINE_FACCIA) * scala),
                )
                toppa = pygame.transform.smoothscale(disegni[stato], posa.size)
                if config.AQUILA_PULCINI_SPECCHIATO[indice]:
                    toppa = pygame.transform.flip(toppa, True, False)
                toppa = grafica.ritaglia_con(
                    toppa, grafica.sagoma_ritirata(toppa, spessore))
                strato = pygame.Surface(zona.size, pygame.SRCALPHA)
                strato.blit(toppa, (posa.left - zona.left, posa.top - zona.top))
                toppe[(stato, indice)] = (
                    grafica.ritaglia_con(strato, dentro).convert_alpha(), zona.topleft)
        return toppe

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
            # La schermata di gioco era gia' tutta li', ferma: da qui parte
            # davvero, e si allarga lo spazio che il sottotitolo occupava.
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
            # La barra spaziatrice arriva anche come TEXTINPUT (" "), non solo
            # come KEYDOWN: senza questo scarto verrebbe letta come una lettera
            # sbagliata (stessa nota in giochi/silvia.py).
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase != "gioca" or self.pulcino is None:
            # Mentre l'aquila sta scendendo/risalendo il pulcino e' gia' None
            # (si azzera in `_pasto`), quindi un tasto premuto li' non toglie
            # niente ne' assegna niente.
            return
        # Confronto ESATTO, maiuscola compresa (richiesta di Riccardo, 29 agosto
        # 2026). Una lettera maiuscola e' un tasto che si preme col MAIUSC,
        # esattamente come "!" si fa con MAIUSC+1: se il bersaglio e' "!" e il
        # bambino preme "1" e' un errore, e per la stessa ragione se il
        # bersaglio e' "A" premere "a" e' un errore. Vale in tutti e cinque i
        # giochi, e coincide con l'esercizio Tasti (core/motore_caratteri.py).
        if carattere != self.carattere:
            self._sbaglia()
            return
        self._pasto()

    def _sbaglia(self) -> None:
        """Lettera sbagliata: suono d'errore, vita persa, MA la lettera resta
        -- non c'e' piu' nulla da cui il bersaglio possa "fuggire" essendo
        fermo (stesso comportamento di `TracceLupo._sbaglia`)."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._mostra_faccia(self.pulcino, "triste")
        if config.AQUILA_VITA_SU_ERRORE:
            self._perdi_vita()

    def _mostra_faccia(self, indice: int | None, stato: str) -> None:
        """Accende l'espressione di un pulcino per `config.AQUILA_FACCIA_S`.

        E' un'aggiunta al segnale, non il segnale: l'errore si sente comunque
        (suono) e si vede comunque (una vita in meno sulla barra). Un bambino
        che non distingue la faccia capisce lo stesso cos'e' successo.
        """
        if indice is None:
            return
        self.faccia = (indice, stato)
        self.faccia_t = config.AQUILA_FACCIA_S

    def _scaduto(self) -> None:
        """Il tempo invisibile e' scaduto: la lettera sparisce di colpo e costa
        una vita, come la marmotta che torna nella buca."""
        self._mostra_faccia(self.pulcino, "triste")
        self.pulcino = None
        self.carattere = None
        self.tempo_spawn = 0.0
        self.app.suoni.riproduci("gioco_sbagliato")
        self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    def _pasto(self) -> None:
        """Lettera giusta: l'aquila scende dal pulcino e gli da' il verme."""
        idx = self.pulcino
        self.pulcino = None
        self.carattere = None
        self.tempo_spawn = 0.0
        self.ultimo_pulcino = idx
        self.prese += 1
        self.punteggio += self._punti_presa()
        self.app.suoni.riproduci("gioco_preso")
        campo = self._campo(self.app.schermo.get_size())
        self._da = self.posto_aquila()
        self._a = self._pulcino_frac(idx, campo)
        self.fase_aquila = "scende"
        self.t_aquila = 0.0
        if config.RIDUCI_MOVIMENTO:
            # Niente animazione: la consegna e' immediata.
            self._finisci_discesa()

    def _finisci_discesa(self) -> None:
        # L'aquila e' arrivata sul pulcino: e' QUI che il verme passa di becco,
        # non quando si preme il tasto giusto. La faccia contenta lo dice.
        self._mostra_faccia(self.ultimo_pulcino, "contento")
        self._da = self.posto_aquila() if self.fase_aquila != "scende" else self._a
        self._a = self._volo(self.tempo)
        self.fase_aquila = "risale"
        self.t_aquila = 0.0
        if config.RIDUCI_MOVIMENTO:
            self.fase_aquila = "vola"

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.pulcino = None
        self.carattere = None
        self.faccia = None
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
            # La schermata di gioco resta FERMA finche' non si preme la barra
            # spaziatrice: niente aquila che ondeggia.
            return
        self.tempo += dt
        self._muovi_aquila(dt)
        if self.faccia is not None:
            self.faccia_t -= dt
            if self.faccia_t <= 0:
                self.faccia = None
        if self.pulcino is not None:
            self.eta_pulcino += dt
            if self.eta_pulcino >= self._preset()["tempo_visibile_s"]:
                self._scaduto()
            self.tempo_spawn = 0.0
            return
        if self.fase_aquila != "vola":
            # Il pulcino successivo aspetta che l'aquila sia tornata a
            # planare: farlo comparire mentre lei e' ancora giu' offrirebbe una
            # lettera che nessuno puo' ancora prendere.
            self.tempo_spawn = 0.0
            return
        self.tempo_spawn += dt
        if self.tempo_spawn >= self._preset()["intervallo_spawn_s"]:
            self.tempo_spawn = 0.0
            self._genera()

    def _muovi_aquila(self, dt: float) -> None:
        if self.fase_aquila == "vola":
            return
        self.t_aquila += dt
        if self.fase_aquila == "scende":
            if self.t_aquila >= config.AQUILA_DISCESA_S:
                self._finisci_discesa()
        elif self.t_aquila >= config.AQUILA_RISALITA_S:
            self.fase_aquila = "vola"

    def _genera(self) -> None:
        """Sceglie un pulcino (mai lo stesso due volte di fila) e una lettera."""
        scelte = [i for i in range(3) if i != self.ultimo_pulcino]
        self.pulcino = random.choice(scelte or [0, 1, 2])
        self.carattere = self.estrai_carattere()
        self.eta_pulcino = 0.0
        if self.faccia is not None and self.faccia[0] == self.pulcino:
            # Tocca di nuovo a lui: si riparte dalla faccia di sempre, non da
            # quella con cui aveva salutato la lettera precedente.
            self.faccia = None
        # La lettera viene anche letta a voce (richiesta educatrice): clip
        # pre-generata, nessuna sintesi vocale a runtime.
        slugs = slugs_lettera(self.carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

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
        # Cielo a tinta unica dedicato a questo gioco (`nido_cielo`), non il
        # `cielo` scuro condiviso con marmotte/orso/lupo: e' quello che rende
        # la scena piu' chiara e piu' "cielo" (richiesta di Riccardo).
        pygame.draw.rect(superficie, P["nido_cielo"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        self._disegna_nido(superficie, campo)
        self._disegna_faccia(superficie, campo)
        self._disegna_aquila(superficie, campo)
        self._disegna_cartello(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.AQUILA_ISTRUZIONI_PRONTI)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        widget.disegna_testo(
            superficie, "IL NIDO DELL'AQUILA", self.app.font_corpo, P["testo"],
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

    def _disegna_nido(self, superficie, campo: pygame.Rect) -> None:
        img = self._pezzi["nido"]
        superficie.blit(img, self._nido_rect(campo).topleft)

    def _disegna_faccia(self, superficie, campo: pygame.Rect) -> None:
        """L'espressione del pulcino, subito sopra il nido.

        Compare e sparisce di colpo, come il cartellino: non e' un'animazione,
        e' uno stato che dura -- quindi non passa da `RIDUCI_MOVIMENTO` e non
        sfuma mai (una faccia che sbiadisce a meta' non e' piu' leggibile).
        """
        if self.faccia is None:
            return
        indice, stato = self.faccia
        toppa = self._facce.get((stato, indice))
        if toppa is None:
            return
        immagine, (x, y) = toppa
        nido = self._nido_rect(campo)
        superficie.blit(immagine, (nido.left + x, nido.top + y))

    def _disegna_aquila(self, superficie, campo: pygame.Rect) -> None:
        """L'aquila sta SEMPRE davanti a tutto: e' lei che vola sopra la scena."""
        posto = self.posto_aquila()
        # Si specchia quando viaggia verso sinistra: il disegno guarda a destra,
        # e un'aquila che scende all'indietro si nota subito.
        verso_sinistra = self.fase_aquila != "vola" and self._a[0] < self._da[0]
        destra, sinistra = self._aquila
        img = sinistra if verso_sinistra else destra
        superficie.blit(img, img.get_rect(center=self._punto(campo, posto)))

    def _rettangolo_cartello(self, campo: pygame.Rect
                             ) -> tuple[pygame.Rect, pygame.Surface, int]:
        P = tema.PALETTE_GIOCO
        img = self._font_lettera.render(self.carattere, True, P["testo_accento"])
        pad = max(6, int(img.get_height() * config.AQUILA_CARTELLO_MARGINE))
        cartello = img.get_rect().inflate(pad * 2, pad)
        testa_x, testa_y = self._pulcini_punti(campo)[self.pulcino]
        cartello.centerx = testa_x
        punta = max(4, int(campo.height * config.AQUILA_CARTELLO_PUNTA))
        cartello.bottom = testa_y - int(campo.height * config.AQUILA_CARTELLO_SOPRA)
        bordo = self._bordo(campo)
        cartello.top = max(cartello.top, campo.top + bordo + punta)
        cartello.left = max(campo.left + bordo, min(cartello.left, campo.right - bordo
                                                    - cartello.width))
        return cartello, img, punta

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        """Cartellino con la lettera, sopra il pulcino bersaglio. A PIENA
        leggibilita' sempre: sparisce di colpo, non sfuma mai (vedi docstring
        del modulo)."""
        if self.pulcino is None or self._font_lettera is None:
            return
        P = tema.PALETTE_GIOCO
        cartello, img, punta = self._rettangolo_cartello(campo)
        testa_x, testa_y = self._pulcini_punti(campo)[self.pulcino]
        pad = max(6, int(img.get_height() * config.AQUILA_CARTELLO_MARGINE))
        raggio = max(6, pad)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        giu = min(testa_y, cartello.bottom + punta)
        pygame.draw.polygon(superficie, P["cartello"], [
            (cartello.centerx - punta, cartello.bottom - 1),
            (cartello.centerx + punta, cartello.bottom - 1),
            (cartello.centerx, giu),
        ])
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        superficie.blit(img, img.get_rect(center=cartello.center))

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite: aquile rimaste + testo (mai il solo colore)."""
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
        for i in range(config.AQUILA_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                # Vita gia' persa: sagoma vuota, distinta anche per FORMA
                # (cerchio cavo contro aquila piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_height() * 0.34),
                                   width=max(3, icona.get_height() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta fra le aquile e il bordo
        destro della barra, come negli altri giochi (`giochi/marmotte.py`): a 4:3
        la barra si blocca contro i pulsanti della velocita' ed e' piu' corta, e
        col corpo fisso "PRESE" arrivava sul bordo (visto il 30 ottobre 2026).

        Pubblica perche' la collauda un test.
        """
        barra = self._barra_vite(size)
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.AQUILA_VITE * passo + passo // 3)
        testo = f"{self.vite} su {config.AQUILA_VITE}   PRESE {self.prese}"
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
            etichetta = _VELOCITA_ETICHETTE[nome]
            widget.disegna_testo_centrato(superficie, etichetta, self.app.font_piccolo,
                                          colore, rect.center)

    def _disegna_finito(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        record = self.punteggio
        if self.app.profilo_attivo is not None:
            record = self.app.profilo_attivo.record_massimo(NOME_GIOCO)
        aquila = self._pezzi["finale"]
        superficie.blit(aquila, aquila.get_rect(midtop=(larghezza // 2, int(altezza * 0.11))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Pulcini sfamati: {self.prese}",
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
