"""Gioco "Lo zaino della guida" (Fase 3, tema montagna) — quinto minigioco.

Silvia la guida cammina su un sentiero di montagna, vista **di spalle**. Dal suo
zaino cadono PAROLE, una alla volta, ognuna verso un punto diverso dello schermo:
il bambino le digita lettera per lettera prima che tocchino terra. Dopo venti
parole si arriva al rifugio, e da li' si riparte piu' veloci.

**E' il primo gioco in cui si digitano parole e non lettere singole**, ed e' il
motivo per cui esiste: e' il gioco piu' difficile, quello in cui compare la guida.
Fino al 27 agosto 2026 un ciclo lungo cinque lo faceva cadere sulle lezioni 5, 10 e
15; ora il gioco lo sceglie chi gioca (`ui/scena_scelta_gioco.py`), e questo resta
l'ultimo dei cinque sul sentiero -- il posto piu' vicino alla vetta.

**La quinta risposta alla domanda "come si legge il tempo che resta"**, che e' l'asse
su cui i cinque giochi si distinguono. Nelle marmotte e' un timer invisibile,
nell'orso la posizione di una mela che cade, nel lupo l'opacita' che sbiadisce,
nell'aquila la distanza dal bordo opposto. Qui e' **quanto e' scesa la parola**: la
stessa lettura dell'orso, ma su un bersaglio che si scrive invece che colpire, e
quindi con una corsa molto piu' lunga.

La partita non parte appena si entra: dal 29 agosto 2026 fra l'intro e il gioco
c'e' la fase **"pronti"**, in cui la schermata di gioco e' gia' tutta li', ferma, e
un pannello in sovraimpressione dice cosa si digita e come si comincia -- letto per
intero dalla voce. E' la risposta a una perdita segnalata il 16 agosto e rimasta
aperta: le uniche righe che spiegavano il gioco erano scritte e mute, e su un
ipovedente scritte e mute vuol dire assenti. Il pannello compare **una volta sola**,
all'inizio: dopo un rifugio si torna a camminare diretti, perche' li' c'e' gia' una
schermata parlata sua e ripetere le istruzioni a ogni viaggio sarebbe un muro.

Regole: `config.SILVIA_VITE` vite, e come nell'orso, nel lupo e nell'aquila la
partita finisce **solo quando finiscono**. Una lettera sbagliata NON costa una vita
(`SILVIA_VITA_SU_ERRORE`, falso qui e vero negli altri due): una parola sono quattro
o cinque battute, e togliere una vita a ogni errore le brucerebbe tutte e cinque
dentro una parola sola. Si perde una vita solo quando una parola tocca terra.

La PAROLA sta su un **cartellino** opaco, non sul disegno: lo sfondo e' un fondale
illustrato pieno di verdi, viola e rosa, e il nero su quei campi va molto sotto la
redline dei 7:1. Sul cartellino fa 17,8:1 qualunque cosa ci passi dietro. E' la
stessa soluzione delle marmotte e dell'aquila. La parte gia' digitata si colora
(richiesta di Riccardo) e si porta dietro una **barra piena**: il colore da solo non
porta mai l'informazione, ed e' anche l'unico segnale che resta nella palette
monocromatica. Il disegno lo fa `ui/widget.py::disegna_frase`, lo stesso
dell'esercizio Frasi.

Grafica: `sentiero.svg` e `rifugio.svg`, i due fogli **rifatti da capo** il 29
agosto 2026 con meno fiori nel prato (la richiesta dell'educatrice che il giro
precedente non era riuscito a soddisfare: su un ricalco a livelli annidati i fiori
non si tolgono, si ridisegnano). Sono gli unici fogli del progetto che si disegnano
**interi** invece che a ritagli, e i primi in cui il bianco — nuvole, cime innevate,
petali, la canottiera di Silvia — e' un BUCO che tocca il bordo del foglio:
`chiudi_fori` per costruzione non lo richiuderebbe, quindi il foglio si compone una
volta sola sopra una superficie piena di `neve` — costa una `fill()` e in cambio il
fondale diventa opaco, quindi si blitta senza alpha.

Il secondo foglio contiene TUTTA la schermata d'arrivo, Silvia compresa: prima
erano tre pezzi montati dal codice, adesso la composizione sta nel disegno e al
codice restano solo il fumetto e il pannello dell'invito. Il primo invece e' il
ricalco del mock intero della schermata di gioco, intestazione e pulsanti
compresi, e di quello serve solo la scena dentro la cornice (`_SCENA_SENTIERO`).

**Il mondo non scorre**, al contrario del lupo: `sentiero.svg` e' una scena
prospettica unica, non e' affiancabile e nessun trucco lo rende tale. La camminata
la vende il ciclo di passo di Silvia, e la cadenza dei fotogrammi sale con la
velocita' — che e' letteralmente quello che le fa dire "vediamo se riesci a starmi
dietro".
"""
from __future__ import annotations

import random

import pygame

import config
from audio.suoni import slug_parola
from core import profili
from core.parole import carica_parole
from giochi.gioco_base import GiocoBase
from ui import grafica, tema, widget

# Nome sotto cui il record di questo gioco sta nel profilo (vedi core/profili.py).
# `record_giochi` e' un dizionario aperto: un nome nuovo non chiede nessuna
# migrazione e non azzera niente sui computer dell'educatrice.
NOME_GIOCO = "silvia"
# Titolo leggibile: pagina Record giochi (ui/scena_record.py), card della
# schermata di scelta, intestazione del gioco e testo della sua clip vocale.
# Era "Lo zaino di Silvia" fino al 30 ottobre 2026 (E8 del piano di ottobre):
# a schermo e a voce la guida non ha piu' un nome. Quello interno resta
# `silvia` (NOME_GIOCO, moduli, costanti), perche' non si vede.
TITOLO_GIOCO = "Lo zaino della guida"
# Animale protagonista, per la card della schermata di scelta
# (ui/scena_scelta_gioco.py). E' un id di ui.avatar.AVATAR_DISEGNI: il disegno
# viene dal foglio degli avatar, gia' ricolorato per ruolo, quindi si comporta
# bene anche nella palette monocromatica.
AVATAR_GIOCO = "guida"

# Ordine ed etichette dei pulsanti velocita' (controllo educatrice, in gioco).
_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- I due fogli a scena intera ----------------------------------------------
# Nessun soggetto da ritagliare: si prende la scena e basta. E' la prima volta che
# succede in questo progetto -- fin qui i fogli erano magazzini di soggetti -- e
# semplifica la vita: niente rettangoli da tarare al pixel, niente `ripulisci`.
#
# Sono i RICALCHI NUOVI portati da Riccardo il 29 agosto 2026, disegnati con meno
# fiori. Il giro precedente aveva provato a diradarli sul ricalco vecchio ed era
# stato bocciato: in un ricalco a livelli annidati un fiore non e' un tracciato
# suo, quindi non esiste un "togli questo" (vedi note/giochi.md). La strada buona
# era rifare il disegno, ed e' questa.
_FOGLIO_SENTIERO = "sentiero.svg"
_FOGLIO_SENTIERO_MISURA = (1365, 768)
# Il foglio del sentiero e' il MOCK INTERO della schermata: Riccardo l'ha
# ricalcato da uno screenshot del gioco, quindi ci sono dentro anche la barra del
# titolo, il badge PUNTI, la barra VITE e i tre pulsanti della velocita'. Quelli
# li disegna il codice, e riusare quelli del disegno non si potrebbe: sono un
# fotogramma congelato, con scritto "PUNTI 21" e "4 su 5". Serve solo la scena
# dentro la cornice, e si prende col RITAGLIO -- misurato sul ricalco: la cornice
# nera sta fra x 41 e 1322 e fra y 88 e 677, e il rettangolo qui sotto le sta
# dentro di quattordici pixel per lato, che bastano a lasciare fuori anche i
# raccordi degli angoli. Che dentro non entri un pixel di intestazione lo verifica
# un test, non l'occhio.
_SCENA_SENTIERO = (61 / 1365, 109 / 768, 1242 / 1365, 548 / 768)
_RUOLI_SENTIERO = {
    "#060c09": "tratto",
    "#206981": "cielo",
    # I quattro grigi-viola delle cime, dal chiaro allo scuro. Non possono riusare
    # `monte` / `monte_scuro`, che nelle marmotte sono VERDI: qui sono rocce, e una
    # roccia verde con la neve in cima non si legge come una montagna.
    "#aaa7c9": "roccia_lontana",
    "#948e98": "roccia_chiara",
    "#78839b": "roccia",
    "#6f7192": "roccia_scura",
    # I verdi: il prato in luce e i versanti in ombra, che nel ricalco nuovo
    # portano dentro anche il bosco -- un tracciato solo per gli alberi non c'e'.
    "#53b063": "prato_zaino",   # suo, non `terra`: piu' chiaro (E26, vedi ui/tema.py)
    "#398349": "terra_ombra",
    # Chiazze e frange lasciate dal ricalco, tutte sotto l'1%: vanno sul ruolo del
    # vicino, mai su un ruolo loro (regola gia' fissata coi fogli dell'aquila).
    "#51b05e": "prato_zaino",
    "#2a6a5f": "cielo",
    "#2b5633": "abete_scuro",
    "#53685c": "roccia_scura",
    # I bruni: il sentiero, i tronchi dei due alberi e la sponda in ombra del
    # sentiero, che nel ricalco e' lo stesso tracciato dell'ombra dei tronchi.
    "#c7994f": "terra_battuta",   # il sentiero: e' il soggetto della scena
    # I tronchi dei due alberi e la sponda in ombra del sentiero. Stanno sui legni
    # del rifugio e non su `tronco`: nel ricalco dell'arrivo sono le stesse tinte a
    # meno di 4 e 7 unita' (il ricalco e' lo stesso paesaggio), e `tronco` e'
    # invece il melo dell'orso, che segue una scala sua.
    "#926a4d": "legno_chiaro",
    "#6e4723": "legno_scuro",
    # I due blu scuri che fuori dal ritaglio fanno l'INTESTAZIONE e la cornice
    # attorno alla scena. Dentro il ritaglio ci finiscono lo stesso, ma solo come
    # frange di uno o due pixel sui contorni delle nuvole (193 in tutto il foglio,
    # contate): sono quindi frange, e per la regola di sempre vanno sul ruolo del
    # VICINO, che qui e' il contorno nero. Mapparli su `intestazione` e `sfondo`
    # sarebbe stato letterale e sbagliato: avrebbe messo dei puntini blu in mezzo
    # alle nuvole per rispettare un pezzo di disegno che non si vede mai.
    "#102c3a": "tratto",
    "#123747": "tratto",
}
# I FIORI del prato non hanno piu' un ruolo, e non e' una dimenticanza: nel
# ricalco nuovo sono BUCHI (bianchi) come le nuvole, quindi escono del colore con
# cui si tappano i buchi. Sono pochi, pallidi e piatti -- esattamente la richiesta
# dell'educatrice -- e i ruoli `fiore` / `fiore_scuro` del ricalco vecchio a questo
# foglio non servono piu'.

