"""Test dell'orologio dello stack di scene (`main.App.push`/`pop`).

Le decisioni chiuse e le regole sempre valide stanno in `CLAUDE.md`.
"""
import os
import time

from main import App


class _SceneLenta:
    """Una scena il cui `entra()` impiega un tempo misurabile a caricare
    qualcosa -- come fa `PiccoloArrampicatore.entra()` al primo ingresso
    (~2,4 s per sette fogli), ma qui bastano pochi millisecondi: quello che
    conta e' che il tempo passi DAVVERO, non che sia lungo."""

    def __init__(self, secondi: float) -> None:
        self._secondi = secondi
        self.uscita_chiamata = False

    def entra(self) -> None:
        time.sleep(self._secondi)

    def esce(self) -> None:
        self.uscita_chiamata = True

    def aggiorna(self, dt: float) -> None:
        pass

    def disegna(self, superficie) -> None:
        pass


def test_push_scarta_il_tempo_speso_in_entra():
    """`entra()` gira FRA due `clock.tick()` di `esegui()`: se carica asset
    pesanti, quel tempo si accumulerebbe nel `dt` del fotogramma successivo
    invece di sparire. E' cosi' che il primo dialogo della parete veniva
    interrotto a meta' (segnalato da Riccardo, 2 settembre 2026, "non succede
    sempre pero'" -- solo al primo ingresso nel gioco, quando gli asset non
    sono ancora in cache): un timer avviato dentro `entra()` riceveva un `dt`
    gonfiato dal tempo di caricamento e scattava subito.

    Il test simula il caso con un `entra()` che dorme 60 ms: senza lo scarto
    del `tick()` in piu', il PROSSIMO `clock.tick()` (quello che `esegui()`
    farebbe al giro dopo) misurerebbe anche quei 60 ms.
    """
    app = App(schermo_intero=False, dimensione=(320, 240))
    app.clock.tick()  # punto di partenza pulito

    app.push(_SceneLenta(0.06))

    dt_ms = app.clock.tick()
    assert dt_ms < 30, (
        f"il dt del fotogramma dopo push() e' {dt_ms} ms: si e' portato "
        "dietro il tempo speso in entra()"
    )


def test_pop_scarta_anche_lui_il_tempo_speso_in_entra():
    """Stessa protezione al rientro: `pop()` richiama `entra()` sulla scena
    sottostante, e quel tempo va scartato allo stesso modo."""
    app = App(schermo_intero=False, dimensione=(320, 240))
    app.push(_SceneLenta(0.0))
    app.clock.tick()

    app.push(_SceneLenta(0.06))
    app.pop()

    dt_ms = app.clock.tick()
    assert dt_ms < 30, (
        f"il dt del fotogramma dopo pop() e' {dt_ms} ms: si e' portato "
        "dietro il tempo speso in entra()"
    )


class ScenaPercorso:
    """Il NOME conta: era una delle due schermate "hub" su cui il vecchio
    `_aggiorna_pausa` sceglieva di impilare il promemoria (l'altra era
    `ScenaProfilo`), e la condizione era scritta su `type(...).__name__`."""

    def entra(self) -> None:
        pass

    def esce(self) -> None:
        pass

    def aggiorna(self, dt: float) -> None:
        pass

    def disegna(self, superficie) -> None:
        pass


def test_il_promemoria_pausa_non_esce_mai():
    """Nessuna schermata "Facciamo una pausa!" si impila piu', mai.

    Decisione di Riccardo (10 settembre 2026): il messaggio non deve uscire piu'.
    Il promemoria arrivava dopo `DURATA_SESSIONE_MIN` minuti (12) e poi ogni sei;
    qui ne passa un'ora simulata, con un profilo attivo e proprio la schermata su
    cui il vecchio codice aspettava di comparire.

    Il codice archiviato sta in `archivio/scena_pausa.py`.
    """
    app = App(schermo_intero=False, dimensione=(320, 240))
    app.profilo_attivo = object()  # basta che non sia None: era l'unica guardia
    app.push(ScenaPercorso())
    profondita = len(app._stack)

    for _ in range(60):  # 60 giri da un minuto = un'ora di sessione
        app.aggiorna(60.0)

    assert len(app._stack) == profondita, (
        "qualcosa si e' impilato durante la sessione: e' tornato il promemoria pausa"
    )
    assert isinstance(app.scena_attiva, ScenaPercorso)


