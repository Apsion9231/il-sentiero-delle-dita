"""Settimo minigioco: "Il maglione del pastore" (1 settembre 2026).

Un pastore di montagna siede sullo sgabello con le forbici in mano e davanti a
lui c'e' una FILA DI DUE PECORE, una dietro l'altra. La lettera ce l'ha una sola,
la prima: digitarla la fa vedere tosata, sbagliarla la fa scappare. In tutti e due
i casi la prima esce di scena, la seconda avanza al suo posto e una terza entra in
coda -- in scena ce ne sono sempre due, ed e' uno stato fisso, non un numero che
varia. A venti pecore tosate il pastore ha la lana per il maglione, se lo mette, e
propone di ricominciare piu' in fretta.

Bersaglio FERMO, la famiglia di marmotte / aquila / pesca: la pecora sta immobile
per tutto il tempo in cui la lettera e' leggibile, e il cartellino si SPEGNE ogni
volta che la fila si muove (la prima che esce, la seconda che avanza, la terza che
entra). Nessun indicatore del tempo che resta: e' un timer invisibile e la lettera
non sfuma mai -- e' il punto su cui Riccardo ha corretto l'aquila il 30 agosto.

Le quattro decisioni che Riccardo ha preso descrivendolo:
  * cinque vite come gli altri cinque giochi che ne hanno;
  * la pecora ha una pazienza: se non arriva niente, scappa da sola e costa una
    vita, e sono i tre preset dell'educatrice a dire quanta;
  * la sfida dopo il maglione CONTINUA la partita -- punteggio che sale da dov'era,
    vite che non si ricaricano, tempi che si accorciano dentro la partita senza
    toccare il preset dell'educatrice;
  * il punteggio va nei record gia' al traguardo, non solo a vite finite: Esc lo
    intercetta `main.py` PRIMA delle scene, quindi uscire dalla schermata della
    sfida non deve buttare via quello che il bambino ha fatto.

Grafica: tre ricalchi del 1 settembre 2026. `pascolo.svg` e' la scena intera
(cielo, creste, monti, prato e la baita a destra) e non ha soggetti da ritagliare;
`pastore.svg` porta le due versioni del pastore, in canottiera e col maglione;
`pecore.svg` la pecora intera e quella tosata. Il pastore sta a SINISTRA perche'
nel ricalco la baita occupa la fascia destra fra x 0,61 e x 0,95: la fila di pecore
gli passa davanti nel prato libero.
"""
from __future__ import annotations

import pygame

import config
from audio.suoni import slugs_lettera
from core import profili
from giochi.gioco_base import (GiocoBase, disegna_pannello_istruzioni,
                               disegna_pronti, font_righe)
from ui import grafica, tema, widget

# Nome sotto cui il record di questo gioco sta nel profilo (vedi core/profili.py).
NOME_GIOCO = "pastore"
# Titolo leggibile: pagina Record giochi, card della schermata di scelta e testo
# della sua clip vocale. Nomina il PREMIO e non l'azione: "tosatura" e' una parola
# che un bambino di sei anni probabilmente non conosce, il maglione si vede.
TITOLO_GIOCO = "Il maglione del pastore"
# Animale protagonista. Qui non viene MAI disegnato, perche' la card mostra
# l'illustrazione dedicata qui sotto: il protagonista e' un uomo, e fra gli otto
# avatar non ce n'e' uno che gli somigli. Lo stambecco e' l'unico animale ancora
# libero ed e' il piu' vicino a una pecora. Il campo resta obbligatorio
# (`tests/test_elenco.py` vuole un id vero di `ui.avatar.AVATAR_DISEGNI`).
AVATAR_GIOCO = "stambecco"
# Illustrazione dedicata della card: la pecora INTERA, non tosata -- e' quella che
# il bambino vede all'inizio di ogni giro, ed e' cio' che il gioco chiede di
# tosare (scelta di Riccardo). Vedi `ui/scena_scelta_gioco.py::_CARD_DEDICATE`.
CARD_GIOCO = "pecora"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset: la scena ------------------------------------------------------------
# Un foglio unico a scena intera, come `fiume.svg` della pesca e i due di Silvia:
# cielo, creste, monti, prato e la baita. Nessun soggetto da ritagliare, quindi il
# ritaglio e' tutto il foglio.
_FOGLIO_SCENA = "pascolo.svg"
_FOGLIO_SCENA_MISURA = (2752, 1536)
_RITAGLI_SCENA = {"scena": (0, 0, 2752, 1536)}
# Tredici tinte. La scelta che conta e' quella dei QUATTRO VERDI, che nel ricalco
# stanno stretti (coppie a 10, 15, 19 e 28) e sono quindi il caso in cui scegliere
# un ruolo per volta guardando il nome accende tutte le schegge. Non se ne sceglie
# nessuno: il verde dominante (`#55ab67`, il prato, un quarto dell'inchiostro) va
# su `terra` e gli altri sono TRASLATI dello stesso vettore, che conserva ogni
# distanza. Cresta e cespugli seguono la stessa traslazione perche' confinano coi
# verdi (32 e 39). Il cielo invece prende il `cielo` degli altri sei giochi: nel
# ricalco dista 68 da tutto, non e' vincolato da nessuno, e cosi' il settimo resta
# in famiglia. I valori stanno in `ui/tema.py`, con il conto per esteso.
_RUOLI_SCENA = {
    "#030804": "tratto",
    "#297996": "cielo",
    "#29565b": "pastore_cresta",
    "#55ab67": "terra",
    "#429762": "pastore_collina",
    "#3b886b": "pastore_monte",
    "#3c905e": "pastore_monte_erba",
    "#516934": "pastore_cespuglio",
    "#4e5d52": "pastore_cespuglio_scuro",
    "#989998": "pastore_pietra",
    # Il sole in cielo e la finestra illuminata della baita: nel ricalco sono la
    # stessa tinta, e devono restarlo -- sono tutti e due "il giallo caldo" della
    # scena. `accento` nomina gia' il sole fra i suoi mestieri.
    "#e9c247": "accento",
    "#593519": "pastore_legno_scuro",
    "#885a34": "pastore_baita",
}