# Il foglio dell'ARRIVO: rifugio, prato, monti e Silvia che saluta, tutto in una
# scena sola a schermo pieno. Fino al 29 agosto 2026 erano tre pezzi montati dal
# codice -- il fondale del sentiero, la baita staccata dal suo cielo con
# `togli_sfondo` e `sfronda`, e la posa che saluta presa dal foglio degli avatar --
# posati con tre coppie di frazioni tarate a mano. Ora la composizione sta nel
# disegno: niente sagoma da ripulire, e Silvia sta sul sentiero dove l'ha messa
# chi l'ha disegnata.
_FOGLIO_RIFUGIO = "rifugio.svg"
_FOGLIO_RIFUGIO_MISURA = (1365, 768)
# Silvia e' DENTRO questo foglio, e il ricalco a livelli annidati le fa dividere
# quasi tutte le tinte con la scena: la pelle sta sullo stesso tracciato della
# pietra del rifugio, i capelli su quello dei tronchi, le spalline dello zaino su
# quello della roccia. Non e' un difetto da aggirare -- e' come sono fatti questi
# ricalchi -- ma ha una conseguenza: questo foglio passa TUTTO da PALETTE_GIOCO,
# guida compresa, e non da `tema.palette_guida()` come i fogli in cui Silvia sta
# da sola. Nella palette monocromatica la scena dell'arrivo resta quindi a colori,
# come tutto il resto del minigioco, che ha una palette sua e non adattiva.
_RUOLI_RIFUGIO = {
    "#0c110d": "tratto",
    "#236881": "cielo",
    # Le rocce. Il ricalco ne porta CINQUE toni ma i ruoli sono quattro: #897d95
    # dista 10 da #8e8599 e si fonde, se no quella differenza -- che nel disegno
    # non si vede -- diventa una chiazza. Le spalline dello zaino di Silvia sono
    # su questo stesso tracciato, e un lilla su di lei ci sta.
    "#9d9cc6": "roccia_lontana",
    "#8e8599": "roccia_chiara",
    "#897d95": "roccia_chiara",
    "#6e6fa4": "roccia",
    "#666996": "roccia_scura",
    # I verdi: prato in luce, ciuffi d'erba, versanti in ombra e le macchie di
    # bosco. Sei tinte per TRE ruoli, ed e' il punto in cui le macchie mordevano di
    # piu': nel ricalco i ciuffi distano 7 dal prato e i cespugli 6 e 11 dal
    # versante, cioe' non si distinguono a occhio. Ognuno sta sull'ancora della sua
    # famiglia, e solo il verde piu' scuro (#357d43, che dista 15) ha un ruolo suo.
    # I primi due ruoli sono gli stessi del sentiero, cosi' le due scene si leggono
    # come lo stesso posto.
    "#54a85c": "prato_zaino",
    "#59a761": "prato_zaino",
    "#41814b": "terra_ombra",
    "#447b4c": "terra_ombra",
    "#3c8047": "terra_ombra",
    "#357d43": "cespuglio_scuro",
    # Frange del ricalco, sotto l'1%: sul ruolo del vicino. #0d2a10 e' quasi nero e
    # il suo vicino e' il CONTORNO, non un verde: mandarlo su un verde lo accendeva
    # (25 di distanza nel ricalco, 138 in palette).
    "#2e5433": "cespuglio_scuro",
    "#0d2a10": "tratto",
    "#2a667b": "cielo",
    # I bruni caldi: intonaco e pietre del rifugio, che sono anche la pelle di
    # Silvia. Stesso tracciato, non si possono separare.
    "#d3a691": "intonaco",
    "#d5a27a": "pietra",
    "#d1976f": "pietra_ombra",
    # Il sentiero, che entra in scena dal basso ed e' lo stesso di prima.
    "#c08a42": "terra_battuta",
    "#bb8a4c": "terra_battuta",   # frangia del bordo del sentiero
    # I legni, dal chiaro alla notte. `legno_scuro` fa anche i capelli di Silvia e
    # la sponda in ombra del sentiero: stesso tracciato, stesso mestiere.
    "#90664e": "legno_chiaro",
    "#95613a": "legno_medio",
    "#744927": "legno_scuro",
    "#503122": "legno_ombra",
    "#2a1107": "legno_notte",
    "#554d49": "tetto",
    # Le due tinte che sono soltanto di Silvia, e che infatti prendono i valori di
    # PALETTE_GUIDA: cosi' la guida che saluta all'arrivo e la guida che cammina
    # -- che viene da un foglio suo, con la palette sua -- portano la stessa
    # bandana e gli stessi pantaloni.
    "#b43c63": "bandana",
    "#2c3748": "pantaloni",
}
# Dove stanno, DENTRO il foglio dell'arrivo, le tre cose che il codice deve sapere
# per posarci intorno le scritte. Sono frazioni del foglio, misurate sul ricalco, e
# il codice le riporta a schermo passando per il rettangolo con cui il fondale e'
# stato blittato: cosi' valgono a qualunque risoluzione e a qualunque proporzione,
# anche quando la scena sborda dai lati.
_ARRIVO_TESTA = (892 / 1365, 395 / 768)          # centro della bandana, bordo alto
_ARRIVO_GUIDA = (818 / 1365, 386 / 768,          # tutta Silvia, dalla mano alzata
                 170 / 1365, 202 / 768)          # alla punta del bastoncino
_ARRIVO_BAITA = (398 / 1365, 172 / 768,          # il rifugio, dal colmo del tetto
                 358 / 1365, 325 / 768)          # alla base del ballatoio

# --- Silvia ------------------------------------------------------------------
# La posa che saluta, gia' nel repo: la usano la scelta avatar, le tessere dei
# profili e l'intestazione del menu, e qui le due schermate parlate. Il ritaglio e'
# lo stesso di ui/avatar.py ed e' tarato al pixel su quel ricalco: non si tocca.
_FOGLIO_SALUTA = "avatar_guida.svg"
_FOGLIO_SALUTA_MISURA = (1536, 768)
_RITAGLI_SALUTA = {"guida": (138, 63, 542, 650)}
_RUOLI_SALUTA = {
    "#0d0807": "linea",
    "#e3aa74": "pelle",
    "#ddb28d": "pelle_ombra",
    "#c55274": "bandana",
    "#3b7aa3": "zaino",
    "#4f331c": "capelli",
    "#3c4648": "pantaloni",
}

# Il ciclo di passo visto di spalle (foglio portato da Riccardo il 16 agosto 2026,
# buono al secondo giro: il primo aveva la linea di terra, la quarta posa ferma e
# senza bastoncino, e il bastoncino a distanza diversa dal corpo).
#
# Il foglio porta QUATTRO sagome ma le pose utili sono TRE: la seconda e' quasi
# identica alla prima (stessa gamba avanti, appena piu' aperta) e non si usa. Le
# tre che servono sono le due falcate specchiate e quella a gambe unite.
_FOGLIO_PASSI = "silvia_cammina.svg"
_FOGLIO_PASSI_MISURA = (1376, 768)
# I ritagli hanno tutti la STESSA misura e sono centrati sul centro dello ZAINO,
# non sui bordi dell'inchiostro. E' la cosa che tiene ferma Silvia: ancorando col
# `midbottom`, cioe' col centro del rettangolo, ritagli di larghezza diversa la
# farebbero scivolare di lato a ogni fotogramma -- e con lei il punto da cui
# escono le parole. Gli zaini stanno a x 209 / 862 / 1187 e l'inchiostro va da
# y 90 a 691 in tutte e quattro, misurato.
_RITAGLI_PASSI = {
    "falcata_sx": (47, 85, 324, 612),
    "falcata_dx": (700, 85, 324, 612),
    "unite": (1025, 85, 324, 612),
}
_RUOLI_PASSI = {
    "#0a0808": "linea",
    "#d0a372": "pelle",
    "#b95772": "bandana",
    "#477788": "zaino",        # spalline e bastoncini, come nella posa che saluta
    "#3c7a83": "zaino_scuro",  # il corpo dello zaino
    "#3a484b": "pantaloni",
    "#483221": "capelli",      # capelli e scarponi
}
# L'ordine del ciclo: falcata, gambe unite, falcata specchiata, gambe unite. La
# posa a gambe unite compare DUE volte, ed e' giusto cosi': da dietro le due fasi
# di passaggio di una camminata si distinguono solo per quale gamba sta davanti,
# che e' esattamente quello che da dietro non si vede.
_CICLO_PASSI = ("falcata_sx", "unite", "falcata_dx", "unite")
# Le due pose "di passaggio" del ciclo: sono quelle in cui il corpo sta in alto.
# Il saltello lo fa il codice e non il disegno, cosi' al foglio basta tenere le
# quattro sagome allineate -- che e' gia' la cosa difficile da ottenere.
_PASSI_IN_ALTO = (1, 3)