# --- finestra ridimensionabile (Impostazioni -> Schermo, 11 settembre 2026) ---
#
# In modalita' finestra l'app gira con il flag RESIZABLE, che non e' una scelta:
# senza, `Window.maximize()` non fa niente (misurato su SDL 2.32.10). Il prezzo
# e' che la finestra si puo' anche trascinare, e che arriva un VIDEORESIZE.
#
# Quello che si romperebbe in silenzio: TRE righe di main.py leggono
# `self.altezza`, presa una volta all'avvio -- `_prepara_font` e
# `_rect_indietro`. Tutto il resto del progetto (284 letture fra ui/ e giochi/)
# ricalcola il layout dalla superficie a ogni fotogramma e si adatta da solo.
# Senza `_ridimensiona` il testo resterebbe alla misura di partenza dentro una
# finestra di un'altra misura, e non e' un caso di nicchia: il primo VIDEORESIZE
# lo manda `maximize()` a ogni avvio in finestra.
import config  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from ui import tema  # noqa: E402


def test_il_resize_rifa_i_font_sulla_nuova_altezza():
    app = App(schermo_intero=False, dimensione=(1280, 720))
    prima = app.font_titolo.get_height()

    app._ridimensiona((1280, 1000))

    assert app.altezza == 1000
    assert app.font_titolo.get_height() > prima, (
        "i font sono rimasti alla misura di partenza: la finestra e' cresciuta "
        "del 39% e il testo no"
    )


def test_il_resize_rifa_anche_il_pulsante_indietro():
    """`_rect_indietro` e' l'altra riga che legge `self.altezza`. Non cade
    niente se resta indietro: il pulsante si disegna solo piccolo, e sopra una
    zona sensibile che non e' piu' dove si vede."""
    app = App(schermo_intero=False, dimensione=(1280, 720))
    prima = app._rect_indietro().height

    app._ridimensiona((1280, 1000))

    assert app._rect_indietro().height > prima


def test_la_finestra_non_scende_sotto_il_minimo():
    """Non e' un layout minimo -- le schermate sono frazioni e si
    rimpiccioliscono senza rompersi -- e' la soglia sotto cui l'app smette di
    essere usabile da un ipovedente."""
    app = App(schermo_intero=False, dimensione=(1280, 720))

    app._ridimensiona((200, 150))

    assert app.altezza == config.ALTEZZA_MINIMA_FINESTRA
    assert app.schermo.get_width() >= config.LARGHEZZA_MINIMA_FINESTRA
    assert app.schermo.get_height() == config.ALTEZZA_MINIMA_FINESTRA


def test_l_evento_videoresize_arriva_a_ridimensiona():
    """Il ramo in `gestisci_eventi`: se mancasse, l'evento finirebbe alla scena
    attiva, che non sa cosa farsene, e i font non si rifarebbero mai."""
    app = App(schermo_intero=False, dimensione=(1280, 720))

    app.gestisci_eventi([pygame.event.Event(pygame.VIDEORESIZE, size=(1280, 1000))])

    assert app.altezza == 1000


def test_il_resize_non_arriva_alla_scena():
    """Le scene rileggono le misure da sole: un VIDEORESIZE che le raggiungesse
    sarebbe solo un evento da ignorare in dieci posti diversi."""
    class ScenaSpia:
        def __init__(self):
            self.eventi = []

        def entra(self): pass
        def esce(self): pass
        def aggiorna(self, dt): pass
        def disegna(self, superficie): pass

        def gestisci_evento(self, evento):
            self.eventi.append(evento.type)

    app = App(schermo_intero=False, dimensione=(1280, 720))
    spia = ScenaSpia()
    app.push(spia)

    app.gestisci_eventi([pygame.event.Event(pygame.VIDEORESIZE, size=(1280, 1000))])

    assert spia.eventi == []