# --- Asset: il pastore ----------------------------------------------------------
# Due versioni dello stesso uomo nello stesso foglio, quindi con le stesse
# proporzioni e la stessa linea di base: in canottiera e sciarpa (com'e' all'inizio)
# e col maglione di lana addosso (dopo le venti pecore).
#
# Quale ritaglio sia quale NON e' stato deciso a occhio: e' stato contato
# l'inchiostro. Il ritaglio di sinistra ha il 3,2 % di bruno (solo lo sgabello),
# quello di destra il 27 % (lo sgabello PIU' il maglione). Invertirli capovolgerebbe
# tutta la narrazione del gioco senza far cadere niente.
_FOGLIO_PASTORE = "pastore.svg"
_FOGLIO_PASTORE_MISURA = (2816, 1536)
_RITAGLI_PASTORE = {
    "canottiera": (244, 78, 1080, 1380),
    "maglione": (1596, 78, 1087, 1379),
}
# Barba, capelli e canottiera non hanno un ruolo: nel ricalco sono aree chiuse
# TRASPARENTI (il "Rimuovi sfondo" di Inkscape ha tolto il bianco ovunque) e le
# riempie `chiudi_fori` col bianco di `neve`. Sono bianche tutte e tre per davvero,
# quindi basta un colore solo per tutto il foglio.
_RUOLI_PASTORE = {
    "#080403": "tratto",
    "#e0a46f": "pastore_pelle",
    "#443a2f": "pastore_pantaloni",
    "#ab3124": "pastore_sciarpa",
    "#9a9ea1": "pastore_forbici",
    "#83542a": "pastore_maglione",
    "#754f2c": "pastore_sgabello",
}

# --- Asset: le pecore -----------------------------------------------------------
# Stessa pecora in due condizioni, di nuovo verificate contando l'inchiostro: il
# ritaglio di sinistra e' 53,8 % lana e 0 % pelle (intera), quello di destra 39,9 %
# pelle (tosata).
_FOGLIO_PECORE = "pecore.svg"
_FOGLIO_PECORE_MISURA = (2816, 1536)
_RITAGLI_PECORE = {
    "intera": (104, 118, 1275, 1305),
    "tosata": (1484, 166, 1230, 1257),
}
# `#e5b19d` NON ha un ruolo suo: dista 5,9 dalla pelle tosata, cioe' nel disegno
# le due tinte non si distinguono, e va fusa sull'ancora. Tenerle separate avrebbe
# significato poterle mandare lontane e accendere le 437 schegge dell'una dentro
# l'altra.
_RUOLI_PECORE = {
    "#0e0c0b": "tratto",
    "#f2eee3": "pastore_lana",
    "#d2c9b6": "pastore_lana_ombra",
    "#e6b4a2": "pastore_tosata",
    "#e5b19d": "pastore_tosata",
    "#cf8f7a": "pastore_tosata_ombra",
}