def zone_arrivo() -> int:
    """Quante zone d'arrivo ci sono in tutto: meta' a sinistra e meta' a destra."""
    return config.SILVIA_ARRIVI_PER_LATO * 2


def fascia_di(zona: int) -> tuple[float, float]:
    """La fascia (sinistra o destra) a cui appartiene la zona."""
    return (config.SILVIA_ARRIVI_SINISTRA if zona < config.SILVIA_ARRIVI_PER_LATO
            else config.SILVIA_ARRIVI_DESTRA)


def partenza_x(zona: int) -> float:
    """Da che parte dello zaino esce una parola diretta a quella zona.

    E' il bordo INTERNO della fascia, cioe' il punto piu' vicino a Silvia in cui il
    cartellino non la copre gia' piu'. Da li' la parola si allontana ancora mentre
    scende, quindi non le passa mai sopra -- che e' la richiesta.
    """
    sinistra, destra = fascia_di(zona)
    return destra if zona < config.SILVIA_ARRIVI_PER_LATO else sinistra


def arrivo_x(zona: int, quanto: float) -> float:
    """Dove tocca terra una parola diretta alla zona `zona`, in larghezze di campo.

    `quanto` (da 0 a 1) e' dove cade dentro la zona: cosi' due parole della stessa
    zona non arrivano nello stesso identico punto. Funzione pura di modulo, come
    `aquila.corsia_y` e `lupo.sentiero_y`: la usano il gioco, le rese e i test.
    """
    sinistra, destra = fascia_di(zona)
    dentro = zona % config.SILVIA_ARRIVI_PER_LATO
    larga = (destra - sinistra) / config.SILVIA_ARRIVI_PER_LATO
    return sinistra + larga * (dentro + quanto)


class _Parola:
    """Una parola che scende dallo zaino verso il suo punto d'arrivo.

    `digitati` e' il numero di lettere gia' battute: e' sempre un PREFISSO, come
    nell'esercizio Frasi, perche' si scrive da sinistra e una lettera sbagliata non
    fa perdere terreno.

    La x non si muove per conto suo: si interpola fra partenza e arrivo con lo
    stesso avanzamento della caduta. Cosi' il punto d'arrivo e' garantito -- una
    deriva a tot per secondo, moltiplicata per una durata che cambia con la
    velocita', finirebbe fuori dal campo alle velocita' alte e si vedrebbe solo
    come un bersaglio schiacciato contro il bordo.
    """

    __slots__ = ("testo", "digitati", "x", "y", "x0", "y0", "x1", "zona")

    def __init__(self, testo: str, posto: tuple[float, float], meta_x: float,
                 zona: int):
        self.testo = testo
        self.digitati = 0
        self.x, self.y = posto
        self.x0, self.y0 = posto
        self.x1 = meta_x
        self.zona = zona

    @property
    def prossima(self) -> str:
        return self.testo[self.digitati]

    @property
    def completa(self) -> bool:
        return self.digitati >= len(self.testo)

    def avanzamento(self) -> float:
        """Quanto della caduta e' stato fatto, da 0 a 1. E' il tempo che resta."""
        corsa = config.SILVIA_QUOTA_ARRIVO - self.y0
        if corsa <= 0:
            return 1.0
        return max(0.0, min(1.0, (self.y - self.y0) / corsa))

    def a_terra(self) -> bool:
        return self.y >= config.SILVIA_QUOTA_ARRIVO