# --- la geometria "ripristinata" (difetto segnalato l'11 settembre 2026) ------
#
# Riccardo: "schiaccio il bottone in mezzo, la schermata si ingrandisce e non
# riesco piu' a rimpicciolire coi pulsanti". Misurato con una sonda: la finestra
# nasceva con `set_mode(desktop, RESIZABLE)`, e quella misura e' la geometria che
# Windows ricorda come RIPRISTINATA. Ma un'area client grande quanto il desktop,
# PIU' la barra del titolo, nello schermo non ci sta:
#
#     massimizzata   client 1600x829  posizione (0, 23)
#     ripristinata   client 1600x900  posizione (0,  0)   <-- piu' GRANDE
#
# Ripristinare quindi ingrandiva, e spingeva la barra del titolo fuori dallo
# schermo: i pulsanti diventavano irraggiungibili. Trascinando il bordo a mano si
# risolveva, perche' cosi' si imposta una geometria ripristinata nuova.
#
# L'invariante che lo impedisce: la misura di partenza deve lasciare posto alla
# barra del titolo, cioe' essere STRETTAMENTE piu' piccola del desktop.
# La regola vale su ogni desktop in cui la frazione dell'80% resta sopra il
# pavimento dei minimi, cioe' su ogni schermo vero. Sotto -- 1024x600 e meno --
# comanda il pavimento e l'altezza torna quella del desktop: e' una scelta
# dichiarata, fissata da `test_su_un_desktop_minuscolo_vince_il_minimo`, e il
# difetto dei pulsanti irraggiungibili li' si ripresenterebbe.
DESKTOP_VERI = [(1920, 1080), (1600, 900), (1366, 768), (1280, 1024),
                (1280, 800), (1024, 768)]


@pytest.mark.parametrize("desktop", DESKTOP_VERI)
def test_la_finestra_ripristinata_lascia_posto_alla_barra_del_titolo(desktop):
    larghezza, altezza = App._misura_finestra_ripristinata(desktop)
    assert altezza < desktop[1], (
        f"su un desktop {desktop} la finestra ripristinata e' alta {altezza}: "
        "con la barra del titolo esce dallo schermo e i pulsanti spariscono"
    )
    assert larghezza <= desktop[0]


@pytest.mark.parametrize("desktop", DESKTOP_VERI)
def test_la_finestra_ripristinata_resta_sopra_i_minimi(desktop):
    larghezza, altezza = App._misura_finestra_ripristinata(desktop)
    assert larghezza >= config.LARGHEZZA_MINIMA_FINESTRA
    assert altezza >= config.ALTEZZA_MINIMA_FINESTRA


def test_su_un_desktop_minuscolo_vince_il_minimo():
    """Sotto gli 800x600 le due regole non possono valere insieme: comanda la
    soglia di usabilita', non l'estetica della finestra. Nessuno schermo vero e'
    cosi' piccolo, ma la funzione non deve tornare una finestra da 400 px."""
    larghezza, altezza = App._misura_finestra_ripristinata((640, 480))
    assert (larghezza, altezza) == (config.LARGHEZZA_MINIMA_FINESTRA,
                                    config.ALTEZZA_MINIMA_FINESTRA)


# --- la modalita' si applica A CALDO (11 settembre 2026) ---------------------
#
# Il primo giro rimandava alla prossima apertura, ed era una rinuncia presa senza
# misurare. Riccardo l'ha provata e si aspettava il cambio immediato. Misurato
# poi sul codice vero: dopo il passaggio il disegno e' pixel-identico a una resa
# pulita alla stessa misura (0 differenze su 83.200 campionati) e la velocita' non
# cambia (0,93 ms contro 0,96), quindi le superfici `convert_alpha` in cache
# reggono il cambio di display e non c'e' niente da svuotare.
#
# Quello che si romperebbe in silenzio: `applica_schermo` che cambia il display e
# si dimentica `self.altezza` o i font. Non cade niente -- si continua a disegnare
# col corpo della modalita' precedente dentro una finestra di un'altra misura.


def test_imposta_schermo_applica_subito_e_non_aspetta_il_riavvio():
    """E' il difetto segnalato da Riccardo: sceglieva "Finestra" e non succedeva
    niente fino alla riapertura."""
    app = App(schermo_intero=False, dimensione=(1280, 720))
    applicate = []
    app.applica_schermo = lambda intero: applicate.append(intero)

    app.imposta_schermo(False)

    assert applicate == [False], "la scelta e' stata solo salvata, non applicata"
    assert app.impostazioni.schermo_intero is False