class TosaturaPastore(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        # La FILA. Due voci fisse: la pecora al posto 0 (davanti al pastore, quella
        # con la lettera) e quella al posto 1, che aspetta il suo turno. Ogni voce
        # e' un dizionario con lo stato di quella pecora; `None` non capita mai
        # durante il gioco, la fila si tiene sempre piena di due.
        self.fila: list[dict] = []
        self.carattere: str | None = None
        self.eta = 0.0                  # secondi da quando la lettera e' leggibile
        # Fase della FILA, indipendente da quella della partita:
        #   "ferma"  la prima e' al suo posto: la lettera si legge
        #   "esce"   la prima se ne va (tosata o in fuga) e le altre scorrono
        self.fase_fila = "ferma"
        self.t_fila = 0.0
        self.attesa = 0.0               # pausa fra un giro e l'altro
        self.tosate = 0                 # pecore tosate in questa tornata (0..20)
        self.tosate_totali = 0
        self.maglioni = 0               # quante volte si e' arrivati al traguardo
        self.punteggio = 0
        self.vite = config.PASTORE_VITE
        # La velocita' in corso: parte da quella dell'educatrice e sale a ogni
        # sfida, dentro la partita. Non si riscrive nelle impostazioni.
        self.velocita = self._velocita_impostata()
        # "intro" | "pronti" | "gioca" | "maglione" | "sfida" | "finito"
        self.fase = "intro"
        self.t_fase = 0.0               # tempo passato nella fase parlata corrente
        self.record_battuto = False
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        self._font_lettera: pygame.font.Font | None = None

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "intro":
            self._parla(config.PASTORE_SLUG_INTRO)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' ----------------------------------------------------------------
    # La velocita' IN CORSO vive in `self.velocita` e non si legge dalle
    # impostazioni: dalla seconda tornata sale da sola, e il pulsante acceso e' il
    # modo in cui il bambino se ne accorge. E' il modello di lupo e Silvia, gli
    # altri due giochi che invitano a ripartire piu' veloci. Il primo assetto di
    # questo gioco leggeva invece la velocita' dall'educatrice e accorciava i tempi
    # di un fattore: **cambiava del 15 % e non lo diceva a nessuno** -- pulsante
    # fermo su "Medio", punti per pecora fermi a 2 -- e Riccardo l'ha giustamente
    # letto come "la velocita' non aumenta".
    def _nome_velocita(self) -> str:
        return self.velocita

    def _velocita_impostata(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.PASTORE_VELOCITA else config.PASTORE_VELOCITA_DEFAULT

    def _prossima_velocita(self) -> str | None:
        """La velocita' dopo questa, o None se e' gia' l'ultima (li' si smette)."""
        i = _VELOCITA_ORDINE.index(self.velocita)
        return _VELOCITA_ORDINE[i + 1] if i + 1 < len(_VELOCITA_ORDINE) else None

    def _preset(self) -> dict:
        return config.PASTORE_VELOCITA[self._nome_velocita()]

    def _punti_pecora(self) -> int:
        return config.PASTORE_PUNTI_PECORA.get(
            self._nome_velocita(),
            config.PASTORE_PUNTI_PECORA[config.PASTORE_VELOCITA_DEFAULT],
        )

    def _imposta_velocita(self, nome: str) -> None:
        """Cambio chiesto dall'educatrice coi tre pulsanti: questo si', si salva."""
        if nome == self.velocita and nome == self.app.impostazioni.velocita_gioco:
            return
        self.velocita = nome
        self.salva_velocita(nome)

    # --- geometria ----------------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.PASTORE_FRAZIONE_CAMPO, size)

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _corpo_lettera(self, size) -> int:
        return tema.px_da_frazione(size[1], config.FRAZIONE_FONT_PASTORE_LETTERA)

    def scena_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Rettangolo del pascolo, scalato alla LARGHEZZA del campo e ancorato in
        basso.

        Puramente geometrico, non dipende dagli asset gia' caricati. Il foglio ha
        aspetto 1,79 contro i ~2,29 del campo, quindi scalato alla larghezza
        risulta piu' alto: la parte che sborda in cima e' cielo vuoto e il ritaglio
        del campo la taglia via. Ancorare in BASSO e' quello che tiene il prato --
        dove stanno il pastore e le pecore -- sempre dentro il campo.
        """
        largo, alto = _FOGLIO_SCENA_MISURA
        altezza_scalata = int(campo.width * alto / largo)
        return pygame.Rect(campo.left, campo.bottom - altezza_scalata,
                           campo.width, altezza_scalata)

    def _punto_scena(self, scena: pygame.Rect, fx: float, fy: float) -> tuple[int, int]:
        return (scena.left + int(fx * scena.width), scena.top + int(fy * scena.height))

    def pastore_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Dove va posato il pastore. Le due versioni hanno la stessa larghezza e
        la stessa linea di base: passare dalla canottiera al maglione non lo deve
        far saltare di un pixel."""
        scena = self.scena_rect(campo)
        img = self._pezzi[self._posa_pastore()]
        rect = img.get_rect()
        rect.centerx = scena.left + int(config.PASTORE_X * scena.width)
        rect.bottom = scena.top + int(config.PASTORE_BASE_Y * scena.height)
        return rect

    def _posa_pastore(self) -> str:
        """Col maglione da quando se l'e' guadagnato, e per sempre dopo -- anche
        nella schermata finale. Se non e' mai arrivato a venti resta in canottiera:
        mostrarlo col maglione sarebbe raccontare una cosa che non e' successa."""
        return "maglione" if self.maglioni > 0 else "canottiera"

    def posto_x(self, scena: pygame.Rect, posto: int) -> int:
        """L'ascissa di un posto della fila, in pixel. I due posti sono FISSI: a
        muoversi sono le pecore fra un posto e l'altro, mai i posti."""
        if posto < 0:
            frazione = config.PASTORE_USCITA_X
        elif posto >= len(config.PASTORE_PECORE_X):
            frazione = config.PASTORE_INGRESSO_X
        else:
            frazione = config.PASTORE_PECORE_X[posto]
        return scena.left + int(frazione * scena.width)

    def pecora_rect(self, campo: pygame.Rect, voce: dict) -> pygame.Rect:
        """Dove sta adesso una pecora della fila.

        Durante lo scorrimento interpola fra il posto da cui viene e quello a cui
        va; a fila ferma i due coincidono e non c'e' nessun movimento.
        """
        scena = self.scena_rect(campo)
        img = self._pezzi["tosata" if voce["tosata"] else "intera"]
        rect = img.get_rect()
        da, a = self.posto_x(scena, voce["da"]), self.posto_x(scena, voce["a"])
        rect.centerx = int(da + (a - da) * self._avanzamento())
        rect.bottom = scena.top + int(config.PASTORE_PECORA_BASE_Y * scena.height)
        return rect

    def _avanzamento(self) -> float:
        """Da 0 (le pecore sono ancora al posto di partenza) a 1 (sono arrivate)."""
        if self.fase_fila == "ferma":
            return 1.0
        durata = config.PASTORE_AVANZA_S
        return 1.0 if durata <= 0 else min(1.0, self.t_fila / durata)

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap).

        Barra delle vite e pulsanti della velocita' stanno sulla STESSA riga, come
        negli altri sei giochi."""
        larghezza, altezza = size
        banda = widget.riquadro(config.PASTORE_FRAZIONE_BARRA_VITE, size)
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

    # --- asset ----------------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        # Niente `con_fori` qui: la scena e' a PIENO FOGLIO e non ha uno sfondo da
        # tenere trasparente, quindi si posa su un fondo bianco pieno e ogni
        # trasparenza torna il bianco che era. `chiudi_fori` da sola non bastava:
        # delle due nuvole del ricalco ne riempiva una -- l'altra sfiora il margine
        # sinistro del foglio, e le zone che toccano il bordo restano fuori
        # apposta. Risultato: una nuvola bianca e una blu.
        scena_pezzi = grafica.foglio(
            _FOGLIO_SCENA, _RUOLI_SCENA, P, _RITAGLI_SCENA, _FOGLIO_SCENA_MISURA,
            chiave_palette="pastore-scena",
        )
        uomo = grafica.foglio(
            _FOGLIO_PASTORE, _RUOLI_PASTORE, P, _RITAGLI_PASTORE,
            _FOGLIO_PASTORE_MISURA, chiave_palette="pastore-uomo",
            con_fori=tuple(_RITAGLI_PASTORE), colore_fori=P["neve"],
        )
        pecore = grafica.foglio(
            _FOGLIO_PECORE, _RUOLI_PECORE, P, _RITAGLI_PECORE, _FOGLIO_PECORE_MISURA,
            chiave_palette="pastore-pecore", con_fori=tuple(_RITAGLI_PECORE),
            colore_fori=P["neve"],
        )
        campo = self._campo(size)
        scena = self.scena_rect(campo)
        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        alto_uomo = max(4, int(scena.height * config.PASTORE_FRAZIONE_ALTEZZA))
        # Il pastore si scala sull'ALTEZZA e non sulla larghezza: il suo ritaglio e'
        # piu' alto che largo, e quanto e' grande in scena si giudica da quanto e'
        # alto rispetto al prato.
        pezzi = {
            posa: grafica.scala_ad_altezza(uomo[posa], alto_uomo).convert_alpha()
            for posa in _RITAGLI_PASTORE
        }
        pezzi["scena"] = grafica.su_fondo(
            grafica.scala_a_larghezza(scena_pezzi["scena"], scena.width),
            P["neve"]).convert_alpha()
        # Le pecore si SPECCHIANO: nel ricalco guardano a destra, e il pastore sta
        # a sinistra -- gli mostravano la coda. Girate, guardano lui e anche il
        # verso in cui la fila cammina.
        largo_pecora = max(4, int(scena.width * config.PASTORE_FRAZIONE_PECORA))
        for nome in _RITAGLI_PECORE:
            pezzi[nome] = pygame.transform.flip(
                grafica.scala_a_larghezza(pecore[nome], largo_pecora),
                True, False).convert_alpha()
        pezzi["vita"] = pygame.transform.flip(
            grafica.scala_per_contenere(
                pecore["intera"],
                int(size[1] * config.PASTORE_FRAZIONE_BARRA_VITE[3] * 0.80)),
            True, False).convert_alpha()
        # Il pastore della schermata finale si scala sull'altezza, come il salmone
        # del sesto gioco e per la stessa ragione (ritaglio piu' alto che largo).
        pezzi["finale_canottiera"] = grafica.scala_ad_altezza(
            uomo["canottiera"], max(4, int(size[1] * config.PASTORE_ALTEZZA_FINALE))
        ).convert_alpha()
        pezzi["finale_maglione"] = grafica.scala_ad_altezza(
            uomo["maglione"], max(4, int(size[1] * config.PASTORE_ALTEZZA_FINALE))
        ).convert_alpha()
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
        if self.fase == "intro":
            # La barra salta avanti: chi ha gia' sentito la battuta non deve
            # riascoltarla per intero a ogni partita.
            if barra:
                self._vai_a_pronti()
            return
        if self.fase == "pronti":
            if barra:
                self._comincia()
            return
        if self.fase == "maglione":
            if barra:
                self._vai_a_sfida()
            return
        if self.fase == "sfida":
            # Qui la BARRA riparte e Esc esce: Esc pero' lo intercetta `main.py`
            # prima di arrivare qui, e va bene -- il record e' gia' stato salvato
            # entrando in "maglione".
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
        if self.fase != "gioca" or self.fase_fila != "ferma" or self.carattere is None:
            # Mentre la fila scorre non c'e' nessuna lettera leggibile, e un tasto
            # premuto li' non toglie ne' assegna nulla.
            return
        # Confronto ESATTO, maiuscola compresa (decisione di Riccardo, 29 agosto
        # 2026, valida per tutti i giochi). Una lettera maiuscola e' un tasto che si
        # preme col MAIUSC: se il bersaglio e' "A", premere "a" e' un errore, e
        # viceversa.
        if carattere != self.carattere:
            self._sbaglia()
            return
        self._tosa()

    # --- il ciclo della fila ------------------------------------------------------------
    def _nuova_pecora(self, posto: int) -> dict:
        """Una pecora al suo posto, ferma: `da` e `a` coincidono."""
        return {"da": posto, "a": posto, "tosata": False}

    def _riempi_fila(self) -> None:
        """Le due pecore di partenza, gia' ai loro posti, e la lettera sulla prima."""
        self.fila = [self._nuova_pecora(0), self._nuova_pecora(1)]
        self.fase_fila = "ferma"
        self.t_fila = 0.0
        self.attesa = 0.0
        self._accendi_lettera()

    def _accendi_lettera(self) -> None:
        """Assegna la lettera alla PRIMA della fila e la legge a voce.

        Si chiama solo a fila ferma: e' la regola del bersaglio fermo, la lettera
        non compare mai su una pecora che si sta ancora spostando.
        """
        self.carattere = self.estrai_carattere()
        self.eta = 0.0
        # La lettera viene anche letta a voce (richiesta educatrice): clip
        # pre-generata, nessuna sintesi vocale a runtime.
        slugs = slugs_lettera(self.carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    def _fai_scorrere(self) -> None:
        """La prima esce, la seconda avanza al suo posto, una terza entra in coda.

        La lettera si spegne QUI e si riaccende solo quando lo scorrimento e'
        finito: e' il momento in cui qualcosa si muove, e su qualcosa che si muove
        non si legge.
        """
        self.carattere = None
        self.eta = 0.0
        for voce in self.fila:
            voce["da"] = voce["a"]
            voce["a"] = voce["da"] - 1
        # La nuova entra da fuori campo e si ferma all'ultimo posto libero.
        entrante = self._nuova_pecora(len(config.PASTORE_PECORE_X))
        entrante["a"] = len(config.PASTORE_PECORE_X) - 1
        self.fila.append(entrante)
        self.fase_fila = "esce"
        self.t_fila = 0.0
        if config.RIDUCI_MOVIMENTO:
            self._fine_scorrimento()

    def _fine_scorrimento(self) -> None:
        """Scorrimento finito: si butta via la pecora uscita e la fila torna a due."""
        self.fila = [v for v in self.fila if v["a"] >= 0]
        for voce in self.fila:
            voce["da"] = voce["a"]
        self.fase_fila = "ferma"
        self.t_fila = 0.0
        self.attesa = 0.0
        if self.fase == "gioca":
            self._accendi_lettera()

    def _sbaglia(self) -> None:
        """Lettera sbagliata: la pecora scappa e ne arriva un'altra.

        Qui il bersaglio NON resta, al contrario di lupo, aquila e pesca: e' la
        regola che Riccardo ha descritto ("altrimenti scappa e viene avanti la
        seconda"), la stessa della marmotta che rientra nella buca.
        """
        self.app.suoni.riproduci("gioco_sbagliato")
        self._fai_scorrere()
        if config.PASTORE_VITA_SU_ERRORE:
            self._perdi_vita()

    def _scaduto(self) -> None:
        """La pazienza della pecora e' finita: scappa da sola e costa una vita."""
        self.app.suoni.riproduci("gioco_sbagliato")
        self._fai_scorrere()
        self._perdi_vita()

    def _tosa(self) -> None:
        """Lettera giusta: la pecora si vede tosata SUL POSTO, senza spostarsi.

        Resta ferma `PASTORE_REAZIONE_S` perche' il bambino veda cosa ha ottenuto
        -- e' il premio del gioco -- e solo dopo la fila scorre.
        """
        self.fila[0]["tosata"] = True
        self.tosate += 1
        self.tosate_totali += 1
        self.punteggio += self._punti_pecora()
        self.app.suoni.riproduci("gioco_preso")
        self.carattere = None
        self.eta = 0.0
        self.attesa = config.PASTORE_REAZIONE_S

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    # --- i passaggi di fase --------------------------------------------------------------
    def _parla(self, *slugs: str) -> None:
        """Fa dire una battuta al pastore e azzera il tempo della fase parlata."""
        self.t_fase = 0.0
        self.app.suoni.annuncia(*slugs)

    def _attesa_voce(self, *slugs: str) -> float:
        """Quanto dura la battuta, piu' un margine. Se le clip non ci sono ancora
        (`durata_voce` torna 0) resta il solo margine, e la fase passa comunque:
        una schermata che non avanza sarebbe molto peggio di una che avanza in
        fretta."""
        return self.app.suoni.durata_voce(*slugs) + config.PASTORE_ATTESA_VOCE_S

    def _vai_a_pronti(self) -> None:
        self.fase = "pronti"
        self._parla(config.PASTORE_SLUG_PRONTI)

    def _comincia(self) -> None:
        self.fase = "gioca"
        self._riempi_fila()

    def _traguardo(self) -> None:
        """Venti pecore: il pastore ha la lana e si mette il maglione.

        Il record si registra QUI, non solo a vite finite: Esc lo intercetta
        `main.py` prima delle scene, quindi se aspettassimo `_finisci()` uscire
        dalla schermata della sfida butterebbe via il punteggio -- ed e'
        esattamente quello che Riccardo ha chiesto di non fare.
        """
        self.maglioni += 1
        self.punteggio += config.PASTORE_BONUS_MAGLIONE
        self.fase = "maglione"
        self.carattere = None
        self.eta = 0.0
        self.fila = []
        self.fase_fila = "ferma"
        self._salva_record()
        self._parla(config.PASTORE_SLUG_MAGLIONE)

    def _vai_a_sfida(self) -> None:
        self.fase = "sfida"
        self._parla(config.PASTORE_SLUG_SFIDA)

    def _riparti(self) -> None:
        """Nuova tornata, un gradino piu' veloce: il conto delle pecore riparte,
        punteggio e vite no.

        La salita e' un GRADINO DELLA SCALA (lento -> medio -> veloce), non una
        limatura percentuale: cosi' si sente -- da medio a veloce la pecora aspetta
        4,2 s invece di 2,8 -- e soprattutto **si vede**, perche' il pulsante acceso
        si sposta e la voce dice la velocita' nuova. E' il modello di lupo e Silvia.

        Arrivati alla velocita' piu' alta **la scala finisce ma le tornate no**: si
        continua a quella velocita' finche' ci sono vite. E' la correzione che
        Riccardo aveva gia' chiesto sul lupo e che vale identica su Silvia.

        La salita NON si persiste: sta in `self.velocita`, dentro la partita. Il
        pulsante dell'educatrice scrive in `impostazioni.velocita_gioco`, questa no.
        """
        prossima = self._prossima_velocita()
        if prossima is not None:
            self.velocita = prossima
            self.app.suoni.annuncia(prossima, fallback="cambio_schermata")
        self.tosate = 0
        self.fase = "gioca"
        self._riempi_fila()

    def _salva_record(self) -> None:
        """Il punteggio nel profilo. Idempotente: `registra_record_gioco` aggiorna
        solo se il punteggio e' maggiore, quindi chiamarla a ogni traguardo E a
        fine partita e' sicuro."""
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
        self.fila = []
        self._salva_record()
        self.annuncia_fine()

    # --- aggiornamento ----------------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase == "finito":
            return
        if self.fase in ("intro", "maglione"):
            # Le due battute del pastore passano da sole quando la voce ha finito.
            # La scena sotto resta FERMA: non c'e' niente da aggiornare.
            self.t_fase += dt
            if self.fase == "intro":
                if self.t_fase >= self._attesa_voce(config.PASTORE_SLUG_INTRO):
                    self._vai_a_pronti()
            elif self.t_fase >= self._attesa_voce(config.PASTORE_SLUG_MAGLIONE):
                self._vai_a_sfida()
            return
        if self.fase != "gioca":
            # "pronti" e "sfida": la schermata resta ferma finche' non si preme la
            # barra spaziatrice.
            return
        if self.fase_fila == "esce":
            self.t_fila += dt
            if self.t_fila >= config.PASTORE_AVANZA_S:
                self._fine_scorrimento()
            return
        if self.attesa > 0:
            # La pecora tosata si sta facendo guardare.
            self.attesa -= dt
            if self.attesa <= 0:
                if self.tosate >= config.PASTORE_PECORE_PER_MAGLIONE:
                    self._traguardo()
                else:
                    self._fai_scorrere()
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
        self._disegna_header(superficie)
        campo = self._campo(superficie.get_size())
        raggio = max(6, int(campo.height * 0.04))
        # Il fondo del campo e' il cielo: la scena lo copre tutto, ma negli angoli
        # arrotondati resterebbe scoperto un filo di `sfondo`.
        pygame.draw.rect(superficie, P["cielo"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        self._disegna_scena(superficie, campo)
        self._disegna_pastore(superficie, campo)
        self._disegna_pecore(superficie, campo)
        self._disegna_cartello(superficie, campo)
        if self.fase in ("intro", "maglione"):
            # In "sfida" il fumetto NON resta: la sua battuta e' gia' stata detta
            # e letta, e due pannelli crema insieme sono un elemento di troppo.
            self._disegna_fumetto(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.PASTORE_ISTRUZIONI_PRONTI)
        elif self.fase == "sfida":
            self._disegna_sfida(superficie, campo)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        widget.disegna_testo(
            superficie, "IL MAGLIONE DEL PASTORE", self.app.font_corpo, P["testo"],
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

    def _disegna_pastore(self, superficie, campo: pygame.Rect) -> None:
        img = self._pezzi[self._posa_pastore()]
        superficie.blit(img, self.pastore_rect(campo).topleft)

    def _disegna_pecore(self, superficie, campo: pygame.Rect) -> None:
        """La fila, dalla piu' lontana alla piu' vicina.

        Ordine di disegno al contrario dei posti: la pecora al posto 0 e' la piu'
        avanti nella scena e deve stare SOPRA le altre quando si sovrappongono.
        """
        for voce in reversed(self.fila):
            img = self._pezzi["tosata" if voce["tosata"] else "intera"]
            superficie.blit(img, self.pecora_rect(campo, voce).topleft)

    def prima_pecora(self) -> dict | None:
        """La pecora che porta la lettera: la prima della fila, e solo lei."""
        return self.fila[0] if self.fila else None

    def _rettangolo_cartello(self, campo: pygame.Rect
                             ) -> tuple[pygame.Rect, pygame.Surface, int]:
        P = tema.PALETTE_GIOCO
        img = self._font_lettera.render(self.carattere, True, P["testo_accento"])
        pad = max(6, int(img.get_height() * config.PASTORE_CARTELLO_MARGINE))
        cartello = img.get_rect().inflate(pad * 2, pad)
        pecora = self.pecora_rect(campo, self.fila[0])
        cartello.centerx = pecora.centerx
        punta = max(4, int(campo.height * config.PASTORE_CARTELLO_PUNTA))
        cartello.bottom = pecora.top - int(campo.height * config.PASTORE_CARTELLO_SOPRA)
        bordo = self._bordo(campo)
        cartello.top = max(cartello.top, campo.top + bordo + punta)
        cartello.left = max(campo.left + bordo, min(cartello.left, campo.right - bordo
                                                    - cartello.width))
        return cartello, img, punta

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        """Cartellino con la lettera, sopra la PRIMA pecora della fila.

        Si accende solo a fila ferma e si spegne appena qualcosa si muove: non lo
        si vede mai spostarsi.
        """
        if (self.carattere is None or self.fase_fila != "ferma"
                or not self.fila or self._font_lettera is None):
            return
        P = tema.PALETTE_GIOCO
        cartello, img, punta = self._rettangolo_cartello(campo)
        pecora = self.pecora_rect(campo, self.fila[0])
        pad = max(6, int(img.get_height() * config.PASTORE_CARTELLO_MARGINE))
        raggio = max(6, pad)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        giu = min(pecora.top, cartello.bottom + punta)
        pygame.draw.polygon(superficie, P["cartello"], [
            (cartello.centerx - punta, cartello.bottom - 1),
            (cartello.centerx + punta, cartello.bottom - 1),
            (cartello.centerx, giu),
        ])
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        superficie.blit(img, img.get_rect(center=cartello.center))

    def fumetto_testo(self) -> str:
        return (config.PASTORE_FUMETTO_INTRO if self.fase == "intro"
                else config.PASTORE_FUMETTO_MAGLIONE)

    def riquadro_pannello(self, campo: pygame.Rect, centro, misura) -> pygame.Rect:
        """Lo spazio in cui un pannello deve stare, in frazioni del CAMPO.

        Del campo e non della scena: la scena e' piu' alta del campo e sborda in
        cima, quindi una frazione della scena poteva cadere sopra il bordo
        superiore e farsi tagliare. E' anche lo spazio in cui si MISURA il corpo
        del carattere, quindi decide quanto diventa grande il pannello.
        """
        rect = pygame.Rect(0, 0, int(campo.width * misura[0]),
                           int(campo.height * misura[1]))
        rect.center = (campo.left + int(campo.width * centro[0]),
                       campo.top + int(campo.height * centro[1]))
        return rect

    def fumetto_riquadro(self, campo: pygame.Rect) -> pygame.Rect:
        """Il fumetto: in alto e a destra, dalla parte opposta al pastore."""
        return self.riquadro_pannello(
            campo, config.PASTORE_FUMETTO_CENTRO,
            (config.PASTORE_FUMETTO_LARGHEZZA, config.PASTORE_FUMETTO_ALTEZZA))

    def sfida_riquadro(self, campo: pygame.Rect) -> pygame.Rect:
        """L'invito alla sfida: in BASSO e a destra, non al centro del campo.

        Il pannello della fase "pronti" occupa tutto il campo, e va bene li'
        perche' sotto non c'e' niente da vedere. Qui sotto c'e' il pastore che si
        e' appena messo il maglione, cioe' il premio delle venti pecore: coprirlo
        con la domanda vorrebbe dire nascondere proprio la cosa per cui il bambino
        ha giocato.
        """
        return self.riquadro_pannello(
            campo, config.PASTORE_SFIDA_CENTRO,
            (config.PASTORE_SFIDA_LARGHEZZA, config.PASTORE_SFIDA_ALTEZZA))

    def _disegna_sfida(self, superficie, campo: pygame.Rect) -> None:
        testo = config.PASTORE_ISTRUZIONI_SFIDA
        riquadro = self.sfida_riquadro(campo)
        disegna_pannello_istruzioni(superficie, testo, riquadro.center,
                                    font=font_righe(riquadro, testo))

    def _disegna_fumetto(self, superficie, campo: pygame.Rect) -> None:
        """La battuta del pastore, in un pannello con la punta rivolta a lui.

        Stesso pannello crema del cartellino e della fase "pronti"
        (`disegna_pannello_istruzioni`): nero su crema fa 18:1, e un fondo pieno e'
        l'unica cosa che rende leggibile una scritta sopra una scenografia. Il
        corpo si MISURA nel riquadro con la stessa funzione della fase "pronti",
        non si stima da una frazione dell'altezza.
        """
        testo = self.fumetto_testo()
        riquadro = self.fumetto_riquadro(campo)
        pannello = disegna_pannello_istruzioni(
            superficie, testo, riquadro.center, font=font_righe(riquadro, testo))
        # La punta e' un MONCONE corto inclinato verso il pastore, non una linea
        # che lo raggiunge: puntare alla sua testa produceva un triangolo lungo
        # cinquecento pixel e alto venti, che non si legge come la coda di un
        # fumetto -- si legge come un graffio, per giunta sulla sua faccia.
        P = tema.PALETTE_GIOCO
        punta = max(4, int(campo.height * config.PASTORE_CARTELLO_PUNTA))
        base = pannello.left + punta * 3
        lungo = punta * 3
        verso = base + max(-lungo * 2, min(lungo * 2,
                                           self.pastore_rect(campo).centerx - base))
        vertici = [(base - punta, pannello.bottom - 1),
                   (base + punta, pannello.bottom - 1),
                   (verso, pannello.bottom + lungo)]
        pygame.draw.polygon(superficie, P["cartello"], vertici)
        spesso = max(3, punta // 3)
        pygame.draw.line(superficie, P["bordo"], vertici[0], vertici[2], spesso)
        pygame.draw.line(superficie, P["bordo"], vertici[1], vertici[2], spesso)

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite: pecore rimaste + il conto (mai il solo colore)."""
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
        for i in range(config.PASTORE_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                # Vita gia' persa: distinta anche per FORMA (cerchio cavo contro
                # pecora piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_height() * 0.34),
                                   width=max(3, icona.get_height() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta davvero fra le sagome delle vite
        e il bordo destro della barra, invece di essere fisso: qui il testo porta
        due conti (vite e pecore) ed e' piu' lungo che negli altri giochi. Stessa
        guardia di `giochi/lupo.py::conto_vite` e `giochi/silvia.py::conto_vite`.

        Pubblica perche' la collauda un test: che il conto stia dentro la barra e'
        una cosa da verificare a tutte le proporzioni, non da guardare.
        """
        barra = self._barra_vite(size)
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.PASTORE_VITE * passo + passo // 3)
        testo = (f"{self.vite} su {config.PASTORE_VITE}   PECORE "
                 f"{self.tosate}/{config.PASTORE_PECORE_PER_MAGLIONE}")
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
        uomo = self._pezzi[f"finale_{self._posa_pastore()}"]
        superficie.blit(uomo, uomo.get_rect(midtop=(larghezza // 2, int(altezza * 0.11))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Pecore tosate: {self.tosate_totali}",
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
