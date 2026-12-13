"""Gioco "Le tracce del lupo" (Fase 3, tema montagna) — terzo minigioco.

Il lupo attraversa un bosco innevato seguendo un SENTIERO nella neve. A ogni passo
compare piu' avanti una ZAMPATA — quattro o cinque impronte vicine, come le
lascerebbe un lupo che cammina — con una lettera sopra: chi la digita manda il lupo
su quelle impronte. Sbagliando, il lupo resta dov'e'. Dopo
`config.LUPO_ORME_PER_BRANCO` passi arriva alla famiglia che lo aspetta.

La cosa che distingue questo gioco dai tre giri precedenti e' che **non sta dentro
una schermata sola: il mondo scorre**. Le venti zampate non devono starci — si
attraversano. Le nove radure sparse della versione scorsa erano il compromesso per
farcele stare, e da li' nascevano sia il bosco a corridoi sia le orme senza ordine.
Qui il mondo e' una striscia senza fine misurata in larghezze-di-campo, e la camera
insegue il lupo con smorzamento esponenziale: senza scatti per costruzione, perche'
non c'e' nessuna soglia da superare ne' salto quando il lupo si ferma.

Il tempo che resta si legge come SPARIZIONE: la zampata perde opacita' finche' non
si dissolve nel bianco della neve. E' la terza risposta alla stessa domanda — nelle
marmotte e' un timer invisibile, nell'orso e' la posizione di una mela che cade —
ed e' la ragione per cui questo gioco esiste accanto agli altri due.

La LETTERA sta SOPRA il gruppo, sulla neve, non dentro un'impronta: le impronte
nuove sono piccole e veritiere e il cuscinetto e' pieno, e sulla neve il nero fa
16,8:1 — meglio dei 15:1 che faceva la vecchia zona chiara. Cala insieme alle
impronte ma si ferma a `config.LUPO_ALFA_MIN_LETTERA`, dove il composto e' ancora
7,4:1, e poi sparisce di colpo con loro: il tempo si legge anche sulla lettera, ma
il contrasto non scende mai sotto la redline.

Regole: `config.LUPO_VITE` vite, come nell'orso, e come nell'orso la partita
finisce quando finiscono. Raggiunta la famiglia si fa festa e **il viaggio
prosegue**, senza reset — cosi' la camera non fa mai un salto e il bosco continua a
cambiare da solo.

Grafica: tre fogli ricalcati. `lupo.svg` (tre pose del lupo), `alberi.svg` (tre
sagome per due, con e senza neve) e `orme.svg` (sei impronte), piu'
`famiglia_lupo.svg` per il traguardo. Niente montagne sul fondo — le ha fatte
togliere Riccardo — e niente scenografia presa in prestito dagli altri due giochi:
qui il bosco e' il fondale.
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
NOME_GIOCO = "lupo"
# Titolo leggibile: pagina Record giochi (ui/scena_record.py), card della
# schermata di scelta e testo della sua clip vocale.
TITOLO_GIOCO = "Le tracce del lupo"
# Animale protagonista, per la card della schermata di scelta
# (ui/scena_scelta_gioco.py). E' un id di ui.avatar.AVATAR_DISEGNI: il disegno
# viene dal foglio degli avatar, gia' ricolorato per ruolo, quindi si comporta
# bene anche nella palette monocromatica.
AVATAR_GIOCO = "lupo"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

_POSE = ("lupo_cammina", "lupo_contento", "lupo_deluso")

# --- Asset -------------------------------------------------------------------
# Il ricalco del lupo e' 1408x768 e si rasterizza a misura naturale, non al doppio:
# al doppio si quadruplicherebbe il costo del primo fotogramma per poi buttare via
# meta' dei pixel nella scalatura.
_FOGLIO_LUPO = "lupo.svg"
# 2x il ricalco. Col lupo ingrandito il 28 agosto 2026 i ritagli si ritrovavano
# INGRANDITI invece che rimpiccioliti -- `lupo_cammina` era largo 457 px e ne
# serviva 558 -- e la sagoma usciva sgranata e sfocata (segnalato da Riccardo).
# Rasterizzare il foglio al doppio riporta ogni posa a essere una RIDUZIONE, che
# e' l'unico verso in cui una scalatura non perde niente.
_FOGLIO_LUPO_MISURA = (2816, 1536)
# Del foglio del lupo servono ormai solo le tre POSE: le sue due orme e il suo
# branco sono stati sostituiti dai fogli nuovi portati da Riccardo il 14 agosto.
# Le coordinate sono nel foglio raddoppiato qui sopra.
_RITAGLI_LUPO = {
    "lupo_cammina": (68, 204, 914, 388),
    "lupo_contento": (1088, 56, 728, 540),
    "lupo_deluso": (1954, 136, 762, 460),
}
# I codici del ricalco non hanno significato: qui diventano ruoli. Le tinte sotto
# l'1% sono frange di antialiasing e vanno sul ruolo della tinta vicina.
_RUOLI_LUPO = {
    "#020304": "tratto", "#010203": "tratto",
    "#485662": "lupo", "#46515b": "lupo", "#475460": "lupo", "#475561": "lupo",
    "#46525d": "lupo", "#46535e": "lupo", "#45515b": "lupo",
    "#949ca2": "lupo_chiaro",
    "#232c35": "orma",
}

# La famiglia che aspetta al traguardo: un soggetto solo, foglio suo. Gli occhi
# sono aree chiuse lasciate trasparenti dal ricalco e li richiude `chiudi_fori`.
_FOGLIO_FAMIGLIA = "famiglia_lupo.svg"
_FOGLIO_FAMIGLIA_MISURA = (1380, 752)
_RITAGLI_FAMIGLIA = {"famiglia": (116, 69, 1051, 613)}
_RUOLI_FAMIGLIA = {
    "#090b0f": "tratto",
    "#38444f": "lupo", "#435362": "lupo", "#44505a": "lupo",
    "#919aa0": "lupo_chiaro",
}

# Sei alberi: tre sagome (slanciata, a falde, tonda) per due versioni, senza e con
# la neve posata sui rami. La neve e' un'area chiusa che il ricalco ha lasciato
# trasparente (il "Rimuovi sfondo" toglie il bianco ovunque): la richiude
# `chiudi_fori` col colore della neve.
_FOGLIO_ALBERI = "alberi.svg"
_FOGLIO_ALBERI_MISURA = (880, 1216)
_RITAGLI_ALBERI = {
    "albero_slanciato": (31, 98, 270, 456),
    "albero_falde": (316, 99, 255, 455),
    "albero_tondo": (587, 101, 268, 453),
    "albero_slanciato_neve": (31, 646, 270, 454),
    "albero_falde_neve": (316, 647, 255, 453),
    "albero_tondo_neve": (587, 648, 269, 451),
}
# Il foglio porta QUATTRO verdi, uno per sagoma piu' l'ombra della tonda: tenerli
# separati e' quello che rende un bosco fitto un bosco e non una macchia sola.
_RUOLI_ALBERI = {
    "#030603": "tratto", "#030703": "tratto", "#040a05": "tratto",
    "#59864f": "abete_chiaro",
    "#426e4b": "abete",
    "#3a6a45": "abete_medio",
    "#2b5533": "abete_scuro",
    "#78492c": "tronco",
}
_ALBERI = tuple(_RITAGLI_ALBERI)

# Sei impronte, tutte rivolte nel verso di marcia. Ognuna e' fatta di CINQUE pezzi
# staccati (cuscinetto e quattro polpastrelli), quindi il suo ritaglio non va mai
# passato a `ripulisci`: `solo_soggetto` terrebbe la forma piu' grande e butterebbe
# via proprio i polpastrelli.
_FOGLIO_ORME = "orme.svg"
_FOGLIO_ORME_MISURA = (1175, 372)
_RITAGLI_ORME = {
    "orma_a": (37, 134, 203, 134),
    "orma_b": (400, 68, 174, 109),
    "orma_c": (319, 214, 192, 126),
    "orma_d": (644, 179, 171, 103),
    "orma_e": (795, 69, 161, 97),
    "orma_f": (965, 230, 183, 111),
}
_RUOLI_ORME = {
    "#14161a": "tratto",
    "#455565": "orma", "#474e56": "orma",
    "#3b454f": "orma_scura", "#353b44": "orma_scura",
    "#a0a0a0": "orma_chiara",
}
_ORME = tuple(_RITAGLI_ORME)

# Quante volte il campo e' piu' largo che alto, IN PIXEL. Non basta il rapporto fra
# le due frazioni di `LUPO_FRAZIONE_CAMPO`: quelle sono frazioni dello schermo, che
# e' 16:9, quindi va moltiplicato per il rapporto dello schermo o si ottiene 1,42
# invece di 2,53. Serve ogni volta che si confrontano una distanza orizzontale e
# una verticale espresse in frazioni di campo.
_ASPETTO_CAMPO = (config.LUPO_FRAZIONE_CAMPO[2] / config.LUPO_FRAZIONE_CAMPO[3]) * (16 / 9)


def sentiero_y(mondo_x: float) -> float:
    """Quota del centro del sentiero a quella x di mondo (frazione del campo).

    Una sola onda dolce: e' la forma che Riccardo ha scelto fra le tre proposte, e
    il fatto che sia una funzione pura di `x` e non un elenco di punti e' quello
    che permette al mondo di essere senza fine.
    """
    return config.LUPO_SENTIERO_CENTRO + config.LUPO_SENTIERO_AMPIEZZA * math.sin(
        mondo_x * 2.0 * math.pi / config.LUPO_SENTIERO_PERIODO
    )


def posto_step(indice: int) -> tuple[float, float]:
    """Dove poggia la zampata dello step `indice`, in coordinate di mondo."""
    x = indice * config.LUPO_PASSO_STEP
    return (x, sentiero_y(x))


class _Zampata:
    """Le impronte di un passo, con la loro lettera e la loro eta'.

    Le posizioni delle singole impronte si decidono UNA volta, alla nascita, con un
    RNG seminato sull'indice dello step: cosi' non ballano da un fotogramma
    all'altro e due partite mostrano lo stesso passo nello stesso modo.
    """
    __slots__ = ("indice", "carattere", "t", "impronte")

    def __init__(self, indice: int, carattere: str):
        self.indice = indice
        self.carattere = carattere
        self.t = 0.0  # secondi da quando e' comparsa
        rng = random.Random(config.LUPO_BOSCO_SEME * 7919 + indice)
        minimo, massimo = config.LUPO_IMPRONTE_PER_STEP
        quante = rng.randint(minimo, massimo)
        base_x, _ = posto_step(indice)
        # Il gruppo e' centrato sul punto dello step e si allunga lungo il sentiero;
        # le impronte si alternano sopra e sotto l'asse, che e' come cammina un
        # quadrupede e non come si dispone una fila di bolli.
        passo = config.LUPO_ZAMPATA_LUNGHEZZA / max(1, quante - 1)
        self.impronte = []
        for i in range(quante):
            dx = -config.LUPO_ZAMPATA_LUNGHEZZA / 2 + i * passo
            x = base_x + dx
            scarto = config.LUPO_ZAMPATA_SCARTO * (1 if i % 2 else -1)
            self.impronte.append((
                x,
                sentiero_y(x) + scarto * rng.uniform(0.7, 1.0),
                _ORME[rng.randrange(len(_ORME))],
            ))


class TracceLupo(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.zampata: _Zampata | None = None   # una alla volta (punto 2)
        self.scia: list[_Zampata] = []         # quelle gia' indovinate, dietro
        self.passo = 0              # a che step e' arrivato il lupo
        self.orme = 0               # passi fatti verso questa famiglia
        self.totale = 0             # passi fatti in tutta la partita
        self.branchi = 0            # quante volte ha raggiunto la famiglia
        self.vite = config.LUPO_VITE
        self.punteggio = 0
        self.fase = "pronti"        # "pronti" | "gioca" | "festa" | "finito"
        self.velocita = self._velocita_impostata()
        self.tempo_spawn = 0.0
        self.record_battuto = False
        self.posa = "lupo_cammina"
        self.reazione = 0.0         # secondi che restano alla posa non di cammino
        # Posizione del lupo e della camera, in coordinate di MONDO (larghezze di
        # campo lungo x). Il punto di partenza non porta impronte (punto 10).
        self.posto = posto_step(0)
        self.meta = self.posto
        self.camera = self.posto[0] - config.LUPO_LUPO_A_SCHERMO
        self._fiocchi: list[list[float]] = []   # (x, y, raggio) in frazioni del campo
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        self._orme_scalate: dict[str, list[pygame.Surface]] = {}
        self._lupi: dict[str, list[pygame.Surface]] = {}
        self._alberi_scalati: dict[str, list[pygame.Surface]] = {}
        self._piastrelle: dict[int, list[tuple]] = {}
        self._font_lettera: pygame.font.Font | None = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            # Letto per intero dalla voce: stessa ragione della fase "pronti"
            # di Silvia e degli altri giochi.
            self.app.suoni.annuncia(config.LUPO_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' -----------------------------------------------------------
    # Parte da quella dell'educatrice — condivisa con gli altri due giochi, perche'
    # e' una caratteristica del bambino e non del singolo gioco — ma qui SALE da
    # sola a ogni famiglia raggiunta. La salita resta dentro la partita e NON viene
    # persistita: l'impostazione dell'educatrice e' una sua scelta, e un gioco che
    # gliela riscrive alle spalle glie la fa ritrovare cambiata alla lezione dopo.
    def _nome_velocita(self) -> str:
        return self.velocita

    def _velocita_impostata(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.LUPO_VELOCITA else config.LUPO_VELOCITA_DEFAULT

    def _prossima_velocita(self) -> str | None:
        """La velocita' dopo questa, o None se e' gia' l'ultima (li' si smette)."""
        i = _VELOCITA_ORDINE.index(self.velocita)
        return _VELOCITA_ORDINE[i + 1] if i + 1 < len(_VELOCITA_ORDINE) else None

    def _preset(self) -> dict:
        return config.LUPO_VELOCITA[self._nome_velocita()]

    def _punti_orma(self) -> int:
        return config.LUPO_PUNTI_ORMA.get(
            self._nome_velocita(), config.LUPO_PUNTI_ORMA[config.LUPO_VELOCITA_DEFAULT]
        )

    def _imposta_velocita(self, nome: str) -> None:
        """Cambio chiesto dall'educatrice coi tre pulsanti: questo si', si salva."""
        if nome == self.velocita and nome == self.app.impostazioni.velocita_gioco:
            return
        self.velocita = nome
        self.salva_velocita(nome)

    def _velocita_attiva(self) -> bool:
        """I pulsanti velocita' restano vivi anche in "festa", fra una corsa e
        l'altra (GiocoBase._velocita_attiva assume da sola solo "gioca")."""
        return self.fase in ("gioca", "festa")

    # --- geometria, prospettiva e camera -------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.LUPO_FRAZIONE_CAMPO, size)

    def _linea_terra(self, campo: pygame.Rect) -> int:
        return campo.top + int(campo.height * config.LUPO_FRAZIONE_TERRA)

    def _bordo(self, campo: pygame.Rect) -> int:
        """Spessore della cornice del campo, in pixel: e' anche il limite oltre il
        quale una cima d'albero verrebbe tranciata."""
        return max(4, int(campo.height * 0.013))

    def _punto(self, campo: pygame.Rect, posto: tuple[float, float]) -> tuple[int, int]:
        """Coordinate di mondo -> pixel sullo schermo, tenendo conto della camera."""
        return (campo.left + int((posto[0] - self.camera) * campo.width),
                campo.top + int(campo.height * posto[1]))

    def _scala(self, frazione_y: float) -> float:
        """Quanto e' grande una cosa che poggia a quella quota.

        1.0 sul bordo basso del campo, `LUPO_SCALA_LONTANA` appena sotto
        l'orizzonte. La usano lupo, alberi e (attenuata) le impronte: e' l'unica
        sorgente della prospettiva, cosi' tre soggetti alla stessa quota hanno per
        forza la stessa taglia relativa.
        """
        vicina, lontana = config.LUPO_QUOTA_VICINA, config.LUPO_QUOTA_LONTANA
        t = (frazione_y - vicina) / (lontana - vicina)
        return max(0.20, 1.0 + (config.LUPO_SCALA_LONTANA - 1.0) * t)

    def _scala_orma(self, frazione_y: float) -> float:
        """La stessa prospettiva, ATTENUATA.

        Le impronte sono gia' piccole di loro, e ogni punto di rimpicciolimento le
        porta sotto la soglia in cui si leggono come impronte invece che come
        macchie. La profondita' la raccontano il bosco e il lupo.
        """
        return 1.0 - (1.0 - self._scala(frazione_y)) * config.LUPO_COMPRESSIONE_ORMA

    def _corridoio(self, size) -> tuple[float, float]:
        """Fascia di quote che gli alberi non possono toccare (frazioni di campo).

        Non e' la sola fascia del sentiero: comprende anche la striscia SOPRA, dove
        va la lettera. Un albero li' dietro traspare attraverso la zampata che
        sbiadisce, e la lettera finisce su fogliame verde — 5:1 invece di 16,8:1.
        """
        campo_h = size[1] * config.LUPO_FRAZIONE_CAMPO[3]
        alto_lettera = self._corpo_lettera(size) / max(1.0, campo_h)
        # Sopra: impronta piu' alta + aria + lettera. Sotto: la meta' della fascia,
        # o lo scarto delle impronte se sporgono di piu'.
        alto = (config.LUPO_SENTIERO_CENTRO - config.LUPO_SENTIERO_AMPIEZZA
                - config.LUPO_ZAMPATA_SCARTO - config.LUPO_ORMA_SU_CAMPO
                - config.LUPO_LETTERA_SOPRA - alto_lettera - config.LUPO_BOSCO_MARGINE)
        basso = (config.LUPO_SENTIERO_CENTRO + config.LUPO_SENTIERO_AMPIEZZA
                 + max(config.LUPO_SENTIERO_SPESSORE / 2, config.LUPO_ZAMPATA_SCARTO)
                 + config.LUPO_BOSCO_MARGINE)
        return alto, basso

    def _corpo_lettera(self, size) -> int:
        return tema.px_da_frazione(size[1], config.FRAZIONE_FONT_LUPO_LETTERA)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap).

        Barra delle vite (che porta anche il conto ALLA FAMIGLIA) e pulsanti
        della velocita' stanno sulla STESSA riga dal 29 agosto 2026 (richiesta
        dell'educatrice, la stessa gia' applicata a orso, marmotte e Silvia):
        prima ne occupavano due, e quella riga in meno e' quello che ha allungato
        il campo di gioco.
        """
        larghezza, _ = size
        banda = widget.riquadro(config.LUPO_FRAZIONE_BARRA_VITE, size)
        piu_lunga = max(self.app.font_piccolo.size(e)[0]
                        for e in _VELOCITA_ETICHETTE.values())
        larg = piu_lunga + int(larghezza * 0.018)
        gap = int(larghezza * 0.01)
        x0 = larghezza - int(larghezza * 0.03) - (larg * 3 + gap * 2)
        return banda, x0, larg, gap

    def _barra_vite(self, size) -> pygame.Rect:
        """Barra delle vite, col bordo destro BLOCCATO contro i pulsanti.

        La larghezza di `config.LUPO_FRAZIONE_BARRA_VITE` e' un massimo: e' una
        frazione della LARGHEZZA dello schermo, mentre i pulsanti si dimensionano
        sul corpo del carattere, che segue l'ALTEZZA. A 16:9 e 16:10 il massimo
        passa intero; a 4:3 i pulsanti stanno piu' a sinistra e la barra ci
        finirebbe sotto. E' la stessa guardia di `giochi/orso.py::_barra_vite`.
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

        Col mondo che scorre gli alberi e le impronte nascono di continuo, quindi
        NON si scalano uno per uno: ogni soggetto si tiene pronto in poche taglie e
        chi lo disegna prende la piu' vicina alla propria quota. Fra una taglia e
        l'altra la differenza e' di pochi punti percentuali e non si vede, mentre
        una `smoothscale` per fotogramma si sentirebbe tutta.
        """
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        soggetti = _carica_soggetti(P)
        campo = self._campo(size)
        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        self._pezzi = {
            "famiglia": grafica.scala_a_larghezza(
                soggetti["famiglia"],
                max(4, int(campo.width * config.LUPO_FRAZIONE_FAMIGLIA
                           * self._scala(config.LUPO_SENTIERO_CENTRO)))),
            "orma_vita": grafica.scala_per_contenere(
                soggetti["orma_a"],
                int(size[1] * config.LUPO_FRAZIONE_BARRA_VITE[3] * 0.80)),
        }
        self._pezzi = {nome: img.convert_alpha() for nome, img in self._pezzi.items()}
        alto_orma = campo.height * config.LUPO_ORMA_SU_CAMPO
        self._orme_scalate = {
            nome: [grafica.scala_ad_altezza(
                soggetti[nome], max(3, int(alto_orma * self._scala_orma(fy)))).convert_alpha()
                for fy in self._quote()]
            for nome in _ORME
        }
        larg_lupo = campo.width * config.LUPO_LUPO_SU_CAMPO
        self._lupi = {
            posa: [grafica.scala_a_larghezza(
                soggetti[posa], max(4, int(larg_lupo * self._scala(fy)))).convert_alpha()
                for fy in self._quote()]
            for posa in _POSE
        }
        alto_albero = campo.height * config.LUPO_FRAZIONE_ABETE
        self._alberi_scalati = {
            nome: [grafica.scala_ad_altezza(
                soggetti[nome], max(4, int(alto_albero * self._scala(fy)))).convert_alpha()
                for fy in self._quote(config.LUPO_QUOTE_ALBERO)]
            for nome in _ALBERI
        }
        self._piastrelle.clear()
        self._misura = size

    def _quote(self, quante: int = config.LUPO_QUOTE_LUPO) -> list[float]:
        """Le quote per cui si tiene pronta una taglia.

        Partono da sopra l'orizzonte, non da `LUPO_QUOTA_LONTANA`: gli alberi in
        fondo poggiano piu' su del lupo, e senza estenderle finirebbero tutti sulla
        taglia piu' piccola disponibile invece di rimpicciolire con la distanza.
        """
        lontana = min(config.LUPO_QUOTA_LONTANA, config.LUPO_BOSCO_QUOTA_FONDO[0])
        vicina = config.LUPO_QUOTA_VICINA
        return [lontana + (vicina - lontana) * i / (quante - 1) for i in range(quante)]

    def _piu_vicina(self, taglie: list[pygame.Surface], frazione_y: float,
                    quante: int) -> pygame.Surface:
        quote = self._quote(quante)
        i = min(range(len(quote)), key=lambda k: abs(quote[k] - frazione_y))
        return taglie[i]

    def _lupo_corrente(self) -> pygame.Surface:
        return self._piu_vicina(self._lupi[self.posa], self.posto[1],
                                config.LUPO_QUOTE_LUPO)

    # --- il bosco a piastrelle -------------------------------------------------
    def _piastrella(self, indice: int, size) -> list[tuple]:
        """Gli alberi della piastrella `indice`: (x, y, superficie).

        Ogni piastrella semina i suoi con un RNG seminato sul proprio indice: il
        bosco e' deterministico — un bambino che rigioca ritrova la stessa scena —
        ma cambia disposizione mentre si avanza, senza elenchi scritti a mano.

        Il rifiuto si fa sui RETTANGOLI SCALATI VERI, non su una stima delle
        proporzioni: e' il difetto trovato al giro scorso, e li' non e' estetica —
        la zampata sbiadisce, quindi un albero dietro traspare e la lettera finisce
        su fogliame verde.

        Un albero viene scartato anche se la sua PUNTA uscirebbe dal bordo alto del
        campo (segnalazione di Riccardo: "non tagliare mai gli alberi"). Un abete
        con la cima tranciata di netto dalla cornice non e' un abete lontano, e' un
        errore di disegno. E' anche quello che spinge il bosco piu' in basso: gli
        alberi sull'orizzonte non ci stanno in altezza e cadono da soli.
        """
        if indice in self._piastrelle:
            return self._piastrelle[indice]
        campo = self._campo(size)
        alto_corr, basso_corr = self._corridoio(size)
        # Il corridoio e' una fascia orizzontale infinita: attraversa tutto il mondo
        # insieme al sentiero, quindi per rifiutare un albero basta la sua QUOTA, e
        # la piastrella non dipende da dove sta la camera.
        cima_vietata = campo.height * alto_corr
        fondo_vietato = campo.height * basso_corr
        rng = random.Random(config.LUPO_BOSCO_SEME * 104729 + indice)
        x0 = indice * config.LUPO_TILE_LARGHEZZA
        alberi: list[tuple] = []
        for _ in range(config.LUPO_ALBERI_PER_TILE * 3):
            if len(alberi) >= config.LUPO_ALBERI_PER_TILE:
                break
            fx = x0 + rng.random() * config.LUPO_TILE_LARGHEZZA
            fy = rng.uniform(*config.LUPO_BOSCO_QUOTA_FONDO)
            nome = _ALBERI[rng.randrange(len(_ALBERI))]
            # La taglia si sceglie da una quota leggermente diversa da quella dove
            # l'albero poggia: gli alberi veri non sono tutti alti uguali, e senza
            # questo scarto il bosco viene una fila di cloni rimpiccioliti. Costa
            # zero — pesca da un'altra casella delle taglie gia' pronte.
            img = self._piu_vicina(
                self._alberi_scalati[nome],
                fy + rng.uniform(-config.LUPO_ALBERO_VARIETA, config.LUPO_ALBERO_VARIETA),
                config.LUPO_QUOTE_ALBERO)
            base = campo.height * fy
            if base > cima_vietata and base - img.get_height() < fondo_vietato:
                continue
            if base - img.get_height() < self._bordo(campo):
                continue    # la punta uscirebbe dal campo: mai alberi tagliati
            alberi.append((fx, fy, img))
        alberi.sort(key=lambda a: a[1])
        self._piastrelle[indice] = alberi
        return alberi

    def _bosco_visibile(self, size) -> list[tuple]:
        """Gli alberi delle piastrelle che toccano lo schermo, piu' una per lato."""
        primo = int(math.floor(self.camera / config.LUPO_TILE_LARGHEZZA)) - 1
        ultimo = int(math.floor((self.camera + 1.0) / config.LUPO_TILE_LARGHEZZA)) + 1
        # Le piastrelle di scorta ai lati servono per gli alberi a cavallo del
        # bordo, ma i loro alberi lontani no: scartarli QUI e non nel disegno
        # toglie un terzo dei pezzi prima dell'ordinamento.
        sinistra, destra = self.camera - 0.12, self.camera + 1.12
        visibili = []
        for i in range(primo, ultimo + 1):
            visibili.extend(a for a in self._piastrella(i, size)
                            if sinistra <= a[0] <= destra)
        # Le piastrelle lontane non servono piu': tenerle tutte farebbe crescere la
        # memoria per tutta la partita, che non ha una fine prestabilita.
        for i in list(self._piastrelle):
            if i < primo - 2 or i > ultimo + 2:
                del self._piastrelle[i]
        return visibili

    # --- eventi --------------------------------------------------------------
    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): il carattere da battere adesso."""
        return self.zampata.carattere if self.zampata is not None else None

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
            # La barra spaziatrice arriva anche come TEXTINPUT (" "), non solo
            # come KEYDOWN: senza questo scarto verrebbe letta come una
            # lettera sbagliata (stessa nota in giochi/silvia.py). Qui non si
            # vedeva -- lo spazio che fa partire la partita cade quando
            # `zampata` e' ancora None, e `_digita` lo scarta gia' per quello
            # -- ma con una zampata attiva sarebbe successo lo stesso.
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase != "gioca" or self.zampata is None:
            # Durante la festa, e nell'attimo in cui il sentiero e' ancora pulito,
            # non c'e' bersaglio: un tasto premuto li' non deve togliere niente.
            return
        # Confronto ESATTO, maiuscola compresa (richiesta di Riccardo, 29 agosto
        # 2026). Una lettera maiuscola e' un tasto che si preme col MAIUSC,
        # esattamente come "!" si fa con MAIUSC+1: se il bersaglio e' "!" e il
        # bambino preme "1" e' un errore, e per la stessa ragione se il bersaglio
        # e' "A" premere "a" e' un errore. Vale in tutti e cinque i giochi, e
        # coincide con l'esercizio Tasti (core/motore_caratteri.py), che il
        # confronto esatto lo faceva gia'.
        if carattere != self.zampata.carattere:
            self._sbaglia()
            return
        zampata = self.zampata
        self.zampata = None
        self.scia.append(zampata)
        del self.scia[:-config.LUPO_SCIA_PASSI]
        self.passo = zampata.indice
        self.orme += 1
        self.totale += 1
        self.punteggio += self._punti_orma()
        # Il lupo raggiunge le impronte indovinate: e' l'unica cosa che lo muove.
        self.meta = posto_step(zampata.indice)
        self._posa("lupo_contento", config.LUPO_REAZIONE_S)
        self.app.suoni.riproduci("gioco_preso")
        if self.orme >= config.LUPO_ORME_PER_BRANCO:
            self._raggiunge_famiglia()

    def _sbaglia(self) -> None:
        """Lettera che non e' quella della zampata: il lupo resta dov'e'."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._posa("lupo_deluso", config.LUPO_DELUSIONE_S)
        if config.LUPO_VITA_SU_ERRORE:
            self._perdi_vita()

    def _svanisce(self) -> None:
        """La zampata si e' dissolta nella neve prima che qualcuno la leggesse.

        Il passo NON avanza: ne comparira' un'altra allo stesso punto, con una
        lettera nuova. I venti passi si fanno indovinando, non aspettando.
        """
        self.zampata = None
        self.app.suoni.riproduci("gioco_sbagliato")
        self._posa("lupo_deluso", config.LUPO_DELUSIONE_S)
        self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    def _posa(self, nome: str, durata: float) -> None:
        self.posa = nome
        self.reazione = durata

    def _passo_famiglia(self) -> int:
        """Lo step a cui aspetta la prossima famiglia."""
        return (self.branchi + 1) * config.LUPO_ORME_PER_BRANCO

    def _posto_famiglia(self) -> tuple[float, float]:
        x = (self._passo_famiglia() + config.LUPO_FAMIGLIA_OLTRE) * config.LUPO_PASSO_STEP
        return (x, sentiero_y(x))

    def _posto_incontro(self) -> tuple[float, float]:
        """Dove si ferma il lupo quando arriva: ACCANTO alla famiglia, non sopra.

        Mandandolo sul loro stesso punto le sagome si sovrappongono e la festa
        diventa un groviglio di lupi — si vede subito nella resa di controllo.
        """
        x = self._posto_famiglia()[0] - config.LUPO_ACCANTO_FAMIGLIA
        return (x, sentiero_y(x))

    def _raggiunge_famiglia(self) -> None:
        """Traguardo raggiunto: il gioco SI FERMA e aspetta la barra spaziatrice.

        Non e' un timer (decisione di Riccardo, 14 agosto 2026): il bambino guarda
        l'incontro quanto vuole e riparte quando e' pronto, e la ripartenza e' una
        sua decisione invece che un conto alla rovescia che gli scappa.

        Il corno delle Alpi e' la stessa clip che nelle marmotte suonava a sentiero
        completato (fino al 30 ottobre 2026, quando i sentieri sono diventati vite): e' gia' il suono del traguardo grosso, e non c'e' niente da
        generare.
        """
        self.fase = "festa"
        self.meta = self._posto_incontro()
        self.punteggio += config.LUPO_BONUS_BRANCO
        self.zampata = None
        # Contento e basta: con `reazione` a zero la posa non torna a cammina, e il
        # lupo resta felice per tutto il tempo che il bambino si prende.
        self.posa = "lupo_contento"
        self.reazione = 0.0
        self.app.suoni.riproduci("gioco_sentiero")

    def _prosegui(self) -> None:
        """Barra spaziatrice sulla festa: si va a cercare il branco successivo.

        Ogni viaggio si fa a una velocita' piu' alta del precedente (decisione di
        Riccardo): lento -> medio -> veloce. Arrivati alla piu' alta la scala
        finisce li' ma **i viaggi no**: si continua a quella velocita' finche' ci
        sono vite. A chiudere la partita restano solo loro.
        """
        prossima = self._prossima_velocita()
        if prossima is not None:
            self.velocita = prossima
            self.app.suoni.annuncia(prossima, fallback="cambio_schermata")
        self._riparte()

    def _riparte(self) -> None:
        """Viaggio successivo: si prosegue, senza reset e senza salti di camera.

        `branchi` sale QUI e non quando si raggiunge la famiglia: da lui dipende
        dove sta la famiglia disegnata, e alzarlo prima la farebbe sparire in
        avanti proprio durante la festa che le si fa intorno.

        Il lupo **riparte a camminare** fino al passo dopo la famiglia invece di
        restare fermo accanto a lei. Non e' un dettaglio: fermo li' sta a 20,17
        passi, e la zampata successiva — che nasce sempre a `passo + 1` — cadrebbe
        a 1,83 passi da lui, cioe' oltre il bordo destro del campo (davanti al lupo
        se ne vedono 0,70 larghezze, meno di due passi). Era il motivo per cui dopo
        il primo branco non si vedeva piu' nessuna orma.
        """
        self.passo = self._passo_famiglia() + 1
        self.meta = posto_step(self.passo)
        self.branchi += 1
        self.fase = "gioca"
        self.orme = 0
        self.tempo_spawn = 0.0
        self.scia.clear()
        self.posa = "lupo_cammina"

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.zampata = None
        if self.app.profilo_attivo is not None:
            self.record_battuto = profili.registra_record_gioco(
                self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
            )
            self.app.salva_profilo_attivo()
        self.annuncia_fine()

    # --- aggiornamento -------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase == "finito":
            return
        if self.fase == "pronti":
            # La schermata di gioco resta FERMA finche' non si preme la barra
            # spaziatrice: niente neve che scende, niente camera che scivola.
            return
        if self.reazione > 0.0:
            self.reazione = max(0.0, self.reazione - dt)
            if self.reazione == 0.0:
                self.posa = "lupo_cammina"
        self._aggiorna_neve(dt)
        self._cammina(dt)
        self._muovi_camera(dt)
        if self.fase == "festa":
            # Il lupo finisce di raggiungere la famiglia e poi si sta li': da qui in
            # avanti decide la barra spaziatrice, non il tempo.
            return
        # La pausa si conta solo a sentiero pulito, e il fotogramma in cui una
        # zampata sparisce non ne accende mai un'altra: contando la pausa anche
        # mentre un bersaglio e' acceso, il successivo comparirebbe nello stesso
        # istante in cui si indovina, senza dare al lupo il tempo di incamminarsi.
        if self.zampata is not None:
            self.zampata.t += dt
            if self.zampata.t >= self._preset()["durata_orma_s"]:
                self._svanisce()
            self.tempo_spawn = 0.0
            return
        self.tempo_spawn += dt
        # La zampata nuova aspetta che il lupo sia FERMO al suo posto. In marcia
        # normale non cambia niente (la pausa e' piu' lunga del passo), ma dopo la
        # festa il lupo deve prima oltrepassare la famiglia: accendere il bersaglio
        # mentre e' ancora indietro lo farebbe nascere fuori dal bordo destro, col
        # suo tempo che scorre senza che nessuno lo possa vedere.
        if self.tempo_spawn >= self._preset()["pausa_s"] and self.posto == self.meta:
            self.tempo_spawn = 0.0
            self._genera()

    def _cammina(self, dt: float) -> None:
        """Il lupo avanza lungo il sentiero verso le impronte che ha indovinato.

        L'andatura e' un tetto di VELOCITA', non una durata: un passo sta dentro
        `DURATA_ANIMAZIONE_MS`, la corsa fino alla famiglia dura di piu'. E' lo
        stesso compromesso gia' accettato per l'orso che insegue la mela.
        """
        if config.RIDUCI_MOVIMENTO:
            self.posto = self.meta
            return
        dx = self.meta[0] - self.posto[0]
        if abs(dx) < 1e-5:
            self.posto = self.meta
            return
        passo = math.copysign(min(abs(dx), config.LUPO_ANDATURA * dt), dx)
        x = self.posto[0] + passo
        # La quota non si interpola: il lupo sta SUL sentiero, sempre.
        self.posto = (x, sentiero_y(x))

    def _muovi_camera(self, dt: float) -> None:
        """La camera insegue il lupo con smorzamento esponenziale.

        Senza scatti PER COSTRUZIONE: non c'e' nessuna soglia da superare e nessun
        salto quando il lupo si ferma — la camera si limita ad avvicinarsi sempre di
        meno. E' la richiesta "scorre in modo fluido e non ha scatti".

        Punta a dove il lupo sta ANDANDO, non a dov'e'. Inseguendo la sua posizione
        istante per istante la camera accumula un ritardo pari a velocita'/costante,
        cioe' mezza larghezza di campo mentre lui cammina: il lupo scivola a destra
        e la zampata successiva finisce oltre il bordo. Puntando alla meta i due
        convergono insieme, e a lupo fermo il risultato e' identico a prima.

        La velocita' della camera ha un TETTO. Serve dopo la festa, dove il lupo
        oltrepassa la famiglia e la distanza da recuperare e' il triplo di un passo:
        senza tetto la scena partirebbe con una panoramica sparata. Il tetto limita
        la velocita', non crea un salto — la posizione resta continua.
        """
        bersaglio = self.meta[0] - config.LUPO_LUPO_A_SCHERMO
        if config.RIDUCI_MOVIMENTO:
            self.camera = bersaglio
            return
        scarto = bersaglio - self.camera
        passo = scarto * min(1.0, dt * config.LUPO_CAMERA_INSEGUE)
        tetto = config.LUPO_CAMERA_MAX * dt
        self.camera += math.copysign(min(abs(passo), tetto), scarto)

    def _genera(self) -> None:
        """Accende la zampata del passo successivo, con la sua lettera.

        Sempre UNA sola e sempre avanti: e' il punto 2, ed e' anche il motivo per cui
        al punto di partenza non ci sono impronte (punto 10) — la prima zampata nasce
        un passo oltre.
        """
        if self.zampata is not None:
            return
        carattere = self.estrai_carattere()
        self.zampata = _Zampata(self.passo + 1, carattere)
        # La lettera viene anche letta a voce (richiesta educatrice): clip
        # pre-generata, nessuna sintesi vocale a runtime.
        slugs = slugs_lettera(carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    def _aggiorna_neve(self, dt: float) -> None:
        """Fiocchi che scendono su tutto il campo, in frazioni del campo.

        Sono decorazione, non informazione: con `RIDUCI_MOVIMENTO` restano fermi. Si
        disegnano PRIMA di alberi, impronte e lupo, quindi non passano mai davanti
        alla lettera da leggere.
        """
        attesi = self._preset()["fiocchi"]
        while len(self._fiocchi) < attesi:
            self._fiocchi.append([random.random(), random.random(),
                                  random.uniform(0.005, 0.012)])
        del self._fiocchi[attesi:]
        if config.RIDUCI_MOVIMENTO:
            return
        passo = self._preset()["neve_velocita"] * dt
        for fiocco in self._fiocchi:
            fiocco[1] += passo
            if fiocco[1] > 1.0:
                fiocco[0] = random.random()
                fiocco[1] = 0.0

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
        self._disegna_manto(superficie, campo)
        self._disegna_sentiero(superficie, campo)
        self._disegna_neve(superficie, campo)
        self._disegna_profondita(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        if self.fase == "festa":
            self._disegna_festa(superficie, campo)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.LUPO_ISTRUZIONI_PRONTI)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        # Titolo a sinistra (spostato per non finire sotto il pulsante Indietro).
        widget.disegna_testo(
            superficie, "LE TRACCE DEL LUPO", self.app.font_corpo, P["testo"],
            (int(larghezza * 0.24), int(altezza * 0.022)),
        )
        # Il sottotitolo "Digita la lettera prima che la neve copra le orme" non
        # c'e' piu' (29 agosto 2026): confluito nel pannello della fase "pronti",
        # che libera lo spazio al campo di gioco (LUPO_FRAZIONE_CAMPO).
        img = self.app.font_corpo.render(f"PUNTI {self.punteggio}", True, P["testo_accento"])
        pad = int(altezza * 0.012)
        badge = img.get_rect()
        badge.inflate_ip(pad * 4, pad * 2)
        badge.topright = (int(larghezza * 0.97), int(altezza * 0.018))
        pygame.draw.rect(superficie, P["accento"], badge, border_radius=badge.height // 2)
        pygame.draw.rect(superficie, P["bordo"], badge, width=max(3, pad // 2),
                         border_radius=badge.height // 2)
        superficie.blit(img, img.get_rect(center=badge.center))

    def _disegna_manto(self, superficie, campo: pygame.Rect) -> None:
        """Il manto nevoso, che parte da un orizzonte altissimo: e' quasi tutto."""
        P = tema.PALETTE_GIOCO
        terra = self._linea_terra(campo)
        manto = pygame.Rect(campo.left, terra, campo.width, campo.bottom - terra)
        pygame.draw.rect(superficie, P["manto"], manto)
        pygame.draw.line(superficie, P["tratto"], (campo.left, terra), (campo.right, terra),
                         max(3, int(campo.height * 0.011)))

    def _disegna_sentiero(self, superficie, campo: pygame.Rect) -> None:
        """La fascia di neve battuta che ondeggia da sinistra a destra.

        Un poligono solo — bordo alto piu' bordo basso al contrario — invece di una
        linea verticale per colonna: a 1080p sarebbero millenovecento `draw.line`
        per fotogramma contro una `draw.polygon`.

        I due bordi si disegnano: neve battuta e neve fresca sono due bianchi
        vicini, e senza una riga che li separi la fascia non si legge come sentiero.
        """
        P = tema.PALETTE_GIOCO
        meta = campo.height * config.LUPO_SENTIERO_SPESSORE / 2
        passo = max(4, config.LUPO_SENTIERO_PASSO_PX)
        sopra, sotto = [], []
        for px in range(0, campo.width + passo, passo):
            y = campo.top + campo.height * sentiero_y(self.camera + px / campo.width)
            sopra.append((campo.left + px, y - meta))
            sotto.append((campo.left + px, y + meta))
        pygame.draw.polygon(superficie, P["manto_ombra"], sopra + sotto[::-1])
        spessore = max(2, int(campo.height * 0.006))
        for bordo in (sopra, sotto):
            pygame.draw.lines(superficie, P["manto_bordo"], False, bordo, spessore)

    def _disegna_neve(self, superficie, campo: pygame.Rect) -> None:
        P = tema.PALETTE_GIOCO
        for fx, fy, fr in self._fiocchi:
            raggio = max(2, int(fr * campo.height))
            pygame.draw.circle(
                superficie, P["neve"],
                (campo.left + int(fx * campo.width), campo.top + int(fy * campo.height)),
                raggio)

    def _disegna_profondita(self, superficie, campo: pygame.Rect) -> None:
        """Alberi, famiglia, lupo e impronte in UNA passata ordinata per quota.

        Disegnarli per categoria — prima tutti gli alberi, poi tutte le impronte —
        metterebbe un albero in primo piano dietro a una zampata molto piu' lontana,
        e la profondita' si romperebbe proprio dove serve. Ordinati per quota, chi
        sta piu' in basso e' piu' vicino e passa davanti.

        Le LETTERE non entrano in questa passata: si disegnano dopo, sopra tutto,
        perche' fra la profondita' e una lettera leggibile vince la lettera.
        """
        pezzi: list[tuple[float, pygame.Surface, tuple[int, int], int]] = []
        for fx, fy, albero in self._bosco_visibile(superficie.get_size()):
            pezzi.append((fy, albero, self._punto(campo, (fx, fy)), 255))
        famiglia = self._posto_famiglia()
        pezzi.append((famiglia[1], self._pezzi["famiglia"],
                      self._punto(campo, famiglia), 255))
        pezzi.append((self.posto[1], self._lupo_corrente(),
                      self._punto(campo, self.posto), 255))
        durata = self._preset()["durata_orma_s"]
        for zampata in self.scia:
            # Le impronte gia' percorse restano ma piu' chiare: e' quello che fa la
            # neve che continua a cadere, e tiene la scia distinta dal bersaglio
            # senza doverla togliere. Alfa FISSA, non calante: quella e' il timer.
            pezzi.extend(self._pezzi_zampata(campo, zampata, config.LUPO_ALFA_SCIA))
        if self.zampata is not None:
            # Il tempo che resta E' l'opacita': le impronte si dissolvono nel bianco
            # della neve.
            alfa = max(0, min(255, int(255 * (1.0 - self.zampata.t / durata))))
            pezzi.extend(self._pezzi_zampata(campo, self.zampata, alfa))
        # Quota crescente = dal fondo verso lo spettatore. Fuori campo si salta:
        # il mondo e' senza fine, ma lo schermo no.
        for _, img, punto, alfa in sorted(pezzi, key=lambda p: p[0]):
            rect = img.get_rect(midbottom=punto)
            if rect.right < campo.left or rect.left > campo.right:
                continue
            if alfa != 255:
                img.set_alpha(alfa)
                superficie.blit(img, rect)
                img.set_alpha(255)
            else:
                superficie.blit(img, rect)
        self._disegna_lettera(superficie, campo)

    def _pezzi_zampata(self, campo: pygame.Rect, zampata: _Zampata, alfa: int) -> list[tuple]:
        return [
            (fy, self._piu_vicina(self._orme_scalate[nome], fy, config.LUPO_QUOTE_LUPO),
             self._punto(campo, (fx, fy)), alfa)
            for fx, fy, nome in zampata.impronte
        ]

    def _alfa_lettera(self) -> int:
        """Opacita' della lettera: cala con le impronte ma si FERMA.

        E' il punto in cui questo gioco si tiene dentro la redline del contrasto.
        Nero al 70% composto sul manto da' 7,4:1: sotto quella soglia la lettera
        diventa illeggibile proprio a chi ne ha piu' bisogno, e il tempo lo
        raccontano gia' le impronte, che scendono fino a zero.
        """
        if self.zampata is None:
            return 255
        avanzamento = min(1.0, self.zampata.t / self._preset()["durata_orma_s"])
        quota = 1.0 - (1.0 - config.LUPO_ALFA_MIN_LETTERA) * avanzamento
        return max(0, min(255, int(255 * quota)))

    def _disegna_lettera(self, superficie, campo: pygame.Rect) -> None:
        """La lettera della zampata attiva, sopra il gruppo e sopra tutto il resto."""
        if self.zampata is None or self._font_lettera is None:
            return
        P = tema.PALETTE_GIOCO
        cime = [self._punto(campo, (fx, fy))[1]
                - self._piu_vicina(self._orme_scalate[nome], fy,
                                   config.LUPO_QUOTE_LUPO).get_height()
                for fx, fy, nome in self.zampata.impronte]
        centro_x = sum(self._punto(campo, (fx, fy))[0]
                       for fx, fy, _ in self.zampata.impronte) // len(self.zampata.impronte)
        img = self._font_lettera.render(self.zampata.carattere, True, P["testo_accento"])
        img.set_alpha(self._alfa_lettera())
        superficie.blit(img, img.get_rect(
            midbottom=(centro_x, min(cime) - int(campo.height * config.LUPO_LETTERA_SOPRA))))

    def _cima_lupi(self, campo: pygame.Rect) -> int:
        """La y piu' alta occupata dal lupo o dalla famiglia, in pixel.

        Serve al cartello della festa, che non deve MAI finirgli sopra (richiesta di
        Riccardo). Si misura sui rettangoli veri delle due sagome invece di fidarsi
        di una frazione fissa: il lupo cambia taglia con la quota, e la quota
        dipende da dove ondeggia il sentiero.
        """
        lupo = self._lupo_corrente().get_rect(midbottom=self._punto(campo, self.posto))
        famiglia = self._pezzi["famiglia"].get_rect(
            midbottom=self._punto(campo, self._posto_famiglia()))
        return min(lupo.top, famiglia.top)

    def _disegna_festa(self, superficie, campo: pygame.Rect) -> None:
        """Cartello del traguardo: cosa e' successo, e come si riparte.

        La ripartenza e' della barra spaziatrice e non di un timer, quindi va
        scritta: senza, il gioco sembrerebbe piantato.
        """
        P = tema.PALETTE_GIOCO
        righe = [
            (f"FAMIGLIA RAGGIUNTA! ({self.branchi + 1})", self.app.font_corpo),
            ("Premi la BARRA SPAZIATRICE per cercare un altro branco", self.app.font_piccolo),
        ]
        immagini = [font.render(testo, True, P["testo_accento"]) for testo, font in righe]
        pad = max(8, int(campo.height * 0.030))
        interlinea = max(4, int(campo.height * 0.012))
        larga = max(img.get_width() for img in immagini) + pad * 3
        alta = sum(img.get_height() for img in immagini) + interlinea + pad * 2
        cartello = pygame.Rect(0, 0, larga, alta)
        cartello.centerx = campo.centerx
        # Sopra le teste, e mai oltre il bordo del campo: se non ci sta si appoggia
        # in cima, dove al massimo copre il bosco -- che non e' il bersaglio.
        cartello.bottom = self._cima_lupi(campo) - pad
        cartello.top = max(cartello.top, campo.top + self._bordo(campo) + pad // 2)
        raggio = max(8, pad)
        pygame.draw.rect(superficie, P["accento"], cartello, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        y = cartello.top + pad
        for img in immagini:
            superficie.blit(img, img.get_rect(midtop=(cartello.centerx, y)))
            y += img.get_height() + interlinea

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite e conto dei passi alla famiglia (mai il solo colore).

        VITE e ALLA FAMIGLIA stavano in due barre affiancate, su una riga tutta
        loro: ora sono un conto solo dentro la barra delle vite, come SILVIA fa
        con VITE e PAROLE, e la riga libera passa al campo di gioco.
        """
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
        orma = self._pezzi["orma_vita"]
        passo = int(orma.get_width() * 1.35)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.LUPO_VITE):
            centro = (x0 + i * passo + orma.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(orma, orma.get_rect(center=centro))
            else:
                # Vita gia' persa: sagoma vuota, distinta anche per FORMA (cerchio
                # cavo contro impronta piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(orma.get_width() * 0.42),
                                   width=max(3, orma.get_width() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta davvero fra le sagome delle
        vite e il bordo destro della barra, invece di essere fisso: a 4:3 la
        barra si blocca contro i pulsanti della velocita' ed e' piu' corta.
        Stessa guardia di `giochi/silvia.py::conto_vite`.

        Pubblica perche' la collauda un test: che il conto stia dentro la barra
        e' una cosa da verificare a tutte le proporzioni, non da guardare.
        """
        barra = self._barra_vite(size)
        orma = self._pezzi["orma_vita"]
        passo = int(orma.get_width() * 1.35)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.LUPO_VITE * passo + passo // 3)
        testo = (f"{self.vite} su {config.LUPO_VITE}   ALLA FAMIGLIA "
                 f"{self.orme}/{config.LUPO_ORME_PER_BRANCO}")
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
        # Quella IN CORSO, non quella salvata: dal secondo viaggio in poi salgono da
        # sole, e il pulsante acceso e' il modo in cui il bambino se ne accorge.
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
        festa = self._pezzi["famiglia"]
        superficie.blit(festa, festa.get_rect(midtop=(larghezza // 2, int(altezza * 0.11))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Orme seguite: {self.totale}",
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
    """Pose del lupo, famiglia, alberi e impronte, dai quattro fogli ricalcati.

    Le aree chiuse lasciate trasparenti dal ricalco vanno riempite con colori
    DIVERSI (gli occhi dei lupi, la neve posata sui rami degli alberi), quindi
    `chiudi_fori` si applica pezzo per pezzo e non da `foglio(con_fori=...)`, che
    avrebbe un colore solo per tutto il foglio.

    Le impronte non ne hanno bisogno: sono cinque sagome piene e staccate. Il foglio
    che Riccardo ha portato aveva pero' anche una TEXTURE puntinata di neve sparsa su
    tutto il ricalco — lo stesso difetto che aveva fatto rifiutare il foglio
    precedente. Le macchioline stavano tutte in un `<path>` solo, tolto dall'SVG una
    volta per sempre: costava 1,67 MB su 1,87 e sarebbero finite dentro ogni ritaglio,
    a puntinare di bianco la fascia scura del sentiero.
    """
    lupo = grafica.foglio(
        _FOGLIO_LUPO, _RUOLI_LUPO, palette, _RITAGLI_LUPO, _FOGLIO_LUPO_MISURA,
        chiave_palette="lupo",
    )
    famiglia = grafica.foglio(
        _FOGLIO_FAMIGLIA, _RUOLI_FAMIGLIA, palette, _RITAGLI_FAMIGLIA,
        _FOGLIO_FAMIGLIA_MISURA, chiave_palette="lupo-famiglia",
    )
    alberi = grafica.foglio(
        _FOGLIO_ALBERI, _RUOLI_ALBERI, palette, _RITAGLI_ALBERI, _FOGLIO_ALBERI_MISURA,
        chiave_palette="lupo-alberi",
    )
    orme = grafica.foglio(
        _FOGLIO_ORME, _RUOLI_ORME, palette, _RITAGLI_ORME, _FOGLIO_ORME_MISURA,
        chiave_palette="lupo-orme",
    )
    # I dizionari in cache non si mutano: si costruisce il proprio.
    pezzi: dict[str, pygame.Surface] = {}
    for nome in _POSE:
        pezzi[nome] = grafica.chiudi_fori(lupo[nome], palette["neve"])
    pezzi["famiglia"] = grafica.chiudi_fori(famiglia["famiglia"], palette["neve"])
    for nome in _ALBERI:
        pezzi[nome] = grafica.chiudi_fori(alberi[nome], palette["neve"])
    pezzi.update(orme)
    return pezzi