def test_applica_schermo_rifa_altezza_e_font():
    """Le tre righe che congelano la geometria stanno in main.py: se
    `applica_schermo` non le rimettesse a posto, il testo resterebbe al corpo
    della modalita' precedente."""
    app = App(schermo_intero=False, dimensione=(1280, 720))

    app.applica_schermo(True)   # -> schermo intero

    assert app.altezza == app.schermo.get_height()
    atteso = tema.crea_font(tema.px_da_frazione(app.altezza, config.FRAZIONE_FONT_TITOLO))
    assert app.font_titolo.get_height() == atteso.get_height()


def test_applica_schermo_va_nei_due_versi():
    app = App(schermo_intero=False, dimensione=(1280, 720))
    app.applica_schermo(True)
    intero = app.schermo.get_size()
    app.applica_schermo(False)
    finestra = app.schermo.get_size()
    assert app.altezza == app.schermo.get_height()
    assert intero and finestra  # il set_mode e' riuscito in tutti e due i versi


def test_la_strada_per_massimizzare_esiste_ancora():
    """`from_display_module()` e' DEPRECATA: quando sparira', questo test cade.

    E' l'unico modo di arrivare alla `Window` di un display aperto con
    `pygame.display.set_mode`, e `_apri_finestra_massimizzata` la avvolge in un
    `except` largo -- giusto, perche' una finestra non massimizzata vale molto
    piu' di un avvio fallito. Il prezzo e' che il giorno in cui il metodo viene
    rimosso non cade niente: l'app si apre in finestra PICCOLA sul computer
    dell'educatrice, in silenzio, e nessuno lo scopre finche' non lo vede.

    Questo test converte quel silenzio in una caduta: se un aggiornamento di
    pygame-ce toglie il metodo (o `maximize`, o `restore`, o `position`), si
    scopre qui e non li'. Il modo di sistemarlo, quel giorno, e' scritto nel
    docstring di `main.App._apri_finestra_massimizzata`.
    """
    assert hasattr(pygame, "Window"), "pygame.Window non c'e' piu'"
    for nome in ("from_display_module", "maximize", "restore"):
        assert hasattr(pygame.Window, nome), f"pygame.Window.{nome} non c'e' piu'"

    finestra = pygame.Window.from_display_module()
    assert isinstance(finestra, pygame.Window)
    # `position` e' un attributo scrivibile, non un metodo: se diventasse di sola
    # lettura la finestra nascerebbe in un angolo invece che centrata.
    finestra.position = finestra.position


# --- la finestra si dipinge PRIMA di caricare -----------------------------------
def test_lo_schermo_e_gia_dipinto_quando_comincia_il_caricamento(monkeypatch):
    """Fra il `set_mode` e il primo `flip()` del ciclo passa tutto il
    caricamento -- lezioni, mixer, clip, profili, illustrazioni della prima
    scena: 4,7 s misurati da sorgente, di piu' dall'exe. In quei secondi la
    finestra esiste e nessuno le ha mai disegnato dentro, quindi Windows mostra
    la memoria video com'e': quasi tutta a zero (nera) con dentro i frammenti di
    quello che c'era prima. Sono i rettangoli bianchi visti da Riccardo il
    12 settembre 2026 -- niente di rotto, ma niente di voluto.

    Il test guarda lo schermo nel momento in cui il caricamento COMINCIA
    (`carica_lezioni` e' la prima cosa pesante) e pretende di trovarci gia' il
    fondo della palette e la scritta d'attesa.

    La palette col fondo bianco non e' un vezzo: una superficie appena creata e'
    nera, cioe' proprio il fondo della palette di default, e il test passerebbe
    anche senza riempimento.
    """
    import main as _main
    from core import impostazioni

    fondo = tema.PALETTE["nero_bianco"]["sfondo"]
    primario = tema.PALETTE["nero_bianco"]["primario"]
    percorso = impostazioni.salva(impostazioni.Impostazioni(palette="nero_bianco"))

    visto: dict = {}
    vero = _main.carica_lezioni

    def spia():
        s = pygame.display.get_surface()
        visto["angolo"] = s.get_at((2, 2))[:3]
        meta = s.get_height() // 2
        visto["riga"] = {s.get_at((x, meta))[:3] for x in range(s.get_width())}
        return vero()

    monkeypatch.setattr(_main, "carica_lezioni", spia)
    try:
        App(schermo_intero=False, dimensione=(1280, 720))
    finally:
        percorso.unlink()
        tema.applica_palette(impostazioni.PALETTE_DEFAULT)

    assert visto, "carica_lezioni non e' stata chiamata: la spia non ha visto niente"
    assert visto["angolo"] == fondo, "lo schermo non e' stato riempito col fondo della palette"
    assert primario in visto["riga"], "la scritta d'attesa non c'era"