class ZainoSilvia(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        self.corpus = carica_parole()
        # I caratteri gia' insegnati, come negli altri quattro giochi
        # (giochi/marmotte.py e compagni fanno la stessa riga per il loro pool).
        # Fino al 29 agosto 2026 qui non c'era niente: il gioco serviva sempre
        # tutte le parole, quindi chiedeva lettere non ancora viste alle lezioni
        # 1-4 e dalla 5 in poi non cambiava mai piu'.
        self.ammessi = app.lezioni.caratteri_fino_a(numero_lezione)
        # La velocita' e' una COPIA LOCALE, come nel lupo e non come nell'aquila:
        # sale da sola a ogni rifugio, e quella dell'educatrice non va riscritta
        # alle spalle (se no la ritrova cambiata alla lezione dopo).
        self.velocita = self._velocita_impostata()
        self.parola: _Parola | None = None
        self.fatte = 0            # parole di QUESTO viaggio
        self.totali = 0           # parole della partita, per la schermata finale
        self.viaggi = 0
        self.punteggio = 0
        self.vite = config.SILVIA_VITE
        # "intro" | "pronti" | "cammino" | "rifugio" | "finito"
        self.fase = "intro"
        self.record_battuto = False
        self.tempo_spawn = 0.0
        self.tempo = 0.0          # per il ciclo di passo
        self.attesa = 0.0         # quanto manca alla fine della battuta parlata
        self.coda: list[str] = []  # le parole del viaggio, gia' sorteggiate
        self.ultima_zona: int | None = None
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        self._passi: list[pygame.Surface] = []
        self._font_parola: pygame.font.Font | None = None
        self._rifornisci()

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "intro":
            self._parla(config.SILVIA_SLUG_INTRO, config.SILVIA_SLUG_INVITO)

    def esce(self) -> None:
        pygame.key.stop_text_input()
        # La battuta della guida e' lunga: uscendo non deve continuare a parlare
        # sopra la schermata successiva. Stessa ragione della pagina Crediti.
        self.app.suoni.ferma_voce()

    # --- le due schermate parlate --------------------------------------------
    def _parla(self, slug: str, poi: str | None = None) -> None:
        """Fa parlare la guida e apre l'attesa prima dell'invito.

        L'invito a premere la barra spaziatrice compare SOLO a clip finita
        (richiesta di Riccardo): la durata la da' il file, non un numero scelto a
        mano, cosi' rigenerare la clip ritara l'attesa da se'. La riserva serve per
        quando l'audio manca o e' spento: senza, la schermata resterebbe bloccata
        su una macchina muta.

        `poi` e' una seconda clip ACCODATA alla prima (29 agosto 2026: l'intro
        legge anche l'invito alla barra spaziatrice). L'attesa resta quella della
        SOLA prima clip: cosi' l'invito compare a schermo nell'istante in cui la
        voce comincia a leggerlo, invece che dopo. Due clip sono il massimo
        riproducibile -- il canale voce e' monofonico e ne accoda una sola in piu',
        una terza taglierebbe le prime.
        """
        self.app.suoni.annuncia(*((slug, poi) if poi else (slug,)))
        durata = self.app.suoni.durata_voce(slug)
        self.attesa = durata if durata > 0.0 else config.SILVIA_ATTESA_VOCE_S

    def pronta(self) -> bool:
        """Se la guida ha finito di parlare: da qui compare l'invito e vale la barra."""
        return self.attesa <= 0.0

    # --- velocita' -----------------------------------------------------------
    def _velocita_impostata(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.SILVIA_VELOCITA else config.SILVIA_VELOCITA_DEFAULT

    def _nome_velocita(self) -> str:
        """Quella IN CORSO, non quella salvata: dal secondo viaggio in poi salgono
        da sole, e il pulsante acceso e' il modo in cui il bambino se ne accorge."""
        return self.velocita

    def _preset(self) -> dict:
        return config.SILVIA_VELOCITA[self._nome_velocita()]

    def _punti_parola(self) -> int:
        return config.SILVIA_PUNTI_PAROLA.get(
            self._nome_velocita(),
            config.SILVIA_PUNTI_PAROLA[config.SILVIA_VELOCITA_DEFAULT],
        )

    def _lunghezza_massima(self) -> int:
        return config.SILVIA_LUNGHEZZA_PER_VELOCITA.get(
            self._nome_velocita(), config.SILVIA_LUNGHEZZA_MAX
        )

    def _prossima_velocita(self) -> str | None:
        """La velocita' dopo questa, o None se e' gia' l'ultima."""
        i = _VELOCITA_ORDINE.index(self.velocita)
        return _VELOCITA_ORDINE[i + 1] if i + 1 < len(_VELOCITA_ORDINE) else None

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.velocita and nome == self.app.impostazioni.velocita_gioco:
            return
        self.velocita = nome
        self.salva_velocita(nome)
        # Le parole del viaggio in corso si risorteggiano: senza, restavano
        # della lunghezza della velocita' vecchia fino al viaggio dopo.
        self._rifornisci()

    def _velocita_attiva(self) -> bool:
        """Qui la fase di gioco si chiama "cammino", non "gioca" come negli
        altri sette (GiocoBase._velocita_attiva assume "gioca")."""
        return self.fase == "cammino"

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo dello schermo: (banda della barra vite, x0, larg, gap).

        Barra delle vite e pulsanti della velocita' stanno sulla STESSA riga dal
        29 agosto 2026 (richiesta dell'educatrice, la stessa gia' applicata a orso
        e marmotte il giorno prima): prima ne occupavano due, e quella riga in meno
        e' meta' di cio' che ha allungato il campo di gioco.
        """
        larghezza, _ = size
        banda = widget.riquadro(config.SILVIA_FRAZIONE_BARRA_VITE, size)
        piu_lunga = max(self.app.font_piccolo.size(e)[0]
                        for e in _VELOCITA_ETICHETTE.values())
        larg = piu_lunga + int(larghezza * 0.018)
        gap = int(larghezza * 0.01)
        x0 = larghezza - int(larghezza * 0.03) - (larg * 3 + gap * 2)
        return banda, x0, larg, gap

    def _barra_vite(self, size) -> pygame.Rect:
        """Barra delle vite, col bordo destro BLOCCATO contro i pulsanti.

        La larghezza di `config.SILVIA_FRAZIONE_BARRA_VITE` e' un massimo: e' una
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
        return [(pygame.Rect(x0 + i * (larg + gap), y, larg, alt), i)
                for i in range(len(_VELOCITA_ORDINE))]

    def _indice_velocita(self, pos):
        for rect, i in self._zone_velocita(self.app.schermo.get_size()):
            if rect.collidepoint(pos):
                return i
        return None

    # --- geometria -----------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.SILVIA_FRAZIONE_CAMPO, size)

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _punto(self, campo: pygame.Rect, posto: tuple[float, float]) -> tuple[int, int]:
        return (campo.left + int(posto[0] * campo.width),
                campo.top + int(posto[1] * campo.height))

    def rettangolo_guida(self, campo: pygame.Rect) -> pygame.Rect | None:
        """Il rettangolo che Silvia occupa in scena, alla taglia vera.

        None finche' gli asset non sono stati preparati: succede solo prima del
        primo fotogramma, perche' la preparazione e' pigra e sta dentro `disegna`
        (cosi' il gioco si costruisce anche senza display valido, che e' come lo
        costruiscono i test).
        """
        if not self._passi:
            return None
        img = self._passo_corrente()
        return img.get_rect(midbottom=self._punto(campo, config.SILVIA_POSTO))

    def posto_zaino(self, campo: pygame.Rect) -> tuple[float, float]:
        """Da dove esce una parola, in frazioni di campo.

        Si ricava dal rettangolo SCALATO di Silvia, non da una frazione fissa: la
        sua taglia cambia con la risoluzione e con `SILVIA_FRAZIONE_GUIDA`, e un
        punto scritto a mano si sfaserebbe alla prima ritaratura. E' anche la
        misura che promuove o boccia il foglio del ciclo di passo: nelle quattro
        pose deve venire uguale.
        """
        sagoma = self.rettangolo_guida(campo)
        if sagoma is None:
            # Prima del primo fotogramma: la spalla sta a meta' strada fra la cima
            # del campo e i piedi. Serve solo perche' una parola non possa nascere
            # senza posizione, non a fare geometria.
            return (config.SILVIA_POSTO[0], config.SILVIA_POSTO[1] * 0.5)
        x = (sagoma.centerx - campo.left) / campo.width
        y = (sagoma.top + sagoma.height * config.SILVIA_ZAINO_QUOTA
             - campo.top) / campo.height
        return (x, y)

    def _passo_corrente(self) -> pygame.Surface:
        return self._passi[self._indice_passo()]

    def _indice_passo(self) -> int:
        if config.RIDUCI_MOVIMENTO or len(self._passi) <= 1:
            return 0
        passo_s = self._preset()["passo_s"]
        return int(self.tempo / max(0.05, passo_s)) % len(self._passi)

    def _saltello(self, campo: pygame.Rect) -> int:
        """Di quanto sale il corpo nelle due pose di passaggio, in pixel."""
        if config.RIDUCI_MOVIMENTO or self._indice_passo() not in _PASSI_IN_ALTO:
            return 0
        return int(self.rettangolo_guida(campo).height * config.SILVIA_SALTELLO)

    # --- le parole -----------------------------------------------------------
    def _rifornisci(self) -> None:
        """Sorteggia le parole del viaggio: distinte, della fascia della velocita'."""
        self.coda = self.corpus.sorteggia(
            config.SILVIA_PAROLE_PER_VIAGGIO,
            self._lunghezza_massima(),
            ammessi=self.ammessi,
        )

    def _genera(self, campo: pygame.Rect) -> None:
        if not self.coda:
            self._rifornisci()
        if not self.coda:
            # Nessuna parola fatta solo di lettere della lezione (col corpus vero
            # non succede): non cade niente, invece di una parola con lettere mai
            # insegnate o di un errore che chiude l'app (R18, 30 ottobre 2026).
            return
        testo = self.coda.pop()
        # Zona d'arrivo diversa dalla precedente: e' cio' che fa cadere le parole
        # "in diverse parti della schermata" (punto 10 della richiesta).
        zone = [z for z in range(zone_arrivo()) if z != self.ultima_zona]
        zona = random.choice(zone or list(range(zone_arrivo())))
        self.ultima_zona = zona
        # La parola esce dallo zaino ALL'ALTEZZA dello zaino, ma gia' di lato: da
        # li' in poi si allontana soltanto, quindi non copre mai Silvia.
        posto = (partenza_x(zona), self.posto_zaino(campo)[1])
        self.parola = _Parola(testo, posto, arrivo_x(zona, random.random()), zona)
        # Letta a voce appena compare, come le lettere negli altri quattro giochi:
        # e' il canale ridondante che serve a un ipovedente.
        self.app.suoni.annuncia(slug_parola(testo))

    def _digita(self, carattere: str) -> None:
        if self.fase != "cammino" or self.parola is None:
            return
        # Confronto ESATTO, maiuscola compresa (richiesta di Riccardo, 29 agosto
        # 2026). Una lettera maiuscola e' un tasto che si preme col MAIUSC,
        # esattamente come "!" si fa con MAIUSC+1: se il bersaglio e' "!" e il
        # bambino preme "1" e' un errore, e per la stessa ragione se il bersaglio
        # e' "A" premere "a" e' un errore. Vale in tutti e cinque i giochi, e
        # coincide con l'esercizio Tasti (core/motore_caratteri.py), che il
        # confronto esatto lo faceva gia'.
        # Qui la maiuscola c'e' davvero: dalla lezione 8 il corpus contiene nomi
        # propri (Roma, Zeno), quindi la prima lettera si batte col MAIUSC.
        if carattere != self.parola.prossima:
            self._sbaglia()
            return
        self.parola.digitati += 1
        if not self.parola.completa:
            # Suono appena accennato a ogni lettera: quello grosso e' della parola
            # finita, se no venti parole da cinque lettere sarebbero cento squilli.
            self.app.suoni.riproduci("corretto")
            return
        self.parola = None
        self.fatte += 1
        self.totali += 1
        self.punteggio += self._punti_parola()
        self.app.suoni.riproduci("gioco_preso")
        if self.fatte >= config.SILVIA_PAROLE_PER_VIAGGIO:
            self._arriva_al_rifugio()

    def _sbaglia(self) -> None:
        """Lettera sbagliata: suono e basta.

        Nessuna vita (`SILVIA_VITA_SU_ERRORE`, falso qui e vero in orso e aquila,
        decisione di Riccardo del 16 agosto 2026): una parola sono quattro o cinque
        battute e le cinque vite se ne andrebbero dentro una parola sola. La parola
        resta dov'e' e si riprende da dove si era.
        """
        self.app.suoni.riproduci("gioco_sbagliato")
        if config.SILVIA_VITA_SU_ERRORE:
            self._perdi_vita()

    def _cade(self) -> None:
        self.parola = None
        self.app.suoni.riproduci("gioco_sbagliato")
        self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci()

    # --- rifugio e ripartenza ------------------------------------------------
    def _arriva_al_rifugio(self) -> None:
        """Venti parole: si arriva al rifugio e il gioco SI FERMA.

        Non c'e' timer (e' la stessa scelta fatta col lupo alla famiglia): il
        bambino guarda l'arrivo quanto vuole e riparte quando e' pronto. Siccome la
        ripartenza e' sua, va scritta a schermo -- e dal 29 agosto 2026 anche
        DETTA: l'invito a ripartire si accoda alla battuta della guida, come
        nell'intro. Fino a quel giorno era l'unica scritta parlante del gioco a
        restare muta, e su un ipovedente muta vuol dire assente.
        Il corno delle Alpi e' la clip che nelle marmotte suonava a sentiero completato
        (fino al 30 ottobre 2026, quando i sentieri sono diventati vite).
        """
        self.fase = "rifugio"
        self.parola = None
        self.punteggio += config.SILVIA_BONUS_RIFUGIO
        self.app.suoni.riproduci("gioco_sentiero")
        self._parla(config.SILVIA_SLUG_RIFUGIO, config.SILVIA_SLUG_INVITO_RIFUGIO)

    def _riparte(self) -> None:
        """Barra spaziatrice sul rifugio: si riparte, un gradino piu' veloci.

        Arrivati alla velocita' piu' alta **la scala finisce ma i viaggi no**: si
        continua a quella velocita' finche' ci sono vite. E' la correzione che
        Riccardo aveva gia' chiesto sul lupo, e vale identica qui.

        La salita NON si persiste: sta in `self.velocita`, dentro la partita. Il
        pulsante dell'educatrice scrive in `impostazioni.velocita_gioco`, questa no.
        """
        prossima = self._prossima_velocita()
        if prossima is not None:
            self.velocita = prossima
            self.app.suoni.annuncia(prossima, fallback="cambio_schermata")
        self.viaggi += 1
        self.fatte = 0
        self.fase = "cammino"
        self.tempo_spawn = 0.0
        self._rifornisci()

    def _finisci(self) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo."""
        self.fase = "finito"
        self.parola = None
        if self.app.profilo_attivo is not None:
            self.record_battuto = profili.registra_record_gioco(
                self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
            )
            self.app.salva_profilo_attivo()
        self.annuncia_fine()

    # --- eventi --------------------------------------------------------------
    def slugs_bersaglio(self) -> tuple[str, ...]:
        """Per F1 (GiocoBase.gestisci_f1): la parola in viaggio, letta con la
        stessa clip di quando e' uscita dallo zaino."""
        if self.parola is None:
            return ()
        return (slug_parola(self.parola.testo),)

    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "finito":
            self.gestisci_evento_fine(evento)
            return
        # La barra spaziatrice si legge per CODICE e non come TEXTINPUT: nelle
        # parole lo spazio non e' mai un carattere da digitare, e chiederlo per
        # codice toglie ogni ambiguita'. Vale solo a guida che ha finito di parlare.
        if (self.fase in ("intro", "pronti", "rifugio")
                and evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE):
            if not self.pronta():
                return
            if self.fase == "intro":
                # Non si parte: si passa alla schermata di gioco FERMA, col
                # pannello delle istruzioni sopra (29 agosto 2026). La partita la
                # fa cominciare la seconda barra spaziatrice.
                self.fase = "pronti"
                self._parla(config.SILVIA_SLUG_PRONTI)
            elif self.fase == "pronti":
                self.fase = "cammino"
                self.tempo_spawn = 0.0
            else:
                self._riparte()
            return
        if self.fase != "cammino":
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
            for ch in evento.text:
                self._digita(ch)

    def aggiorna(self, dt: float) -> None:
        if self.fase == "finito":
            return
        if self.attesa > 0.0:
            self.attesa = max(0.0, self.attesa - dt)
        if self.fase != "cammino":
            return
        self.tempo += dt
        if self.parola is not None:
            self._muovi(dt)
            return
        self.tempo_spawn += dt
        if self.tempo_spawn >= self._preset()["pausa_s"]:
            self.tempo_spawn = 0.0
            self._genera(self._campo(self.app.schermo.get_size()))

    def _muovi(self, dt: float) -> None:
        parola = self.parola
        corsa = config.SILVIA_QUOTA_ARRIVO - parola.y0
        parola.y += corsa / max(0.1, self._preset()["durata_caduta_s"]) * dt
        # La x segue l'avanzamento della caduta: partenza e arrivo sono fissati
        # alla nascita, quindi il bersaglio non puo' finire fuori dal campo per
        # colpa della velocita'.
        t = parola.avanzamento()
        parola.x = parola.x0 + (parola.x1 - parola.x0) * t
        if parola.a_terra():
            self._cade()

    # --- asset ---------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        campo = self._campo(size)
        self._font_parola = tema.crea_font(
            tema.px_da_frazione(size[1], config.FRAZIONE_FONT_SILVIA_PAROLA)
        )

        # Due fondali, uno per schermata, ognuno rasterizzato UNA volta per
        # misura di finestra: il sentiero grande quanto il campo di gioco,
        # l'arrivo grande quanto tutta la finestra. Fino al 29 agosto 2026 il
        # foglio del sentiero serviva a due misure -- il campo e la finestra
        # intera, che faceva anche da scenografia all'arrivo -- e la seconda si
        # ricavava dalla prima con una `smoothscale` per non pagare due
        # rasterizzazioni da 285 ms. Ora l'arrivo ha un foglio suo e quel giro
        # non serve piu': si e' risparmiata proprio la rasterizzazione in piu'
        # che quel trucco serviva a evitare.
        self._pezzi["sentiero"] = _fondale(
            _FOGLIO_SENTIERO, _RUOLI_SENTIERO, P,
            _misura_cover((campo.width, campo.height)), "silvia-sentiero",
            P["neve"], scena=_SCENA_SENTIERO,
        )
        self._pezzi["arrivo"] = _fondale(
            _FOGLIO_RIFUGIO, _RUOLI_RIFUGIO, P,
            _misura_cover(size, foglio=_FOGLIO_RIFUGIO_MISURA), "silvia-arrivo",
            P["neve"],
        )

        saluta = _carica_saluta()
        self._pezzi["saluta_intro"] = grafica.scala_ad_altezza(
            saluta, int(size[1] * config.SILVIA_FRAZIONE_GUIDA_INTRO)
        ).convert_alpha()
        self._pezzi["saluta_finito"] = grafica.scala_ad_altezza(
            saluta, int(size[1] * config.SILVIA_FRAZIONE_GUIDA_FINITO)
        ).convert_alpha()
        self._pezzi["vita"] = grafica.scala_per_contenere(
            saluta, int(size[1] * config.SILVIA_FRAZIONE_BARRA_VITE[3] * 0.80)
        ).convert_alpha()

        alta = int(campo.height * config.SILVIA_FRAZIONE_GUIDA)
        self._passi = [grafica.scala_ad_altezza(p, alta).convert_alpha()
                       for p in _carica_passi()]
        self._misura = size

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        P = tema.PALETTE_GIOCO
        superficie.fill(P["sfondo"])
        self._prepara_asset(superficie.get_size())
        if self.fase == "intro":
            self._disegna_intro(superficie)
            return
        if self.fase == "rifugio":
            self._disegna_rifugio(superficie)
            return
        if self.fase == "finito":
            self._disegna_finito(superficie)
            return

        self._disegna_header(superficie)
        campo = self._campo(superficie.get_size())
        raggio = max(6, int(campo.height * 0.04))
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        fondale = self._pezzi["sentiero"]
        superficie.blit(fondale, fondale.get_rect(center=campo.center))
        self._disegna_guida(superficie, campo)
        self._disegna_cartello(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            self._disegna_pronti(superficie, campo)

    def _disegna_pronti(self, superficie, campo: pygame.Rect) -> pygame.Rect:
        """Il pannello delle istruzioni, in sovraimpressione sulla scena ferma.

        La schermata di gioco sotto e' gia' tutta disegnata -- fondale, Silvia,
        barra vite, pulsanti -- e non c'e' nessuna parola: il bambino vede dove
        guardera' fra un attimo mentre gli si dice cosa fare. Il pannello e'
        OPACO e sta dentro il campo, quindi la redline del testo sopra
        un'illustrazione e' rispettata come al rifugio.

        Il corpo si misura nel campo (`_font_righe`), non si sceglie: e' la
        scritta piu' importante del gioco e deve essere la piu' grande.
        """
        pad = int(campo.height * config.SILVIA_PRONTI_MARGINE)
        dentro = campo.inflate(-2 * pad, -2 * pad)
        font = self._font_righe(dentro, config.SILVIA_ISTRUZIONI_GIOCO)
        return self._disegna_pannello(
            superficie, config.SILVIA_ISTRUZIONI_GIOCO, campo.centery,
            font=font, centro_x=campo.centerx)

    def _font_righe(self, rect: pygame.Rect, testo: str, *,
                    frazione: float = 0.92):
        """Il corpo piu' grande con cui tutte le righe di `testo` stanno in `rect`.

        `widget.font_nel_riquadro` misura una riga sola; qui le righe sono gia'
        spezzate a mano (il testo porta i suoi a capo) e vince la piu' stretta.
        L'altezza a disposizione si divide per le righe tenendo conto
        dell'interlinea, che e' quella che il pannello usa davvero.
        """
        righe = testo.split("\n")
        una = pygame.Rect(0, 0, rect.width,
                          max(8, int(rect.height / (len(righe) * tema.INTERLINEA))))
        scelto = None
        for riga in righe:
            prova = widget.font_nel_riquadro(una, riga, frazione=frazione)
            if scelto is None or prova.get_height() < scelto.get_height():
                scelto = prova
        return scelto

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        # A 0.24 e non a sinistra: fin li' arriva il pulsante Indietro globale che
        # main.py disegna sopra ogni scena.
        widget.disegna_testo(superficie, TITOLO_GIOCO.upper(), self.app.font_corpo,
                             P["testo"], (int(larghezza * 0.24), int(altezza * 0.022)))
        # La riga "Digita la parola prima che tocchi terra" stava qui sotto, a
        # 0.125 dell'altezza, ed e' stata tolta il 29 agosto 2026 (richiesta
        # dell'educatrice): la stessa cosa la dice ora il pannello della fase
        # "pronti", che la dice anche a voce. La riga che si e' liberata e' quella
        # che ha alzato il bordo alto del campo.
        img = self.app.font_corpo.render(f"PUNTI {self.punteggio}", True,
                                         P["testo_accento"])
        pad = int(altezza * 0.012)
        badge = img.get_rect()
        badge.inflate_ip(pad * 4, pad * 2)
        badge.topright = (int(larghezza * 0.97), int(altezza * 0.018))
        pygame.draw.rect(superficie, P["accento"], badge, border_radius=badge.height // 2)
        pygame.draw.rect(superficie, P["bordo"], badge, width=max(3, pad // 2),
                         border_radius=badge.height // 2)
        superficie.blit(img, img.get_rect(center=badge.center))

    def _disegna_guida(self, superficie, campo: pygame.Rect) -> None:
        img = self._passo_corrente()
        rect = img.get_rect(midbottom=self._punto(campo, config.SILVIA_POSTO))
        rect.y -= self._saltello(campo)
        superficie.blit(img, rect)

    def _rettangolo_cartello(self, campo: pygame.Rect):
        """Cartellino della parola: rettangolo, font e glifi gia' colorati.

        Resta SEMPRE dentro il campo, come quello dell'aquila: un bersaglio acceso
        che sconfina e' illeggibile proprio mentre il suo tempo scorre.
        """
        P = tema.PALETTE_GIOCO
        parola = self.parola
        font = self._font_parola
        larg = font.size(parola.testo)[0]
        alto = font.get_height()
        pad = max(6, int(alto * config.SILVIA_CARTELLO_MARGINE))
        spessore = max(3, int(alto * config.SILVIA_CARTELLO_BARRA))
        cartello = pygame.Rect(0, 0, larg + pad * 2, alto + pad * 2 + spessore)
        cartello.center = self._punto(campo, (parola.x, parola.y))
        bordo = self._bordo(campo)
        cartello.left = max(campo.left + bordo,
                            min(cartello.left, campo.right - bordo - cartello.width))
        cartello.top = max(campo.top + bordo,
                           min(cartello.top, campo.bottom - bordo - cartello.height))
        glifi = [
            (c, P["parola_fatta"] if i < parola.digitati else P["testo_accento"])
            for i, c in enumerate(parola.testo)
        ]
        return cartello, glifi, font

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        if self.parola is None:
            return
        P = tema.PALETTE_GIOCO
        cartello, glifi, font = self._rettangolo_cartello(campo)
        raggio = max(6, cartello.height // 5)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], cartello,
                         width=max(3, cartello.height // 14), border_radius=raggio)
        # Lo stesso disegno dell'esercizio Frasi: glifi colorati uno per uno piu' la
        # barra piena sotto la parte fatta. La barra e' la ridondanza di forma che
        # la redline impone, ed e' l'unico segnale che sopravvive in monocromatica.
        # `disegna_frase` vuole la y del CENTRO della riga, e sotto ci mette la
        # barra: il testo sta in alto nel cartellino e lo spessore della barra e'
        # gia' compreso nell'altezza calcolata da `_rettangolo_cartello`.
        pad = (cartello.height - font.get_height()
               - max(3, int(font.get_height() * config.SILVIA_CARTELLO_BARRA))) // 2
        widget.disegna_frase(
            superficie, glifi, font, cartello.centerx,
            cartello.top + pad + font.get_height() // 2,
            cartello.width, digitati=self.parola.digitati,
            colore_barra=P["parola_fatta"],
        )

    def _disegna_vite(self, superficie) -> None:
        """Barra delle vite e conto delle parole (mai il solo colore)."""
        P = tema.PALETTE_GIOCO
        size = superficie.get_size()
        barra = self._barra_vite(size)
        raggio = max(6, barra.height // 3)
        pygame.draw.rect(superficie, P["barra"], barra, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], barra,
                         width=max(3, int(size[1] * 0.005)), border_radius=raggio)
        widget.disegna_testo_centrato(
            superficie, "VITE", self.app.font_piccolo, P["testo_accento"],
            (barra.left + int(size[0] * 0.045), barra.centery))
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.SILVIA_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                # Vita gia' persa: distinta anche per FORMA (cerchio cavo contro
                # sagoma piena), non solo per colore.
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_height() * 0.34),
                                   width=max(3, icona.get_height() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta davvero fra le sagome delle
        vite e il bordo destro della barra, invece di essere fisso: a 4:3 la
        barra si blocca contro i pulsanti della velocita' ed e' piu' corta, e
        "PAROLE 7/20" finiva tagliato a meta' (visto nella resa di controllo a
        1024x768). A 16:9 non cambia niente, perche' li' il corpo pieno ci sta.

        Pubblica perche' la collauda un test: che il conto stia dentro la barra
        e' una cosa da verificare a tutte le proporzioni, non da guardare.
        """
        barra = self._barra_vite(size)
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.SILVIA_VITE * passo + passo // 3)
        testo = (f"{self.vite} su {config.SILVIA_VITE}   PAROLE "
                 f"{self.fatte}/{config.SILVIA_PAROLE_PER_VIAGGIO}")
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

    # --- le due schermate parlate --------------------------------------------
    def _misura_fumetto(self, font, testo: str, larghezza_max: int):
        """Righe e ingombro del fumetto: (righe, pad, passo, coda, larga, alta).

        Sta qui, e non dentro `_disegna_fumetto`, perche' la stessa formula serve
        anche a `_font_fumetto`, che cerca il corpo piu' grande che ci sta in una
        fascia. Una formula sola: se il fumetto cambia forma, il corpo misurato la
        segue da solo invece di restare tarato su quella vecchia.
        """
        righe = widget.avvolgi(testo, font, larghezza_max)
        pad = max(8, int(font.get_height() * config.SILVIA_FUMETTO_MARGINE))
        passo = int(font.get_height() * tema.INTERLINEA)
        coda = max(8, pad)
        larga = max(font.size(r)[0] for r in righe) + pad * 2
        alta = passo * len(righe) + pad * 2
        return righe, pad, passo, coda, larga, alta

    def _font_fumetto(self, fascia: pygame.Rect, testo: str, larghezza_max: int,
                      *, righe_max: int):
        """Il corpo piu' grande con cui il fumetto INTERO sta dentro `fascia`.

        "Intero" vuol dire bolla piu' coda: e' la coda a farlo sbordare sulla testa
        di chi parla, ed e' proprio quello che nell'intro non deve succedere.
        Misurare batte stimare -- prima il corpo era `app.font_corpo`, cioe' una
        frazione fissa dell'altezza, e nella schermata d'ingresso lasciava mezzo
        schermo vuoto.
        """
        px = max(12, fascia.height)
        while px > 12:
            font = tema.crea_font(px)
            righe, _, _, coda, larga, alta = self._misura_fumetto(
                font, testo, larghezza_max)
            if (len(righe) <= righe_max and alta + coda <= fascia.height
                    and larga <= fascia.width):
                return font
            px -= 2
        return tema.crea_font(12)

    def _disegna_fumetto(self, superficie, testo: str, punta, basso: int, *,
                         larghezza_max: float = config.SILVIA_FUMETTO_LARGHEZZA,
                         evita: pygame.Rect | None = None,
                         font: pygame.font.Font | None = None) -> pygame.Rect:
        """Fumetto con la coda rivolta verso chi parla.

        La coda non e' una decorazione: dice quale delle cose a schermo sta
        parlando, ed e' l'unica cosa che distingue la battuta della guida dalle
        righe di istruzioni, che stanno scritte sul fondo e non hanno voce.

        Il fumetto e' un pannello OPACO, quindi puo' anche appoggiarsi sopra il
        disegno del rifugio: la regola del progetto vieta il testo sopra un
        pannello illustrato, non un cartello che ci si posa sopra.
        """
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        # Senza `font` si tiene il corpo di sempre: la schermata del rifugio non e'
        # in questa revisione e non deve cambiare di riflesso.
        font = font or self.app.font_corpo
        righe, pad, passo, coda, larga, alta = self._misura_fumetto(
            font, testo, int(larghezza * larghezza_max))
        fumetto = pygame.Rect(0, 0, larga, alta)
        fumetto.centerx = punta[0]
        fumetto.bottom = basso
        margine = int(altezza * 0.02)
        fumetto.left = max(margine, min(fumetto.left,
                                        larghezza - margine - fumetto.width))
        # Se il fumetto non ci sta sopra la testa si appoggia in cima: meglio una
        # coda lunga che una battuta tagliata dal bordo dello schermo.
        fumetto.top = max(margine, fumetto.top)
        if evita is not None and fumetto.colliderect(evita):
            # Prima si prova a scostarlo di fianco a cio' che non deve coprire --
            # il tetto della baita, che e' il disegno che il bambino e' arrivato
            # fin li' per vedere.
            accanto = fumetto.copy()
            accanto.left = evita.right + margine
            if accanto.right <= larghezza - margine:
                fumetto = accanto
            else:
                # Di fianco non ci sta: si sale sopra, dove c'e' solo cielo.
                fumetto.bottom = max(fumetto.height + margine, evita.top - margine)
                fumetto.top = max(margine, fumetto.top)
        raggio = max(10, pad)
        spessore = max(3, pad // 3)
        # Coda: prima il triangolo col suo contorno, poi il riquadro, poi si
        # ricuce il tratto che il bordo del riquadro ha disegnato attraverso la
        # base della coda -- senza, resta una riga nera in mezzo al fumetto.
        base_x = max(fumetto.left + raggio,
                     min(punta[0], fumetto.right - raggio - coda * 2))
        vertici = [(base_x - coda, fumetto.bottom - spessore),
                   (base_x + coda, fumetto.bottom - spessore),
                   (punta[0], min(punta[1], fumetto.bottom + coda * 2))]
        pygame.draw.polygon(superficie, P["cartello"], vertici)
        pygame.draw.polygon(superficie, P["bordo"], vertici, width=spessore)
        pygame.draw.rect(superficie, P["cartello"], fumetto, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], fumetto,
                         width=spessore, border_radius=raggio)
        pygame.draw.rect(superficie, P["cartello"], pygame.Rect(
            base_x - coda + spessore, fumetto.bottom - spessore * 2,
            coda * 2 - spessore * 2, spessore * 3))
        y = fumetto.top + pad + passo // 2
        for riga in righe:
            widget.disegna_testo_centrato(superficie, riga, font, P["testo_accento"],
                                          (fumetto.centerx, y))
            y += passo
        return fumetto

    def fasce_intro(self, size) -> tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
        """Le tre fasce della schermata d'ingresso: (fumetto, Silvia, invito).

        Pubblica perche' la collaudano i test e la stampano le rese: il corpo del
        carattere di quella schermata esce da queste due fasce, non da un numero
        scelto, e sapere dove finiscono e' l'unico modo di verificare che le
        scritte siano cresciute davvero senza accavallarsi.
        """
        larghezza, altezza = size
        self._prepara_asset(size)   # idempotente: le fasce seguono la sagoma
        margine = int(altezza * config.SILVIA_INTRO_MARGINE)
        guida = self._pezzi["saluta_intro"]
        fx, fy = config.SILVIA_INTRO_GUIDA
        silvia = guida.get_rect(midbottom=(int(larghezza * fx), int(altezza * fy)))
        fumetto = pygame.Rect(
            margine, margine,
            int(larghezza * config.SILVIA_FUMETTO_LARGHEZZA),
            max(1, silvia.top - 2 * margine))
        invito = pygame.Rect(
            margine, silvia.bottom + margine,
            larghezza - 2 * margine,
            max(1, altezza - silvia.bottom - 2 * margine))
        return fumetto, silvia, invito

    def font_intro(self, size):
        """I corpi MISURATI della schermata d'ingresso: (fumetto, invito).

        Pubblica perche' la collaudano i test: la richiesta dell'educatrice era
        "ingrandire tutte le scritte nel limite del possibile", e l'unico modo di
        verificare che siano davvero cresciute e' chiedere alla scena il corpo
        che ha scelto, non rifarne il conto nel test.
        """
        fascia_fumetto, _, fascia_invito = self.fasce_intro(size)
        return (
            self._font_fumetto(
                fascia_fumetto, config.SILVIA_FUMETTO_INTRO,
                int(size[0] * config.SILVIA_FUMETTO_LARGHEZZA),
                righe_max=config.SILVIA_INTRO_RIGHE_FUMETTO),
            widget.font_nel_riquadro_avvolto(
                fascia_invito, config.SILVIA_INVITO_INTRO,
                righe_max=config.SILVIA_INTRO_RIGHE_INVITO),
        )

    def _disegna_intro(self, superficie) -> None:
        """Schermata d'ingresso: la guida parla e dice come si comincia.

        Qui il bambino non fa altro (punto 3 della richiesta): nessun focus, nessun
        pulsante, nessuna voce di menu. L'unica cosa che si puo' fare e' la barra
        spaziatrice, e compare scritta solo quando la guida ha finito di parlare --
        cioe' quando la voce comincia a leggerla, dal 29 agosto 2026.

        Le due scritte hanno il corpo MISURATO nelle fasce che restano libere
        (`fasce_intro`), non piu' `font_corpo` e `font_piccolo`: e' la richiesta
        dell'educatrice di ingrandirle "nel limite del possibile", e il limite lo
        dice la misura. La riga di istruzioni che stava in fondo non c'e' piu': il
        suo testo e' passato al pannello della fase "pronti", che si sente anche.
        """
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        _, rect, fascia_invito = self.fasce_intro((larghezza, altezza))
        superficie.blit(self._pezzi["saluta_intro"], rect)
        font, font_invito = self.font_intro((larghezza, altezza))
        # La coda punta alla TESTA, che nel ricalco non sta al centro della sagoma:
        # a sinistra c'e' il braccio alzato che saluta e sposta il rettangolo.
        self._disegna_fumetto(
            superficie, config.SILVIA_FUMETTO_INTRO,
            (rect.left + int(rect.width * 0.58), rect.top),
            rect.top - int(altezza * config.SILVIA_INTRO_MARGINE), font=font)
        if not self.pronta():
            return
        righe = widget.avvolgi(config.SILVIA_INVITO_INTRO, font_invito,
                               fascia_invito.width)
        passo = int(font_invito.get_height() * tema.INTERLINEA)
        alta = (len(righe) - 1) * passo + font_invito.get_height()
        widget.disegna_paragrafo(
            superficie, righe, font_invito, P["accento"], larghezza // 2,
            fascia_invito.centery - alta // 2 + font_invito.get_height() // 2)

    def rettangolo_arrivo(self, size) -> pygame.Rect:
        """Dove finisce a schermo il foglio dell'arrivo, bordi tagliati compresi.

        E' il rettangolo con cui il fondale viene blittato: puo' essere piu' largo
        della finestra (a 4:3 la scena sborda di 170 px per lato), ed e' il sistema
        di riferimento in cui sono espresse `_ARRIVO_*`. Pubblico perche' lo usano
        le rese di controllo e i test: senza, per sapere dove sta Silvia bisogna
        rifare il conto della scena dentro il test, che e' il modo di collaudare
        il test invece della schermata.
        """
        self._prepara_asset(size)
        return self._pezzi["arrivo"].get_rect(center=(size[0] // 2, size[1] // 2))

    def _dentro_arrivo(self, size, frazioni) -> pygame.Rect:
        """Una zona del foglio dell'arrivo, riportata a schermo."""
        scena = self.rettangolo_arrivo(size)
        fx, fy, fw, fh = frazioni
        return pygame.Rect(scena.left + round(fx * scena.width),
                           scena.top + round(fy * scena.height),
                           max(1, round(fw * scena.width)),
                           max(1, round(fh * scena.height)))

    def punto_arrivo(self, size, frazioni) -> tuple[int, int]:
        """Un punto del foglio dell'arrivo, riportato a schermo.

        Pubblico perche' serve al test del fumetto: la coda deve puntare alla testa
        di Silvia, e dove sta la testa lo sa il disegno, non il test.
        """
        scena = self.rettangolo_arrivo(size)
        return (scena.left + round(frazioni[0] * scena.width),
                scena.top + round(frazioni[1] * scena.height))

    def fasce_rifugio(self, size):
        """Le tre zone della schermata d'arrivo: (Silvia, baita, fascia invito).

        Le prime due sono disegnate dentro il foglio e qui si leggono soltanto:
        servono al fumetto, che punta alla testa di Silvia e non deve coprire il
        rifugio. La terza e' la striscia libera SOTTO i piedi di Silvia, ed e'
        quella in cui si misura il corpo dell'invito a ripartire -- la richiesta
        di Riccardo era "ingrandiscilo un po', senza coprire Silvia", e il limite
        lo dice la misura invece di un numero scelto.

        Pubblica perche' la collaudano i test: che l'invito non le finisca addosso
        va verificato a piu' proporzioni, non guardato a una sola.
        """
        larghezza, altezza = size
        guida = self._dentro_arrivo(size, _ARRIVO_GUIDA)
        baita = self._dentro_arrivo(size, _ARRIVO_BAITA)
        margine = int(altezza * config.SILVIA_INTRO_MARGINE)
        invito = pygame.Rect(
            margine, guida.bottom + margine,
            larghezza - 2 * margine,
            max(1, altezza - guida.bottom - 2 * margine))
        return guida, baita, invito

    def font_rifugio(self, size):
        """Il corpo MISURATO dell'invito a ripartire.

        Pubblico per lo stesso motivo di `font_intro`: l'unico modo di verificare
        che la scritta sia cresciuta davvero e' chiedere alla scena il corpo che
        ha scelto.
        """
        _, _, fascia = self.fasce_rifugio(size)
        return self._font_pannello(fascia, config.SILVIA_INVITO_RIFUGIO)

    def _disegna_rifugio(self, superficie) -> None:
        """Arrivo al rifugio: la guida si complimenta e si riparte piu' veloci.

        La scena e' un foglio solo -- rifugio, prato, monti e Silvia che saluta --
        e il codice ci posa sopra due sole cose: il fumetto della battuta e il
        pannello con l'invito a ripartire.
        """
        size = superficie.get_size()
        sfondo = self._pezzi["arrivo"]
        superficie.blit(sfondo, self.rettangolo_arrivo(size))
        guida, baita, fascia = self.fasce_rifugio(size)
        testa_x, _ = self.punto_arrivo(size, _ARRIVO_TESTA)
        # Il fumetto sta nel CIELO, a destra della baita, e `evita=baita` glielo
        # garantisce: sopra il tetto coprirebbe proprio il disegno che il bambino e'
        # arrivato fin li' per vedere (segnalazione di Riccardo, due volte). La coda
        # scende verso la testa di Silvia, che e' li' sotto.
        self._disegna_fumetto(
            superficie, config.SILVIA_FUMETTO_RIFUGIO,
            (testa_x, guida.top), guida.top - int(size[1] * 0.02),
            larghezza_max=config.SILVIA_FUMETTO_LARGHEZZA_RIFUGIO,
            evita=baita)
        if not self.pronta():
            return
        # L'invito compare SOLO a battuta finita (punto 9 della richiesta). La
        # scenografia occupa tutta la finestra, quindi non c'e' una fascia di fondo
        # su cui scriverlo: si posa su un pannello pieno, che la regola del progetto
        # ammette -- vieta il testo NUDO sopra un'illustrazione, non un cartello.
        # Il pannello sta nella striscia sotto i piedi di Silvia e ci si allarga
        # quanto puo': non la copre perche' non arriva dove sta lei.
        self._disegna_pannello(superficie, config.SILVIA_INVITO_RIFUGIO,
                               fascia.centery,
                               font=self._font_pannello(
                                   fascia, config.SILVIA_INVITO_RIFUGIO))

    def _font_pannello(self, fascia: pygame.Rect, testo: str, *,
                       frazione: float = 0.96):
        """Il corpo piu' grande con cui il PANNELLO INTERO sta dentro `fascia`.

        "Intero" vuol dire con i suoi margini: e' il pannello a dover stare nella
        striscia, non le sue righe, e misurare solo il testo lo faceva sbordare
        dei due `pad`. La formula e' la stessa di `_disegna_pannello`, ed e' qui
        che deve restare l'unica: se il pannello cambia forma, il corpo la segue.
        """
        righe = testo.split("\n")
        px = max(12, fascia.height)
        while px > 12:
            font = tema.crea_font(px)
            pad = max(8, int(font.get_height() * config.SILVIA_FUMETTO_MARGINE))
            passo = int(font.get_height() * tema.INTERLINEA)
            larga = max(font.size(r)[0] for r in righe) + pad * 2
            alta = passo * len(righe) + pad * 2
            if larga <= fascia.width * frazione and alta <= fascia.height:
                return font
            px -= 2
        return tema.crea_font(12)

    def _disegna_pannello(self, superficie, testo: str, centro_y: int, *,
                          font: pygame.font.Font | None = None,
                          centro_x: int | None = None) -> pygame.Rect:
        """Una o piu' righe su un pannello pieno, leggibili sopra la scenografia.

        Il fondo e' la carta crema di `cartello`, la stessa del cartellino delle
        parole e del fumetto della guida (richiesta di Riccardo, 29 agosto 2026:
        prima era il giallo di `accento`, poi bianco, infine "tutto color crema" --
        all'arrivo il pannello e il fumetto si vedono insieme e due carte diverse
        si leggevano come due cose diverse). Nero sul crema fa 18,4:1, contro i
        13,0:1 del giallo: sulle due scritte piu' lunghe del gioco quel salto si
        vede.
        """
        P = tema.PALETTE_GIOCO
        larghezza = superficie.get_width()
        font = font or self.app.font_piccolo
        righe = testo.split("\n")
        pad = max(8, int(font.get_height() * config.SILVIA_FUMETTO_MARGINE))
        passo = int(font.get_height() * tema.INTERLINEA)
        pannello = pygame.Rect(0, 0,
                               max(font.size(r)[0] for r in righe) + pad * 2,
                               passo * len(righe) + pad * 2)
        pannello.center = (larghezza // 2 if centro_x is None else centro_x,
                           centro_y)
        # Mai oltre il bordo basso: su una finestra piu' bassa di 16:9 l'ultima riga
        # finiva tagliata a meta'.
        pannello.bottom = min(pannello.bottom,
                              superficie.get_height() - max(6, pad // 2))
        raggio = max(8, pad)
        pygame.draw.rect(superficie, P["cartello"], pannello, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], pannello, width=max(3, pad // 3),
                         border_radius=raggio)
        y = pannello.top + pad + passo // 2
        for riga in righe:
            widget.disegna_testo_centrato(superficie, riga, font, P["testo_accento"],
                                          (pannello.centerx, y))
            y += passo
        return pannello

    def _disegna_finito(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        record = self.punteggio
        if self.app.profilo_attivo is not None:
            record = self.app.profilo_attivo.record_massimo(NOME_GIOCO)
        guida = self._pezzi["saluta_finito"]
        superficie.blit(guida, guida.get_rect(midtop=(larghezza // 2, int(altezza * 0.11))))
        widget.disegna_testo_centrato(superficie, self.titolo_fine(),
                                      self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Parole scritte: {self.totali}",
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
def _misura_cover(riquadro, *, foglio=None) -> tuple[int, int]:
    """La scena scalata per COPRIRE `riquadro` senza deformarsi.

    Si scala al massimo dei due rapporti e l'eccesso esce dai lati: il sentiero e
    il rifugio stanno al centro dei rispettivi fogli, quindi non si perde niente di
    quello che conta. `foglio` da' le proporzioni da tenere; senza, sono quelle
    della SCENA ritagliata dal foglio del sentiero, non del foglio intero.
    """
    if foglio is None:
        foglio = (_SCENA_SENTIERO[2] * _FOGLIO_SENTIERO_MISURA[0],
                  _SCENA_SENTIERO[3] * _FOGLIO_SENTIERO_MISURA[1])
    larga, alta = foglio
    scala = max(riquadro[0] / larga, riquadro[1] / alta)
    return (max(2, round(larga * scala)), max(2, round(alta * scala)))


def _fondale(nome_file: str, ruoli: dict, palette: dict, misura, chiave: str,
             colore_buchi, *,
             scena: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)
             ) -> pygame.Surface:
    """Un foglio a scena intera, gia' composto su fondo opaco.

    In questi due fogli il bianco non e' una tinta ma un BUCO — le nuvole nel
    sentiero, le cime innevate nel rifugio — e i buchi TOCCANO il bordo del foglio.
    `grafica.chiudi_fori` per costruzione butta via tutto cio' che tocca il bordo
    (li' presume ci sia lo sfondo), quindi non li richiuderebbe: le nuvole
    resterebbero trasparenti e sotto si vedrebbe il fondo della scena.

    Comporre il foglio sopra una superficie piena costa una `fill()` invece di una
    passata di maschere, e in cambio il fondale esce **opaco**: si blitta senza
    alpha, che su una superficie grande quanto il campo e' la differenza che conta.

    `scena` e' la porzione di foglio che serve, in frazioni del foglio. Serve al
    sentiero, che e' il ricalco del mock INTERO della schermata e si porta dentro
    anche l'intestazione e i pulsanti: per avere la scena grande `misura` il foglio
    si rasterizza piu' grande in proporzione e poi si ritaglia. Rasterizzare
    grande e ritagliare, invece di ritagliare e scalare, e' quello che tiene i
    bordi netti: su un'immagine gia' scalata il ritaglio si porta dietro l'alone.
    """
    fx, fy, fw, fh = scena
    intero = (max(2, round(misura[0] / fw)), max(2, round(misura[1] / fh)))
    angolo = (max(0, min(round(fx * intero[0]), intero[0] - misura[0])),
              max(0, min(round(fy * intero[1]), intero[1] - misura[1])))
    # L'ANGOLO del ritaglio va nella chiave di cache, e non basta che ci sia gia'
    # la misura del foglio: `grafica.foglio` mette in chiave i NOMI dei ritagli,
    # non i loro rettangoli, quindi due scene diverse dello stesso foglio alla
    # stessa misura si ritroverebbero il pezzo l'una dell'altra, in silenzio. E' la
    # trappola piu' ricorrente del progetto, e qui si chiude sul posto invece di
    # lasciarla in mano a chi chiama.
    pezzi = grafica.foglio(nome_file, ruoli, palette,
                           {"scena": (*angolo, *misura)}, intero,
                           chiave_palette=f"{chiave}-{angolo[0]}x{angolo[1]}")
    fondo = pygame.Surface(misura)
    fondo.fill(colore_buchi)
    fondo.blit(pezzi["scena"], (0, 0))
    return fondo.convert()


def _carica_saluta() -> pygame.Surface:
    """La guida che saluta, dal foglio gia' nel repo.

    I colori restano l'ECCEZIONE della guida (tema.PALETTE_GUIDA) e non passano dai
    ruoli del gioco: e' un tributo all'educatrice e tiene le tinte del disegno
    originale. Nella palette monocromatica i colori se ne vanno lo stesso, come per
    ogni altra illustrazione.
    """
    G = tema.palette_guida()
    pezzi = grafica.foglio(
        _FOGLIO_SALUTA, _RUOLI_SALUTA, G, _RITAGLI_SALUTA, _FOGLIO_SALUTA_MISURA,
        chiave_palette=tema.chiave_guida(),
        con_fori=tuple(_RITAGLI_SALUTA), colore_fori=G["canottiera"],
    )
    return pezzi["guida"]


def _carica_passi() -> list[pygame.Surface]:
    """Le pose del ciclo di passo, gia' nell'ordine in cui vanno mostrate.

    I ritagli hanno tutti la stessa misura e sono centrati sullo zaino, quindi le
    superfici che escono di qui si possono ancorare col `midbottom` senza che il
    corpo scivoli di lato da un fotogramma all'altro.
    """
    G = tema.palette_guida()
    pezzi = grafica.foglio(
        _FOGLIO_PASSI, _RUOLI_PASSI, G, _RITAGLI_PASSI, _FOGLIO_PASSI_MISURA,
        chiave_palette=f"silvia-passi-{tema.chiave_guida()}",
        # I fori sono la canottiera, che il ricalco ha lasciato trasparente come
        # ogni altro bianco. Niente `ripulisci`: i tre ritagli non si toccano e
        # nessuno pesca inchiostro del vicino (misurato).
        con_fori=tuple(_RITAGLI_PASSI), colore_fori=G["canottiera"],
    )
    return [pezzi[nome] for nome in _CICLO_PASSI]
