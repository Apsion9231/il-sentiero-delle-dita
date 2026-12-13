"""Gioco "Marmotte in montagna" (Fase 3, tema montagna).

Una marmotta ALLA VOLTA esce da una delle `config.GIOCO_BUCHE` buche con una
lettera; il bambino la "schiaccia" digitando quella lettera. Ci sono
`config.GIOCO_VITE` vite, come negli altri nove giochi (E19 del piano di
ottobre, decisione D7 di Riccardo, 30 ottobre 2026: prima c'erano tre sentieri
da quindici lettere e non si perdeva mai niente). Una vita va via quando la
marmotta torna nella buca senza essere presa e -- `config.GIOCO_VITA_SU_ERRORE`
-- a ogni lettera sbagliata; la partita finisce quando le vite finiscono e
basta, come nell'orso.

Grafica: illustrazioni vettoriali da `assets/grafica/*.svg`, ricolorate sui ruoli
di `tema.PALETTE_GIOCO` da `ui/grafica.py`. La palette e' DEDICATA al gioco (piu'
colori, fissa, indipendente dalle palette adattive del resto dell'app: decisione
educatrice) e resta a tinte piene con contorno nero spesso. Il terreno e'
disegnato da codice, tutto il resto sono asset. Le montagne non ci sono piu' dal
30 ottobre 2026 (E20 del piano di ottobre: "meglio togliere le montagne per
creare piu' contrasto"); al loro posto un terzo abete, sopra la terza buca.

Modifiche chieste dall'educatrice dopo la prova sul campo:
  - 4 buche invece di 5, per poter ingrandire la lettera da digitare;
  - la lettera che esce viene anche LETTA a voce (clip `let_*`, nessun TTS);
  - suoni di giusto/sbagliato dedicati, distinti da quelli del programma originale;
  - partita piu' corta (3 sentieri invece di 5; i sentieri sono poi diventati
    vite il 30 ottobre 2026).

Il gioco NON accredita punti alla barra del Percorso: ha la sua barra VITE e
salva il miglior punteggio come record del profilo
(`core.profili.registra_record_gioco`). Il punteggio e' calibrato sulla velocita'.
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
# Coincide con `profili.GIOCO_STORICO`, che era il default di quando il gioco era
# uno solo: scritto qui come negli altri quattro, cosi' `giochi/elenco.py` puo'
# leggerlo da tutti allo stesso modo.
NOME_GIOCO = "marmotte"
# Titolo leggibile: pagina Record giochi (ui/scena_record.py), card della
# schermata di scelta e testo della sua clip vocale.
TITOLO_GIOCO = "Marmotte in montagna"
# Animale protagonista, per la card della schermata di scelta
# (ui/scena_scelta_gioco.py). E' un id di ui.avatar.AVATAR_DISEGNI: il disegno
# viene dal foglio degli avatar, gia' ricolorato per ruolo, quindi si comporta
# bene anche nella palette monocromatica.
AVATAR_GIOCO = "marmotta"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset -------------------------------------------------------------------
# I due SVG sono fogli con piu' soggetti affiancati: qui i rettangoli di ritaglio,
# espressi nello spazio del foglio rasterizzato a _FOGLIO.
_FOGLIO = (2816, 1536)
_RITAGLI_MARMOTTE = {
    "spunta": (79, 359, 622, 265),    # solo la testa che affiora
    "fuori": (764, 191, 632, 607),    # posa principale, mezzo busto
    "felice": (1397, 191, 754, 609),  # esulta (lettera presa)
    "delusa": (2189, 331, 546, 471),  # rientra senza essere stata presa
}
_RITAGLI_SCENA = {
    "abete": (962, 759, 427, 528),
    "buca": (1918, 861, 807, 382),
    "nuvola": (1726, 282, 572, 321),
    "sole": (2400, 262, 323, 323),
}
# I codici colore prodotti dal ricalco non hanno significato: qui diventano ruoli.
_RUOLI_MARMOTTE = {
    "#0d0a07": "tratto", "#5d5c59": "tratto",
    "#b1692c": "marmotta", "#a37147": "marmotta",
    "#e9b882": "marmotta_chiaro",
}
_RUOLI_SCENA = {
    "#0f0e09": "tratto", "#29622c": "monte_scuro", "#f8d23a": "accento",
    "#d69f65": "buca_bordo", "#b16b2f": "buca_bordo_scuro",
    "#9d5c27": "buca_bordo_scuro", "#5a381e": "foro",
}
# I monti del foglio (x 116-1596, y 205-635) non si ritagliano piu' dal 30
# ottobre 2026 (E20). Condividevano i marroni del bordo delle buche, e per questo
# si rasterizzava il foglio una seconda volta con quei marroni mandati sul verde:
# quella passata e' sparita con loro.
# Gli abeti, appoggiati alla linea del terreno, in frazioni della larghezza del
# campo. I due ai lati ci sono dalla nascita del gioco; il terzo e' quello che
# Riccardo ha chiesto "piu' o meno in corrispondenza della terza buca partendo da
# sinistra", quando le montagne sono uscite: il centro della terza buca e' a
# (2 + 0,5) / GIOCO_BUCHE = 0,625.
_ABETI = (0.05, 0.625, 0.95)
# Frazione della salita in cui si vede la posa "spunta" prima di "fuori".
_QUOTA_SPUNTA = 0.35


class _Marmotta:
    __slots__ = ("buca", "carattere", "t", "delusione")

    def __init__(self, buca: int, carattere: str):
        self.buca = buca
        self.carattere = carattere
        self.t = 0.0          # secondi da quando e' uscita
        self.delusione = 0.0  # secondi di faccia delusa dopo una lettera sbagliata


class _Reazione:
    """Marmotta che resta un attimo in scena dopo la presa o la scadenza."""
    __slots__ = ("buca", "posa", "t")

    def __init__(self, buca: int, posa: str):
        self.buca = buca
        self.posa = posa
        self.t = 0.0


class MarmotteMontagna(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.marmotta: _Marmotta | None = None
        self.reazione: _Reazione | None = None
        self.presi = 0                 # marmotte prese
        self.vite = config.GIOCO_VITE  # non si ricaricano mai
        self.punteggio = 0             # punti della partita (calibrati su velocita')
        self.tempo_spawn = 0.0         # cooldown prima della prossima marmotta
        self.fase = "pronti"           # "pronti" | "gioca" | "finito"
        self.record_battuto = False
        self._hover_vel: int | None = None  # pulsante velocita' sotto il mouse
        self._misura = None            # dimensione schermo per cui gli asset sono pronti
        self._pose: dict[str, pygame.Surface] = {}
        self._scena: dict[str, pygame.Surface] = {}
        self._font_lettera = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            # Letto per intero dalla voce: per un ipovedente il pannello scritto
            # e muto varrebbe come assente (stessa ragione della fase "pronti"
            # di Silvia).
            self.app.suoni.annuncia(config.GIOCO_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' (regolabile dall'educatrice, persistita) ------------------
    def _nome_velocita(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.GIOCO_VELOCITA else config.GIOCO_VELOCITA_DEFAULT

    def _preset(self) -> dict:
        return config.GIOCO_VELOCITA[self._nome_velocita()]

    def _punti_marmotta(self) -> int:
        return config.GIOCO_PUNTI_MARMOTTA.get(
            self._nome_velocita(),
            config.GIOCO_PUNTI_MARMOTTA[config.GIOCO_VELOCITA_DEFAULT],
        )

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.app.impostazioni.velocita_gioco:
            return
        self.salva_velocita(nome)

    # --- geometria (tutto in frazioni: si adatta alla risoluzione) -----------
    def _campo(self, size) -> pygame.Rect:
        """Riquadro (bordato) del campo di gioco."""
        return widget.riquadro(config.GIOCO_FRAZIONE_CAMPO, size)

    def _linea_terra(self, campo: pygame.Rect) -> int:
        return campo.top + int(campo.height * 0.58)

    def _buche(self, size):
        """Centri delle buche lungo la linea del terreno."""
        campo = self._campo(size)
        passo = 1.0 / config.GIOCO_BUCHE
        cy = self._linea_terra(campo) + int(campo.height * 0.20)
        return [
            (campo.left + int(campo.width * passo * (i + 0.5)), cy)
            for i in range(config.GIOCO_BUCHE)
        ]

    def _quota_appoggio(self, size) -> int:
        """Y a cui appoggia il fondo della marmotta (dentro il bordo della buca)."""
        _, cy = self._buche(size)[0]
        return cy + int(self._scena["buca"].get_height() * 0.14)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra VITE, x0, larg, gap).

        Barra (allora del sentiero) e pulsanti della velocita' stanno sulla STESSA riga dal
        28 agosto 2026 (richiesta dell'educatrice, la stessa gia' applicata al gioco
        dell'orso): prima ne occupavano due, e quella riga in meno e' quello che ha
        allungato il campo di gioco.
        """
        larghezza = size[0]
        banda = widget.riquadro(config.GIOCO_FRAZIONE_BARRA_VITE, size)
        # Larghezza dedotta dall'etichetta piu' lunga, cosi' il testo non esce
        # mai dal pulsante a nessuna risoluzione.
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
        """Ritaglia e scala le illustrazioni per questa risoluzione (una volta)."""
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        marmotte = grafica.foglio(
            "marmotte.svg", _RUOLI_MARMOTTE, P, _RITAGLI_MARMOTTE, _FOGLIO,
            chiave_palette="gioco", con_fori=tuple(_RITAGLI_MARMOTTE),
            colore_fori=P["neve"],
        )
        scena = grafica.foglio(
            "scenografia.svg", _RUOLI_SCENA, P, _RITAGLI_SCENA, _FOGLIO,
            chiave_palette="gioco", con_fori=("nuvola",), colore_fori=P["neve"],
        )
        campo = self._campo(size)
        larg_buca = int(campo.width / config.GIOCO_BUCHE * 0.80)
        self._scena = {
            "buca": grafica.scala_a_larghezza(scena["buca"], larg_buca),
            "abete": grafica.scala_ad_altezza(scena["abete"], int(campo.height * 0.30)),
            "nuvola": grafica.scala_a_larghezza(scena["nuvola"], int(campo.width * 0.14)),
            "sole": grafica.scala_a_larghezza(scena["sole"], int(campo.height * 0.17)),
            # La sagoma di una vita: la marmotta a mezzo busto, la stessa posa che
            # esce dalla buca, contenuta nell'80 % dell'altezza della barra (come
            # l'aquila e il salmone negli altri giochi).
            "vita": grafica.scala_per_contenere(
                marmotte["fuori"], int(size[1] * config.GIOCO_FRAZIONE_BARRA_VITE[3] * 0.80)),
        }
        # `convert_alpha` su tutto: buca, abete e sole non passano da `con_fori`, e
        # senza conversione restano nel formato del rasterizzatore SVG (rosso e blu
        # scambiati). Misurato: il fotogramma costava 6,8 ms invece di 2,3 a 1080p.
        self._scena = {nome: img.convert_alpha() for nome, img in self._scena.items()}
        # Tutte le pose scalate con lo STESSO fattore, altrimenti la marmotta
        # cambierebbe taglia passando da una posa all'altra.
        k = (larg_buca * 0.86) / marmotte["fuori"].get_width()
        self._pose = {
            nome: pygame.transform.smoothscale(
                img, (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k)))
            ).convert_alpha()
            for nome, img in marmotte.items()
        }
        self._font_lettera = tema.crea_font(
            tema.px_da_frazione(size[1], config.FRAZIONE_FONT_GIOCO_LETTERA))
        self._misura = size

    # --- eventi --------------------------------------------------------------
    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): il carattere da battere adesso."""
        return self.marmotta.carattere if self.marmotta is not None else None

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
        # Controllo velocita' (educatrice, mouse): hover = focus, clic = imposta.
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
            # lettera sbagliata. Nessuna lezione insegna lo spazio come
            # carattere (stessa nota in giochi/silvia.py).
            for ch in evento.text:
                if ch != " ":
                    self._colpisci(ch)

    def _colpisci(self, carattere: str) -> None:
        if self.fase == "pronti":
            # Non c'e' ancora nessuna marmotta in scena: un tasto premuto per
            # prepararsi non deve suonare come un errore.
            return
        # Confronto ESATTO, maiuscola compresa (richiesta di Riccardo, 29 agosto
        # 2026). Una lettera maiuscola e' un tasto che si preme col MAIUSC,
        # esattamente come "!" si fa con MAIUSC+1: se il bersaglio e' "!" e il
        # bambino preme "1" e' un errore, e per la stessa ragione se il bersaglio
        # e' "A" premere "a" e' un errore. Vale in tutti e cinque i giochi, e
        # coincide con l'esercizio Tasti (core/motore_caratteri.py), che il
        # confronto esatto lo faceva gia'.
        if self.marmotta is None or carattere != self.marmotta.carattere:
            self.app.suoni.riproduci("gioco_sbagliato")
            if self.marmotta is not None:
                # La marmotta fa la faccia delusa ma RESTA in gioco: c'e' ancora
                # tempo per digitare la lettera giusta. La vita pero' va via, come
                # negli altri giochi (E19). Un tasto premuto mentre nessuna
                # marmotta e' fuori non costa niente: non c'era niente da sbagliare.
                self.marmotta.delusione = config.GIOCO_DELUSIONE_S
                if config.GIOCO_VITA_SU_ERRORE:
                    self._perdi_vita()
            return
        # Presa: la marmotta esulta, si accreditano i punti, si prepara la prossima.
        self.reazione = _Reazione(self.marmotta.buca, "felice")
        self.marmotta = None
        self.tempo_spawn = 0.0
        self.presi += 1
        self.punteggio += self._punti_marmotta()
        self.app.suoni.riproduci("gioco_preso")

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.marmotta = None
        self.reazione = None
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
        if self.reazione is not None:
            self.reazione.t += dt
            if self.reazione.t >= config.GIOCO_REAZIONE_S:
                self.reazione = None
        preset = self._preset()
        if self.marmotta is not None:
            self.marmotta.t += dt
            if self.marmotta.delusione > 0.0:
                self.marmotta.delusione = max(0.0, self.marmotta.delusione - dt)
            if self.marmotta.t >= preset["tempo_visibile_s"]:
                # Scaduta: rientra da sola con un attimo di delusione, e costa una
                # vita (E19). Il suono d'errore c'e' perche' perdere una vita e' un
                # evento da sentire oltre che da vedere sulla barra.
                self.reazione = _Reazione(self.marmotta.buca, "delusa")
                self.marmotta = None
                self.tempo_spawn = 0.0
                self.app.suoni.riproduci("gioco_sbagliato")
                self._perdi_vita()
            return
        self.tempo_spawn += dt
        if self.tempo_spawn >= preset["intervallo_spawn_s"]:
            self.tempo_spawn = 0.0
            self._genera()

    def _genera(self) -> None:
        carattere = self.estrai_carattere()
        self.marmotta = _Marmotta(random.randrange(config.GIOCO_BUCHE), carattere)
        # La lettera viene anche letta a voce (richiesta educatrice): clip
        # pre-generata, nessuna sintesi vocale a runtime.
        slugs = slugs_lettera(carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        P = tema.PALETTE_GIOCO
        superficie.fill(P["sfondo"])
        if self.fase == "finito":
            self._disegna_finito(superficie)
            return
        self._prepara_asset(superficie.get_size())
        self._disegna_header(superficie)
        campo = self._campo(superficie.get_size())
        raggio = max(6, int(campo.height * 0.04))
        pygame.draw.rect(superficie, P["cielo"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        self._disegna_scenografia(superficie, campo)
        self._disegna_buche(superficie)
        superficie.set_clip(precedente)
        # Cornice sopra la scenografia, per tagliarla netta.
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=max(4, int(campo.height * 0.013)), border_radius=raggio)
        if self.marmotta is not None:
            self._disegna_cartello(superficie, self.marmotta)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.GIOCO_ISTRUZIONI_PRONTI)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        # Titolo a sinistra (spostato per non finire sotto il pulsante Indietro).
        widget.disegna_testo(
            superficie, "MARMOTTE IN MONTAGNA", self.app.font_corpo, P["testo"],
            (int(larghezza * 0.24), int(altezza * 0.022)),
        )
        # Il sottotitolo "Digita la lettera che vedi" non c'e' piu' (29 agosto
        # 2026): il suo testo e' confluito nel pannello della fase "pronti", e lo
        # spazio che ha liberato va al campo di gioco (GIOCO_FRAZIONE_CAMPO).
        # Badge PUNTI in alto a destra (giallo pieno, testo scuro).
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
        P = tema.PALETTE_GIOCO
        terra = self._linea_terra(campo)
        spessore = max(3, int(campo.height * 0.011))
        superficie.blit(self._scena["sole"],
                        self._scena["sole"].get_rect(center=(
                            campo.left + int(campo.width * 0.07),
                            campo.top + int(campo.height * 0.17))))
        superficie.blit(self._scena["nuvola"],
                        self._scena["nuvola"].get_rect(center=(
                            campo.left + int(campo.width * 0.86),
                            campo.top + int(campo.height * 0.17))))
        # Abeti appoggiati alla linea del terreno: due ai lati e uno sopra la
        # terza buca (vedi `_ABETI`). Le montagne che stavano qui sono uscite il
        # 30 ottobre 2026 (E20): dietro gli abeti ora c'e' solo il cielo.
        abete = self._scena["abete"]
        for ax_f in _ABETI:
            superficie.blit(abete, abete.get_rect(midbottom=(
                campo.left + int(campo.width * ax_f), terra + int(campo.height * 0.03))))
        # Terreno pieno sotto la linea d'orizzonte, con contorno.
        prato = pygame.Rect(campo.left, terra, campo.width, campo.bottom - terra)
        pygame.draw.rect(superficie, P["terra"], prato)
        pygame.draw.line(superficie, P["tratto"], (campo.left, terra), (campo.right, terra), spessore)

    def _disegna_buche(self, superficie) -> None:
        size = superficie.get_size()
        buca = self._scena["buca"]
        centri = self._buche(size)
        appoggio = self._quota_appoggio(size)
        for i, centro in enumerate(centri):
            superficie.blit(buca, buca.get_rect(center=centro))
            if self.marmotta is not None and self.marmotta.buca == i:
                self._disegna_emersione(superficie, self.marmotta, centro[0], appoggio)
            elif self.reazione is not None and self.reazione.buca == i:
                img = self._pose[self.reazione.posa]
                superficie.blit(img, img.get_rect(midbottom=(centro[0], appoggio)))

    def _disegna_emersione(self, superficie, marmotta, cx, appoggio) -> None:
        """Marmotta che sale dalla buca: prima la testa, poi il mezzo busto.

        Il ritaglio nasconde tutto quello che sta sotto la quota d'appoggio, cosi'
        la marmotta sembra uscire da sotto terra invece che comparire di colpo.
        """
        frazione = min(1.0, marmotta.t / config.GIOCO_SALITA_S)
        if frazione >= 1.0 and marmotta.delusione > 0.0:
            # Lettera sbagliata: faccia delusa, ferma alla quota d'appoggio.
            img = self._pose["delusa"]
            superficie.blit(img, img.get_rect(midbottom=(cx, appoggio)))
            return
        alta = self._pose["fuori"]
        bassa = self._pose["spunta"]
        if frazione < _QUOTA_SPUNTA:
            img = bassa
            avanzamento = frazione / _QUOTA_SPUNTA
        else:
            img = alta
            # Riparte da dove finiva la posa "spunta": nessuno scatto al cambio.
            inizio = bassa.get_height() / alta.get_height()
            g = (frazione - _QUOTA_SPUNTA) / (1.0 - _QUOTA_SPUNTA)
            avanzamento = inizio + (1.0 - inizio) * g
        precedente = superficie.get_clip()
        campo = self._campo(superficie.get_size())
        superficie.set_clip(pygame.Rect(campo.left, campo.top,
                                        campo.width, appoggio - campo.top))
        rect = img.get_rect(midbottom=(cx, appoggio + int((1.0 - avanzamento) * img.get_height())))
        superficie.blit(img, rect)
        superficie.set_clip(precedente)

    def _disegna_cartello(self, superficie, marmotta) -> None:
        """Cartello con la lettera, sopra la marmotta. Lettera molto grande."""
        P = tema.PALETTE_GIOCO
        size = superficie.get_size()
        larghezza, altezza = size
        cx = self._buche(size)[marmotta.buca][0]
        appoggio = self._quota_appoggio(size)
        card = pygame.Rect(0, 0, int(altezza * 0.19), int(altezza * 0.17))
        punta = int(altezza * 0.035)
        card.midbottom = (cx, appoggio - self._pose["fuori"].get_height() - punta)
        raggio = max(6, int(card.height * 0.18))
        spessore = max(3, int(altezza * 0.008))
        pygame.draw.rect(superficie, P["cartello"], card, border_radius=raggio)
        vertici = [(cx - punta // 2, card.bottom - 1), (cx, card.bottom + punta),
                   (cx + punta // 2, card.bottom - 1)]
        pygame.draw.polygon(superficie, P["cartello"], vertici)
        pygame.draw.polygon(superficie, P["bordo"], vertici, width=spessore)
        pygame.draw.rect(superficie, P["bordo"], card, width=spessore, border_radius=raggio)
        img = self._font_lettera.render(marmotta.carattere, True, P["testo_accento"])
        superficie.blit(img, img.get_rect(center=card.center))

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite: marmotte rimaste + testo (mai il solo colore)."""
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
        icona = self._scena["vita"]
        passo = int(icona.get_width() * 1.35)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.GIOCO_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                # Vita gia' persa: sagoma vuota, distinta anche per FORMA (cerchio
                # cavo contro marmotta piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_width() * 0.42),
                                   width=max(3, icona.get_width() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta davvero fra le sagome delle
        vite e il bordo destro della barra, come `giochi/lupo.py::conto_vite`:
        a 4:3 la barra si blocca contro i pulsanti della velocita' ed e' piu'
        corta, e Luciole e DejaVu Sans sono piu' larghi di Liberation.

        Pubblica perche' la collauda un test.
        """
        barra = self._barra_vite(size)
        icona = self._scena["vita"]
        passo = int(icona.get_width() * 1.35)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.GIOCO_VITE * passo + passo // 3)
        testo = f"{self.vite} su {config.GIOCO_VITE}"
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
        # La marmotta che esulta accompagna il riepilogo.
        self._prepara_asset(superficie.get_size())
        festa = self._pose["felice"]
        superficie.blit(festa, festa.get_rect(midtop=(larghezza // 2, int(altezza * 0.06))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Punteggio: {self.punteggio}",
                                      self.app.font_corpo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.60)))
        riga_record = "Nuovo record!" if self.record_battuto else f"Record: {record}"
        widget.disegna_testo_centrato(superficie, riga_record, self.app.font_corpo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.70)))
        widget.disegna_testo_centrato(superficie, "Premi un tasto per tornare",
                                      self.app.font_piccolo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.82)))