# --- la scala di Windows (H-0002 della biblioteca, 14 ottobre 2026) ------------
def test_la_scala_di_windows_si_dichiara_prima_di_aprire_lo_schermo(monkeypatch):
    """Senza dichiarazione Windows ingrandisce l'app come una fotografia, e le
    scritte vengono sfocate.

    Misurato il 14 ottobre 2026 con la scala di Windows al 150% su uno schermo
    2560x1440: l'app vedeva un desktop di 1707x960, disegnava a quella misura e
    Windows la stirava di una volta e mezza. Nel campione di righe bianche e nere
    larghe un pixel, il 100% dei pixel usciva grigio, in finestra e a schermo
    intero; con la dichiarazione lo 0%. Riccardo, guardando l'app vera:
    "leggermente sfuocata" la prima, "nitida" la seconda.

    SDL legge l'impostazione quando si accende il video, cioe' in
    `pygame.init()`: messa dopo non conta piu' niente. Per questo la spia guarda
    l'ambiente nel momento in cui `pygame.init` viene chiamata, e non dopo che
    l'app e' partita. Il driver finto dei test la ignora: qui si collauda
    l'ordine, l'effetto l'ha misurato la prova sullo schermo vero.
    """
    import main as _main

    monkeypatch.delenv("SDL_WINDOWS_DPI_AWARENESS", raising=False)
    visto: list = []
    vero_init = _main.pygame.init

    def init_spia():
        visto.append(os.environ.get("SDL_WINDOWS_DPI_AWARENESS"))
        return vero_init()

    monkeypatch.setattr(_main.pygame, "init", init_spia)
    App(schermo_intero=False, dimensione=(320, 240))

    assert visto, "pygame.init non e' stata chiamata: la spia non ha visto niente"
    assert visto[0] == config.SCALA_WINDOWS_SDL, (
        "quando si accende il video l'app non ha ancora detto a Windows come "
        f"gestire la scala (trovato: {visto[0]!r})"
    )


def test_la_dichiarazione_della_scala_si_puo_scavalcare(monkeypatch):
    """Chi la imposta da fuori (per confrontare, o se un giorno servisse
    spegnerla su un computer) vince sull'app: e' un `setdefault`, non un
    assegnamento."""
    monkeypatch.setenv("SDL_WINDOWS_DPI_AWARENESS", "unaware")
    App(schermo_intero=False, dimensione=(320, 240))
    assert os.environ["SDL_WINDOWS_DPI_AWARENESS"] == "unaware"


# --- il tempo si ferma senza fuoco (H-0001 della biblioteca, 14 ottobre 2026) --
def _gira(app, secondi: float) -> None:
    """Il ciclo di `App.esegui()` senza orologio: eventi in coda, poi `aggiorna`."""
    for _ in range(int(secondi * 60)):
        app.gestisci_eventi(pygame.event.get())
        app.aggiorna(1 / 60)


def _aquila_in_gioco():
    from giochi.aquila import VoloAquila

    app = App(schermo_intero=False, dimensione=(1280, 720))
    gioco = VoloAquila(app, 4)
    app.push(gioco)
    gioco.fase = "gioca"
    pygame.event.clear()
    return app, gioco


