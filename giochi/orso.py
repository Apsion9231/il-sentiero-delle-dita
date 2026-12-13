"""Gioco "Il pranzo dell'orso" (Fase 3, tema montagna) — secondo minigioco.

Le mele cadono dal melo, ognuna con una lettera scritta sopra: il bambino la
digita prima che tocchi terra e l'orso la mangia. Due o tre mele in scena
insieme (secondo la velocita'), su corsie diverse della chioma e mai su corsie
adiacenti, cosi' restano ben distanziate.

Differenza VOLUTA rispetto alle marmotte: li' il tempo che resta e' un timer
invisibile, qui e' una POSIZIONE — quanto e' scesa la mela. Per un bambino
ipovedente e' l'unica delle due informazioni che si legge a colpo d'occhio, ed e'
la ragione per cui questo gioco esiste accanto a quello.

Regole (decisione di Riccardo, 12 agosto 2026): ci sono `config.ORSO_VITE` vite.
Una se ne va quando una mela tocca terra e — se `config.ORSO_VITA_SU_ERRORE` —
anche a ogni lettera sbagliata. La partita finisce QUANDO FINISCONO LE VITE e
basta: non c'e' un tetto di mele, chi gioca bene va avanti. Niente sentieri:
quelli restano il segno distintivo delle marmotte.

Grafica: stessa ricetta del gioco gemello (illustrazioni vettoriali ricolorate
sui ruoli di `tema.PALETTE_GIOCO` da `ui/grafica.py`). Lo sfondo — cielo, abeti,
terreno — viene dallo STESSO foglio delle marmotte, cosi' i due giochi si leggono
come una famiglia; il foglio proprio porta solo orso, mele e melo.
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
NOME_GIOCO = "orso"
# Titolo leggibile: pagina Record giochi (ui/scena_record.py), card della
# schermata di scelta e testo della sua clip vocale.
TITOLO_GIOCO = "Il pranzo dell'orso"
# Animale protagonista, per la card della schermata di scelta
# (ui/scena_scelta_gioco.py). E' un id di ui.avatar.AVATAR_DISEGNI: il disegno
# viene dal foglio degli avatar, gia' ricolorato per ruolo, quindi si comporta
# bene anche nella palette monocromatica.
AVATAR_GIOCO = "orso"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset -------------------------------------------------------------------
# Lo sfondo e' quello delle marmotte: stesso foglio, stessa mappa di ruoli,
# stessa cache. Qui non servono i monti (decisione di Riccardo: dietro un melo
# ci stanno altri alberi, non una catena) ma l'ABETE, riusato tal quale e
# scalato a tre altezze diverse per dare la prospettiva. Nessun soggetto nuovo
# da disegnare, e i due giochi restano una famiglia.
_FOGLIO = (2816, 1536)
_RUOLI_SCENA = {
    "#0f0e09": "tratto", "#29622c": "monte_scuro", "#f8d23a": "accento",
    "#d69f65": "buca_bordo", "#b16b2f": "buca_bordo_scuro",
    "#9d5c27": "buca_bordo_scuro", "#5a381e": "foro",
}
_RITAGLI_SCENA = {"abete": (962, 759, 427, 528)}
# Abeti di sfondo: (frazione della larghezza del campo, frazione dell'altezza).
# Altezze diverse = profondita', senza dover disegnare un secondo albero.
_ABETI = ((0.07, 0.30), (0.17, 0.20), (0.84, 0.26), (0.94, 0.18))
# Foglio proprio del gioco: orso, mele e melo, dal ricalco di Gemini. Porta anche
# due rami staccati e due fiori, che dal 28 agosto 2026 non si ritagliano piu'.
_FOGLIO_ORSO = "orso.svg"
_FOGLIO_ORSO_MISURA = (2062, 3072)  # 2x il ricalco: la chioma va larga quanto il campo
_RITAGLI_ORSO = {
    # Fogliame INTERO, fin sotto la punta dei rami del ventaglio con cui si
    # attacca al tronco: fermarsi prima li lasciava tagliati di netto. Non ci sta
    # in altezza (viene 4,3:1, non 7:1) e la parte in eccesso esce dal bordo
    # SUPERIORE del campo (vedi `_disegna_scenografia`). Cosi' in basso pesca
    # anche la punta del ramo staccato che nel foglio sta li' sotto, e la toglie
    # `ripulisci`: quella briciola tocca il bordo del ritaglio, il fogliame no.
    "chioma": (82, 148, 1904, 448),
    # I due RAMI staccati e i due FIORI del prato erano ritagliati qui e sono
    # stati tolti il 28 agosto 2026 (richieste 1 e 5 dell'educatrice): il melo si
    # legge meglio come tronco pulito, e il prato senza fiori non contende
    # attenzione alle mele che scendono. Restano disegnati nel foglio -- non si
    # ritagliano piu', e basta. I fiori continuano a servire al gioco
    # dell'aquila, che di quel foglio ha i propri ritagli a meta' formato.
    "mela": (1406, 906, 514, 514),
    "mela_caduta": (1368, 1534, 608, 368),
    "orso_attesa": (84, 2020, 560, 982),
    "orso_mangia": (734, 2028, 570, 974),
    "orso_deluso": (1388, 2026, 594, 976),
}
# I codici del ricalco non hanno significato: qui diventano ruoli. Le tinte sotto
# l'1% sono frange di antialiasing e vanno sul ruolo della tinta vicina.
_RUOLI_ORSO = {
    "#090603": "tratto", "#080502": "tratto", "#0a0602": "tratto",
    "#8b4f1c": "orso",
    "#c6a145": "orso_chiaro",   # ventre e muso dell'orso, cuore dei fiori
    "#4f3217": "tronco", "#31190b": "tronco", "#33210d": "tronco",
    "#73ad3d": "chioma",        # fogliame, foglia della mela, steli dei fiori
    "#af281c": "mela",          # buccia della mela e petali del fiore rosso
    "#dd588f": "fiore",         # petali del fiore rosa
}
# Nota: `fiore` resta mappato anche ora che i fiori non si ritagliano piu'. La
# mappa dei ruoli si applica a TUTTO il foglio, non ai singoli ritagli: un fill
# senza ruolo tiene il colore del disegno e nella palette monocromatica diventa
# una macchia colorata. E' una delle trappole ricorrenti annotate in CLAUDE.md.
# Aree chiuse lasciate trasparenti dal ricalco, da richiudere con COLORI DIVERSI:
# la mela va riempita con la sua zona chiara (li' ci va la lettera), l'orso col
# bianco degli occhi. Per questo `chiudi_fori` si applica pezzo per pezzo invece
# che da `foglio(con_fori=...)`, che avrebbe un colore solo per tutto il foglio.
_FORI_BIANCHI = ("orso_attesa", "orso_mangia", "orso_deluso")
# Corpo da cui parte la misura della lettera nella mela: sotto questo non si
# scende comunque, ed e' il punto di partenza del ciclo di `_lettera_nella_zona`.
_CORPO_MINIMO = 8


class _Mela:
    __slots__ = ("corsia", "carattere", "t")

    def __init__(self, corsia: int, carattere: str):
        self.corsia = corsia
        self.carattere = carattere
        self.t = 0.0  # secondi di caduta


class _Caduta:
    """Mela spiaccicata che resta un attimo a terra dopo essere caduta."""
    __slots__ = ("corsia", "t")

    def __init__(self, corsia: int):
        self.corsia = corsia
        self.t = 0.0


class PranzoOrso(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.mele: list[_Mela] = []
        self.cadute: list[_Caduta] = []
        self.prese = 0              # mele mangiate (la partita non ha un tetto)
        self.vite = config.ORSO_VITE
        self.punteggio = 0
        self.tempo_spawn = 0.0
        self.fase = "pronti"        # "pronti" | "gioca" | "finito"
        self.record_battuto = False
        self.posa = "orso_attesa"   # posa corrente dell'orso
        self.reazione = 0.0         # secondi che restano alla posa non di attesa
        self.corsia_orso = config.ORSO_CORSIE // 2  # corsia verso cui cammina
        self._x_orso: float | None = None           # posizione vera, in pixel
        self._hover_vel: int | None = None
        self._misura = None
        self._alto_chioma = 0        # y del fondo della chioma (da cui cadono le mele)
        self._larg_corsie = 0        # larghezza della fascia di caduta (= la chioma)
        self._pezzi: dict[str, pygame.Surface] = {}
        self._zona_lettera = None    # ovale chiaro della mela, dove va la lettera
        self._font_lettera = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            # Letto per intero dalla voce: stessa ragione della fase "pronti"
            # di Silvia e delle marmotte.
            self.app.suoni.annuncia(config.ORSO_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' (regolabile dall'educatrice, persistita) ------------------
    # Condivide l'impostazione col gioco delle marmotte: la velocita' e' una
    # caratteristica del bambino, non del singolo gioco.
    def _nome_velocita(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.ORSO_VELOCITA else config.ORSO_VELOCITA_DEFAULT

    def _preset(self) -> dict:
        return config.ORSO_VELOCITA[self._nome_velocita()]

    def _punti_mela(self) -> int:
        return config.ORSO_PUNTI_MELA.get(
            self._nome_velocita(), config.ORSO_PUNTI_MELA[config.ORSO_VELOCITA_DEFAULT]
        )

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.app.impostazioni.velocita_gioco:
            return
        self.salva_velocita(nome)

    # --- geometria (tutto in frazioni: si adatta alla risoluzione) -----------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.ORSO_FRAZIONE_CAMPO, size)

    def _linea_terra(self, campo: pygame.Rect) -> int:
        return campo.top + int(campo.height * config.ORSO_FRAZIONE_TERRA)

    def _piano(self, campo: pygame.Rect) -> int:
        """Quota su cui poggiano l'orso e le mele gia' cadute: dentro il prato.

        Una sola per tutti e due. Prima la mela caduta stava sulla linea di terra
        e l'orso mezzo prato piu' avanti: con l'orso alto il doppio, la mela gli
        finiva a meta' pancia invece che ai piedi.
        """
        return self._linea_terra(campo) + int(campo.height * config.ORSO_QUOTA_PIANO)

    def _x_corsia(self, campo: pygame.Rect, corsia: int) -> int:
        """Centro di una corsia di caduta.

        Le corsie stanno dentro la LARGHEZZA DEL FOGLIAME, non del campo: una
        mela deve staccarsi da sopra il melo, non dal cielo vuoto ai suoi lati.
        Cosi' seguono da sole la chioma qualunque misura prenda il ricalco.
        """
        larghezza = self._larg_corsie or campo.width * config.ORSO_FRAZIONE_CHIOMA_L
        passo = larghezza / config.ORSO_CORSIE
        return int(campo.centerx - larghezza / 2 + passo * (corsia + 0.5))

    def _quote_caduta(self, campo: pygame.Rect) -> tuple[int, int]:
        """Y del centro della mela quando nasce e quando tocca terra."""
        lato = int(campo.height * config.ORSO_FRAZIONE_MELA)
        # La mela nasce dentro il fogliame VERO (non a una quota di config): cosi'
        # si stacca dal melo anche se il ricalco arriva piu' alto o piu' basso.
        partenza = self._alto_chioma - lato // 3
        arrivo = self._linea_terra(campo) - lato // 2
        return partenza, arrivo

    def _centro_mela(self, campo: pygame.Rect, mela: _Mela) -> tuple[int, int]:
        partenza, arrivo = self._quote_caduta(campo)
        frazione = min(1.0, mela.t / self._preset()["durata_caduta_s"])
        return self._x_corsia(campo, mela.corsia), int(partenza + (arrivo - partenza) * frazione)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap).

        Barra delle vite e pulsanti della velocita' stanno sulla STESSA riga dal
        28 agosto 2026 (richiesta dell'educatrice): prima ne occupavano due, e
        quella riga in meno e' quello che ha allungato il campo di gioco.
        """
        larghezza, altezza = size
        banda = widget.riquadro(config.ORSO_FRAZIONE_BARRA_VITE, size)
        piu_lunga = max(self.app.font_piccolo.size(e)[0]
                        for e in _VELOCITA_ETICHETTE.values())
        larg = piu_lunga + int(larghezza * 0.018)
        gap = int(larghezza * 0.01)
        x0 = larghezza - int(larghezza * 0.03) - (larg * 3 + gap * 2)
        return banda, x0, larg, gap

    def _barra_vite(self, size) -> pygame.Rect:
        """Barra delle vite, col bordo destro BLOCCATO contro i pulsanti.

        La larghezza di `config.ORSO_FRAZIONE_BARRA_VITE` e' un massimo: e' una
        frazione della LARGHEZZA dello schermo, mentre i pulsanti si dimensionano
        sul corpo del carattere, che segue l'ALTEZZA. A 16:9 e 16:10 il massimo
        passa intero; a 4:3 i pulsanti stanno piu' a sinistra e la barra ci
        finirebbe sotto di una decina di pixel. Il contenuto della barra ci sta
        comunque anche li' (misurato: 93 px di avanzo).
        """
        banda, x0, _, gap = self._fascia_fondo(size)
        banda.width = min(banda.width, max(1, x0 - gap - banda.left))
        return banda

    def _zone_velocita(self, size):
        """Tre pulsanti Lento/Medio/Veloce in fondo a destra (educatrice)."""
        banda, x0, larg, gap = self._fascia_fondo(size)
        alt = int(size[1] * 0.055)
        y = banda.y + (banda.height - alt) // 2   # centrati nella riga della barra
        return [
            (pygame.Rect(x0 + i * (larg + gap), y, larg, alt), i)
            for i in range(len(_VELOCITA_ORDINE))
        ]

    def _indice_velocita(self, pos):
        for rect, i in self._zone_velocita(self.app.schermo.get_size()):
            if rect.collidepoint(pos):
                return i
        return None

    # --- asset ----------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        """Ritaglia e scala le illustrazioni per questa risoluzione (una volta).

        La chiave comprende il FONT corrente e non solo la risoluzione: il corpo
        della lettera nella mela e' misurato sul font, e un corpo misurato su
        Atkinson riusato su Liberation sarebbe una lettera che sborda dal suo ovale.
        """
        chiave = (size, tema.FONT_CORRENTE)
        if self._misura == chiave:
            return
        P = tema.PALETTE_GIOCO
        scena = grafica.foglio(
            "scenografia.svg", _RUOLI_SCENA, P, _RITAGLI_SCENA, _FOGLIO,
            chiave_palette="gioco",
        )
        soggetti = _carica_soggetti(P)
        campo = self._campo(size)
        lato_mela = int(campo.height * config.ORSO_FRAZIONE_MELA)
        # La chioma si scala a LARGHEZZA e basta: quello che non ci sta in
        # altezza esce dal bordo superiore del campo. Stringerla per farcela
        # stare tutta la porterebbe a coprire meno della meta' delle corsie, e
        # tagliarla in basso -- come nella prima versione -- le toglierebbe
        # proprio le due cose che servono: il bordo frastagliato e il ventaglio
        # di rami con cui si attacca al tronco. In alto il taglio cade su
        # fogliame uniforme e coincide con la cornice nera del campo.
        chioma = grafica.scala_a_larghezza(
            soggetti["chioma"], int(campo.width * config.ORSO_FRAZIONE_CHIOMA_L))
        self._alto_chioma = campo.top + int(campo.height * config.ORSO_FRAZIONE_CHIOMA_H)
        self._larg_corsie = chioma.get_width()
        # Il tronco che scende fino a terra e' l'ULTIMA RIGA della chioma,
        # stirata in basso. Il soggetto "tronco" disegnato a parte non si usa:
        # scalato alla larghezza giusta gli si assottigliava il contorno nero,
        # che quindi non combaciava con quello del tronco gia' dentro la chioma,
        # e l'attacco si leggeva come un gradino. Prendendo la riga di confine
        # colore, larghezza e contorni sono identici per costruzione.
        sovrapposizione = int(campo.height * config.ORSO_SOVRAPPOSIZIONE_TRONCO)
        sinistra, destra = _run_alla_base(chioma)
        if destra <= sinistra:  # ripiego: nessun tronco sulla riga di confine
            sinistra = (chioma.get_width() - int(campo.width * config.ORSO_FRAZIONE_TRONCO_L)) // 2
            destra = chioma.get_width() - sinistra
        riga = chioma.subsurface(
            pygame.Rect(sinistra, chioma.get_height() - 1, destra - sinistra, 1)).copy()
        tronco = pygame.transform.scale(
            riga, (riga.get_width(),
                   max(1, self._linea_terra(campo) - self._alto_chioma + sovrapposizione)))
        self._pezzi = {
            "chioma": chioma,
            "tronco": tronco,
            "mela": grafica.scala_per_contenere(soggetti["mela"], lato_mela),
            "mela_caduta": grafica.scala_a_larghezza(soggetti["mela_caduta"], lato_mela),
            "mela_vita": grafica.scala_per_contenere(
                soggetti["mela"], int(size[1] * config.ORSO_FRAZIONE_BARRA_VITE[3] * 0.72)),
        }
        alt_orso = int(campo.height * config.ORSO_FRAZIONE_ORSO)
        for posa in ("orso_attesa", "orso_mangia", "orso_deluso"):
            self._pezzi[posa] = grafica.scala_ad_altezza(soggetti[posa], alt_orso)
        # L'orso della schermata di fine e' un pezzo A PARTE, e non e' un lusso:
        # alla taglia di gioco (438 px a 1080p) coprirebbe il titolo di fine partita.
        self._pezzi["orso_fine"] = grafica.scala_ad_altezza(
            soggetti["orso_mangia"], int(size[1] * config.ORSO_FRAZIONE_ORSO_FINE))
        for _, frazione in _ABETI:
            self._pezzi[f"abete{frazione}"] = grafica.scala_ad_altezza(
                scena["abete"], max(1, int(campo.height * frazione)))
        # convert_alpha() su tutti i pezzi: senza, ogni blit riconverte il
        # formato della superficie, ed e' da solo il grosso del costo del
        # fotogramma (qui 11,6 ms contro 1,7). Stessa trappola gia' incontrata
        # con le mani sopra la tastiera.
        self._pezzi = {nome: img.convert_alpha() for nome, img in self._pezzi.items()}
        self._font_lettera, self._zona_lettera = _lettera_nella_zona(
            self._pezzi["mela"], P["mela_chiara"], self.pool,
            ripiego=tema.px_da_frazione(size[1], config.FRAZIONE_FONT_ORSO_LETTERA))
        self._misura = chiave

    # --- eventi --------------------------------------------------------------
    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): la mela piu' BASSA, la stessa che un
        tasto giusto prenderebbe (vedi `_colpisci`), perche' sta per cadere."""
        if not self.mele:
            return None
        return max(self.mele, key=lambda mela: mela.t).carattere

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
            # come KEYDOWN: senza questo scarto, lo spazio che fa partire la
            # partita (o un tasto premuto a vuoto) verrebbe letto come una
            # lettera sbagliata -- e qui costerebbe anche una vita
            # (ORSO_VITA_SU_ERRORE). Nessuna lezione insegna lo spazio come
            # carattere (stessa nota in giochi/silvia.py).
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase == "pronti":
            # Non c'e' ancora nessuna mela in scena: un tasto premuto per
            # prepararsi non deve suonare come un errore.
            return
        # Confronto ESATTO, maiuscola compresa (richiesta di Riccardo, 29 agosto
        # 2026). Una lettera maiuscola e' un tasto che si preme col MAIUSC,
        # esattamente come "!" si fa con MAIUSC+1: se il bersaglio e' "!" e il
        # bambino preme "1" e' un errore, e per la stessa ragione se il bersaglio
        # e' "A" premere "a" e' un errore. Vale in tutti e cinque i giochi, e
        # coincide con l'esercizio Tasti (core/motore_caratteri.py), che il
        # confronto esatto lo faceva gia'.
        cercato = carattere
        # Fra due mele con la stessa lettera prende la piu' BASSA: e' quella che
        # sta per cadere, ed e' quella che il bambino sta guardando.
        bersaglio = None
        for mela in self.mele:
            if mela.carattere == cercato and (bersaglio is None or mela.t > bersaglio.t):
                bersaglio = mela
        if bersaglio is None:
            self._sbaglia()
            return
        self.mele.remove(bersaglio)
        self.prese += 1
        self.punteggio += self._punti_mela()
        self._posa("orso_mangia", config.ORSO_REAZIONE_S)
        self.app.suoni.riproduci("gioco_preso")

    def _sbaglia(self) -> None:
        """Lettera che non e' su nessuna mela in scena."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._posa("orso_deluso", config.ORSO_DELUSIONE_S)
        if config.ORSO_VITA_SU_ERRORE:
            self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    def _posa(self, nome: str, durata: float) -> None:
        self.posa = nome
        self.reazione = durata

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.mele.clear()
        if self.app.profilo_attivo is not None:
            self.record_battuto = profili.registra_record_gioco(
                self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
            )
            self.app.salva_profilo_attivo()
        self.annuncia_fine()

    # --- aggiornamento -------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase != "gioca":
            return
        if self.reazione > 0.0:
            self.reazione = max(0.0, self.reazione - dt)
            if self.reazione == 0.0:
                self.posa = "orso_attesa"
        for caduta in list(self.cadute):
            caduta.t += dt
            if caduta.t >= config.ORSO_SPIACCICATA_S:
                self.cadute.remove(caduta)

        durata = self._preset()["durata_caduta_s"]
        for mela in list(self.mele):
            mela.t += dt
            if mela.t >= durata:
                self._cade(mela)
                if self.fase != "gioca":
                    return
        self._insegue(dt)

        self.tempo_spawn += dt
        if self.tempo_spawn >= self._preset()["intervallo_spawn_s"]:
            self.tempo_spawn = 0.0
            self._genera()

    def _cade(self, mela: _Mela) -> None:
        self.mele.remove(mela)
        self.cadute.append(_Caduta(mela.corsia))
        self.app.suoni.riproduci("gioco_sbagliato")
        self._posa("orso_deluso", config.ORSO_DELUSIONE_S)
        self._perdi_vita()

    def _insegue(self, dt: float) -> None:
        """L'orso si mette sotto la mela piu' bassa: e' quella da digitare.

        Non e' decorazione: con due o tre mele in scena, indica al bambino quale
        sta per cadere senza aggiungere una seconda codifica a colore.
        """
        if self.mele:
            self.corsia_orso = max(self.mele, key=lambda m: m.t).corsia
        campo = self._campo(self.app.schermo.get_size())
        bersaglio = float(self._x_corsia(campo, self.corsia_orso))
        if self._x_orso is None or config.RIDUCI_MOVIMENTO:
            self._x_orso = bersaglio
            return
        # Due corsie in DURATA_ANIMAZIONE_MS: il caso tipico (una corsia sola)
        # sta dentro il tetto delle animazioni, e l'orso non attraversa mai il
        # campo di scatto.
        velocita = (campo.width / config.ORSO_CORSIE * 2.0) / (config.DURATA_ANIMAZIONE_MS / 1000.0)
        massimo = velocita * dt
        delta = bersaglio - self._x_orso
        self._x_orso += max(-massimo, min(massimo, delta))

    def _corsie_libere(self) -> list[int]:
        """Corsie dove puo' nascere una mela: mai adiacenti a una occupata."""
        occupate = {mela.corsia for mela in self.mele}
        return [
            corsia for corsia in range(config.ORSO_CORSIE)
            if all(abs(corsia - o) >= config.ORSO_CORSIE_DISTANZA_MIN for o in occupate)
        ]

    def _genera(self) -> None:
        if len(self.mele) >= self._preset()["max_mele"]:
            return
        libere = self._corsie_libere()
        if not libere:
            return
        carattere = self.estrai_carattere()
        self.mele.append(_Mela(random.choice(libere), carattere))
        # La lettera viene anche letta a voce (richiesta educatrice): clip
        # pre-generata, nessuna sintesi vocale a runtime.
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
        pygame.draw.rect(superficie, P["cielo"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        self._disegna_scenografia(superficie, campo)
        self._disegna_orso(superficie, campo)
        self._disegna_cadute(superficie, campo)
        self._disegna_mele(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=max(4, int(campo.height * 0.013)), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.ORSO_ISTRUZIONI_PRONTI)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        # Titolo a sinistra (spostato per non finire sotto il pulsante Indietro).
        widget.disegna_testo(
            superficie, "IL PRANZO DELL'ORSO", self.app.font_corpo, P["testo"],
            (int(larghezza * 0.24), int(altezza * 0.022)),
        )
        # Il sottotitolo "Digita la lettera prima che la mela cada" non c'e' piu'
        # (29 agosto 2026): confluito nel pannello della fase "pronti", che libera
        # lo spazio al campo di gioco (ORSO_FRAZIONE_CAMPO).
        img = self.app.font_corpo.render(f"PUNTI {self.punteggio}", True, P["testo_accento"])
        pad = int(altezza * 0.012)
        badge = img.get_rect()
        badge.inflate_ip(pad * 4, pad * 2)
        badge.topright = (int(larghezza * 0.97), int(altezza * 0.018))
        pygame.draw.rect(superficie, P["accento"], badge, border_radius=badge.height // 2)
        pygame.draw.rect(superficie, P["bordo"], badge, width=max(3, pad // 2),
                         border_radius=badge.height // 2)
        superficie.blit(img, img.get_rect(center=badge.center))

    def _disegna_scenografia(self, superficie, campo: pygame.Rect) -> None:
        """Melo al centro, abeti di sfondo ai lati, terreno pieno.

        Gli abeti stanno SOLO ai bordi e a altezze diverse (la prospettiva), mai
        in mezzo: la fascia centrale del campo e' la corsa di caduta delle mele e
        deve restare cielo pulito. Tre mele che scendono su un fondo decorato non
        si leggono piu'.
        """
        P = tema.PALETTE_GIOCO
        terra = self._linea_terra(campo)
        spessore = max(3, int(campo.height * 0.011))
        for frazione_x, frazione_h in _ABETI:
            abete = self._pezzi[f"abete{frazione_h}"]
            superficie.blit(abete, abete.get_rect(midbottom=(
                campo.left + int(campo.width * frazione_x), terra + spessore)))
        prato = pygame.Rect(campo.left, terra, campo.width, campo.bottom - terra)
        pygame.draw.rect(superficie, P["terra"], prato)
        pygame.draw.line(superficie, P["tratto"], (campo.left, terra), (campo.right, terra),
                         spessore)
        # Il melo: tronco dietro (parte dalla chioma e scende fino a terra), poi
        # la chioma sopra, che copre l'attacco del tronco. I due rami staccati
        # che uscivano dal tronco sono stati tolti il 28 agosto 2026.
        tronco = self._pezzi["tronco"]
        superficie.blit(tronco, tronco.get_rect(midbottom=(campo.centerx, terra + spessore)))
        # Appoggiata per il BASSO alla sua quota: l'eccesso esce dall'alto e lo
        # taglia il clip del campo.
        chioma = self._pezzi["chioma"]
        superficie.blit(chioma, chioma.get_rect(midbottom=(campo.centerx, self._alto_chioma)))

    def _disegna_orso(self, superficie, campo: pygame.Rect) -> None:
        orso = self._pezzi[self.posa]
        if self._x_orso is None:
            self._x_orso = float(self._x_corsia(campo, self.corsia_orso))
        superficie.blit(orso, orso.get_rect(
            midbottom=(int(self._x_orso), self._piano(campo))))

    def _disegna_cadute(self, superficie, campo: pygame.Rect) -> None:
        """Mele gia' cadute, appoggiate a terra. DOPO l'orso, non prima.

        Stavano nella scenografia, cioe' dietro: con l'orso ingrandito al doppio
        una mela caduta nella corsia dov'e' fermo gli finirebbe interamente dietro
        le spalle, e sparirebbe proprio il segnale di quello che e' appena successo.
        """
        piano = self._piano(campo)
        caduta = self._pezzi["mela_caduta"]
        for pezzo in self.cadute:
            superficie.blit(caduta, caduta.get_rect(
                midbottom=(self._x_corsia(campo, pezzo.corsia), piano)))

    def _disegna_mele(self, superficie, campo: pygame.Rect) -> None:
        """Mele in caduta, con la lettera scritta sopra.

        La lettera e' NERA sulla zona chiara al centro della mela (15:1), non sul
        rosso della buccia, che si fermerebbe a 4,2:1. E' il motivo per cui quella
        zona chiara e' richiesta nel disegno: cosi' la mela resta un soggetto solo
        -- niente cartellino sovrapposto come nelle marmotte -- e il bambino segue
        una forma sola mentre scende.

        Si centra l'INCHIOSTRO del glifo sul centro dell'ovale, non la superficie
        renderizzata: quella porta sopra e sotto l'aria di ascendenti e discendenti
        che il glifo non usa, e centrandola la lettera si posa storta nell'ovale.
        """
        P = tema.PALETTE_GIOCO
        mela = self._pezzi["mela"]
        zx = self._zona_lettera.centerx - mela.get_width() // 2
        zy = self._zona_lettera.centery - mela.get_height() // 2
        for pezzo in self.mele:
            centro = self._centro_mela(campo, pezzo)
            superficie.blit(mela, mela.get_rect(center=centro))
            img = self._font_lettera.render(pezzo.carattere, True, P["testo_accento"])
            inchiostro = img.get_bounding_rect()
            superficie.blit(img, (centro[0] + zx - inchiostro.centerx,
                                  centro[1] + zy - inchiostro.centery))

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite: mele rimaste + testo (mai il solo colore)."""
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
        mela = self._pezzi["mela_vita"]
        passo = int(mela.get_width() * 1.25)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.ORSO_VITE):
            centro = (x0 + i * passo + mela.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(mela, mela.get_rect(center=centro))
            else:
                # Vita gia' persa: sagoma vuota, distinta anche per FORMA (cerchio
                # cavo contro mela piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(mela.get_width() * 0.42),
                                   width=max(3, mela.get_width() // 8))
        widget.disegna_testo(
            superficie, f"{self.vite} vite su {config.ORSO_VITE}",
            self.app.font_piccolo, P["testo_accento"],
            (x0 + config.ORSO_VITE * passo + passo // 2,
             barra.centery - self.app.font_piccolo.get_height() // 2))

    def _disegna_velocita(self, superficie) -> None:
        """Tre pulsanti Lento/Medio/Veloce (controllo educatrice); testo+colore."""
        P = tema.PALETTE_GIOCO
        corrente = self.app.impostazioni.velocita_gioco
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
        festa = self._pezzi["orso_fine"]
        superficie.blit(festa, festa.get_rect(midtop=(larghezza // 2, int(altezza * 0.06))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Mele mangiate: {self.prese}",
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
    """Orso, mele e melo, dal ricalco `orso.svg`.

    Il ramo di ripiego che stava qui chiamava una `_pezzi_provvisori` cancellata
    quando l'asset e' arrivato: era un NameError in attesa, non un ripiego. Se il
    foglio manca, `grafica.foglio` solleva e si vede subito qual e' il file.
    """
    pezzi = grafica.foglio(
        _FOGLIO_ORSO, _RUOLI_ORSO, palette, _RITAGLI_ORSO, _FOGLIO_ORSO_MISURA,
        chiave_palette="orso", ripulisci=("chioma",),
    )
    # Il dizionario in cache non si muta: si costruisce il proprio.
    chiusi = dict(pezzi)
    for nome in _FORI_BIANCHI:
        chiusi[nome] = grafica.chiudi_fori(pezzi[nome], palette["neve"])
    chiusi["mela"] = grafica.chiudi_fori(pezzi["mela"], palette["mela_chiara"])
    return chiusi


def _lettera_nella_zona(mela: pygame.Surface, colore, pool, *, ripiego: int):
    """Font e ovale chiaro in cui scrivere la lettera: `(font, zona)`.

    Il corpo si MISURA nella zona vera invece di essere una frazione fissa
    dell'altezza dello schermo, che e' la richiesta dell'educatrice del 28 agosto
    2026 ("ingrandire la lettera al massimo possibile"). E' anche la ricetta gia'
    scritta nel docstring di `grafica.macchia`: il rettangolo serve due volte,
    per centrare il testo e per sceglierne il corpo.

    La zona e' una macchia OVALE, quindi il suo rettangolo direbbe piu' spazio di
    quello che c'e': si interroga la MASCHERA vera. Per ogni corpo candidato si
    prende il rettangolo d'inchiostro di ogni lettera del pool, lo si centra sul
    centro dell'ovale, lo si allarga di `config.ORSO_LETTERA_MARGINE` e si
    controllano i quattro angoli. Fuori dall'ovale c'e' il rosso della buccia,
    dove il nero fa 4,2:1 contro i 15:1 della zona chiara: la redline vuole 7:1,
    quindi la lettera non ha il permesso di sporgere nemmeno di un angolo.

    Il corpo e' UNO per tutta la lezione, misurato sulla lettera piu' ingombrante
    del pool (decisione di Riccardo, 28 agosto 2026). Le maiuscole e le accentate
    delle lezioni alte lo tengono piu' basso di quanto una minuscola potrebbe
    prendersi, ma e' lo stesso principio dell'esercizio Tasti: una lettera che
    cambia misura da una mela all'altra sarebbe peggio di una un po' piu' piccola.
    Nelle lezioni basse il pool e' corto e la lettera cresce da sola.

    `ripiego` e' il corpo fisso di prima, usato solo se il ricalco perdesse la
    zona chiara: meglio una lettera piccola che un errore.
    """
    zona = grafica.macchia(mela, colore)
    if zona is None:
        return tema.crea_font(ripiego), mela.get_rect()
    maschera = pygame.mask.from_threshold(mela, colore, (24, 24, 24, 255))
    larghezza, altezza = mela.get_size()
    cx, cy = zona.center

    def ci_sta(px: int) -> bool:
        font = tema.crea_font(px)
        for carattere in pool:
            inchiostro = font.render(carattere, True, (0, 0, 0)).get_bounding_rect()
            if inchiostro.width == 0:      # lo spazio non ha inchiostro da vestire
                continue
            mezza_l = int(inchiostro.width * config.ORSO_LETTERA_MARGINE) // 2
            mezza_h = int(inchiostro.height * config.ORSO_LETTERA_MARGINE) // 2
            for dx in (-mezza_l, mezza_l):
                for dy in (-mezza_h, mezza_h):
                    x, y = cx + dx, cy + dy
                    if not (0 <= x < larghezza and 0 <= y < altezza):
                        return False
                    if not maschera.get_at((x, y)):
                        return False
        return True

    # A due pixel per volta dal minimo: il tetto e' l'altezza della zona per il
    # rapporto fra corpo e inchiostro di una minuscola, cioe' non ci si arriva mai.
    px = _CORPO_MINIMO
    while px < zona.height * 3 and ci_sta(px + 2):
        px += 2
    return tema.crea_font(px), zona


def _run_alla_base(chioma: pygame.Surface) -> tuple[int, int]:
    """Bordi del tronco disegnato dentro la chioma, sull'ultima riga.

    Da qui si ricava la striscia che diventa il tronco fino a terra: presa dalla
    riga di confine, colore, larghezza e contorno nero sono identici a quelli
    del tronco che le sta sopra, e la giunzione non si vede. Misurata e non
    indovinata, quindi regge anche se il ricalco cambia. (0, 0) se al centro
    dell'ultima riga non c'e' niente.
    """
    maschera = pygame.mask.from_surface(chioma)
    y = chioma.get_height() - 1
    larghezza = chioma.get_width()
    centro = larghezza // 2
    if not maschera.get_at((centro, y)):
        return (0, 0)
    sinistra = centro
    while sinistra > 0 and maschera.get_at((sinistra - 1, y)):
        sinistra -= 1
    destra = centro
    while destra < larghezza - 1 and maschera.get_at((destra + 1, y)):
        destra += 1
    return (sinistra, destra + 1)