@pytest.mark.parametrize("evento", [pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED])
def test_senza_fuoco_il_gioco_non_toglie_vite(evento):
    """Il tasto Windows premuto per sbaglio, o l'educatrice che passa a un altro
    programma: i tasti non arrivano piu' all'app, ma fino al 14 ottobre 2026 il
    gioco continuava a correre e ogni lettera scaduta toglieva una vita.
    Misurato: aquila 5 -> 2 vite in 15 s con la finestra ridotta a icona (SDL
    manda gli eventi e non ferma il ciclo), e Riccardo col tasto Windows,
    in finestra e a schermo intero: "perdo 2 vite".

    La seconda meta' conta quanto la prima: al ritorno il gioco deve RIPARTIRE,
    se no il rimedio sarebbe un'app ferma per sempre.
    """
    app, gioco = _aquila_in_gioco()
    pygame.event.post(pygame.event.Event(evento))
    _gira(app, 15)
    assert gioco.vite == config.AQUILA_VITE, (
        f"senza fuoco l'aquila e' scesa a {gioco.vite} vite su {config.AQUILA_VITE}"
    )

    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSGAINED))
    _gira(app, 15)
    assert gioco.vite < config.AQUILA_VITE, "tornato il fuoco, il gioco non e' ripartito"


def test_il_cambio_di_modalita_a_caldo_non_ferma_il_tempo():
    """Misurato su Windows vero: passare fra finestra e schermo intero dalle
    Impostazioni manda solo WINDOWRESTORED, mai un "fuoco perso". Se un giorno
    il fermo si attaccasse anche a quello, il gioco si fermerebbe a ogni cambio
    di modalita' senza un "fuoco preso" che lo faccia ripartire."""
    app, gioco = _aquila_in_gioco()
    pygame.event.post(pygame.event.Event(pygame.WINDOWRESTORED))
    _gira(app, 15)
    assert gioco.vite < config.AQUILA_VITE, "un WINDOWRESTORED ha fermato il gioco"


# --- un tetto al tempo di un fotogramma (H-0005 della biblioteca, 14 ottobre 2026)
def test_una_fermata_dell_app_non_arriva_intera_al_gioco():
    """Se l'app resta ferma, il primo `clock.tick` dopo misura tutto quel tempo.
    Misurato su Windows vero: aquila congelata 5 s -> dt 5,018 s e una vita persa
    in un colpo solo. Il test gira il ciclo VERO (`App.esegui`) con una scena che
    al primo fotogramma si ferma mezzo secondo, e guarda il dt del secondo."""

    class _ScenaCheSiFerma:
        def __init__(self, app):
            self.app = app
            self.dt: list[float] = []

        def entra(self): pass
        def esce(self): pass
        def gestisci_evento(self, evento): pass
        def disegna(self, superficie): pass
        def mostra_indietro(self): return False

        def aggiorna(self, dt):
            self.dt.append(dt)
            if len(self.dt) == 1:
                time.sleep(0.5)
            else:
                self.app.in_esecuzione = False

    app = App(schermo_intero=False, dimensione=(320, 240))
    scena = _ScenaCheSiFerma(app)
    app.push(scena)
    try:
        app.esegui()  # finisce con pygame.quit()
    finally:
        tema.crea_font.cache_clear()  # sopravvive a pygame.quit (vedi CLAUDE.md)
    assert scena.dt[1] <= config.DT_MASSIMO_S, (
        f"dopo una fermata di 0,5 s il gioco ha ricevuto dt = {scena.dt[1]:.3f} s"
    )


def test_con_un_altra_copia_aperta_non_si_apre_niente(monkeypatch):
    """R9: la seconda copia esce prima di aprire la finestra."""
    import main
    from core import percorsi_utente

    def _non_deve_partire(*a, **k):
        raise AssertionError("la seconda copia ha aperto l'app")

    monkeypatch.setattr(percorsi_utente, "prendi_lucchetto", lambda: False)
    monkeypatch.setattr(main, "App", _non_deve_partire)
    assert main.main() == 0


# --- un tasto tenuto premuto (R4, pacchetto 1 del piano di ottobre) ----------
def _tasto(chiave, testo=None):
    """Gli eventi di una pressione: il KEYDOWN e, se il tasto scrive, il suo
    carattere. La ripetizione automatica di Windows manda SOLO il carattere."""
    eventi = [pygame.event.Event(pygame.KEYDOWN, key=chiave, mod=0, unicode=testo or "",
                                 scancode=0)]
    if testo is not None:
        eventi.append(pygame.event.Event(pygame.TEXTINPUT, text=testo))
    return eventi


def _ripetizioni(testo, quante):
    return [pygame.event.Event(pygame.TEXTINPUT, text=testo) for _ in range(quante)]


def test_un_tasto_tenuto_premuto_toglie_una_vita_sola():
    """Il caso del revisore: tasto sbagliato tenuto giu' per un secondo, cioe'
    una pressione e una trentina di caratteri ripetuti. Prima: 5 vite perse."""
    app, gioco = _aquila_in_gioco()
    for _ in range(600):  # finche' un pulcino non chiede la sua lettera
        if gioco.pulcino is not None and gioco.carattere:
            break
        app.aggiorna(1 / 60)
    assert gioco.carattere, "nessun pulcino in 10 s: il test non prova niente"
    sbagliato = "z" if gioco.carattere != "z" else "x"
    app.gestisci_eventi(_tasto(pygame.K_z, sbagliato) + _ripetizioni(sbagliato, 30))
    assert gioco.vite == config.AQUILA_VITE - 1


def test_tasti_diversi_in_fila_passano_tutti():
    """Il filtro non deve mangiare la digitazione veloce, ne' i caratteri che
    vogliono un modificatore: MAIUSC+a e ALT GR+o' (la @)."""
    ricevuti = []

    class _Registra:
        def entra(self): pass
        def esce(self): pass
        def aggiorna(self, dt): pass
        def disegna(self, s): pass
        def mostra_indietro(self): return False
        def gestisci_evento(self, evento):
            if evento.type == pygame.TEXTINPUT:
                ricevuti.append(evento.text)

    app = App(schermo_intero=False, dimensione=(320, 240))
    app.push(_Registra())
    app.gestisci_eventi(
        _tasto(pygame.K_c, "c") + _tasto(pygame.K_i, "i") + _tasto(pygame.K_a, "a")
        + _tasto(pygame.K_LSHIFT) + _tasto(pygame.K_a, "A")
        + _tasto(pygame.K_RALT) + [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SEMICOLON,
                                                       mod=0, unicode="@", scancode=0),
                                    pygame.event.Event(pygame.TEXTINPUT, text="@")]
        + _ripetizioni("@", 5)
    )
    assert ricevuti == ["c", "i", "a", "A", "@"]


def test_pygame_non_ripete_i_tasti():
    """Il filtro si regge su questo: finche' nessuno chiama `key.set_repeat`,
    pygame non manda KEYDOWN ripetuti. Se un giorno l'app la chiamasse, ogni
    ripetizione si porterebbe dietro il suo carattere e il filtro non
    servirebbe piu' a niente."""
    App(schermo_intero=False, dimensione=(320, 240))
    assert pygame.key.get_repeat() == (0, 0)


# --- Esc chiede "Vuoi uscire?", F4 non fa niente (R8, decisione D9) -----------
from ui.scena import Scena  # noqa: E402


class _ScenaCheRegistra(Scena):
    """Una scena che si annota cosa riceve; `protetta` fa da partita in corso."""

    def __init__(self, app, protetta):
        super().__init__(app)
        self.protetta = protetta
        self.testi: list[str] = []
        self.tempo = 0.0

    def gestisci_evento(self, evento):
        if evento.type == pygame.TEXTINPUT:
            self.testi.append(evento.text)

    def aggiorna(self, dt):
        self.tempo += dt

    def protegge_da_esc(self):
        return self.protetta


def _app_con(protetta):
    app = App(schermo_intero=False, dimensione=(1280, 720))
    scena = _ScenaCheRegistra(app, protetta)
    app.push(scena)
    return app, scena


def test_f4_non_fa_piu_niente():
    app, scena = _app_con(protetta=True)
    app.gestisci_eventi(_tasto(pygame.K_F4))
    assert app.in_esecuzione and app.scena_attiva is scena
    assert not app._domanda_uscita


def test_esc_in_partita_chiede_e_il_secondo_esc_esce():
    app, scena = _app_con(protetta=True)
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    assert app._domanda_uscita and app.scena_attiva is scena
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    assert not app._domanda_uscita
    assert app.scena_attiva is not scena and app.in_esecuzione


def test_un_altro_tasto_continua_e_non_e_una_battuta():
    """Il tasto che risponde "continua" non arriva al gioco, e nemmeno il suo
    carattere: se no la lettera premuta per tornare a giocare sarebbe un errore."""
    app, scena = _app_con(protetta=True)
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE) + _tasto(pygame.K_a, "a"))
    assert not app._domanda_uscita and app.scena_attiva is scena
    assert scena.testi == []
    app.gestisci_eventi(_tasto(pygame.K_b, "b"))
    assert scena.testi == ["b"], "dopo la risposta la digitazione deve ripartire"


def test_mentre_chiede_la_partita_e_ferma():
    app, scena = _app_con(protetta=True)
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    for _ in range(60):
        app.aggiorna(1 / 60)
    assert scena.tempo == 0.0
    app.disegna()  # la domanda si disegna al posto della scena, senza cadere


def test_l_aquila_non_perde_vite_mentre_chiede():
    """Lo stesso, sul gioco vero: 15 s di domanda aperta, nessuna vita persa."""
    app, gioco = _aquila_in_gioco()
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    _gira(app, 15)
    assert gioco.vite == config.AQUILA_VITE and app.scena_attiva is gioco


def test_nei_menu_esc_esce_subito_come_prima():
    app, scena = _app_con(protetta=False)
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    assert not app._domanda_uscita and app.scena_attiva is not scena


def test_dalla_prima_schermata_esc_chiede_prima_di_chiudere():
    app = App(schermo_intero=False, dimensione=(1280, 720))
    assert len(app._stack) == 1
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    assert app._domanda_uscita and app.in_esecuzione
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    assert not app.in_esecuzione


@pytest.mark.parametrize("pulsante,esce", [(0, True), (1, False)])
def test_col_mouse_si_esce_no_continua(pulsante, esce):
    app, scena = _app_con(protetta=True)
    app.gestisci_eventi(_tasto(pygame.K_ESCAPE))
    centro = app._zone_domanda_uscita()[pulsante].center
    app.gestisci_eventi([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=centro)])
    assert not app._domanda_uscita
    assert (app.scena_attiva is not scena) == esce


def test_quali_schermate_chiedono():
    """La regola di D9 scritta sulle scene vere: partita in ogni fase tranne
    la fine (e l'ululato della luna, che arriva a partita salvata); esercizi
    mentre si digita, non sul riepilogo."""
    from giochi.aquila import VoloAquila
    from giochi.luna import UlulatoLupo
    from ui.scena_caratteri import ScenaCaratteri
    from ui.scena_frasi import ScenaFrasi

    app = App(schermo_intero=False, dimensione=(1280, 720))
    gioco = VoloAquila(app, 4)
    for fase, chiede in (("pronti", True), ("gioca", True), ("finito", False)):
        gioco.fase = fase
        assert gioco.protegge_da_esc() == chiede, fase
    luna = UlulatoLupo(app, 4)
    for fase, chiede in (("gioca", True), ("ululato", False), ("finito", False)):
        luna.fase = fase
        assert luna.protegge_da_esc() == chiede, fase
    for classe in (ScenaCaratteri, ScenaFrasi):
        esercizio = classe.__new__(classe)
        esercizio.fase = "gioca"
        assert esercizio.protegge_da_esc()
        esercizio.fase = "riepilogo"
        assert not esercizio.protegge_da_esc()


# --- l'audio che non parte (R14) ----------------------------------------------
def test_senza_audio_l_educatrice_lo_legge_prima_di_cominciare(monkeypatch):
    """Il mixer non e' partito: prima della prima schermata c'e' l'avviso, la
    schermata sotto e' ferma, e il tasto che lo chiude non arriva a lei."""
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    app = App(schermo_intero=False, dimensione=(1280, 720))
    assert app._avviso_audio
    scena = _ScenaCheRegistra(app, protetta=False)
    app.sostituisci_radice(scena)
    app.aggiorna(1.0)
    assert scena.tempo == 0.0
    app.disegna()
    app.gestisci_eventi(_tasto(pygame.K_a, "a"))
    assert not app._avviso_audio and scena.testi == []
    assert app.in_esecuzione and app.scena_attiva is scena


def test_con_l_audio_che_va_nessun_avviso():
    app = App(schermo_intero=False, dimensione=(320, 240))
    assert pygame.mixer.get_init() is not None, "i test girano col driver audio finto"
    assert not app._avviso_audio
