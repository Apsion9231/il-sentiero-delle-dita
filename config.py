"""Costanti di configurazione de "Il sentiero delle dita" (Fase 1).

Valori di default derivati dalla tabella parametri di RICERCA-BEST-PRACTICE.md
(base normativa) e da FASE-1-CONVERSIONE.md. In caso di conflitto prevale la
ricerca, salvo redline.

REDLINE: i colori NON stanno qui, stanno in ui/tema.py. Qui vivono solo le
costanti di gioco (pesi, soglie, conteggi), i parametri audio/movimento e le
metriche tipografiche parametriche. Nessun valore di gioco va hardcoded altrove.
"""
# =============================================================================
# COME SI LEGGE QUESTO FILE — ~2600 righe, ~44k token: NON si apre intero.
#
#   grep -n "^# --- " config.py                 # l'indice vero, sempre aggiornato
#   sed -n '/^# --- Gioco "Marmotte/,/^# --- Gioco "Il pranzo/p' config.py
#
# L'indice qui sotto dice COSA c'e' e in che ordine; il grep dice a che riga.
# Non porta i numeri di riga di proposito: marcirebbero a ogni modifica, e un
# indice che mente costa piu' di un indice che manca.
# Lo tiene onesto `tests/test_config_indice.py`, che confronta questa sequenza
# con le intestazioni vere del file: se aggiungi o rinomini una sezione e non
# aggiorni qui, il test cade.
#
# --8<-- INDICE
# Percorsi
# Tastiere selezionabili (schermata Impostazioni -> Tastiera)
# Font selezionabili (schermata Impostazioni -> Carattere)
# Loop / finestra
# Credito autori
# Esercizio caratteri
# Simbolo speciale nelle frasi
# Lezioni con opzione "tutto maiuscolo"
# Audio (RICERCA §4; FASE-1 §6)
# Movimento / sicurezza (RICERCA §3; WCAG)
# Tipografia (metriche parametriche; i COLORI sono in ui/tema.py)
# Tessere illustrate della schermata d'ingresso (Fase 3)
# Schermata Impostazioni (hub a quadrati, Fase 3)
# Schermata Tastiera (Impostazioni -> Tastiera, Fase 3)
# Finestra e schermo (Impostazioni -> Schermo, Fase 3)
# Schermata Giochi (Impostazioni -> Giochi, ui/scena_giochi.py)
# Icona sul desktop (ui/scena_icona.py)
# Schermata Record giochi (ui/scena_record.py)
# Schermata "Scegli il gioco" (ui/scena_scelta_gioco.py)
# Schermata Percorso, hub della lezione (Fase 3)
# Tastiera virtuale (Fase 3)
# Schermata dell'esercizio Tasti (Fase 3)
# Schermata dell'esercizio Frasi (Fase 3)
# Mani sopra la tastiera (Fase 3)
# Avatar illustrati (Fase 3)
# Punteggio e sblocchi per lezione (FASE-2 §5)
# I minigiochi
# Gioco "Marmotte in montagna" (Fase 3; tema montagna)
# Gioco "Il pranzo dell'orso" (Fase 3; tema montagna)
# Gioco "Le tracce del lupo" (Fase 3; tema montagna)
#     Il mondo che scorre
#     Il sentiero
#     Le zampate
#     Prospettiva
#     Il bosco
# Gioco "Il nido dell'aquila" (Fase 3; tema montagna) -- RIFATTO 30 agosto 2026
#     Layout
#     Il nido e i tre pulcini
#     Le facce dei pulcini
#     Il cartellino della lettera
#     L'aquila
# Quinto minigioco: "Lo zaino della guida"
# Sesto minigioco: "Il salto del salmone"
#     L'orso
#     Nessun movimento continuo
#     Tre preset regolabili dall'educatrice
#     Layout
# Settimo minigioco: "Il maglione del pastore"
#     Tre preset regolabili dall'educatrice
#     Tempi delle animazioni
#     Layout
#     I testi, che sono anche le clip vocali
# Ottavo minigioco: "Il piccolo arrampicatore" (2 settembre 2026)
#     Tre preset regolabili dall'educatrice
#     Tempi delle animazioni
#     Layout
#     La schermata della CIMA (`cima.svg`, 2 settembre 2026)
#     I testi, che sono anche le clip vocali
# Gioco "L'ululato del lupo" (Fase 3; tema montagna) -- nono minigioco
#     La scenografia notturna
# Gioco "Pulisci il bosco" (Fase 3; tema montagna) -- decimo minigioco
#     Elena nella scena
#     I tre punti del rifiuto
# --8<-- FINE INDICE
#
# QUANDO SPEZZARE QUESTO FILE (deciso il 7 settembre 2026, da fare a >4000 righe)
# Oggi ~2600. Alla soglia, `config.py` diventa il package `config/`: un modulo per
# famiglia (`config/giochi_pesca.py`, `config/schermate.py`...) e un
# `config/__init__.py` che fa `from .giochi_pesca import *`. Tutti i `config.X`
# dei 123 moduli che lo importano continuano a funzionare identici, e si apre il
# pezzo da 2k invece delle ~2600 righe.
# Non e' stato fatto subito perche' il grosso del risparmio lo da' gia' l'indice
# ("non leggere 2200 righe quando ne servono 60") e gli `import *` nascondono le
# collisioni di nome: e' un rischio che a ~2600 righe non si ripaga.
# =============================================================================
from __future__ import annotations

import sys
from pathlib import Path

# --- Percorsi -----------------------------------------------------------------
def _radice_app() -> Path:
    """Cartella base degli asset di SOLA LETTURA (font, audio, dati).

    - Da sorgente (`python main.py`): la cartella di questo file.
    - Da eseguibile PyInstaller: la cartella dove il bootloader estrae/colloca gli
      asset (`sys._MEIPASS`), cosi' `assets/` e `dati/` si trovano anche nell'.exe.

    NB: i dati SCRIVIBILI (profili, impostazioni, CSV) non stanno qui: vivono in
    `%APPDATA%/Il sentiero delle dita` e sul Desktop (vedi core/percorsi_utente.py), quindi
    l'app funziona anche installata in una cartella di sola lettura.
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return Path(__file__).resolve().parent


RADICE = _radice_app()
CARTELLA_DATI = RADICE / "dati"
CARTELLA_ASSET = RADICE / "assets"
CARTELLA_FONT = CARTELLA_ASSET / "fonts"
CARTELLA_AUDIO = CARTELLA_ASSET / "audio"
CARTELLA_GRAFICA = CARTELLA_ASSET / "grafica"  # SVG a tinte piatte (vedi ui/grafica.py)
# L'icona della finestra (main.py). Quella dell'exe e' `assets/icona.ico`, letta
# dagli spec; tutte e due le rifa' `scripts/genera_icona.py`.
ICONA_FINESTRA = CARTELLA_ASSET / "icona_finestra.png"

FILE_LEZIONI = CARTELLA_DATI / "lezioni.json"
# Corpus del quinto minigioco: parole corte, tutte gia' presenti nelle frasi delle
# lezioni 1-5 (vedi core/parole.py e tests/test_parole.py).
FILE_PAROLE = CARTELLA_DATI / "parole.json"
FILE_ALTGR = CARTELLA_DATI / "dita_altgr.json"  # le 5 combinazioni con Alt Gr

# --- Tastiere selezionabili (schermata Impostazioni -> Tastiera) ---------------
# Geometria in unita'-tasto, serigrafie e diteggiatura di ogni tasto (Fase 3).
# Sostituiscono sia il layout costruito a mano dentro ui/widget_tastiera.py sia
# la mappa carattere->dito di dati/dita.json, che resta sul disco ma non viene
# piu' letta da nessuno.
#
# Le geometrie sono TRE dal 25 agosto 2026, perche' la tastiera dell'educatrice
# non era quella che disegnavamo. Fotografate nove tastiere vere (desktop e
# portatili): sette ISO, una mista, una ANSI italianizzata. Si distinguono in
# due punti soli, e i due punti sono indipendenti:
#
#   iso      Invio ad L (due file)     + tasto < > accanto alla Z     [default]
#   mista    Invio rettangolare        + tasto < > accanto alla Z
#   ansi_it  Invio rettangolare        + tasto < > in basso, dopo ALT GR
#
# Nessun carattere manca su nessuna delle tre: cambia dove sta il tasto, non
# cosa scrive. Per questo lezioni, frasi e clip vocali non ne sanno niente.
#
# A schermo va il nome CON il segno che si riconosce a colpo d'occhio; nella
# clip vocale solo il nome corto, perche' SAPI su parentesi e simboli fa il
# pasticcio gia' noto (e' lo stesso trattamento di "Liberation Sans (Arial)").
# I file li genera scripts/genera_tastiere.py derivandoli dall'ISO.
TASTIERE_DISPONIBILI: dict[str, dict] = {
    "iso": {
        "file": CARTELLA_DATI / "tastiera_iso.json",
        "nome": "Tastiera ISO (Invio ad L)",
        "voce": "tastiera_iso",
    },
    "mista": {
        "file": CARTELLA_DATI / "tastiera_mista.json",
        "nome": "Tastiera mista (Invio non ad L, < > vicino alla Z)",
        "voce": "tastiera_mista",
    },
    "ansi_it": {
        "file": CARTELLA_DATI / "tastiera_ansi_it.json",
        "nome": "Tastiera ANSI italianizzata (Invio non ad L, < > vicino ad ALT GR)",
        "voce": "tastiera_ansi",
    },
}
TASTIERE_IDS = tuple(TASTIERE_DISPONIBILI)

# Testo in fondo alla schermata Tastiera. E' SOLO UNA SCRITTA: non prende il
# focus e non viene mai letta a voce (decisione di Riccardo, 25 agosto 2026),
# esattamente come il sottotitolo della home. L'indirizzo e' lo stesso dei
# Crediti e si riusa da li' -- due copie della stessa stringa e' il modo di
# ritrovarsene una vecchia il giorno che il sito cambia nome. Non e' cliccabile:
# l'app resta offline e a schermo intero.
TESTO_ALTRE_TASTIERE = (
    "Se avete tastiere differenti rispetto a quelle descritte e avete "
    "difficoltà ad usare il programma contattateci sul sito"
)

# --- Font selezionabili (schermata Impostazioni -> Carattere) -----------------
# L'educatrice ha segnalato che Atkinson Hyperlegible non le va bene su alcune
# lettere in italiano: lo standard che usa a scuola e' Arial (o Verdana). Da qui
# il font e' una scelta sua, non una decisione del codice.
#
# E' LIBERATION SANS e non Arial perche' Arial e Verdana sono Monotype/Microsoft
# e dentro l'exe da consegnare non ci possono stare. Liberation Sans e'
# METRICAMENTE IDENTICO ad Arial ed e' OFL.
#
# Dal 24 ottobre 2026 (E5 e decisione D4 del piano di ottobre) i caratteri sono
# TRE, e Atkinson non c'e' piu': al suo posto Luciole, disegnato apposta per gli
# ipovedenti, e DejaVu Sans, il "cugino libero" di Verdana. Tutti e due liberi e
# dentro l'exe; il default resta Liberation. Un'impostazione salvata con un id
# che non c'e' piu' ("atkinson") torna al default (core/impostazioni.py).
# Liberation e' in GRASSETTO, Luciole e DejaVu Sans no: il loro grassetto era
# "troppo pesante" (Riccardo, 24 ottobre 2026, guardando l'app).
#
# Nessuna misura del progetto cambia col font, ed e' MISURATO, non dedotto
# (`Mock Giochi/Prototipi Carattere/rendi.py`). A corpo 100 px:
#
#   carattere    riga   x   H   frase di prova
#   Liberation    112  53  69   1824 px
#   Luciole       115  55  77   +4 %
#   DejaVu Sans   117  55  73   +6 %
#   (Atkinson     124  50  67   +0 %, per confronto)
#
# La riga di Luciole e' quella CORRETTA da ui/tema.py::FontRiga: il file ne
# dichiara 102, piu' bassa del puntino della "i" e delle accentate, e cosi'
# disegnato le lettere uscivano dal riquadro e la "i" scendeva sotto la riga
# (rendi.py, che usa il font nudo, stampa ancora 102).
#
# La riga di tutti e tre resta sotto quella di Atkinson, su cui sono tarate le
# fasce piu' strette (la frase delle Frasi, il cartellino della luna), quindi
# nessun carattere viene rimpicciolito per l'altezza. Luciole e DejaVu sono piu'
# LARGHI: dove una scritta e' misurata nel suo riquadro (le frasi lunghe, i
# titoli) scendono un po' prima di Liberation, e lo fanno da soli. L'interlinea
# si calcola come font.get_height() * INTERLINEA, relativa al font stesso.
#
# Il NOME e' quello tecnico, la VOCE dice il nome semplice: la sintesi su
# "parentesi" fa un pasticcio. E' lo stesso trattamento delle geometrie di
# tastiera (TASTIERE_DISPONIBILI qui sopra). La LICENZA e' il file che sta
# accanto al carattere e che deve accompagnarlo in ogni copia, exe compreso;
# tests/test_scena_impostazioni.py verifica che ci sia e che
# THIRD_PARTY_NOTICES.md lo citi.
FONT_DISPONIBILI: dict[str, dict] = {
    "arial": {
        "file": CARTELLA_FONT / "LiberationSans-Bold.ttf",
        "nome": "Liberation Sans (Arial)",
        "voce": "font_arial",
        "licenza": CARTELLA_FONT / "OFL-Liberation.txt",
    },
    "luciole": {
        "file": CARTELLA_FONT / "Luciole-Regular.ttf",
        "nome": "Luciole",
        "voce": "font_luciole",
        "licenza": CARTELLA_FONT / "CC-BY-Luciole.txt",
    },
    "dejavu": {
        "file": CARTELLA_FONT / "DejaVuSans.ttf",
        "nome": "DejaVu Sans",
        "voce": "font_dejavu",
        "licenza": CARTELLA_FONT / "Bitstream-Vera-DejaVu.txt",
    },
}
FONT_IDS = tuple(FONT_DISPONIBILI)

# --- Loop / finestra ----------------------------------------------------------
FPS = 60
# Il tempo massimo che un fotogramma puo' passare alle scene, in secondi. Se l'app
# resta ferma (Windows la sospende, il PC si blocca, la finestra trascinata), al
# primo fotogramma dopo `clock.tick` misurerebbe TUTTO quel tempo, e un gioco lo
# riceverebbe come tempo di gioco: misurato il 14 ottobre 2026, app congelata 5 s
# durante l'aquila -> dt 5,018 s e una vita persa in un colpo solo (H-0005).
# 0,1 s e' piu' del doppio del fotogramma normale piu' lento misurato (46 ms, a
# finestra ridotta a icona) e un ventottesimo della lettera piu' breve (2,8 s,
# aquila veloce): una fermata puo' costare al bambino al massimo un decimo di secondo.
# Sotto i 10 fotogrammi al secondo il tempo dei giochi rallenta: e' voluto.
DT_MASSIMO_S = 0.1
TITOLO_FINESTRA = "Il sentiero delle dita"
SOTTOTITOLO_APP = "software gratuito di dattilografia accessibile"
# La domanda che Esc fa durante una partita o un esercizio, e dalla prima
# schermata (main.py, decisione D9 del piano di ottobre 2026). Le due righe
# dicono la stessa cosa della clip `vuoi_uscire` (scripts/voci_manifest.csv): se
# cambia l'una va cambiata l'altra. I due pulsanti sono per il mouse: con la
# tastiera basta Esc, o un altro tasto qualsiasi.
TESTO_VUOI_USCIRE = "Vuoi uscire?"
RIGHE_VUOI_USCIRE = ("Premi ancora Esc per uscire,", "un altro tasto per continuare.")
PULSANTI_VUOI_USCIRE = ("Sì", "No")
# L'avviso per l'educatrice quando all'avvio l'audio non parte (main.py,
# revisore R14): senza, l'app restava muta senza dire perche'. Solo scritto,
# ovviamente, e solo all'avvio: si chiude con un tasto o un clic.
TESTO_AUDIO_ASSENTE = "L'audio non funziona"
RIGHE_AUDIO_ASSENTE = (
    "Controlla casse o cuffie,",
    "poi riapri il programma.",
    "",  # una riga vuota: quello che si fa ADESSO si stacca dal consiglio
    "Per continuare senza audio",
    "premi un tasto.",
)

# --- Credito autori -------------------------------------------------------------
# La schermata Crediti (con la pagina letta a voce) e' stata tolta il 3 settembre
# 2026 (decisione di Riccardo): al suo posto una sola riga fissa in fondo alla
# home, che NON e' una voce di menu -- non ha zona, non prende il focus e non
# viene mai letta a voce, come il sottotitolo. Codice archiviato in
# `archivio/scena_crediti.py`.
# L'indirizzo del sito, riusato anche nel recapito di ui/scena_tastiere.py: non e'
# cliccabile, l'app resta offline e a schermo intero.
INDIRIZZO_SITO = "www.ilsentierodelledita.it"
TESTO_CREDITO_HOME = f"Programma creato da Riccardo Beretta e Silvia Perego, {INDIRIZZO_SITO}"

# --- Esercizio caratteri ------------------------------------------------------
# Quale parte delle lettere va ai tasti NUOVI della lezione, tutti insieme: la
# stessa nell'esercizio Tasti e nei nove giochi a lettera (R10 del piano di ottobre
# 2026, `core/estrazione.py::quota_della_lezione`; Silvia no, perche' serve parole).
# Deciso da Riccardo il 22 ottobre 2026 in tre prove a mano: META' delle lettere
# a ogni lezione, giochi e Tasti allineati. Prima i Tasti davano ai nuovi un peso 4
# (PESO_TASTO_NUOVO, tolto: dal 76 % della lezione 2 al 4 % della 15) e i giochi
# pescavano tutto alla pari (la @ una lettera su 88). La lezione 1 fa eccezione da
# se': i suoi tasti sono tutti nuovi.
QUOTA_TASTI_NUOVI = 1 / 2
# Le lezioni con una quota loro. Alla 15 l'unico tasto nuovo e' la @: a meta' delle
# lettere sarebbe troppo, e un quarto (una lettera su 4) a Riccardo va bene.
QUOTA_TASTI_NUOVI_PER_LEZIONE = {15: 1 / 4}
# L'esercizio caratteri termina al 20o carattere digitato correttamente.
CARATTERI_PER_ESERCIZIO = 20
# Pausa tra la pressione corretta e l'annuncio vocale della lettera successiva:
# da' al bambino il tempo di registrare, evita la sensazione di "corsa in avanti"
# (regolabile; range consigliato 0.4-0.8 s).
RITARDO_ANNUNCIO_TASTI_S = 0.6

# --- Simbolo speciale nelle frasi ---------------------------------------------
# '®' in lezioni.json = pressione del tasto INVIO (non un carattere da digitare).
SIMBOLO_INVIO = "®"

# --- Lezioni con opzione "tutto maiuscolo" ------------------------------------
# Per i bambini che non padroneggiano ancora il minuscolo (come nell'originale).
# Vale fino alla lezione prima di quella che insegna il MAIUSC: da li' in poi le
# maiuscole sono contenuto dell'esercizio, non una scorciatoia di lettura.
#
# FUORI USO dall'11 agosto 2026: il pulsante "MAIUSC: SI/NO" del Percorso e' stato
# tolto (decisione di Riccardo -- nelle lezioni 1-6 il MAIUSC non e' ancora stato
# insegnato, quindi l'interruttore non significava niente per il bambino). Lo
# legge solo `archivio/scena_esercizio_scelta.py`, la scena di Fase 1 che l'aveva
# in mano (archiviata il 9 settembre 2026 proprio perche' non raggiungibile). La logica in `core/motore_caratteri.py` resta intatta e testata,
# se un giorno l'educatrice rivolesse l'opzione.
LEZIONI_MAIUSCOLO_DISPONIBILE = range(1, 7)  # lezioni 1-6 incluse

# --- Audio (RICERCA §4; FASE-1 §6) --------------------------------------------
VOLUME_VOCE = 0.8          # canale voce (monofonico)
VOLUME_EFFETTI = 0.5       # canale effetti (sovrapponibili)
DUCKING_ABILITATO = True   # abbassa gli effetti mentre parla la voce (Fase 2)
# Quanto deve passare prima che lo stesso annuncio di FOCUS si ripeta.
# Col mouse fermo sul bordo di un pulsante il puntatore entra e esce di continuo,
# e ogni rientro faceva ripartire la clip da capo: si sentiva "in-in-indietro"
# (segnalazione di Riccardo). Vale solo per il focus, mai per gli annunci chiesti
# davvero dal bambino -- il "Ripeti frase" resta ripetibile all'infinito.
ANTIRIMBALZO_VOCE_S = 1.5
# Pre-inizializzazione mixer per minimizzare la latenza (target < 50 ms).
MIXER_FREQUENZA = 44100
MIXER_DIMENSIONE = -16
MIXER_CANALI = 2
MIXER_BUFFER = 256

# Registry evento -> file audio (nomi file in assets/audio/).
# Tutte le clip sono nostre e si rigenerano con scripts/genera_suoni.py: dei
# cinque WAV ereditati dal programma originale non resta niente (l'educatrice li
# trovava troppo simili a quelli di allora). L'identita' e' quella del tema
# di tutto il software: campanaccio quando va bene, legno quando non va, corno
# nei momenti grandi. Le scene non nominano mai un file: solo questi eventi.
SUONI = {
    "avvio": "avvio_montagna.wav",
    "corretto": "corretto.wav",
    "errore": "errore.wav",
    "fine": "fine.wav",
    "cambio_schermata": "cambio.wav",
    # --- eventi Fase 2 ---
    "profilo_focus": "cambio.wav",
    "profilo_creato": "fine.wav",
    "lezione_cambiata": "cambio.wav",
    "sblocco_frasi": "sblocco.wav",
    "sblocco_gioco": "sblocco.wav",
    "elemento_bloccato": "errore.wav",
    # --- feedback del minigioco (Fase 3): clip dedicate, distinte da quelle
    # dell'app (richiesta dell'educatrice, che le sentiva uguali fra loro).
    "gioco_preso": "gioco_preso.wav",
    "gioco_sbagliato": "gioco_sbagliato.wav",
    "gioco_sentiero": "gioco_sentiero.wav",
    # Ululato di ricompensa del nono minigioco, a luna piena (20/20 lettere).
    "gioco_luna_piena": "gioco_luna_piena.wav",
    "tutorial_tasto": "cambio.wav",
}

# Eventi che vanno sul canale "voce" (monofonico): una clip interrompe la
# precedente e attiva il ducking degli effetti (FASE-2 §10). In Fase 1 nessuno.
EVENTI_VOCE = {
    "profilo_focus", "profilo_creato", "lezione_cambiata",
    "sblocco_frasi", "sblocco_gioco", "tutorial_tasto",
}

# --- Movimento / sicurezza (RICERCA §3; WCAG) ---------------------------------
DURATA_ANIMAZIONE_MS = 300  # animazioni lente e prevedibili, <= 300 ms
RIDUCI_MOVIMENTO = False    # se True, disattiva le animazioni
LAMPEGGIO_ABILITATO = False  # WCAG 2.3.1: nessun lampeggio di default

# --- Tipografia (metriche parametriche; i COLORI sono in ui/tema.py) ----------
# Dimensioni espresse come frazione dell'altezza dello schermo, cosi' l'app e'
# "nativamente grande" e si adatta alla risoluzione (RICERCA §1: no zoom software).
FRAZIONE_FONT_TITOLO = 0.10
FRAZIONE_FONT_CORPO = 0.055
FRAZIONE_FONT_PICCOLO = 0.040
# Solo per la scritta del pulsante Indietro (main.py): +20% su richiesta
# dell'educatrice, 22 agosto 2026. Non e' FRAZIONE_FONT_PICCOLO perche' quello
# e' condiviso da decine di altre schermate.
FRAZIONE_FONT_INDIETRO = 0.048
# Titolo e nome dell'avatar nella fase "avatar" di ScenaCreaProfilo: il doppio
# di FRAZIONE_FONT_CORPO (richiesta di Riccardo, 29 agosto 2026 -- prima
# usavano font_corpo e si leggevano la meta' del titolo "Come ti chiami?" della
# fase precedente, nella stessa schermata in due tempi). Il resto della fase
# (avatar, frecce, riga "N / 8") resta alla misura di sempre.
FRAZIONE_FONT_AVATAR_SCELTA = FRAZIONE_FONT_CORPO * 2
# Lettera sul cartello del minigioco: molto grande (richiesta educatrice, resa
# possibile dal passaggio da 5 a 4 buche).
FRAZIONE_FONT_GIOCO_LETTERA = 0.150
# Lettera scritta SULLA mela del gioco dell'orso. Solo un RIPIEGO: dal 28 agosto
# 2026 il corpo si MISURA dentro la zona chiara vera della mela ricalcata
# (`giochi/orso.py::_lettera_nella_zona`), che e' la ricetta scritta nel docstring
# di `ui/grafica.py::macchia`. Questo valore serve solo se un domani il ricalco
# perdesse quella zona: `macchia` tornerebbe None e si ricadrebbe qui invece di
# sollevare. Misurato, il corpo vero e' meta' piu' grande di questo.
FRAZIONE_FONT_ORSO_LETTERA = 0.062
# Lettera del gioco del lupo, scritta SOPRA la zampata, sulla neve. Non dentro
# l'impronta: le impronte nuove sono piccole e veritiere e il cuscinetto e' pieno,
# quindi non c'e' zona chiara dove stamparla -- e sulla neve il nero fa 16,8:1,
# meglio dei 15:1 che faceva la zona chiara. Qui il corpo e' un valore FISSO e non
# un tetto da misurare: non c'e' nessun riquadro in cui entrare, e una lettera che
# cambia misura da uno step all'altro sarebbe peggio di una un po' piu' piccola.
# Ingrandita di molto il 28 agosto 2026 (richiesta di Riccardo: "li hai ampio
# margine"), da 0.090 a 0.200: 97 -> 216 px a 1080p. Il bosco si sposta da solo --
# `_corridoio` ricava la fascia vietata agli alberi dal corpo della lettera -- e
# restano comunque 77 alberi in campo, gli stessi di prima.
FRAZIONE_FONT_LUPO_LETTERA = 0.200
# Lettera del gioco dell'aquila, dentro il cartellino sopra il pulcino bersaglio.
# Il corpo e' FISSO, non misurato su nessun disegno: e' il cartellino ad
# adattarsi alla lettera, non il contrario (`_rettangolo_cartello`). Ingrandita
# il 30 agosto 2026 pomeriggio (richiesta di Riccardo), da 0.085 a 0.150 --
# stesso corpo delle marmotte (`FRAZIONE_FONT_GIOCO_LETTERA`): i tre pulcini
# sono fissi e ben distanziati (0.105/0.505/0.893 della larghezza scena), c'e'
# spazio anche per quello vicino ai bordi.
FRAZIONE_FONT_AQUILA_LETTERA = 0.150
# Lettera del gioco della pesca, dentro il cartellino sopra il salmone che salta.
# Stesso corpo dell'aquila e delle marmotte, e per la stessa ragione: i quattro
# punti da cui esce il salmone sono fissi e distanti fra loro, quindi il
# cartellino non rischia di accavallarsi a un altro.
FRAZIONE_FONT_PESCA_LETTERA = 0.150
# Parola del gioco della guida, dentro il cartellino che cade dallo zaino. Piu'
# piccola delle lettere degli altri quattro perche' qui i glifi sono fino a cinque
# e devono starci tutti su una riga: e' il cartellino, non la parola, a doversi
# vedere da lontano. Il corpo resta FISSO -- una parola di tre lettere e una di
# cinque devono avere lo stesso carattere, se no la difficolta' si legge come un
# difetto di resa.
FRAZIONE_FONT_SILVIA_PAROLA = 0.075
# Lettera del gioco del pastore, nel cartellino sopra la prima pecora della fila.
# Stesso corpo di marmotte, aquila e pesca: la lettera sta sempre nello stesso
# posto (il primo dei due della fila e' fisso), quindi non rischia di
# accavallarsi a niente e puo' stare grande.
FRAZIONE_FONT_PASTORE_LETTERA = 0.150
# Lettera del gioco della parete, nel cartellino accanto all'appiglio. E' il
# corpo piu' grande del progetto, come Elena e il lupo, e ci si e' arrivati
# l'8 settembre 2026 (terzo punto della revisione grafica di Riccardo: "su un
# gioco del genere c'e' spazio per ingrandire ulteriormente le lettere").
#
# Prima era 0,105, meno di tutti gli altri giochi, per un vincolo che non
# esisteva: la nota diceva "tre cartellini in colonna nella stessa schermata",
# ma di acceso ce n'e' sempre e solo UNO (`_disegna_cartello`). Il vincolo vero
# e' un altro -- il cartellino non deve toccare il bambino -- e da quando il lato
# si sceglie rispetto a lui (`PARETE_CARTELLO_ARIA`) lo spazio c'e': a questo
# corpo il cartellino occupa 0,126 larghezze di campo e nel caso piu' stretto
# (la transizione 5->6) ne ha 0,245 libere.
FRAZIONE_FONT_PARETE_LETTERA = 0.200
# Il tetto in larghezza di CAMPO dello stesso corpo (`_corpo_lettera` prende il
# minimo dei due). A 16:9 le due frazioni danno lo stesso numero al pixel --
# 216 px a 1920x1080, 144 a 1280x720 -- quindi questa non fa niente e non e'
# una seconda manopola da tarare: e' il freno che entra in funzione alle
# proporzioni piu' strette, dove il campo si accorcia in larghezza ma il corpo,
# legato all'altezza dello schermo, no. Senza, a 4:3 il cartellino tornava a
# toccare il bambino di 4 px.
FRAZIONE_FONT_PARETE_LETTERA_LARGA = 0.120
# Lettera del gioco della luna, nel cartellino a fianco del disco. Stesso corpo
# di marmotte/aquila/pesca/pastore: le due posizioni sono fisse e distanti (a
# sinistra della luna, mai sotto di lei), niente rischio di accavallarsi.
FRAZIONE_FONT_LUNA_LETTERA = 0.150
# Quanto puo' essere larga la lettera piu' larga della partita, in corpi della
# lettera (24 ottobre 2026, E5). Le due posizioni del cartellino sono tarate su
# un varco fisso fra il lupo e la luna (vedi LUNA_CARTELLINO_POSIZIONI), e il
# varco non sa quale carattere ha scelto l'educatrice. Misurati a corpo 200: la
# lettera piu' larga e' 0,98 corpi in Liberation ("@"), 1,10 in DejaVu Sans
# ("W") e 1,29 in Luciole ("%", che e' larghissimo). Col tetto a 1,12 i primi
# due restano al corpo pieno; con Luciole, da quando il pool comprende il "%",
# le lettere della partita scendono tutte insieme di circa il 13 % -- tutte,
# non il solo "%": una lettera che cambia misura da un bersaglio all'altro e'
# illeggibile. Senza, il cartellino col "%" restava a 3 px dalla luna invece
# dei 23 che `tests/test_luna.py` pretende. Il tetto e' in corpi e non in
# larghezze di campo, cosi' vale uguale a 16:9 e a 4:3.
LUNA_LETTERA_LARGA_MAX = 1.12
# Lettera del gioco di Elena, nel cartellino sopra il rifiuto. 0,200 come il
# lupo, cioe' il corpo PIU' GRANDE di tutti e dieci i minigiochi (216 px a 1080)
# invece dei 0,150 condivisi da marmotte/aquila/pesca/pastore/luna: qui si puo'
# perche' il fumetto galleggia su chiome vuote e non deve stare stretto fra un
# nido o una fila di pecore. Il gioco e' per ipovedenti, quindi la lettera si
# tiene la piu' grande che il campo regge -- verificato sulla resa vera che ci
# stia in tutti e tre i punti, il lontano compreso, che e' il piu' stretto
# perche' e' quello da cui il fumetto sale piu' in alto.
FRAZIONE_FONT_ELENA_LETTERA = 0.200
INTERLINEA = 1.5                   # WCAG 1.4.12 (>= 1.5)

# --- Tessere illustrate della schermata d'ingresso (Fase 3) -------------------
# Frazioni del lato della tessera. Il pannello chiaro (solo palette a colori)
# finisce SOPRA l'etichetta: il testo resta sempre su fondo scuro (>= 7:1).
FRAZIONE_ILLUSTRAZIONE_TESSERA = 0.62   # altezza del disegno (86% del pannello)
FRAZIONE_PANNELLO_TESSERA = (0.88, 0.72)  # (larghezza, altezza) del pannello
CENTRO_PANNELLO_TESSERA = 0.40          # y del centro di pannello e disegno
# Riga dei pulsanti dell'educatrice in fondo alla home: solo Impostazioni dal 3
# settembre 2026 (Crediti tolto). Larghezza del pulsante, non di un blocco: con
# un solo bottone resta comunque centrato. Le tessere finiscono a ~0.705
# dell'altezza, quindi a 0.90 c'e' spazio abbondante.
LARGHEZZA_BOTTONE_HOME = 0.30
GAP_BOTTONI_HOME = 0.04
ALTEZZA_BOTTONE_HOME = 0.09
CENTRO_Y_BOTTONI_HOME = 0.90

# --- Schermata Impostazioni (hub a quadrati, Fase 3) --------------------------
# Impostazioni non e' piu' direttamente l'elenco dei colori: e' un hub di tessere
# quadrate, oggi tre (Colori, Carattere, Tastiera) e domani di piu'. La geometria
# e' quella delle tessere della home -- quadrati affiancati, larghi al massimo un
# quinto in meno della cella -- e regge N colonne senza toccare niente.
CENTRO_Y_TITOLO_IMPOSTAZIONI = 0.12
AREA_TOP_TESSERE_IMPOSTAZIONI = 0.28    # y del bordo alto delle tessere
FRAZIONE_LARGHEZZA_TESSERE_IMPOSTAZIONI = 0.9   # quanta larghezza usa la fila
# Con DUE tessere comandava l'altezza (la larghezza avanzava) e questo numero
# decideva quanto fossero grandi: a 0.50 restava vuota una fascia alta un quinto
# dello schermo. DALLA TERZA IN POI comanda la larghezza e si rimpiccioliscono da
# sole -- che e' il comportamento voluto, ed e' quello che succede da quando c'e'
# anche Tastiera: questo resta come tetto e non morde piu'.
FRAZIONE_ALTEZZA_TESSERA_IMPOSTAZIONI = 0.58    # tetto d'altezza della tessera
FRAZIONE_LATO_TESSERA_IMPOSTAZIONI = 0.86       # margine dentro la cella
# Campioncino dentro la tessera: dice cosa c'e' scelto adesso senza entrare.
# Per Colori la ruota ricalcata, per Tastiera la tastiera ricalcata, per
# Carattere una "Aa" nel font in uso.
# Il campione non e' piu' un QUADRATO ma un rettangolo, largo piu' che alto: la
# ruota e' 1:1 e la "Aa" pure, ma la tastiera e' larga il doppio della propria
# altezza e dentro un quadrato veniva minuscola. Ognuno ci entra dentro senza
# deformarsi, quindi la ruota resta della misura di prima (la limita l'altezza)
# e la tastiera cresce di una volta e mezza (la limita la larghezza).
FRAZIONE_CAMPIONE_IMPOSTAZIONI = 0.54   # ALTEZZA del campione / lato della tessera
FRAZIONE_CAMPIONE_LARGO_IMPOSTAZIONI = 0.84   # e la sua larghezza
CENTRO_CAMPIONE_IMPOSTAZIONI = 0.40     # y del centro del campione nella tessera
CENTRO_Y_ETICHETTA_IMPOSTAZIONI = 0.13  # distanza dell'etichetta dal fondo
# "Icona sul desktop" a 4:3: su una riga scenderebbe sotto il corpo piccolo
# dell'app (28 px su 34 a 1024x768), quindi va su due righe e il disegno si fa
# un po' piu' piccolo e piu' in alto. A 16:9 resta su una riga, come le altre.
FRAZIONE_CAMPIONE_DUE_RIGHE_IMPOSTAZIONI = 0.42
CENTRO_CAMPIONE_DUE_RIGHE_IMPOSTAZIONI = 0.28
ALTEZZA_ETICHETTA_DUE_RIGHE_IMPOSTAZIONI = 0.42
CENTRO_ETICHETTA_DUE_RIGHE_IMPOSTAZIONI = 0.275  # distanza dal fondo, come sopra
# Il pannello chiaro ADERISCE al disegno invece di essere sempre quadrato: la
# ruota e' quadrata e non cambia, la tastiera e' larga il doppio della propria
# altezza e senza questo si portava dietro due fasce vuote sopra e sotto.
MARGINE_PANNELLO_IMPOSTAZIONI = 0.10    # aria fra disegno e bordo del pannello

# --- Schermata Tastiera (Impostazioni -> Tastiera, Fase 3) --------------------
# Tre righe come la schermata Carattere, ma piu' LARGHE e piu' BASSE: il nome
# della geometria ANSI e' lungo il doppio di quello di un font, e sotto le righe
# deve restare spazio per il recapito. Il corpo del carattere non sta qui perche'
# si misura riga per riga (widget.font_nel_riquadro).
FRAZIONE_LARGHEZZA_RIGA_TASTIERE = 0.84
FRAZIONE_ALTEZZA_RIGA_TASTIERE = 0.105
GAP_RIGHE_TASTIERE = 0.022
AREA_TOP_RIGHE_TASTIERE = 0.24
# Il recapito per chi ha una tastiera diversa da tutte e tre. Va a capo da solo
# entro questa larghezza, e l'indirizzo prende una riga sua sotto: e' testo e
# basta, non prende il focus e non si legge mai a voce.
#
# Il conto da rifare se le fasce cambiano: il recapito e' stretto FRA due cose e
# il vincolo e' a due lati. Deve stare sotto l'ultima riga (che finisce a 644 px
# a 1080p e 427 a 720p) e sopra la riga dei comandi (0.94). Occupa tre righe --
# due di testo piu' l'indirizzo -- cioe' 243 px a 1080p e 160 a 720p, su 323 e
# 217 disponibili. A 0.70 sforava di 8 px a 1080p e 3 a 720p.
CENTRO_Y_RECAPITO_TASTIERE = 0.65
FRAZIONE_LARGHEZZA_RECAPITO_TASTIERE = 0.80
# Titolo e sottotitolo della home. Il sottotitolo NON e' una voce di menu: non ha
# zona, non prende il focus e non viene mai letto a voce (richiesta di Riccardo).
CENTRO_Y_TITOLO_HOME = 0.105
CENTRO_Y_SOTTOTITOLO_HOME = 0.185
CENTRO_Y_AVVISO_HOME = 0.225   # sotto il sottotitolo, sopra le tessere (0.26)
FRAZIONE_LARGHEZZA_TITOLO_HOME = 0.92  # oltre questa il titolo si rimpicciolisce
# Larghezza utile per l'etichetta sotto l'illustrazione della tessera. Serve dal
# 10 settembre 2026, da quando la seconda tessera dice "Chi si allena oggi?" e a
# corpo fisso sbordava (519 px su 482 di tessera a 1080p). Le due etichette
# condividono il corpo piu' piccolo: vedi ScenaProfili.font_etichetta_tessera.
FRAZIONE_LARGHEZZA_ETICHETTA_TESSERA = 0.88
# Riga del credito autori, in fondo del tutto: sotto la riga dei pulsanti
# (0.90 + meta' di ALTEZZA_BOTTONE_HOME arriva a ~0.945), stesso trattamento non
# selezionabile/non letto del sottotitolo qui sopra.
CENTRO_Y_CREDITO_HOME = 0.965

# --- Finestra e schermo (Impostazioni -> Schermo, Fase 3) ---------------------
# L'app si apre come finestra di Windows gia' massimizzata (il default dal
# 12 settembre 2026) oppure a schermo intero. La scelta sta in `impostazioni.schermo_intero`, si legge
# all'avvio per il primo `set_mode` e si applica anche a caldo
# (`main.App.applica_schermo`): cambiarla dalle Impostazioni si vede subito.
#
# In finestra serve il flag RESIZABLE, ed e' misurato e non dedotto: senza,
# `Window.maximize()` non fa proprio niente (SDL 2.32.10, provato con e senza).
# Il bambino si ritrova quindi una finestra che si PUO' trascinare, e questi due
# numeri sono il pavimento sotto cui non puo' scendere. Non sono un layout
# minimo: tutte le schermate sono frazioni della superficie e si rimpiccioliscono
# all'infinito senza rompersi -- sono la soglia sotto cui l'app smette di essere
# usabile da un ipovedente, che e' un'altra cosa.
ALTEZZA_MINIMA_FINESTRA = 600
LARGHEZZA_MINIMA_FINESTRA = 800
# Quanto del desktop occupa la finestra RIPRISTINATA -- quella che si rivede
# premendo il pulsante di mezzo della barra del titolo. Non e' la misura con cui
# l'app si apre (si apre massimizzata): e' la geometria che Windows ricorda per
# quando la si rimpicciolisce.
#
# Deve restare STRETTAMENTE sotto il desktop, e non e' un'estetica. Il primo
# giro la faceva grande quanto il desktop, e l'11 settembre 2026 Riccardo ha
# segnalato che il pulsante di mezzo INGRANDIVA invece di rimpicciolire: l'area
# client grande quanto lo schermo, piu' la barra del titolo, non ci sta, e la
# barra finiva fuori schermo con dentro i pulsanti. Misurato a 1600x900:
# massimizzata client 1600x829 a (0, 23), ripristinata client 1600x900 a (0, 0).
FRAZIONE_FINESTRA_RIPRISTINATA = 0.80
# La scritta che riempie l'attesa fra l'apertura della finestra e il primo
# fotogramma vero: 4,7 s misurati da sorgente, di piu' dall'exe (lezioni, mixer,
# clip, profili, illustrazioni della prima scena). Prima li' non c'era niente --
# non "una schermata nera", proprio niente: la finestra non era mai stata
# disegnata e si vedeva la memoria video, coi frammenti bianchi di quello che
# c'era prima. La disegna `main.App._dipingi_attesa`, ferma e nei colori della
# palette scelta. Tre puntini e non "attendere": e' la stessa voce con cui l'app
# parla ai bambini, anche se questa scritta non la legge nessuno -- l'audio non
# e' ancora pronto quando compare.
TESTO_ATTESA = "Un momento..."
# Come l'app dichiara a Windows di saper gestire la scala dello schermo (125%,
# 150%...). E' il valore di `SDL_WINDOWS_DPI_AWARENESS`, che SDL legge quando si
# accende il video: lo mette `main.App.__init__` subito prima di `pygame.init()`.
#
# Senza, ne' l'exe ne' Python lo dichiarano (nessuna riga "dpi" nei loro
# manifesti, e pygame-ce non lo fa da se'): con la scala al 150% su uno schermo
# 2560x1440 l'app vedeva un desktop di 1707x960, disegnava a quella misura e
# Windows la stirava di una volta e mezza come una fotografia. Misurato il
# 14 ottobre 2026 su righe bianche e nere larghe un pixel: 100% di pixel grigi
# senza, 0% con, in finestra e a schermo intero. Le misure a schermo non
# cambiano, perche' tutto e' frazione dell'altezza: cambiano solo i pixel su
# cui si disegna, che diventano quelli veri (fino a 2,25 volte tanti al 150%).
#
# "permonitorv2" e non "system": secondo la documentazione di Windows e' quello
# che segue la scala di ciascuno schermo quando ce ne sono due con scale diverse
# (portatile + LIM) e che ridimensiona da se' anche la barra del titolo. Con due
# schermi non e' stato misurato: la misura del 14 ottobre e' su uno solo.
SCALA_WINDOWS_SDL = "permonitorv2"

# --- Schermata Giochi (Impostazioni -> Giochi, ui/scena_giochi.py) -----------
# L'educatrice toglie dalla scelta i giochi che a un bambino non servono (E11 del
# piano di ottobre, 24 ottobre 2026). DUE PAGINE DA CINQUE card (decisione di
# Riccardo): cinque card piu' una freccia superano la redline "<= 5 elementi per
# schermata", ed e' una deroga voluta, come per Record giochi -- la schermata e'
# per un adulto, e sfogliarne quattro da tre per accendere e spegnere dieci
# giochi costava il doppio dei gesti.
#
# Ogni card mostra lo STESSO disegno che il bambino vede in "Scegli il gioco",
# cosi' l'educatrice sa esattamente quale card sparisce. Sotto, il titolo e lo
# stato scritto ("Acceso" / "Spento") accanto a un quadratino pieno con la spunta
# o vuoto: lo stato non e' mai affidato al solo colore.
GIOCHI_PER_PAGINA_IMPOSTAZIONI = 5
# Il blocco card + titolo + stato si CENTRA su questa y (24 ottobre 2026): prima
# il bordo alto era fisso al 22 % e il blocco restava spinto in alto, con un
# vuoto grande sotto (Riccardo). 0,53 sta a meta' fra il titolo (0,12) e la
# riga dei comandi in fondo (0,94); l'avviso a 0,84 resta libero (test).
CENTRO_Y_BLOCCO_GIOCHI = 0.53
FRAZIONE_CARD_GIOCHI = 0.80             # lato della card / larghezza della cella
FRAZIONE_ALTEZZA_CARD_GIOCHI = 0.36     # tetto del lato, in altezze di schermo
GAP_TITOLO_GIOCHI = 0.015               # aria fra card e titolo
FRAZIONE_ALTEZZA_TITOLO_GIOCHI = 0.12   # fascia del titolo (fino a due righe)
FRAZIONE_ALTEZZA_STATO_GIOCHI = 0.06    # riga "Acceso" / "Spento"
CENTRO_Y_AVVISO_GIOCHI = 0.84           # "Deve restare almeno un gioco"
TESTO_AVVISO_GIOCHI = "Deve restare almeno un gioco"

# --- Icona sul desktop (ui/scena_icona.py) ------------------------------------
# La domanda alla prima apertura e le sue risposte, solo nella versione dello Store
# (core/collegamento.py, 15 dicembre 2026). Per ogni pagina: lo slug della clip, il
# titolo e le righe sotto. La clip dice titolo e righe di fila, composti da
# scripts/genera_manifesto_voci.py: voce e scritta non possono divergere.
ICONA_PAGINE = {
    "domanda": ("icona_domanda", "Vuoi l'icona sul desktop?",
                ("Così apri il programma", "con un doppio clic.")),
    "creato": ("icona_creata", "Fatto!", ("L'icona è sul desktop.",)),
    "gia_presente": ("icona_gia_presente", "C'è già!", ("L'icona è sul desktop.",)),
    "non_riuscito": ("icona_non_riuscita", "Non ha funzionato.",
                     ("Puoi riprovare", "dalle Impostazioni.")),
}
CENTRO_Y_TITOLO_ICONA = 0.22
LARGHEZZA_TITOLO_ICONA = 0.90      # il titolo si misura: a 1280x720 non deve sbordare
CENTRO_Y_RIGHE_ICONA = 0.40
CENTRO_Y_PULSANTI_ICONA = 0.725
PULSANTE_ICONA = (0.30, 0.13)      # (larghezza, altezza): quelli di "Vuoi uscire?"
GAP_PULSANTI_ICONA = 0.06

# --- Schermata Record giochi (ui/scena_record.py) -----------------------------
# Una riga per gioco, TOTALE_GIOCHI righe, tutte in una schermata sola: niente
# scorrimento, che era il difetto della vecchia tabella delle statistiche.
# Dieci righe superano la redline "<= 5 elementi per schermata": e' una deroga
# voluta (richiesta di Riccardo, 26 agosto 2026) e sono una TABELLA da leggere,
# non dieci comandi fra cui scegliere -- nessuna riga prende il focus.
#
# Il titolo sta piu' in alto del solito 0.12 perche' l'altezza serve tutta alle
# righe: sono loro l'informazione, e con dieci ogni centesimo vale corpo del
# carattere. Il conto da rifare se queste fasce cambiano: 10 * 0.077 + 9 * 0.008
# = 0.842, da 0.140 si arriva a 0.982 -- restano 19 px in fondo a 1080p e 12 a
# 720p. Sopra il vincolo e' doppio: il titolo finisce a 0.125 (1080p) e il
# pulsante Indietro, che sta in alto a sinistra dove comincia la prima riga,
# a 0.11.
CENTRO_Y_TITOLO_RECORD = 0.075
AREA_TOP_RIGHE_RECORD = 0.140       # y del bordo alto della prima riga
FRAZIONE_ALTEZZA_RIGA_RECORD = 0.077   # 79 px a 1080p, 52 a 720p
GAP_RIGHE_RECORD = 0.008
# La riga NON e' larga quanto lo schermo: nome a sinistra e punteggio a destra
# sono le due cose da leggere insieme, e su una riga larga 0.9 il bambino se le
# ritroverebbe a mille pixel di distanza. Stretta non costa niente in corpo del
# carattere, perche' a decidere il corpo e' l'altezza della riga.
FRAZIONE_LARGHEZZA_RIGA_RECORD = 0.66
# Rientri del testo dentro la riga, PER LATO (frazioni della riga).
MARGINE_ORIZZONTALE_RIGA_RECORD = 0.04
MARGINE_VERTICALE_RIGA_RECORD = 0.10
# Il corpo del carattere non sta qui: si MISURA (widget.font_nel_riquadro) sulla
# riga piu' lunga possibile, ed e' uno solo per tutte e dieci le righe. Viene 60
# px a 1080p e 38 a 720p -- sempre piu' del corpo piccolo dell'app, e con dieci
# righe piu' un titolo e' anche il massimo che l'altezza consenta. A comandare e'
# l'altezza della riga: in larghezza il nome piu' lungo occupa 709 px su 1166.
# Il punteggio che non c'e' ancora: i giochi dal sesto in poi non esistono, e un
# gioco esistente puo' non essere mai stato giocato. Lo zero direbbe una cosa
# falsa (una partita andata male), il trattino non dice niente ed e' giusto.
SENZA_RECORD = "—"

# --- Schermata "Scegli il gioco" (ui/scena_scelta_gioco.py) -------------------
# Il pulsante GIOCO del Percorso non apre piu' un gioco deciso da un ciclo: apre
# questa, che e' il SENTIERO dal rifugio alla vetta con tutti e dieci i posti
# (richiesta dell'educatrice, 27 agosto 2026 -- molti bambini si fissano su un
# gioco solo, o ne leggono uno meglio degli altri).
#
# Quattro pagine da TRE POSTI: rifugio + giochi 1-2, giochi 3-4-5, 6-7-8,
# 9-10 + vetta. Tre e' il numero giusto e non e' un caso: con tre card piu' le
# due frecce si resta a CINQUE elementi a schermata, cioe' dentro la redline,
# senza le deroghe che sono servite alla pagina Record giochi.
CENTRO_Y_TITOLO_SCELTA = 0.085
POSTI_PER_PAGINA_SCELTA = 3
# Quanta larghezza occupa la fila dei tre posti: il resto sono i due margini
# dove stanno le frecce.
FASCIA_POSTI_SCELTA = 0.86
# Il blocco (scenografia + card + titoli) si CENTRA nella fascia che va da qui
# al fondo dello schermo, invece di partire da una quota fissa: cosi' non resta
# la striscia vuota in fondo (richiesta di Riccardo, 27 agosto 2026). La fascia
# comincia appena sotto il titolo di pagina.
AREA_TOP_CONTENUTO_SCELTA = 0.12
# Il lato della card: il minimo fra quello che consente la cella e quello che
# consente l'altezza, come i tasti quadrati della tastiera virtuale. A 1920x1080
# viene 440 px, a 1280x720 viene 293 -- le tessere piu' grandi dell'app dopo
# quelle della home, che e' il punto di tutta la schermata.
FRAZIONE_CARD_SCELTA = 0.76         # lato / larghezza della cella
FRAZIONE_ALTEZZA_CARD_SCELTA = 0.42  # lato / altezza dello schermo
# Il titolo INTERO sotto la card (decisione di Riccardo: dentro la card va solo
# l'immagine). Due righe al massimo e corpo MISURATO, uno solo per tutte e dieci
# le card -- dieci corpi diversi si leggerebbero come dieci cose di importanza
# diversa, ed e' la lezione della pagina Record giochi.
GAP_TITOLO_SCELTA = 0.025
FRAZIONE_ALTEZZA_TITOLO_SCELTA = 0.17
RIGHE_TITOLO_SCELTA = 2
# Rifugio e vetta sono piu' GRANDI delle card e stanno direttamente sul fondo,
# senza il pannello chiaro (richiesta di Riccardo, 27 agosto 2026): non sono
# tessere da premere, sono l'inizio e la fine del sentiero. Frazione del lato
# della card; il tetto e' la cella, se no mangerebbero il varco delle orme.
FRAZIONE_SCENOGRAFIA_SCELTA = 1.30
# Le frecce di pagina: molto piu' grandi di quelle del Percorso ("freccia bella
# evidente" era la richiesta). L'altezza e' un tetto, non una misura: il triangolo
# e' largo 0.7 della propria altezza, e se il margine non lo contiene comanda la
# larghezza -- la stessa regola del lato dei tasti della tastiera virtuale. Viene
# 114x164 px a 1080p e 75x108 a 720p.
FRAZIONE_ALTEZZA_FRECCIA_SCELTA = 0.20
FRAZIONE_LARGHEZZA_FRECCIA_SCELTA = 0.06
# Le orme fra un posto e il successivo: sono il SENTIERO, cioe' la cosa che dice
# "questi dieci giochi sono un percorso" senza bisogno di leggere niente.
#
# Non stanno piu' in fila in mezzo al varco: descrivono una MEZZA LUNA, che
# scavalca il varco una volta per SOPRA e una volta per SOTTO (richiesta di
# Riccardo, 27 agosto 2026). L'arco e' una semiellisse: in orizzontale largo
# quanto il varco, in verticale alto quanto dice la frazione qui sotto -- che e'
# quello che lo rende una mezza luna e non una gobba appena accennata.
#
# Sul varco stretto le impronte si sovrappongono in x: a tenerle staccate e' la
# QUOTA sull'arco, ed e' anche il motivo per cui sono tre e non due (tre cadono
# a un sesto, meta' e cinque sesti, cioe' a quote diverse a due a due).
ORME_PER_TRATTO_SCELTA = 3
# TRE impronte per arco -- capo, cima e coda -- e il numero non e' estetico: e'
# il massimo che si stacca a tutte e due le risoluzioni. Con cinque, quelle a un
# quarto e a meta' dell'arco distano in verticale meno di un terzo della gobba, e
# a 720p (dove la gobba e' 44 px) si sovrappongono. Con tre, la cima dista una
# gobba intera dalle altre due e le altre due sono ai capi opposti del varco.
#
# La misura dell'impronta ha due tetti, tutti e due misurati: piu' bassa della
# gobba (se no cima e capi si toccano) e larga meno di meta' varco (se no si
# toccano i due capi, che stanno alla stessa quota). Un'impronta di questo
# ricalco e' larga fino a una volta e due terzi la propria altezza.
FRAZIONE_ORMA_SCELTA = 0.034        # altezza dell'orma / altezza dello schermo
# La gobba sta sotto la META' del varco: un arco piu' alto che largo non si
# legge come una mezza luna, si legge come uno zigzag verticale. E' il vincolo
# che ha fatto stringere la card da 0.80 a 0.76 della cella -- il varco doveva
# arrivare a 132 px a 1080p perche' l'arco avesse da distendersi.
FRAZIONE_ARCO_ORME_SCELTA = 0.061   # sporgenza dell'arco / altezza dello schermo

# --- Schermata Percorso, hub della lezione (Fase 3) ---------------------------
# Riquadri come (x, y, larghezza, altezza) in frazioni dello schermo.
# Impianto a DUE COLONNE: la tastiera si prende la meta' sinistra, la colonna
# destra tiene la marmotta-guida e i tasti nuovi della lezione.
#
# Il vincolo piu' stretto e' la tastiera: i tasti sono quadrati (vedi
# ui/widget_tastiera.py) e il passo e' min(larghezza/15u, altezza/5u).
# Qui comanda la LARGHEZZA, ed e' il fatto piu' importante di questa sezione:
# la fascia e' piu' alta di quanto serva (le 5 righe chiedono 360 px sui 475
# disponibili a 1080p), quindi allungarla in verticale non ingrandisce i tasti
# di un pixel -- l'unica leva e' la larghezza.
# Restavano bande nere ai lati: la tastiera si e' presa quasi tutto il margine
# sinistro (0.04 -> 0.02) e un filo di larghezza dalla colonna destra (0.30 ->
# 0.29). Il lato del tasto passa da 64 a 72 px (1920x1080) e da 43 a 48 (1280x720).
# La colonna NON si puo' stringere oltre 0.29: la riga dei tasti nuovi della
# lezione 1 ("a s d f l SPAZIO") e' larga 548 px a 1080p, e sotto quella soglia
# "SPAZIO" andrebbe a capo finendo sull'icona della vetta.
RIQUADRO_TASTIERA_PERCORSO = (0.02, 0.24, 0.645, 0.44)
RIQUADRO_COLONNA_PERCORSO = (0.685, 0.24, 0.29, 0.36)
FRAZIONE_PANNELLO_GUIDA = 0.66      # quota della colonna presa dalla marmotta-guida
PROPORZIONE_PANNELLO_GUIDA = 1.35   # larghezza massima del pannello in altezze
# Rifugio e vetta stanno SOPRA la barra, fra la tastiera e la barra stessa: il
# margine con la tastiera e' il secondo conto da rifare se le fasce cambiano.
# Sulla barra resta la sola VETTA, in fondo: sta sopra la colonna destra, fuori
# dalla larghezza della tastiera. Il rifugio a meta' strada e' stato tolto perche'
# cadeva proprio sotto la tastiera e ne teneva basso il tasto; la soglia delle
# frasi resta segnata dalla tacca sulla barra e dalla scritta FRASI.
FRAZIONE_ICONA_BARRA = 0.085        # lato del pannellino della vetta
CENTRO_ICONA_BARRA = 0.68           # y del suo centro
RIQUADRO_BARRA_PERCORSO = (0.05, 0.73, 0.90, 0.042)
# L'altezza si ferma a 0.97: la cornice di focus dei pulsanti sporge di
# FOCUS_SPORGENZA_PX per lato e a 1280x720 il margine e' tutto quello che c'e'.
RIQUADRO_BOTTONI_PERCORSO = (0.05, 0.835, 0.90, 0.135)
FRAZIONE_ICONA_BOTTONE = 0.64       # lato dell'icona dentro il pulsante
# Quanto il disegno e' piu' piccolo del suo pannello: il contorno nero non deve
# mai toccare il bordo (stessa logica di FRAZIONE_ILLUSTRAZIONE_AVATAR).
FRAZIONE_ILLUSTRAZIONE_PANNELLO = 0.86
# Tutorial: coi tasti quadrati e' l'ALTEZZA della fascia a decidere la misura del
# tasto. Dalla Fase 3 le mani non hanno piu' un riquadro proprio sotto la tastiera
# (RIQUADRO_MANI_TUTORIAL, tolta): si ancorano ai tasti della fila base e stanno
# SOPRA la tastiera, quindi la fascia della tastiera si allarga e prende anche lo
# spazio che era delle mani, lasciando in fondo solo l'etichetta ridondante.
RIQUADRO_TASTIERA_TUTORIAL = (0.05, 0.28, 0.90, 0.55)
# La fila dei pulsanti in alto, uno per tasto nuovo: (y, altezza) in frazioni
# dello schermo. Fino al 24 ottobre 2026 erano (0.15, 0.10) con la scritta in
# font_piccolo, 49 px a 1080p dentro un pulsante di 107: l'educatrice le trovava
# piccole (E6), e "!", "-" o '"' quasi sparivano. Ora la scritta si MISURA nel
# pulsante (widget.font_nel_riquadro) e il pulsante e' piu' alto: finisce a 0.26,
# sotto la cornice di focus resta un filo prima della tastiera (0.28).
PULSANTI_TUTORIAL = (0.125, 0.13)
# Quanto della parte interna del pulsante puo' occupare la scritta.
FRAZIONE_SCRITTA_PULSANTE_TUTORIAL = 0.78
# Il PROSEGUI della pagina "Dove mettere le dita" (E15): sta nella
# stessa fascia, al centro, largo quanto due pulsanti dei tasti.
LARGHEZZA_PROSEGUI_DITA = 0.26
# I due passi di quella pagina: (slug della clip, scritta in basso, testo detto
# dalla voce, dita accese). La scena e scripts/genera_manifesto_voci.py leggono
# questa stessa tupla, quindi scritta, voce e dita non possono divergere. Una
# clip per passo: il canale voce accoda una sola clip in piu'. Erano tre (gli
# indici da soli, poi le altre dita): Riccardo li ha voluti due, le otto dita
# insieme e poi i pollici (24 ottobre 2026).
ISTRUZIONI_PASSI_DITA = (
    ("dita_fila_base", "Indici su F e J, le altre dita accanto",
     "Appoggia gli indici sulla effe e sulla gei: hanno un trattino in rilievo, "
     "lo senti con il dito. Le altre dita stanno accanto, una per tasto.",
     ("mignolo_sx", "anulare_sx", "medio_sx", "indice_sx",
      "indice_dx", "medio_dx", "anulare_dx", "mignolo_dx")),
    ("dita_pollici", "Pollici sulla BARRA SPAZIATRICE",
     "I pollici riposano sulla BARRA SPAZIATRICE. Da qui le dita partono, e qui tornano.",
     ("pollice_sx", "pollice_dx")),
)

# Il limite di 6 profili (`MAX_PROFILI`, Fase 3) e il suo avviso a tempo
# (`DURATA_AVVISO_S`) sono stati tolti il 29 agosto 2026: il limite reggeva
# perche' oltre sei tessere la griglia andava a tre righe e si rimpiccioliva.
# Da quando "Profili salvati" pagina a tre tessere per volta
# (`ui/scena_profili_salvati.py::_TESSERE_PER_PAGINA`) la tessera non si
# rimpicciolisce mai, quindi il limite non protegge piu' niente.

# --- Tastiera virtuale (Fase 3) -----------------------------------------------
# La geometria (quali tasti, dove, quanto larghi) sta nei dati/tastiera_*.json
# elencati in TASTIERE_DISPONIBILI, uno per geometria: qui restano solo le
# misure di disegno, in frazioni del LATO del tasto, che sono le stesse per tutte
# e tre.
#
# Serigrafie: QUALI glifi vanno su ogni tasto lo dice il file dei dati (campi
# `stile` e `glifi`), non il codice -- sui tasti lettera l'incisione e' una sola,
# la maiuscola, come su una tastiera vera. Anche i corpi relativi dei ruoli
# (principale e base 100 %, MAIUSC 83 %, Alt Gr 74 %) stanno nel file.
# Qui resta solo il corpo assoluto del 100 %: e' il massimo che consente di
# impilare base e MAIUSC senza che si tocchino, perche' l'inchiostro di una
# maiuscola e' ~0.72 del corpo, quindi 0.72 * (1 + 0.83) * corpo + 2 * margine
# <= lato. Vale anche per il glifo centrato dei tasti lettera, che ha lo stesso
# corpo del ruolo `base` (lo dice la tabella dei corpi relativi).
#
# Il conto vale per Liberation. Con Luciole (24 ottobre 2026) l'inchiostro e'
# piu' alto -- la "(" scende e sale fino a 1,04 volte il corpo -- e i simboli
# impilati si accavallavano; un po' anche con Liberation, la "|" sulla "\".
# Da allora ogni tasto con piu' incisioni MISURA il proprio corpo
# (ui/widget_tastiera.py::corpi_serigrafie): parte da qui e scende quanto basta
# perche' l'inchiostro di due serigrafie resti staccato di SPAZIO_SERIGRAFIE
# del lato (almeno 2 px). Le lettere, che hanno un'incisione sola, non scendono.
FRAZIONE_FONT_SERIGRAFIA = 0.50       # corpo del 100 %
SPAZIO_SERIGRAFIE = 0.02
# Rientro dai bordi, a cui il codice somma lo spessore del contorno: senza, sui
# tasti piccoli della scena Percorso l'inchiostro finiva dentro la cornice.
MARGINE_SERIGRAFIA = 0.10
FRAZIONE_FONT_ETICHETTA_TASTO = 0.30  # TAB, BLOC, MAIUSC, INVIO, CTRL, ALT GR...
RAGGIO_TASTO_PX = 8                   # arrotondamento degli angoli
BORDO_TASTO_PX = 3                    # spessore del contorno di un tasto normale
# Contorno del tasto DA PREMERE. Era scritto come tema.FOCUS_BORDO_PX*2, ma non
# e' una cornice di focus -- non dice "sei qui", dice "batti questo" -- e quando
# lo spessore del focus e' salito a 7 sarebbe diventato 14 px su un tasto.
BORDO_BERSAGLIO_PX = 8

# --- Schermata dell'esercizio Tasti (Fase 3) ----------------------------------
# Rifacimento sul modello del riferimento portato da Riccardo: la lettera in un
# riquadro in alto, la TASTIERA intera al centro col tasto da premere acceso, le
# MANI sopra la tastiera (ui/mani.py). Quattro elementi: riquadro lettera,
# contatori, tastiera, mani.
#
# Revisione del 23 agosto 2026, tre osservazioni dell'educatrice dopo averla
# vista in uso con un bambino:
# - il riquadro nero "Hai premuto: X" e' SPARITO (qui e nelle Frasi). Resta il
#   suono d'errore, che invece va bene com'e';
# - e' sparito anche il NOME DEL DITO, che stava in mezzo alla riga informativa:
#   scritto in font_piccolo, il bambino non lo vedeva. E' un indebolimento
#   consapevole della ridondanza testuale (il dito acceso sulle mani non ha piu'
#   una scritta che lo doppi): restano il tasto col bordo doppio e il dito
#   disegnato opaco, cioe' due segnali su tre;
# - "Corretti" ed "Errori" si prendono lo spazio bianco liberato dal riquadro
#   d'errore, incolonnati in alto a destra e molto piu' grandi (erano in
#   font_piccolo ai due estremi di una riga sopra la tastiera).
#
# Il riquadro della lettera prende tutta l'altezza libera in alto: parte a 0.025 e
# finisce a 0.225. In larghezza si ferma a 0.625 perche' a 0.645 cominciano i
# contatori: e' QUELLO il vincolo che impedisce di allargarlo ancora.
RIQUADRO_LETTERA_TASTI = (0.375, 0.025, 0.25, 0.200)
RIQUADRO_TASTIERA_TASTI = (0.04, 0.270, 0.92, 0.540)
# I due contatori, uno sopra l'altro, a destra della lettera. Il corpo lo MISURA
# widget.font_nel_riquadro su META' riquadro e sulla stringa piu' lunga
# ("Corretti: 20 / 20"), cosi' le due righe non cambiano misura quando il numero
# passa da una cifra a due -- stesso motivo per cui la lettera si misura
# sull'altezza del proprio riquadro e non sul glifo.
RIQUADRO_CONTATORI_TASTI = (0.645, 0.030, 0.320, 0.190)
# Quanto del riquadro puo' riempire la lettera. Non e' piu' una frazione da cui
# ricavare il corpo a occhio (era 0.62, e il glifo galleggiava in mezzo al vuoto):
# il corpo lo MISURA widget.font_nel_riquadro, prendendo il piu' grande che ci sta.
FRAZIONE_INCHIOSTRO_RIQUADRO_LETTERA = 0.92
# Accendere il tasto giusto trasforma l'esercizio da richiamo a copiatura: il
# riferimento fa cosi', ma l'interruttore resta perche' l'educatrice possa
# toglierlo ai bambini piu' avanti. Le mani restano comunque, quindi l'aiuto sul
# metodo (quale dito) non si perde.
MOSTRA_BERSAGLIO_TASTI = True

# --- Schermata dell'esercizio Frasi (Fase 3) ----------------------------------
# Era l'ultima schermata rimasta a solo testo. Ora sotto la frase c'e' la
# TASTIERA col tasto da premere acceso, **senza mani**: la frase e' lunga e si
# porta via l'altezza, e qui il bambino sa gia' quale dito usare (ci arriva
# dall'esercizio Tasti e dal Tutorial). Cinque elementi: contatore, frase con la
# barra del progresso, tastiera e i due pulsanti in fondo.
#
# Revisione del 23 agosto 2026: via il riquadro nero "Hai premuto: X" (resta il
# suono d'errore) e "Frecce: cambia frase" e' diventato un PULSANTE vero, gemello
# di "Ripeti frase" all'estremo opposto della stessa fascia -- cliccabile, con la
# sua cornice di focus e la sua clip vocale. Le frecce continuano a funzionare.
#
# E4 + E18 del piano di ottobre 2026 (23 ottobre): frase E tastiera piu' grandi,
# misurate insieme. Lo spazio c'era: la fascia della frase era alta per DUE
# righe, ma dal 23 agosto ogni frase ne usa una. Ora la fascia e' alta una riga
# e la tastiera sale a prendersi il resto. Conti a 1920x1080 / 1280x720, da
# rifare se le fasce cambiano:
# - frase: corpo massimo 145 / 97 px (era 124 / 82, +17 %). La fascia e' alta
#   quanto UNA riga al corpo massimo del carattere piu' alto fra quelli
#   selezionabili (Atkinson: 270 / 181 px con l'interlinea), cosi' nessun
#   carattere viene rimpicciolito per l'altezza. Atkinson e' uscito il 24
#   ottobre 2026 e i tre di oggi hanno tutti la riga piu' bassa, quindi la
#   fascia ha un filo d'aria in piu' e non e' stata toccata (pacchetto chiuso); ed e' larga 0.94 invece di
#   0.90, che basta a far stare al massimo tutte le frasi del corpus tranne una;
# - tastiera: tasto da 101 / 67 px (era 84 / 56, +20 %). Qui comanda quasi la
#   LARGHEZZA: il blocco e' largo ~1720 px su 1805, e l'altezza ne darebbe
#   appena un paio di pixel in piu'. A 4:3 comanda solo la larghezza, e il
#   tasto resta quello di prima (56 px a 1024x768);
# - la fascia della frase comincia a 0.075, sotto "Frase N / M": il testo vi e'
#   centrato, e la sua cima resta sotto il pulsante Indietro globale (0.095).
#
# Fino al 23 ottobre: fascia (0.05, 0.085, 0.90, 0.330) e tastiera (0.03, 0.425,
# 0.94, 0.450), corpo 0.115. L'altezza della tastiera e il tasto da 84 px erano
# "chiusi" (CLAUDE.md, l'esercizio Frasi): li ha riaperti Riccardo per questo.
RIQUADRO_FRASE_FRASI = (0.03, 0.075, 0.94, 0.255)
RIQUADRO_TASTIERA_FRASI = (0.03, 0.338, 0.94, 0.537)
# Fascia in fondo, due pulsanti speculari della stessa misura: "Cambia frase" a
# sinistra (dove stava la scritta "Frecce: cambia frase") e "Ripeti frase" a
# destra. Per tutti e due: hover = focus, clic = attiva, TAB li raggiunge in
# quest'ordine. F1 resta la scorciatoia del secondo e NON si scrive a schermo.
RIQUADRO_CAMBIA_FRASI = (0.040, 0.885, 0.295, 0.100)
RIQUADRO_RIPETI_FRASI = (0.665, 0.885, 0.295, 0.100)
Y_CONTATORE_FRASI = 0.050   # "Frase N / M"
Y_AIUTI_FRASI = 0.935       # legenda "Invio = R cerchiata", fra i due pulsanti
X_AIUTI_FRASI = 0.500       # ... e quindi centrata: i lati sono occupati
# Il corpo del carattere resta ADATTIVO per frase (si parte dal massimo e si
# scende finche' l'impaginato sta nella fascia). Dal 23 agosto 2026 il corpus e'
# scritto perche' ogni frase stia su UNA RIGA (richiesta dell'educatrice: andando
# a capo o rimpicciolendo il bambino non le leggeva piu'). Col massimo alzato il
# 23 ottobre a 145 / 97 px, le frasi piu' lunghe non ci stanno piu' tutte: quelle
# scendono quanto basta per restare su una riga -- oggi una sola, "Hai ragione:
# la salita e' dura." (lezione 9), a ~135 px -- e mai sotto i 124 / 82 px di
# prima. Lo garantisce un test sul corpus vero (tests/test_scena_frasi.py), non
# questi numeri.
#
# Il ciclo di riduzione serve anche a 4:3, dove la fascia e' molto piu' stretta:
# meglio una frase rimpicciolita che una frase tagliata.
FRAZIONE_FONT_FRASE_MAX = 0.135
FRAZIONE_FONT_FRASE_MIN = 0.060
# Come MOSTRA_BERSAGLIO_TASTI: l'educatrice puo' spegnere l'aiuto sulla tastiera
# ai bambini piu' avanti. Qui la frase resta comunque scritta a schermo.
MOSTRA_BERSAGLIO_FRASI = True

# --- Mani sopra la tastiera (Fase 3) ------------------------------------------
# DEROGA VOLUTA alla redline "niente trasparenze", decisa da Riccardo dopo aver
# visto le due versioni a confronto: le mani CAVE (solo contorno, interno
# ritagliato) tenevano i tasti leggibili al 100% ma facevano confusione, con nove
# contorni sovrapposti al reticolo della tastiera. Con MANI_TRASPARENTI le mani
# sono sagome piene semitrasparenti, come nel riferimento. Costo: i tasti coperti
# perdono contrasto. Mettendo False si torna alle mani cave, che restano nel
# codice apposta per poterle riprovare sul campo con l'educatrice.
MANI_TRASPARENTI = True
ALFA_MANI = 105  # su 255 (~40%): sopra si perde la tastiera, sotto spariscono le mani

# Misure in LATI DI TASTO: le mani sono ancorate ai tasti della fila base, non a
# un riquadro proprio, quindi seguono la risoluzione senza altri conti.
#
# PER DITO, non piu' un solo scalare per tutte e quattro (rifacimento Fase 3):
# con tre numeri uguali le dita venivano quattro barre identiche e parallele con
# le nocche in fila su una retta, ed e' quello che faceva sembrare la mano un
# guanto. Nessun disegno puo' correggerlo, perche' il difetto nasce nel montaggio.
#
# Le LUNGHEZZE differenziate producono l'arco delle nocche, e vanno nell'ordine
# di una mano vera: il MEDIO e' il dito piu' lungo e ha la nocca piu' lontana dai
# tasti, il MIGNOLO il piu' corto. La prima versione le aveva invertite (mignolo
# 2.55, medio 2.24) su un ragionamento sulla flessione delle dita: a schermo si
# leggeva solo come una mano sbagliata, ed e' la segnalazione di Riccardo.
#
# Il POLLICE e' corto, spesso e molto inclinato verso l'interno: sono le due
# caratteristiche che lo distinguono a colpo d'occhio dalle altre dita. Batte la
# barra spaziatrice, che e' il tasto piu' frequente di tutti.
FRAZIONE_LUNGHEZZA_DITO = {   # dal centro del tasto di riposo alla nocca
    "mignolo": 2.35, "anulare": 2.60, "medio": 2.75, "indice": 2.55,
    "pollice": 1.45,
}
# Larghezze in proporzioni antropometriche.
FRAZIONE_LARGHEZZA_DITO = {
    "mignolo": 0.74, "anulare": 0.86, "medio": 0.92, "indice": 0.94,
    "pollice": 1.15,
}
# Divergenza a ventaglio fra dita adiacenti (5-8 gradi). Gradi, positivo = punta
# verso destra per la mano SINISTRA; per la destra si inverte col resto dello
# specchiamento. Si somma all'angolo calcolato per il dito attivo e vale anche
# per le dita a riposo.
ANGOLO_RIPOSO_DITO = {
    "mignolo": -11.0, "anulare": -4.5, "medio": 1.0, "indice": 8.5,
    "pollice": 38.0,
}
# Quanto un dito puo' allungarsi e accorciarsi rispetto alla propria lunghezza a
# riposo. Sono due limiti simmetrici: si allunga per arrivare alla fila dei
# numeri, si accorcia per piegarsi sulla fila bassa -- che e' quello che fa un
# dito vero, e che la prima versione vietava, lasciando ferma tutta la fila
# z x c v b n m , . - (segnalazione di Riccardo).
FRAZIONE_ALLUNGO_MAX_DITO = 2.35   # oltre, la punta si ferma prima del bersaglio
FRAZIONE_ACCORCIA_MIN_DITO = 0.50  # sotto, il dito resta a riposo
# Oltre questo angolo dalla verticale il dito resta a riposo. Numeri misurati a
# 1920x1080 e 1280x720, che danno le stesse cifre perche' tutto deriva dal lato
# del tasto (allungo = lunghezza richiesta / lunghezza a riposo):
#   numeri        allungo 1.89-2.21   angolo max 23.8
#   alta          allungo 1.44-1.75   angolo max 30.8
#   base          allungo 1.00-1.43   angolo max 45.6  (u-accentata)
#   bassa         allungo 0.55-0.88   angolo max 53.4  (b)
#   MAIUSC sx     allungo 0.96        angolo     59.5
#   MAIUSC dx     allungo 1.31        angolo     68.2
# Con 70 gradi ci arrivano tutti, compresi i due MAIUSC: il mignolo che allunga
# di lato verso il tasto MAIUSC e' il gesto vero, e senza di quello la maiuscola
# mostrava una mano sola in movimento.
ANGOLO_MAX_DITO = 70.0
# Il POLLICE tiene il limite stretto, ed e' il solo caso speciale della regola.
# Il suo unico bersaglio fuori dalla barra spaziatrice e' Alt Gr, che gli chiede
# 64.9 gradi e un allungo di 2.36: sarebbe una barra sbieca lunghissima, su un
# dito che si riconosce proprio per essere corto e tozzo. Su Alt Gr il pollice
# resta a riposo e il collegamento resta triplo -- tasto acceso, pollice opaco,
# "ALT GR" scritto nella riga informativa.
ANGOLO_MAX_POLLICE = 45.0
# Con MAIUSC (o Alt Gr) le dita che si muovono sono due, e vanno in SEQUENZA:
# prima il modificatore, che poi si tiene premuto, e solo dopo la lettera. E' la
# sequenza che il bambino deve imparare, e mostrarla simultanea la nascondeva.
# Questa e' la quota di avanzamento che spetta alla prima fase; ogni fase dura
# DURATA_ANIMAZIONE_MS, quindi una maiuscola impiega il doppio di una lettera.
FRAZIONE_FASE_MODIFICATORE = 0.5
FRAZIONE_MARGINE_PALMO = 0.12         # quanto il dorso sporge oltre le colonne esterne
# Quanto il dorso risale sopra la nocca piu' alta. Alzata da 0.15 a 0.26 col
# nuovo disegno: con le dita inclinate dal ventaglio la base scopre la giunzione
# col dorso, e la sovrapposizione maggiore la nasconde.
FRAZIONE_SOVRAPPOSIZIONE_PALMO = 0.26
# Il pollice non si muove mai: il pool dei caratteri esclude lo spazio, quindi la
# barra spaziatrice non e' mai un bersaglio, e su Alt Gr lo ferma ANGOLO_MAX_POLLICE.
# Dove la punta del dito tocca il tasto, in frazioni dell'altezza dal bordo alto.
# Con le mani cave stava a 0.92, cioe' sul bordo BASSO: le dita salgono da sotto e
# coprono tutto fra la nocca e la punta, e un dito pieno si mangiava la lettera.
# Con le mani velate la lettera si legge attraverso, quindi le dita possono stare
# davvero SOPRA la fila base -- che e' come si tengono le mani, ed e' la posizione
# che il bambino deve imparare a riconoscere.
FRAZIONE_PUNTA_SUL_TASTO = 0.58

# --- Avatar illustrati (Fase 3) -----------------------------------------------
# Frazioni del riquadro passato a ui.avatar.disegna_avatar: l'animale entra in un
# quadrato piu' piccolo del pannello, cosi' il contorno nero non tocca mai il bordo.
FRAZIONE_ILLUSTRAZIONE_AVATAR = 0.86
FRAZIONE_PANNELLO_AVATAR = 0.98
# Gli avatar fra cui sceglie il bambino quando crea il profilo: i sei animali di
# montagna, la marmotta per prima perche' e' quella proposta. La guida e il
# rifugista ne sono usciti il 24 ottobre 2026 (E8 e decisione D5 del piano di
# ottobre): i loro disegni restano, perche' servono ai giochi dello zaino e della
# parete, ma stanno in `ui.avatar.AVATAR_DISEGNI` e non qui.
#
# Sta in config e non in ui/avatar.py perche' lo legge anche
# `core/profili.py`, che non importa ui/: un profilo salvato con un avatar che
# non e' in questo elenco si legge come marmotta. Niente trasloco dei file: il
# profilo si riscrive da solo al primo salvataggio.
AVATAR_PROFILI = ("marmotta", "stambecco", "aquila", "orso", "lupo", "cervo")
AVATAR_PROFILO_DEFAULT = AVATAR_PROFILI[0]
TESTO_MAIUSCOLO_DEFAULT = False    # testo esercizi minuscolo di default

# --- Punteggio e sblocchi per lezione (FASE-2 §5) -----------------------------
# Barra del Percorso a DUE tratti (decisione educatrice): LETTERE (0 -> 50) e
# FRASI (50 -> 100), ognuno da 50 punti. Il gioco NON e' piu' un tratto della
# barra (ha la sua barra SENTIERO interna): si sblocca a frasi completate (100).
SOGLIA_FRASI = 50          # punti per sbloccare l'esercizio frasi (fine tratto LETTERE)
SOGLIA_GIOCO = 100         # punti per sbloccare il minigioco (= frasi completate)
PUNTI_MAX_LEZIONE = 100    # tetto dei punti accumulabili per lezione

# Coefficienti di attribuzione punti. PROVVISORI: vanno tarati sul campo con
# l'educatrice. Restano tutti qui, mai hardcoded in core/punteggio.py.
# Tarati sul tratto LETTERE largo 50 (SOGLIA_FRASI): un giro perfetto riempie il
# tratto e sblocca subito le frasi (come nel modello a 3 tratti, dove il tratto
# lettere era largo 30 e il giro perfetto valeva 30).
#
# E14 del piano di ottobre 2026 (deciso da Riccardo il 21 ottobre): OGNI giro
# finito sblocca le frasi, errori o no. Un giro finisce a 20 tasti GIUSTI, con
# gli errori in mezzo (non devono essere di fila); prima pero' ogni errore
# toglieva 3 punti e con uno solo si restava a 47, sotto la soglia -- da fuori
# sembrava che servissero 20 tasti giusti di fila. Il minimo garantito di un giro
# e' ora la soglia stessa, quindi PENALITA_ERRORE non sposta piu' la barra: resta
# scritta perche' e' la manopola da girare se un giorno si volesse il contrario.
PUNTI_MIN_GIRO = SOGLIA_FRASI  # minimo garantito per un giro caratteri completato (era 15)
PUNTI_GIRO_PERFETTO = 50   # giro caratteri senza errori (riempie LETTERE, sblocca le frasi)
PENALITA_ERRORE = 3        # punti tolti per ogni errore (inerte finche' PUNTI_MIN_GIRO = SOGLIA_FRASI)
PUNTI_FRASE = 8            # per frase completata
BONUS_FRASE_PERFETTA = 8   # in piu' se la frase e' completata senza errori
# Il gioco non accredita piu' punti alla barra del Percorso: ha la sua barra
# SENTIERO interna e salva un record nel profilo (vedi core/profili.py).

# --- I minigiochi -------------------------------------------------------------
# Quanti saranno in tutto (deciso con l'educatrice, 26 agosto 2026). Oggi ne
# esistono cinque: la pagina Record giochi (ui/scena_record.py) mostra comunque
# dieci righe, con un segnaposto per quelli che mancano. E' anche il numero di
# righe che la pagina deve far stare in una schermata sola, senza scorrere.
TOTALE_GIOCHI = 10

# La schermata di fine partita, uguale per tutti e dieci (10 settembre 2026).
# Prima otto dicevano "Bravo!" e due "Ottimo lavoro!": l'educatrice ha chiesto la
# seconda dappertutto, ed e' anche quella che gia' usavano i due esercizi. Titolo
# e clip stanno qui insieme perche' devono dire la stessa cosa -- il bambino legge
# e sente nello stesso istante -- e la voce la manda in fila
# `giochi/gioco_base.py::annuncia_fine`.
TITOLO_FINE_PARTITA = "Ottimo lavoro!"
SLUG_FINE_PARTITA = "ottimo_lavoro"
# Si ACCODA al titolo quando il record e' caduto: due clip, che e' esattamente
# quante il canale voce monofonico ne mette in fila. La scritta "Nuovo record!"
# c'era gia' e non cambia.
SLUG_NUOVO_RECORD = "nuovo_record"
# Il titolo quando la partita finisce perche' le vite sono finite (E16 del piano di
# ottobre 2026: "se si perdono le vite esce comunque la scritta ottimo lavoro:
# meglio scrivere riprovaci"). Se nello stesso momento il record e' caduto resta
# "Ottimo lavoro!", seguito da "Nuovo record!" (deciso da Riccardo il 22 ottobre
# 2026): un record e' un successo anche a vite finite. La scelta la fa
# `giochi/gioco_base.py::titolo_fine`, per tutti e dieci.
TITOLO_RIPROVA = "Riprovaci!"
SLUG_RIPROVA = "riprovaci"
# Quanto resta sorda ai tasti e ai clic la schermata di fine partita, in secondi
# (R5 del piano di ottobre 2026). Senza, il tasto che il bambino stava gia'
# battendo quando la partita e' finita la chiudeva subito: non vedeva punteggio e
# record, e la voce veniva tagliata dalla schermata dopo. Esc non aspetta: lo
# gestisce main.py prima della scena, e uscire con Esc e' una scelta, non un
# tasto in corsa.
GIOCO_FINE_ATTESA_S = 1.0

# La fase "pronti" (29 agosto 2026), condivisa da marmotte, orso, lupo e aquila:
# prima di cominciare la schermata di gioco compare gia' ferma, con sopra un
# pannello che dice cosa si digita e come si comincia -- letto per intero dalla
# voce -- finche' il bambino non preme la BARRA SPAZIATRICE. E' la stessa ricetta gia'
# usata per "Lo zaino di Silvia" (SILVIA_PRONTI_MARGINE / SILVIA_ISTRUZIONI_GIOCO),
# generalizzata in `giochi/gioco_base.py::disegna_pronti`: le due costanti sotto
# sono quelle che quella funzione condivisa usa, il testo e lo slug restano uno
# per gioco (sono parole diverse). La riga di sottotitolo che stava
# nell'intestazione di ognuno ("Digita la lettera che vedi...") non c'e' piu': il
# suo testo e' confluito nel pannello, e lo spazio che ha liberato va tutto al
# campo di gioco (vedi le quattro `*_FRAZIONE_CAMPO` qui sotto).
GIOCO_PRONTI_MARGINE = 0.10    # aria fra il pannello e il bordo del campo, in altezze di campo
GIOCO_PANNELLO_MARGINE = 0.35  # aria dentro il pannello, in altezze del glifo

# --- Gioco "Marmotte in montagna" (Fase 3; tema montagna) ---------------------
# Una marmotta alla volta esce da una buca con una lettera; il bambino la
# "schiaccia" digitandola.
# Dal 30 ottobre 2026 ci sono le VITE, come negli altri nove giochi (E19 del piano
# di ottobre, decisione D7 di Riccardo; l'educatrice: "non e' meglio mantenere
# tutti i giochi uguali e mettere anche qui le vite?"). Prima la partita era fatta
# di 3 sentieri da 15 lettere, finiva alla 45esima marmotta presa e non si perdeva
# mai niente. Ora finisce quando finiscono le vite e basta, come nell'orso: chi
# gioca bene va avanti.
GIOCO_VITE = 5
# Una vita va via quando la marmotta torna nella buca senza essere presa e, se
# questo e' True, anche a ogni lettera sbagliata (come in orso, lupo, aquila e gli
# altri; solo lo zaino di Silvia lo tiene spento). E' il numero da girare se
# l'educatrice lo trova troppo severo per un bambino che il tasto lo cerca ancora.
# Un tasto premuto mentre nessuna marmotta e' fuori non costa mai niente.
GIOCO_VITA_SU_ERRORE = True
GIOCO_BUCHE = 4                       # buche in scena (era 5: ridotte per ingrandire la lettera)
GIOCO_SALITA_S = 0.28                 # durata dell'uscita dalla buca (animazione, <= 300 ms)
GIOCO_REAZIONE_S = 0.45               # quanto resta in scena la marmotta che esulta / e' delusa
GIOCO_DELUSIONE_S = 0.35              # durata della faccia delusa dopo una lettera sbagliata

# Punti per marmotta presa, CALIBRATI sulla velocita' (piu' veloce = piu' punti,
# perche' piu' difficile). PROVVISORI: da tarare sul campo con l'educatrice.
GIOCO_PUNTI_MARMOTTA = {"lento": 1, "medio": 2, "veloce": 3}

# Velocita' regolabile dall'educatrice (dentro il gioco): tre preset. "medio"
# corrisponde ai valori di riferimento; "lento"/"veloce" adattano il ritmo al
# singolo bambino. Una marmotta alla volta in tutte le velocita' (max_marmotte=1).
# La scelta e' persistita in core/impostazioni.py.
GIOCO_VELOCITA_DEFAULT = "medio"
GIOCO_VELOCITA = {
    "lento":  {"intervallo_spawn_s": 1.4, "tempo_visibile_s": 5.0, "max_marmotte": 1},
    "medio":  {"intervallo_spawn_s": 1.0, "tempo_visibile_s": 3.5, "max_marmotte": 1},
    "veloce": {"intervallo_spawn_s": 0.6, "tempo_visibile_s": 2.2, "max_marmotte": 1},
}

# Layout, in frazioni. Sono le due misure toccate il 28 agosto 2026, per la stessa
# richiesta gia' applicata al gioco dell'orso: la barra SENTIERO e i pulsanti della
# velocita' stavano su DUE righe (0.845-0.920 e 0.925-0.980) e ora stanno affiancati
# sulla stessa, in fondo. La riga risparmiata va tutta al campo di gioco, che passa
# da 0.66 a 0.725 dell'altezza (713 -> 783 px a 1080p). Le altre frazioni di questo
# gioco vivono ancora dentro `giochi/marmotte.py` e non sono state toccate.
# Il TOP e' salito ancora il 29 agosto 2026 (0.16 -> 0.115), stessa quota di
# `SILVIA_FRAZIONE_CAMPO`: tolta la riga di sottotitolo nell'intestazione (vedi
# fase "pronti" qui sopra), il campo cresce fino a 0.77 dell'altezza tenendo lo
# stesso fondo di prima (0.885).
GIOCO_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)  # x, y, larghezza, altezza (schermo)
# La LARGHEZZA e' un massimo, non una misura: il bordo destro della barra si blocca
# contro i pulsanti (`giochi/marmotte.py::_barra_vite`). La barra e' larga in
# frazione della LARGHEZZA mentre i pulsanti si dimensionano sul corpo del carattere,
# che segue l'ALTEZZA: a 4:3 senza il blocco la barra ci finirebbe sotto.
# Fino al 30 ottobre 2026 era la barra SENTIERO; e' rimasta nello stesso posto.
GIOCO_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)

# Il pannello della fase "pronti" (29 agosto 2026): il testo che si vede e quello
# che si sente non possono divergere, quindi sta qui e lo legge anche
# scripts/genera_manifesto_voci.py. L'a capo e' per l'occhio, alla voce diventa
# uno spazio. "la BARRA SPAZIATRICE" va a capo da sola (22 ottobre 2026, qui e in
# orso, lupo, Silvia ed Elena): sulla stessa riga di "Per cominciare premi" ne
# faceva la riga piu' lunga, e il pannello, che misura il corpo sulla riga piu'
# lunga, rimpiccioliva tutto (orso da 87 a 75 px a 1920x1080).
GIOCO_ISTRUZIONI_PRONTI = (
    "Digita la lettera che vedi sopra la marmotta.\n"
    "Per cominciare premi\n"
    "la BARRA SPAZIATRICE."
)
GIOCO_SLUG_PRONTI = "marmotte_pronti"

# --- Gioco "Il pranzo dell'orso" (Fase 3; tema montagna) ----------------------
# Le mele cadono dal melo, ognuna con una lettera: il bambino la digita prima che
# la mela tocchi terra e l'orso la mangia. Due o tre mele in scena insieme, su
# corsie diverse della chioma.
#
# Differenza VOLUTA rispetto alle marmotte: qui il tempo che resta e' una
# POSIZIONE (quanto e' scesa la mela), non un timer invisibile. Per un bambino
# ipovedente e' l'unica delle due che si puo' davvero leggere a colpo d'occhio.
#
# Differenza di regole: qui ci sono le VITE, e la partita finisce quando
# finiscono (decisione di Riccardo, 12 agosto 2026). I sentieri restano il segno
# distintivo delle marmotte e qui non ci sono.
# La partita NON ha un tetto di mele: va avanti finche' ci sono vite (decisione
# di Riccardo, 13 agosto 2026 -- prima si fermava a 45). Chi gioca bene continua,
# ed e' il premio; la fine la decide il bambino, non un contatore.
ORSO_VITE = 5
# Una vita si perde quando una mela tocca terra. Se True la si perde ANCHE per
# ogni lettera sbagliata (scelta di Riccardo). E' l'unico numero da girare se
# l'educatrice, dopo la prova sul campo, lo giudica troppo severo per un bambino
# che il tasto lo sta ancora cercando.
ORSO_VITA_SU_ERRORE = True
# Colonne di caduta sotto la chioma. Sono in numero PARI di proposito: cosi'
# nessuna corsia cade sull'asse del tronco, e l'orso -- che si mette sotto la
# mela piu' bassa -- si ferma sempre mezza corsia a lato del melo invece di
# coprirlo (richiesta di Riccardo, 13 agosto 2026).
ORSO_CORSIE = 6
# Una mela nuova non nasce mai in una corsia adiacente a una gia' occupata: con
# tre mele in scena servono corsie dispari (1-3-5), e restano ben distanziate.
ORSO_CORSIE_DISTANZA_MIN = 2
ORSO_REAZIONE_S = 0.45     # quanto resta in scena l'orso che mastica / e' deluso
ORSO_DELUSIONE_S = 0.35    # durata della faccia delusa dopo una lettera sbagliata
ORSO_SPIACCICATA_S = 0.9   # quanto resta a terra la mela caduta

# Punti per mela presa, calibrati sulla velocita' come nelle marmotte.
ORSO_PUNTI_MELA = {"lento": 1, "medio": 2, "veloce": 3}

# Tre preset regolabili dall'educatrice dentro il gioco, come nelle marmotte, e
# persistiti nella STESSA impostazione (`impostazioni.velocita_gioco`): la
# velocita' e' una caratteristica del bambino, non del singolo gioco.
# Le cadute sono piu' lunghe del 25 % dal 30 ottobre 2026 (E21 del piano di
# ottobre: "si possono rallentare un po' le mele in tutte e tre le opzioni?";
# il 25 % l'ha scelto Riccardo). Prima erano 6,0 / 4,5 / 3,0 s. Gli intervalli
# fra una mela e l'altra e il massimo di mele in scena non sono cambiati.
ORSO_VELOCITA_DEFAULT = "medio"
ORSO_VELOCITA = {
    "lento":  {"durata_caduta_s": 7.5, "intervallo_spawn_s": 1.8, "max_mele": 2},
    "medio":  {"durata_caduta_s": 5.6, "intervallo_spawn_s": 1.4, "max_mele": 2},
    "veloce": {"durata_caduta_s": 3.75, "intervallo_spawn_s": 1.0, "max_mele": 3},
}

# Layout, in frazioni. Il campo di gioco e' quello delle marmotte (i due giochi
# devono somigliarsi); le frazioni interne sono invece tutte diverse, perche' qui
# serve una corsa di caduta lunga invece di un terreno largo.
# Il campo si e' allungato in basso il 28 agosto 2026 (richiesta dell'educatrice:
# "ingrandire la schermata di gioco"): barra delle vite e pulsanti velocita' erano
# su DUE righe e ora stanno sulla stessa, in fondo. Il campo passa da 0.66 a 0.725
# dell'altezza, cioe' da 713 a 783 px a 1080p.
# Il TOP e' salito ancora il 29 agosto 2026 (0.16 -> 0.115): stessa ragione delle
# marmotte, la riga di sottotitolo nell'intestazione non c'e' piu' (confluita nel
# pannello della fase "pronti"), e il campo cresce fino a 0.77 tenendo lo stesso
# fondo di prima (0.885).
ORSO_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)  # x, y, larghezza, altezza (schermo)
ORSO_FRAZIONE_TERRA = 0.86        # linea del terreno (altezza del campo)
# La chioma e' una FASCIA di fogliame larga e bassa (rapporto ~7:1), non un
# albero intero: il campo di gioco e' largo 2,5 volte la sua altezza, e una
# chioma tondeggiante larga abbastanza da coprire le cinque corsie sarebbe alta
# tre quarti del campo, cioe' si mangerebbe tutta la corsa di caduta. Si vede la
# parte bassa del melo, che e' anche il punto da cui le mele si staccano.
ORSO_FRAZIONE_CHIOMA_H = 0.30     # tetto dell'altezza della chioma (altezza del campo)
ORSO_FRAZIONE_CHIOMA_L = 0.98     # larghezza della chioma (larghezza del campo)
# Larghezza del tronco: solo un RIPIEGO. Quella vera si misura sul tronco gia'
# disegnato dentro la chioma, perche' i due pezzi devono combaciare al pixel.
ORSO_FRAZIONE_TRONCO_L = 0.088
# Quanto il tronco sale dentro la chioma, che disegnata dopo lo copre: nasconde
# l'attacco anche quando la base della chioma non e' una linea dritta.
ORSO_SOVRAPPOSIZIONE_TRONCO = 0.06
# Mela e orso sono stati ingranditi il 28 agosto 2026 (richieste 3 e 4
# dell'educatrice, viste guardando giocare un bambino ipovedente): la mela da 0.22
# a 0.28, l'orso da 0.30 a 0.56 -- che a 1080p vuol dire 214 -> 438 px, cioe' il
# DOPPIO chiesto. L'orso resta piu' stretto di una corsia (251 px contro 295) e la
# sua testa si ferma 79 px sotto il fogliame, quindi continua a non coprire il melo.
ORSO_FRAZIONE_MELA = 0.28         # diametro della mela (altezza del campo)
ORSO_FRAZIONE_ORSO = 0.56         # altezza dell'orso (altezza del campo)
# L'orso della schermata di fine partita e' scollegato da quello in gioco, ed e'
# una frazione dell'altezza dello SCHERMO: alla taglia di gioco finirebbe sopra il
# titolo di fine partita, che sta a 0.46.
ORSO_FRAZIONE_ORSO_FINE = 0.30
# Quanto l'orso e le mele gia' cadute stanno AVANTI rispetto alla linea di terra,
# cioe' il piano su cui poggiano, in frazione dell'altezza del campo. E' uno solo
# per tutti e due: una mela caduta appoggiata alla linea di terra mentre l'orso e'
# mezzo prato piu' avanti gli finisce sulla pancia invece che ai piedi.
ORSO_QUOTA_PIANO = 0.10
# Aria fra l'inchiostro della lettera e il bordo dell'ovale chiaro della mela.
# Non e' estetica: il rettangolo d'inchiostro si allarga di tanto prima di essere
# controllato contro la macchia, cosi' l'antialiasing del glifo non sborda sul
# rosso della buccia, dove il nero fa 4,2:1 invece dei 15:1 della zona chiara.
ORSO_LETTERA_MARGINE = 1.08
# La LARGHEZZA qui e' un massimo, non una misura: la barra divide la riga di fondo
# coi tre pulsanti della velocita' e il suo bordo destro si blocca contro di loro
# (`giochi/orso.py::_barra_vite`). A 16:9 e 16:10 il massimo passa intero; a 4:3 i
# pulsanti salgono a sinistra e senza il blocco la barra ci finirebbe sotto.
ORSO_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)  # x, y, larghezza, altezza (schermo)

# Il pannello della fase "pronti" (29 agosto 2026): vedi GIOCO_ISTRUZIONI_PRONTI.
ORSO_ISTRUZIONI_PRONTI = (
    "Digita la lettera che vedi sopra la mela,\n"
    "prima che cada a terra.\n"
    "Per cominciare premi\n"
    "la BARRA SPAZIATRICE."
)
ORSO_SLUG_PRONTI = "orso_pronti"

# --- Gioco "Le tracce del lupo" (Fase 3; tema montagna) ----------------------
# Il lupo attraversa un bosco innevato seguendo un SENTIERO nella neve. A ogni
# passo compare piu' avanti una ZAMPATA -- quattro o cinque impronte vicine, come
# le lascerebbe un lupo che cammina -- con una lettera sopra: digitarla manda il
# lupo su quelle impronte. Dopo `LUPO_ORME_PER_BRANCO` passi arriva alla famiglia.
#
# La differenza che conta rispetto ai tre giri precedenti e' che il gioco NON sta
# piu' dentro una schermata sola: il mondo SCORRE. Le venti zampate non devono
# starci -- si attraversano. Le nove radure sparse erano il compromesso per farcele
# stare, e da li' nascevano sia il bosco a corridoi sia le orme senza ordine.
#
# Il tempo che resta si legge come SPARIZIONE: la zampata perde opacita' finche'
# non si dissolve nel bianco della neve. E' la terza risposta alla stessa domanda
# -- nelle marmotte e' un timer invisibile, nell'orso e' la posizione di una mela
# che cade -- ed e' la ragione per cui questo gioco esiste accanto agli altri due.
# La LETTERA cala insieme alle impronte ma si FERMA a `LUPO_ALFA_MIN_LETTERA`, poi
# sparisce di colpo con loro (decisione di Riccardo, 14 agosto 2026): il tempo si
# legge anche sulla lettera, ma il contrasto non scende mai sotto la redline.
#
# Vite come nell'orso, e come nell'orso la partita finisce solo quando finiscono.
LUPO_VITE = 5
# Una vita si perde quando una zampata si dissolve. Se True la si perde ANCHE per
# ogni lettera sbagliata, come nell'orso.
LUPO_VITA_SU_ERRORE = True
LUPO_ORME_PER_BRANCO = 20  # passi per raggiungere la famiglia
# Il traguardo si RIPETE: raggiunta la famiglia si fa festa e il viaggio prosegue,
# col contatore che sale (decisione di Riccardo, 14 agosto 2026). Ogni viaggio va a
# una velocita' piu' alta del precedente; arrivati alla piu' alta la scala finisce
# ma i viaggi NO, si continua di li' in avanti a quella. Le vite non si ricaricano,
# quindi la partita la chiudono sempre e solo quelle.
LUPO_PUNTI_ORMA = {"lento": 1, "medio": 2, "veloce": 3}
LUPO_BONUS_BRANCO = 10     # punti in piu' a ogni famiglia raggiunta
# La festa NON ha una durata: il gioco si ferma e aspetta la barra spaziatrice
# (decisione di Riccardo, 14 agosto 2026). Il bambino guarda l'incontro quanto
# vuole, e riparte quando e' pronto invece di inseguire un conto alla rovescia.
LUPO_REAZIONE_S = 0.45     # durata della posa contento
LUPO_DELUSIONE_S = 0.35    # durata della posa delusa dopo una lettera sbagliata
# Andatura del lupo, in frazioni di LARGHEZZA del campo al secondo. E' un tetto di
# VELOCITA', non una durata: un passo (`LUPO_PASSO_STEP`) sta dentro
# `DURATA_ANIMAZIONE_MS`, ed e' lo stesso compromesso gia' accettato per l'orso.
LUPO_ANDATURA = 1.5

# Tre preset regolabili dall'educatrice dentro il gioco, persistiti nella STESSA
# impostazione degli altri due (`impostazioni.velocita_gioco`): la velocita' e' una
# caratteristica del bambino, non del singolo gioco.
# `durata_orma_s` e' quanto ci mette una zampata a dissolversi, cioe' il tempo che
# il bambino ha per digitarla; `neve_velocita` e' in frazioni di altezza del campo
# al secondo, cosi' i fiocchi scendono alla stessa velocita' apparente a ogni
# risoluzione.
LUPO_VELOCITA_DEFAULT = "medio"
LUPO_VELOCITA = {
    "lento":  {"durata_orma_s": 9.0, "pausa_s": 0.7, "fiocchi": 24, "neve_velocita": 0.09},
    "medio":  {"durata_orma_s": 6.5, "pausa_s": 0.5, "fiocchi": 34, "neve_velocita": 0.15},
    "veloce": {"durata_orma_s": 4.5, "pausa_s": 0.3, "fiocchi": 46, "neve_velocita": 0.23},
}

# Layout, in frazioni. Il campo e' quello degli altri due giochi: i tre devono
# leggersi come una famiglia. Dentro, la scena e' tutta diversa: niente montagne
# sul fondo (decisione di Riccardo), orizzonte alto e un bosco fitto che scorre.
# Il TOP e' salito il 29 agosto 2026 (0.16 -> 0.115), stessa ragione degli altri
# due: la riga di sottotitolo dell'intestazione non c'e' piu' (confluita nel
# pannello della fase "pronti").
# Il FONDO e' sceso lo stesso giorno (0.82 -> 0.885, altezza 0.705 -> 0.77): la
# barra VITE e la barra ALLA FAMIGLIA stavano affiancate su una riga e i
# pulsanti della velocita' su un'altra sotto; ora VITE e ALLA FAMIGLIA sono un
# conto solo dentro la STESSA barra dei pulsanti (richiesta di Riccardo, la
# stessa gia' fatta a orso, marmotte e Silvia), e la riga in meno va al campo.
LUPO_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)  # x, y, larghezza, altezza (schermo)
LUPO_FRAZIONE_TERRA = 0.10        # orizzonte, altissimo: il campo e' quasi tutto neve

# --- Il mondo che scorre ------------------------------------------------------
# Il mondo e' una striscia SENZA FINE misurata in larghezze-di-campo lungo x. Lo
# step n sta a `n * LUPO_PASSO_STEP`; la camera insegue il lupo e la scenografia
# scorre. Non c'e' nessun reset a fine viaggio: la famiglia successiva e'
# semplicemente piu' avanti, e cosi' la camera non fa mai un salto.
LUPO_PASSO_STEP = 0.36            # distanza fra due zampate (larghezze di campo)
# Dove sta il lupo nel campo (0 = bordo sinistro). Piu' e' a sinistra, piu' spazio
# resta davanti a lui: davanti deve starci un passo intero PIU' meta' zampata PIU'
# il ritardo residuo della camera, o il bersaglio si accende fuori dallo schermo.
LUPO_LUPO_A_SCHERMO = 0.22
# Inseguimento della camera: smorzamento esponenziale, cioe' senza scatti PER
# COSTRUZIONE -- nessuna soglia da superare, nessun salto quando il lupo si ferma.
# In 1/s: piu' alto = camera piu' incollata al lupo.
LUPO_CAMERA_INSEGUE = 3.5
# Tetto di velocita' della camera, in larghezze di campo al secondo. Serve dopo la
# festa, dove il lupo oltrepassa la famiglia e c'e' da recuperare il triplo di un
# passo: senza tetto la scena partirebbe con una panoramica sparata. Limita la
# velocita', non crea un salto -- la posizione resta continua.
LUPO_CAMERA_MAX = 2.0

# --- Il sentiero --------------------------------------------------------------
# Una fascia di neve battuta che attraversa il campo ondeggiando dolcemente
# (decisione di Riccardo, 14 agosto 2026). Centro e ampiezza sono frazioni
# dell'ALTEZZA del campo, il periodo e' in larghezze di campo.
# Il sentiero sta BASSO di proposito: tutto quello che gli sta sopra e' bosco, e
# alzarlo lasciava una fascia di neve vuota alta un terzo del campo fra le cime
# degli alberi e la lettera. Con il centro a 0.80 il bosco ha 0.34 di altezza di
# campo in cui disporsi su piu' piani, che e' quello che lo rende fitto.
LUPO_SENTIERO_CENTRO = 0.86
LUPO_SENTIERO_AMPIEZZA = 0.040
LUPO_SENTIERO_PERIODO = 2.4
LUPO_SENTIERO_SPESSORE = 0.15     # quanto e' larga la fascia (altezza del campo)
LUPO_SENTIERO_PASSO_PX = 12       # ogni quanti pixel si campiona il bordo

# --- Le zampate ---------------------------------------------------------------
# Ogni step e' un GRUPPO di impronte, non una sola: e' quello che lascia un lupo
# che cammina, ed e' anche l'unico modo di rendere visibili impronte piccole e
# veritiere (decisione di Riccardo, 14 agosto 2026). Una zampata attiva alla volta.
LUPO_IMPRONTE_PER_STEP = (4, 5)   # minimo e massimo, sorteggiati per zampata
LUPO_ZAMPATA_LUNGHEZZA = 0.14     # quanto si allunga il gruppo (larghezze di campo)
LUPO_ZAMPATA_SCARTO = 0.034       # scarto sopra/sotto l'asse (altezze di campo)
LUPO_ORMA_SU_CAMPO = 0.100        # altezza di UNA impronta (altezza del campo)
LUPO_LETTERA_SOPRA = 0.015        # aria fra la cima del gruppo e la lettera
# Le zampate gia' indovinate restano stampate dietro al lupo per questi passi, poi
# escono da sole dal bordo: un lupo che percorre un sentiero nella neve le impronte
# le lascia. Nessuna ambiguita': la lettera ce l'ha solo il gruppo attivo.
LUPO_SCIA_PASSI = 4
# Opacita' delle impronte gia' percorse. FISSA e non calante: il calo e' il timer
# del bersaglio, e una scia che cala anche lei sarebbe la stessa informazione detta
# due volte per due cose diverse.
LUPO_ALFA_SCIA = 110
# Dove si ferma il calo di opacita' della LETTERA. Non e' un numero estetico: nero
# al 70% composto sul manto (226,236,244) da' ~(70,73,76), cioe' 7,4:1 -- appena
# sopra la redline dei 7:1. Sotto quella soglia la lettera diventa illeggibile
# proprio a chi ne ha piu' bisogno, e il tempo lo raccontano gia' le impronte, che
# scendono fino a zero.
LUPO_ALFA_MIN_LETTERA = 0.70

# --- Prospettiva -------------------------------------------------------------
# Le quote fra cui vive la scena: `VICINA` e' il bordo basso (primo piano),
# `LONTANA` e' appena sotto l'orizzonte. Fra le due la taglia di tutto scala
# linearmente da 1.0 a `LUPO_SCALA_LONTANA`.
LUPO_QUOTA_VICINA = 0.96
LUPO_QUOTA_LONTANA = 0.28
LUPO_SCALA_LONTANA = 0.58         # quanto rimpicciolisce in fondo lupo e alberi
# Le IMPRONTE seguono la stessa prospettiva ma ATTENUATA: sono piccole di loro, e
# ogni punto di rimpicciolimento le porta sotto la soglia in cui si leggono come
# impronte invece che come macchie. La profondita' la raccontano il bosco e il lupo.
LUPO_COMPRESSIONE_ORMA = 0.45
# Il lupo e' stato ingrandito il 28 agosto 2026 (richiesta di Riccardo). Il primo
# giro era il DOPPIO esatto (0.44) e lui l'ha bocciato: "il lupo sgrana ed e'
# sfocato, troppo grande". Ora sta a meta' strada fra l'originale e quello, ed e'
# stato raddoppiato anche il foglio da cui si ritaglia (`_FOGLIO_LUPO_MISURA`),
# perche' la sfocatura non era la taglia in se' ma il ritaglio ingrandito.
LUPO_LUPO_SU_CAMPO = 0.33         # larghezza del lupo piu' vicino (larghezza campo)
# La famiglia cresce INSIEME al lupo e nella stessa proporzione (0.22:0.30 prima,
# 0.33:0.45 ora): sono la stessa specie, e un protagonista molto piu' grosso dei
# suoi al traguardo si legge come un errore di disegno, non come prospettiva.
LUPO_FRAZIONE_FAMIGLIA = 0.45     # larghezza della famiglia (larghezza del campo)
# Di quanti passi la famiglia sta OLTRE il traguardo. Piu' e' vicina e prima entra in
# campo: davanti al lupo si vedono 0,70 larghezze di campo, cioe' meno di due passi,
# quindi e' questo numero a decidere se la famiglia si intravede al 18o passo o al
# 19o. Sta bassa di proposito -- "solo verso la fine" e' una richiesta, ma un
# traguardo che non si vede mai arrivare non e' un traguardo.
LUPO_FAMIGLIA_OLTRE = 0.65
# Quanto prima della famiglia si ferma il lupo, in larghezze di campo. Mandandolo
# sul loro stesso punto le sagome si sovrappongono e la festa diventa un groviglio.
# Alzato da 0.20 a 0.23 col lupo raddoppiato. Non puo' salire oltre: il lupo si
# fermerebbe PRIMA dell'ultima zampata, cioe' tornerebbe indietro. Il tetto e'
# `LUPO_FAMIGLIA_OLTRE * LUPO_PASSO_STEP` = 0.234, e c'e' un test che lo tiene.
LUPO_ACCANTO_FAMIGLIA = 0.23
LUPO_QUOTE_LUPO = 8               # quante taglie del lupo si tengono pronte
LUPO_QUOTE_ALBERO = 7             # quante taglie di ogni albero si tengono pronte

# --- Il bosco ----------------------------------------------------------------
# Il mondo e' diviso in PIASTRELLE larghe `LUPO_TILE_LARGHEZZA`; ogni piastrella
# semina i suoi alberi con `random.Random(SEME + indice)`. Cosi' il bosco e'
# deterministico -- un bambino che rigioca ritrova la stessa scena -- ma cambia
# disposizione mentre si avanza, senza elenchi scritti a mano (richiesta di
# Riccardo: "che non sia noioso"). Si tengono in cache solo le piastrelle visibili.
LUPO_TILE_LARGHEZZA = 0.5
LUPO_ALBERI_PER_TILE = 30
LUPO_BOSCO_SEME = 11
# Di quanto la taglia di un albero puo' scostarsi da quella della sua quota. Non
# tutti gli alberi sono alti uguali, e senza scarto il bosco viene una fila di
# cloni rimpiccioliti; e' anche gratis, perche' pesca fra le taglie gia' pronte.
LUPO_ALBERO_VARIETA = 0.10
# Aria intorno al corridoio del sentiero. Non e' estetica: la zampata SBIADISCE,
# quindi un albero che le finisce dietro traspare e la lettera si ritrova su
# fogliame verde, dove il nero fa 5:1 invece di 16,8:1. Il corridoio vietato non e'
# la sola fascia del sentiero: comprende anche la striscia SOPRA, dove va la
# lettera. Il rifiuto si fa sui rettangoli scalati VERI, non su una stima.
LUPO_BOSCO_MARGINE = 0.02
LUPO_FRAZIONE_ABETE = 0.34        # altezza dell'albero piu' vicino (altezza campo)
# Dove possono poggiare gli alberi, in frazioni di altezza del campo: dall'orizzonte
# fin dove comincia il corridoio del sentiero. Il bosco sta tutto DIETRO, e non c'e'
# una fila in primo piano: col sentiero cosi' in basso, un albero davanti dovrebbe
# poggiare oltre il bordo del campo e se ne vedrebbe una punta di due centesimi
# d'altezza -- il primo tentativo faceva esattamente questo e sembravano cespugli.
# A decidere davvero e' comunque il rifiuto sul corridoio: questi limiti servono
# solo a non sprecare tentativi su quote che verrebbero scartate.
LUPO_BOSCO_QUOTA_FONDO = (0.15, 0.56)

# Una riga sola con i pulsanti della velocita' (vedi sopra), come in
# `ORSO_FRAZIONE_BARRA_VITE` e `SILVIA_FRAZIONE_BARRA_VITE`: e' un massimo,
# perche' la larghezza segue lo schermo mentre i pulsanti seguono il carattere.
LUPO_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)   # x, y, largh., alt. (schermo)

# Il pannello della fase "pronti" (29 agosto 2026): vedi GIOCO_ISTRUZIONI_PRONTI.
LUPO_ISTRUZIONI_PRONTI = (
    "Digita la lettera che vedi sopra le impronte,\n"
    "prima che la neve le copra.\n"
    "Per cominciare premi\n"
    "la BARRA SPAZIATRICE."
)
LUPO_SLUG_PRONTI = "lupo_pronti"

# --- Gioco "Il nido dell'aquila" (Fase 3; tema montagna) -- RIFATTO 30 agosto 2026
# Bocciato dall'educatrice nella versione a traversata orizzontale (le lettere si
# spostavano da un bordo all'altro del campo, e per un ipovedente leggere un
# bersaglio che si sposta e' molto piu' difficile che leggerne uno fermo). Il
# codice vecchio e le sue costanti stanno in `archivio/aquila_traversata.py`
# (vedi il README di `archivio/` per come si riattaccherebbe); qui sotto ci sono
# solo le costanti del nido, non piu' quelle della traversata.
#
# La scena e' un nido con TRE PULCINI FISSI: l'aquila madre plana sempre sopra di
# loro con un verme nel becco, e una lettera alla volta compare sopra la testa di
# UN pulcino. Azzeccarla manda l'aquila a planare su di lui e a dargli il verme;
# sbagliando si perde una vita ma la lettera RESTA (si puo' riprovare, come nel
# lupo -- `TracceLupo._sbaglia`); scaduto il tempo la lettera sparisce e se ne
# perde comunque una.
#
# Tempo che resta: NESSUN indicatore visivo (corretto da Riccardo il 30 agosto
# 2026 -- la prima proposta era far sfumare il cartellino come le impronte del
# lupo, ma sul lupo a sfumare sono le IMPRONTE e mai la lettera: farlo sulla
# lettera avrebbe peggiorato la leggibilita' proprio dove serve di piu'). Il
# modello e' quello delle marmotte (`tempo_visibile_s` qui sotto): il cartellino
# resta a PIENA leggibilita', costante, per tutta la sua durata -- un timer
# invisibile -- e poi sparisce di colpo, senza preavviso, esattamente come la
# marmotta che rientra da sola. Qui la scadenza COSTA una vita (vedi sotto):
# l'aquila resta nel terzetto "difficile" con orso e lupo. Allora le marmotte non
# toglievano niente; dal 30 ottobre 2026 (E19) costa una vita anche li'.
AQUILA_VITE = 5
# Una vita si perde per ogni lettera sbagliata E per ogni lettera scaduta (scelta
# di Riccardo, 30 agosto 2026, confermata dopo la revisione: stessa regola di
# orso e lupo, "un errore costa una vita").
AQUILA_VITA_SU_ERRORE = True
AQUILA_PUNTI_PRESA = {"lento": 1, "medio": 2, "veloce": 3}
# Discesa sul pulcino e risalita a planare: stanno dentro `DURATA_ANIMAZIONE_MS`
# tutte e due, quindi il "pasto" intero dura 0,6 s. E' un'animazione, non un'attesa.
AQUILA_DISCESA_S = DURATA_ANIMAZIONE_MS / 1000
AQUILA_RISALITA_S = DURATA_ANIMAZIONE_MS / 1000

# Tre preset regolabili dall'educatrice, persistiti nella STESSA impostazione degli
# altri quattro giochi (`impostazioni.velocita_gioco`). Le due chiavi sono le STESSE
# delle marmotte (`tempo_visibile_s`/`intervallo_spawn_s`, timer invisibile): qui
# NON sale da sola come nel lupo, non c'e' un traguardo intermedio. Fino al 30
# ottobre 2026 c'era una terza chiave, `nuvola_velocita`, per le nuvole che si
# muovevano: tolte con E22 del piano di ottobre (vedi `giochi/aquila.py`).
AQUILA_VELOCITA_DEFAULT = "medio"
AQUILA_VELOCITA = {
    "lento":  {"tempo_visibile_s": 6.0, "intervallo_spawn_s": 1.2},
    "medio":  {"tempo_visibile_s": 4.2, "intervallo_spawn_s": 0.9},
    "veloce": {"tempo_visibile_s": 2.8, "intervallo_spawn_s": 0.6},
}

# --- Layout --------------------------------------------------------------------
# Il campo e' quello degli altri quattro giochi: devono leggersi come una famiglia.
# Altezza 0.77 dal 30 agosto pomeriggio (era 0.705): la barra vite e i pulsanti
# velocita' sono passati da due righe a una sola (vedi AQUILA_FRAZIONE_BARRA_VITE
# e VoloAquila._fascia_fondo), e la riga in meno allunga il campo -- stesso
# valore gia' usato da orso/marmotte (ORSO_FRAZIONE_CAMPO/GIOCO_FRAZIONE_CAMPO).
AQUILA_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)  # x, y, larghezza, altezza (schermo)

# --- Il nido e i tre pulcini -----------------------------------------------------
# Posizioni MISURATE sul raster nativo di `nido_pulcini.svg` (non sull'export PNG,
# che sfuma i bordi e sposta le soglie): x-centro e sommita' della testa di ciascun
# pulcino, in frazioni della larghezza/altezza della SCENA DEL NIDO -- non del
# campo di gioco, che ha un aspetto diverso (vedi sotto). Le usa
# `giochi/aquila.py::_pulcini_xy`, che le converte in pixel di schermo. Da
# ricontrollare con una resa se il file venisse mai rifatto.
#
# Y ricalcolate il 30 agosto pomeriggio per il ritaglio del foglio (vedi sotto):
# erano frazioni dell'altezza PIENA (1536 px), ora sono frazioni dell'altezza
# RITAGLIATA (1416 px) -- stesso pixel sul raster, nuova frazione, quindi
# moltiplicate per 1536/1416 (es. 0,589 * 1536/1416 = 0,639). X invariate: il
# ritaglio taglia solo dal basso, la larghezza non cambia.
AQUILA_PULCINI_X = (0.105, 0.505, 0.893)
AQUILA_PULCINI_Y_TESTA = (0.639, 0.649, 0.630)
# Risoluzione di rasterizzazione del foglio del nido: 2816x1536 e' il foglio
# NATIVO (stesso di `scenografia.svg`/`marmotte.svg`, aspetto 1,833), ma il
# ritaglio usato in gioco (`_RITAGLI_NIDO["nido"]` in `giochi/aquila.py`) si
# ferma a 1416 px di altezza -- taglia la striscia di rametti in eccesso sotto
# ai piedi dei pulcini (misurato sulla linea rossa del mock di Riccardo:
# cadeva al 92% dell'altezza del foglio). Aspetto ritagliato 1,989.
#
# Il campo di gioco e' ancora piu' "largo" di questo aspetto: scalando la
# scena alla LARGHEZZA del campo, l'immagine risulta un po' piu' ALTA del
# campo e il residuo di cielo dipinto in cima sborda oltre il bordo superiore
# -- il ritaglio del campo lo taglia via, ed e' voluto: sotto c'e' comunque il
# cielo piatto (`P["nido_cielo"]`), mappato sulla STESSA tinta del cielo
# dipinto (vedi ui/tema.py), quindi la cucitura non si vede. Il doppio taglio
# (foglio piu' corto + campo piu' alto, vedi AQUILA_FRAZIONE_CAMPO) e' quello
# che libera piu' cielo sopra il nido.
AQUILA_FOGLIO_NIDO = (2816, 1416)

# --- Le facce dei pulcini --------------------------------------------------------
# Il pulcino sfamato fa una faccia contenta col verme in bocca, quello che ha
# appena visto sbagliare (o scadere) la sua lettera fa una faccia triste con la
# lacrima. Richiesta di Riccardo, 30 agosto 2026, dopo che il primo tentativo --
# una lacrima disegnata SOPRA la faccia allegra di sempre - era stato bocciato:
# una lacrima appiccicata su un becco che ride legge come un adesivo, l'espres-
# sione e' la faccia intera. Il disegno nuovo (`pulcini_facce.svg`) porta il
# pulcino con tre espressioni; in gioco si usano solo le due nuove, perche' la
# faccia neutra e' gia' quella disegnata dentro il nido.
#
# Riquadro del CORPO di ogni pulcino dentro la scena del nido, in frazioni del
# pezzo ritagliato (2816x1416): x, y, larghezza, altezza. Misurati sulla macchia
# gialla del raster nativo, come le posizioni delle teste qui sopra. Servono per
# far cadere la toppa esattamente sul pulcino giusto: la toppa si scala a questo
# riquadro, non a una frazione stimata.
AQUILA_PULCINI_CORPO = (
    (0.04474, 0.63559, 0.11186, 0.26412),
    (0.44709, 0.64619, 0.11009, 0.22952),
    (0.84269, 0.62924, 0.11186, 0.26836),
)
# Il terzo pulcino del nido e' lo stesso disegno degli altri due, SPECCHIATO:
# guarda a sinistra. La toppa si specchia con lui.
AQUILA_PULCINI_SPECCHIATO = (False, False, True)
# Spessore del contorno nero, in larghezze di scena (misurato: 15 px sul raster
# nativo largo 2816). E' la quota di cui si "ritira" la maschera della toppa,
# dalle due parti: sul pulcino del nido cosi' il suo contorno resta intatto (la
# toppa gli entra dentro senza toccarlo), sulla toppa cosi' il contorno del
# disegno nuovo -- che non coincide con quello vecchio -- non finisce mai a
# disegnare una seconda sagoma dentro la prima.
AQUILA_CONTORNO_PULCINO = 15 / 2816
# Quanto resta l'espressione. Non e' un'animazione (compare e sparisce di colpo,
# come il cartellino): e' uno stato che dura. Sta comoda dentro l'attesa piu'
# corta fra una lettera e l'altra a "veloce" (0,3 s di risalita + 0,6 s di spawn).
AQUILA_FACCIA_S = 1.2

# --- Il cartellino della lettera -------------------------------------------------
AQUILA_CARTELLO_SOPRA = 0.020     # aria fra la testa del pulcino e il cartellino
AQUILA_CARTELLO_MARGINE = 0.35    # bordo interno del cartellino, in corpi di lettera
AQUILA_CARTELLO_PUNTA = 0.018     # mezza base della punta verso il pulcino (altezza campo)

# --- L'aquila --------------------------------------------------------------------
# Ondeggia leggermente avanti/indietro e su/giu' per dare il senso del volo, sopra
# il nido, col verme sempre in becco (richiesta di Riccardo, punto 2: "non resta
# ferma"). I due periodi sono DIVERSI di proposito: uguali, le due oscillazioni
# comporrebbero un cerchio, che si legge come un giro meccanico e non come un
# veleggio. Una POSA sola (planata E discesa: il disegno ad ali distese regge
# entrambe con una semplice interpolazione di posizione, senza bisogno di una
# "picchiata" separata come nella versione precedente).
AQUILA_QUOTA_VOLO = 0.20          # quota del centro dell'aquila (altezza del campo)
# Ingrandita il 30 agosto 2026 pomeriggio (richiesta di Riccardo, col nuovo
# ricalco rev3): da 0.24 a 0.32. Verificato sulle rese che non esce dal campo
# nell'oscillazione (AQUILA_ONDA_X/Y) ne' si sovrappone al cartellino.
AQUILA_FRAZIONE_POSA = 0.32       # larghezza dell'aquila (larghezze di campo)
AQUILA_ONDA_X = 0.05              # ampiezza orizzontale (larghezze di campo)
AQUILA_ONDA_Y = 0.025             # ampiezza verticale (altezze di campo)
AQUILA_ONDA_PERIODO_X = 5.5       # secondi
AQUILA_ONDA_PERIODO_Y = 3.5
# Di quanto l'aquila si ferma SOPRA la testa del pulcino quando scende a dargli il
# verme (frazione dell'altezza del campo): senza, coprirebbe la testa e il
# cartellino invece di planarci sopra.
AQUILA_ALZATA_PULCINO = 0.09

# y 0.905 dal 30 agosto pomeriggio (era 0.845): stessa riga dei pulsanti
# velocita', stesso pattern di ORSO_FRAZIONE_BARRA_VITE.
AQUILA_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)  # x, y, largh., alt. (schermo)

# Il pannello della fase "pronti" (29 agosto 2026): vedi GIOCO_ISTRUZIONI_PRONTI.
# Testo riscritto il 30 agosto pomeriggio (richiesta di Riccardo, verbatim).
AQUILA_ISTRUZIONI_PRONTI = (
    "Digita la lettera che appare sopra il pulcino.\n"
    "Digita BARRA SPAZIATRICE per cominciare."
)
AQUILA_SLUG_PRONTI = "aquila_pronti"
# L'aquila della schermata finale, in larghezze di SCHERMO. E' piu' grande di quella
# in gioco: qui e' l'illustrazione che chiude la partita, come la famiglia nel lupo.
AQUILA_FRAZIONE_FINALE = 0.26


# --- Quinto minigioco: "Lo zaino della guida" ---------------------------------
# Il gioco della guida (16 agosto 2026). E' il primo in cui si digitano PAROLE e
# non lettere, ed e' il piu' difficile: per questo sta ultimo dei cinque sul
# sentiero della schermata di scelta, il posto piu' vicino alla vetta. (Fino al 27
# agosto 2026 a sceglierlo era un ciclo, che lo faceva cadere sulle lezioni 5, 10
# e 15; ora sceglie chi gioca.)
#
# Le parole vengono dal corpus dati/parole.json e sono tutte di lezione 1-5.
SILVIA_LUNGHEZZA_MAX = 5          # richiesta di Riccardo: parole corte
SILVIA_PAROLE_PER_VIAGGIO = 20    # quante parole prima di arrivare al rifugio
SILVIA_VITE = 5
# Falso, al contrario di orso e aquila (decisione di Riccardo, 16 agosto 2026).
# Una parola sono quattro o cinque battute: togliere una vita a ogni lettera
# sbagliata brucerebbe tutte e cinque le vite dentro una parola sola. La lettera
# sbagliata fa il suo suono e basta, e la parola si perde solo se tocca terra.
SILVIA_VITA_SU_ERRORE = False
SILVIA_PUNTI_PAROLA = {"lento": 1, "medio": 2, "veloce": 3}
SILVIA_BONUS_RIFUGIO = 10         # come LUPO_BONUS_BRANCO: il traguardo vale

# La fascia di lunghezza cresce col viaggio. E' l'unica cosa che rende il terzo
# viaggio davvero piu' duro del primo, visto che vite e regole non cambiano: chi
# sale di velocita' sale anche di lunghezza. Ogni fascia deve avere almeno
# SILVIA_PAROLE_PER_VIAGGIO parole, se no dentro un viaggio si ripetono (c'e' un
# test).
SILVIA_LUNGHEZZA_PER_VELOCITA = {"lento": 4, "medio": 5, "veloce": 5}

# Piu' lento degli altri quattro giochi, di proposito (richiesta di Riccardo):
# una parola sono quattro o cinque battute, non una, e il tempo di caduta deve
# lasciarle fare a un bambino che cerca ancora i tasti.
SILVIA_VELOCITA_DEFAULT = "lento"
# Le durate sono nate come quelle dell'ORSO rallentate del 20% (decisione di
# Riccardo, 16 agosto 2026, dopo averlo provato: la prima taratura -- 11 / 8,5 /
# 6,5 s -- era troppo lenta perfino in modalita' veloce). Fino al 30 ottobre 2026
# erano CALCOLATE dall'orso; da quando le mele sono piu' lente del 25 % (E21) sono
# scritte qui a mano, con i valori di prima, perche' seguendo l'orso sarebbero
# salite a 9,0 / 6,8 / 4,5 s senza che nessuno l'avesse chiesto (Riccardo: Silvia
# resta com'e'). Da allora il Lento dell'orso (7,5 s) e' un poco piu' lento del suo.
SILVIA_VELOCITA = {
    "lento":  {"durata_caduta_s": 7.2, "pausa_s": 1.0, "passo_s": 0.30},
    "medio":  {"durata_caduta_s": 5.4, "pausa_s": 0.8, "passo_s": 0.24},
    "veloce": {"durata_caduta_s": 3.6, "pausa_s": 0.6, "passo_s": 0.18},
}

# Dove va a finire una parola. E' cosi' che "cadono in diverse parti della
# schermata" (punto 10 della richiesta di Riccardo): la parola parte dallo zaino e
# scivola verso un punto d'arrivo sorteggiato, quindi ogni caduta e' una diagonale
# diversa e il bersaglio non e' mai dove era il precedente.
#
# Il punto d'arrivo si sceglie a ZONE e non a caso libero, per la stessa ragione
# per cui l'aquila ha le corsie: sorteggiando un numero qualsiasi due parole di
# fila possono capitare a due dita l'una dall'altra, e il bambino che ha appena
# imparato dove guardare non se ne accorge. Zona diversa dalla precedente, sempre.
# Le zone stanno in DUE fasce, una a sinistra e una a destra di Silvia, e la parola
# nasce sul bordo interno della fascia verso cui e' diretta: cosi' **non passa mai
# sopra di lei** (richiesta di Riccardo, 16 agosto 2026 — "mandalo a destra o a
# sinistra"). Non basterebbe farla scivolare di lato mentre scende: parte
# all'altezza dello zaino e la sua corsa sta tutta dentro l'altezza della sagoma,
# quindi la coprirebbe comunque per il primo tratto.
#
# I due bordi interni sono MISURATI, e vanno RIMISURATI ogni volta che cambia la
# taglia di Silvia o quella del campo. Rifatti il 29 agosto 2026, con Silvia
# passata a 0.48 del campo: ora occupa da 0.507 a 0.624 della larghezza del campo
# e mezzo cartellino e' 0.088, quindi la fascia vietata al centro del cartellino
# va da 0.419 a 0.712 (prima: Silvia 0.521-0.609, fascia 0.413-0.717). I bordi
# esterni lasciano mezzo cartellino di margine dal bordo del campo, se no il
# ritaglio di sicurezza lo schiaccerebbe li' e le zone estreme si vedrebbero nello
# stesso punto delle vicine. Le misure le stampa il rendi.py del gioco, e il test
# `test_la_parola_non_passa_mai_sopra_silvia` simula cinque minuti a 60 fps.
SILVIA_ARRIVI_PER_LATO = 2
SILVIA_ARRIVI_SINISTRA = (0.15, 0.39)
SILVIA_ARRIVI_DESTRA = (0.74, 0.86)

# Campo di gioco: la stessa fascia di orso, lupo e aquila. Non e' una coincidenza
# da preservare per estetica -- il pulsante Indietro globale e la barra vite
# stanno dove stanno in tutte le scene, e un gioco che sposta il campo sposta
# anche loro.
# Il campo si e' allungato SOPRA E SOTTO il 29 agosto 2026 (richiesta
# dell'educatrice): sotto per la stessa ragione dell'orso -- barra delle vite e
# pulsanti velocita' erano su DUE righe e ora stanno sulla stessa, in fondo --
# e sopra perche' l'intestazione ha perso la riga "Digita la parola prima che
# tocchi terra", che ora la dice il box in sovraimpressione della fase "pronti".
# E' per quella riga in meno che questo campo NON e' piu' quello di famiglia:
# 0.115 in alto e' un limite misurato e non scelto, perche' il pulsante Indietro
# globale (main.py::_rect_indietro) arriva a 0.110 dell'altezza. Sotto finisce a
# 0.885, con lo stesso stacco di 0.02 dalla barra che lascia l'orso.
# Da 0.66 a 0.77 dell'altezza: 713 -> 832 px a 1080p, +17%.
SILVIA_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)
# La stessa dell'orso: la LARGHEZZA e' un massimo, non una misura -- il bordo
# destro si blocca contro i pulsanti della velocita' (giochi/silvia.py::_barra_vite),
# che si dimensionano sul corpo del carattere e quindi seguono l'ALTEZZA. A 4:3,
# senza il blocco, la barra finirebbe sotto di essi.
SILVIA_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)

# Silvia sul sentiero. Le due frazioni sono misurate sul disegno di sentiero.svg,
# dove a y 0.80 il sentiero e' largo 0.123 del foglio e ha il centro a x 0.564:
# messa piu' in basso finirebbe fra i fiori del primo piano, piu' in alto sarebbe
# gia' troppo lontana per vedere lo zaino.
SILVIA_POSTO = (0.565, 0.815)     # piedi, in frazioni di CAMPO
# Ingrandita il 29 agosto 2026 (richiesta dell'educatrice, "ingrandisci un
# pochino Silvia"): da 0.42 a 0.48 dell'altezza di CAMPO, che nello stesso giro
# e' cresciuta del 17% -- in pixel la sagoma guadagna un terzo. Chi la ritocca
# deve rifare anche SILVIA_ARRIVI_SINISTRA/DESTRA qui sotto: la fascia vietata
# alle parole si ricava da dove Silvia sta davvero, e una sagoma piu' larga la
# allarga. Le misure le stampa "Mock Giochi/Prototipi Silvia/rendi.py".
SILVIA_FRAZIONE_GUIDA = 0.48      # altezza della sagoma, in altezze di campo
# Il saltello del passo: le due pose "di passaggio" del ciclo stanno piu' in alto,
# perche' e' quello che fa un corpo che cammina. Lo fa il codice e non il disegno,
# cosi' il foglio deve solo tenere le quattro sagome allineate.
SILVIA_SALTELLO = 0.015           # in altezze della sagoma

# Le parole cadono dallo zaino verso il basso, con una deriva laterale sorteggiata
# a ogni parola: e' cosi' che "cadono in diverse parti della schermata" (punto 10
# della richiesta) senza dover scegliere a mano dei punti d'arrivo. La deriva e'
# in larghezze di campo per secondo di caduta.
SILVIA_CARTELLO_MARGINE = 0.42    # aria intorno alla parola, in altezze del glifo
SILVIA_CARTELLO_BARRA = 0.14      # spessore della barra del progresso, idem
# Dove la parola e' "a terra", in altezze di campo. E' la quota del CENTRO del
# cartellino, ed e' MISURATA e non scelta: mezzo cartellino e' 0,139 dell'altezza
# del campo a tutte e due le risoluzioni (il corpo del carattere e l'altezza del
# campo sono due frazioni della stessa altezza di schermo), quindi qui il suo bordo
# basso tocca esattamente il fondo. Piu' in basso non servirebbe -- il ritaglio di
# sicurezza lo fermerebbe li' comunque -- e sarebbe un difetto: negli ultimi
# istanti il cartellino resterebbe fermo, e proprio in quelli il bambino deve
# vedere che il tempo sta finendo.
# Rimisurato il 29 agosto 2026 col campo cresciuto: mezzo cartellino vale ora
# 0,1077 dell'altezza di campo (era 0,139, perche' il campo era piu' basso e il
# corpo del carattere lo stesso), quindi la quota sale da 0.861 a 0.892.
SILVIA_QUOTA_ARRIVO = 0.892

# Le due schermate parlate (intro e rifugio). L'invito a premere la barra compare
# SOLO a clip finita (punto 9 della richiesta): la durata vera la da' il file, e
# questa e' la riserva per quando l'audio manca o e' spento, cosi' la schermata
# non si pianta mai.
SILVIA_ATTESA_VOCE_S = 3.5
# Le tre misure dell'intro sono TARATE INSIEME (29 agosto 2026): fumetto, Silvia e
# invito si contendono la stessa altezza, e il corpo del carattere delle due
# scritte esce da quello che avanza. Provate quattro combinazioni e misurate a
# 1920x1080, 1280x720 e 1024x768; questa e' quella che fa crescere tutte e tre le
# cose insieme -- a 1080p il fumetto passa da 66 a 79 px (+20%), l'invito da 49 a
# 79 (+61%) e Silvia del 4%. Alzare ancora la guida o abbassarle i piedi ridava
# subito indietro una delle due scritte. Lo spazio l'ha liberato la riga di
# istruzioni tolta dall'intro.
SILVIA_FRAZIONE_GUIDA_INTRO = 0.52   # altezza della guida nella schermata d'ingresso
# La guida sulla schermata di FINE PARTITA. Si chiamava `..._GUIDA_RIFUGIO`
# finche' serviva anche all'arrivo al rifugio: dal 29 agosto 2026 li' Silvia e'
# disegnata dentro il foglio, e questa taglia serve solo al riepilogo finale.
SILVIA_FRAZIONE_GUIDA_FINITO = 0.26
# Centrata il 29 agosto 2026 (era a 0.56): tolta la riga di istruzioni, la
# schermata ha solo il fumetto sopra la testa e l'invito sotto i piedi, e con la
# guida spostata a destra restava mezzo schermo vuoto a sinistra.
SILVIA_INTRO_GUIDA = (0.50, 0.87)    # dove poggia i piedi, in frazioni di schermo
# Le due fasce dell'intro in cui il corpo del carattere si MISURA invece di essere
# scelto (widget.font_nel_riquadro_avvolto): sopra la testa di Silvia il fumetto,
# sotto i suoi piedi l'invito. Sono frazioni di schermo, e sono l'unica cosa che
# decide quanto diventano grandi le scritte -- il corpo esce dalla misura.
SILVIA_INTRO_MARGINE = 0.025         # aria fra le fasce e i bordi/la sagoma
SILVIA_INTRO_RIGHE_FUMETTO = 2       # a capo massimi della battuta della guida
SILVIA_INTRO_RIGHE_INVITO = 2        # a capo massimi dell'invito alla barra spaziatrice
SILVIA_FUMETTO_MARGINE = 0.35     # aria dentro il fumetto, in altezze del glifo
# Allargato da 0.44 a 0.52 il 29 agosto 2026: col corpo misurato il vincolo che
# deve mordere e' l'ALTEZZA della fascia sopra la testa di Silvia, non la
# larghezza. A 0.44 la battuta si stringeva prima di aver finito di crescere.
# Allargato ancora, a 0.80, il 30 ottobre 2026 con la battuta nuova ("Hai voglia
# di fare una passeggiata in montagna con me?", E8): e' piu' lunga della vecchia,
# e a 0.52 scendeva al 63-82% del corpo di prima. A 0.80 torna al 96-100%, alle
# tre risoluzioni e coi tre caratteri. Lo spazio ai lati della guida c'era.
SILVIA_FUMETTO_LARGHEZZA = 0.80   # larghezza massima, in larghezze di schermo
# Al rifugio il fumetto e' piu' stretto (piu' righe) perche' deve stare tutto nel
# cielo a destra della baita senza sconfinarle sopra: nel disegno la baita occupa
# poco piu' di un quarto della scena e sta al centro-sinistra, quindi di spazio
# libero a destra ne resta circa 0.44.
SILVIA_FUMETTO_LARGHEZZA_RIFUGIO = 0.34

# La schermata dell'arrivo e' una SCENA INTERA, non un quadro dentro una cornice
# blu (segnalazione di Riccardo, 16 agosto 2026). Dal 29 agosto 2026 e' anche un
# DISEGNO SOLO -- `rifugio.svg`, che contiene rifugio, prato, monti e Silvia che
# saluta -- invece di tre pezzi montati dal codice. Le quattro frazioni che
# dicevano quanto era alta la baita, dove poggiava, dove stavano i piedi di Silvia
# e a che quota andava il pannello dell'invito non ci sono piu': le prime tre le
# decide il disegno, l'ultima si MISURA nella striscia che resta libera sotto i
# piedi di Silvia (`ScenaSilvia.fasce_rifugio`), che e' la richiesta di Riccardo
# di ingrandire quella scritta senza coprirla. Dove stanno Silvia e il rifugio
# dentro il foglio e' scritto in giochi/silvia.py (`_ARRIVO_*`): sono misure del
# ricalco, non parametri da regolare.
# Aria fra il pannello della fase "pronti" e il bordo del campo, in altezze di
# campo. Non e' estetica: e' il margine dentro cui si MISURA il corpo del
# carattere del pannello, quindi e' l'unica manopola che decide quanto
# diventano grandi quelle tre righe. Un test verifica che il pannello resti
# dentro il campo a tutte e tre le proporzioni.
SILVIA_PRONTI_MARGINE = 0.10

# I testi delle due schermate. Stanno qui e non nella scena perche' li legge anche
# scripts/genera_manifesto_voci.py: cosi' quello che si vede scritto e quello che
# si sente non possono divergere -- e' la stessa ragione per cui TESTO_CREDITI
# (ora in archivio/scena_crediti.py) stava in config e non nella scena.
#
# Le due battute della GUIDA si leggono a voce (slug silvia_seguimi /
# silvia_minestrone). Le due righe di ISTRUZIONI no: Riccardo ha chiesto che
# l'audio legga solo quello che dice la guida (16 agosto 2026).
# La prima battuta e' cambiata il 30 ottobre 2026 (E8 del piano di ottobre):
# era "Vediamo se riesci a starmi dietro, seguimi!", una sfida; ora e' un invito.
SILVIA_FUMETTO_INTRO = "Hai voglia di fare una passeggiata in montagna con me?"
# La riga di istruzioni dell'intro NON c'e' piu' (29 agosto 2026, richiesta
# dell'educatrice: "cosi' hai piu' spazio per ingrandire le altre frasi"). Il suo
# testo non e' andato perso: e' confluito in SILVIA_ISTRUZIONI_GIOCO, il box che
# compare in sovraimpressione sulla schermata di gioco prima che la partita parta.
# L'invito si accende SOLO a battuta finita: e' separato dal fumetto proprio
# perche' compare in un momento diverso, e riconoscerlo da come e' scritto sarebbe
# una trappola al primo ritocco del testo.
SILVIA_INVITO_INTRO = "Per cominciare premi la BARRA SPAZIATRICE."
# Il box della fase "pronti": la schermata di gioco c'e' gia' tutta, ferma, e
# questo pannello ci sta sopra finche' il bambino non preme la barra. Dice le due
# cose che l'intestazione non dice piu' -- cosa si digita e come si comincia -- ed
# e' letto per intero dalla voce (slug SILVIA_SLUG_PRONTI).
# Gli a capo sono dove sono per MISURA, non per ritmo: il corpo del pannello lo
# decide la riga piu' larga, e spezzando la prima in due il corpo e' passato da
# 73 a 87 px a 1080p. Portarle a cinque lo faceva riscendere a 79.
SILVIA_ISTRUZIONI_GIOCO = (
    "Digita le parole che escono\n"
    "dallo zaino della guida\n"
    "prima che tocchino terra.\n"
    "Per cominciare premi\n"
    "la BARRA SPAZIATRICE."
)
SILVIA_FUMETTO_RIFUGIO = "Ottimo lavoro! Ti sei meritato un bel piatto di minestrone!"
# L'accento e' VERO e non un apostrofo: questa riga va anche in bocca a SAPI
# (clip `silvia_riparti`), e li' "velocita'" non e' affidabile -- e' la stessa
# questione del brano dei Crediti.
SILVIA_INVITO_RIFUGIO = (
    "Vuoi seguire la guida a una velocità maggiore?\n"
    "Premi la BARRA SPAZIATRICE."
)
# Da dove esce una parola, in altezze della sagoma di Silvia misurate dalla sua
# cima: e' l'altezza dello zaino sulle spalle. Il punto si ricava poi dal
# rettangolo SCALATO, non da una frazione dello schermo.
SILVIA_ZAINO_QUOTA = 0.34
# Le due battute vanno anche in bocca a SAPI, e li' l'apostrofo al posto
# dell'accento non e' affidabile (stessa questione dei Crediti): sopra non ce n'e'
# bisogno, ma se un giorno una battuta ne avesse uno, va scritto accentato vero.
SILVIA_SLUG_INTRO = "silvia_seguimi"
SILVIA_SLUG_RIFUGIO = "silvia_minestrone"
# Le due clip nate il 29 agosto 2026. Ora la voce non legge piu' soltanto quello
# che dice la guida: legge anche come si comincia, che per un ipovedente e'
# l'informazione senza la quale la schermata sembra piantata (era una perdita
# segnalata il 16 agosto e mai sanata). `silvia_invito` si ACCODA a
# `silvia_seguimi` nell'intro -- il canale voce e' monofonico e accoda una sola
# clip in piu', quindi due e' esattamente il massimo riproducibile.
SILVIA_SLUG_INVITO = "silvia_invito"
SILVIA_SLUG_PRONTI = "silvia_pronti"
# L'invito a ripartire, all'arrivo al rifugio: fino al 29 agosto 2026 era scritto
# e muto, e Riccardo l'ha fatto notare guardando la schermata. Si ACCODA a
# `silvia_minestrone` come `silvia_invito` si accoda a `silvia_seguimi`, ed e' lo
# stesso identico patto: due clip sono il massimo che il canale voce accoda, e
# l'attesa resta quella della sola prima, cosi' la scritta compare a schermo
# nell'istante in cui la voce comincia a leggerla.
SILVIA_SLUG_INVITO_RIFUGIO = "silvia_riparti"


# --- Sesto minigioco: "Il salto del salmone" ----------------------------------
# L'orso pescatore (31 agosto 2026). Un salmone ALLA VOLTA salta fuori dal
# laghetto in uno dei PESCA_PUNTI punti fissi, con una lettera sul cartellino
# sopra la testa; digitarla fa alzare la canna all'orso, che si ritrova il pesce
# in bocca. Sbagliando si perde una vita e la lettera RESTA (si puo' riprovare,
# come nel lupo e nell'aquila); scaduto il tempo il salmone si rituffa e la vita
# si perde comunque. La partita finisce quando finiscono le vite -- non c'e' un
# traguardo, ed e' quello che Riccardo ha chiesto: "va avanti finche' non
# esaurite le 5 vite".
#
# Bersaglio FERMO. Il salmone esce con un salto breve (PESCA_SALTO_S, dentro
# DURATA_ANIMAZIONE_MS) e poi sta immobile per tutto il tempo in cui la lettera
# e' leggibile: e' la lezione dell'aquila (la prima versione, con un bersaglio
# che attraversava il campo, l'educatrice l'ha bocciata -- leggere una lettera
# che si sposta e' molto piu' difficile per un ipovedente). Anche la richiesta di
# Riccardo dice la stessa cosa: "la lettera rimane fissa finche' il salmone non
# torna sott'acqua".
#
# Tempo che resta: NESSUN indicatore visivo, come marmotte e aquila. Il
# cartellino resta a piena leggibilita' per tutta la sua durata e poi il salmone
# si rituffa di colpo. Non si fa sfumare la lettera: e' il punto su cui Riccardo
# ha corretto il gioco dell'aquila il 30 agosto 2026.
PESCA_VITE = 5
# Una vita per ogni lettera sbagliata E per ogni lettera scaduta: stessa regola
# di orso, lupo e aquila.
PESCA_VITA_SU_ERRORE = True
PESCA_PUNTI_PRESA = {"lento": 1, "medio": 2, "veloce": 3}
# I quattro punti da cui esce il salmone, in frazioni della SCENA (non del
# campo). Sono due a sinistra e due a destra apposta: in mezzo c'e' il masso con
# l'orso, e un cartellino li' sopra coprirebbe proprio il personaggio che dice
# se hai preso o no. Verificato che a quelle ascisse la riva piu' bassa del
# ricalco sta a y 0.794 della scena, quindi tutti e quattro cadono in acqua
# libera (misura in note/giochi.md).
PESCA_PUNTI_X = (0.13, 0.25, 0.62, 0.84)
PESCA_PUNTO_Y = 0.866          # la linea d'acqua da cui spunta il salmone
# Larghezza del salmone, in larghezze di scena. Tenuta bassa perche' la fascia
# d'acqua libera e' solo il 21% dell'altezza del foglio: un salmone piu' grande
# spingerebbe il cartellino sopra la riva.
PESCA_FRAZIONE_SALMONE = 0.115
# Quanto del salmone resta SOTTO la linea d'acqua a salto finito: la coda non
# esce mai del tutto, se no il pesce sembra appoggiato sull'acqua invece che
# uscirne. Il taglio cade sul PEDUNCOLO della coda, che e' stretto, e non sulla
# pinna caudale, che e' larga: col primo valore (0.18) il taglio netto della
# sagoma si vedeva a 2x.
PESCA_SALMONE_IMMERSO = 0.26
# Lo spruzzo bianco da cui esce il salmone. Resta acceso per tutto il tempo in
# cui il pesce e' fuori e fa DUE mestieri: dice che sta uscendo dall'acqua e
# nasconde il taglio netto della sua sagoma sul pelo dell'acqua. Il secondo lo
# faceva un anello di increspatura concentrico, tolto il 31 agosto 2026 perche'
# confondeva (richiesta di Riccardo, codice in `archivio/pesca_schiuma.py`).
# Piu' LARGO del salmone (0.115) apposta: uno spruzzo piu' stretto del pesce non
# arriverebbe a coprire il taglio.
PESCA_FRAZIONE_SPRUZZO = 0.17
# Quanta parte dello spruzzo sta SOTTO la linea d'acqua: la corona di goccioline
# si apre dal pelo dell'acqua in su, non ci galleggia sopra.
PESCA_SPRUZZO_IMMERSO = 0.35
# Il salto: la salita e il rituffo. Stanno tutte e due dentro
# DURATA_ANIMAZIONE_MS, quindi non sono un'attesa -- sono il gesto con cui il
# bersaglio compare e sparisce, e con RIDUCI_MOVIMENTO diventano istantanei.
PESCA_SALTO_S = DURATA_ANIMAZIONE_MS / 1000

# --- L'orso ---------------------------------------------------------------------
# Dove siede: centro orizzontale e base, in frazioni della scena. Misurati sul
# masso del ricalco (riquadro x 843-1423, y 747-1013 sul foglio 2752x1536): il
# centro del masso sta a 0.412 e la base dell'orso affonda un po' nella sua
# faccia superiore, se no sembra sospeso.
PESCA_ORSO_X = 0.412
PESCA_ORSO_BASE_Y = 0.560
# Larghezza dell'orso in larghezze di scena. Il masso e' largo 0.211: l'orso sta
# apposta un po' dentro, cosi' si legge seduto SOPRA e non a cavalcioni.
# MISURATA, non scelta a occhio: la posa `preso` e' alta 1329 px di ritaglio
# contro i 1084 delle altre due (la canna e' alzata), e ancorata in basso sul
# masso sfondava il bordo alto del campo. Il primo giro era a 0.175 e la punta
# della canna usciva tagliata di 72 px a 1080p. Il secondo (0.150) la
# tagliava ancora di 5 px a 720p -- invisibile a occhio sulla resa, l'ha
# trovata il test `test_nessuna_posa_sfonda_il_bordo_alto_del_campo`.
PESCA_FRAZIONE_ORSO = 0.145
# Quanto dura l'espressione dell'orso (presa o delusione) prima di tornare
# quella calma. E' un'aggiunta al segnale, mai il segnale: la presa si sente
# (suono) e si vede (PUNTI), l'errore si sente e si vede (una vita in meno).
PESCA_FACCIA_S = 1.2
# La punta della canna dentro il ritaglio dell'orso, in frazioni del ritaglio.
# MISURATE sul raster (il punto d'inchiostro piu' in alto a destra di ogni posa),
# non stimate: da li' parte la lenza. La posa della presa ha la canna alzata e
# non porta lenza -- l'orso ha appena tirato su.
PESCA_PUNTA_CANNA = (0.997, 0.232)
# Dove galleggia il galleggiante, in frazioni della scena, e quanto e' largo.
# Sta in acqua libera fra il masso e il terzo punto del salmone, senza toccare
# nessuno dei due.
PESCA_GALLEGGIANTE = (0.520, 0.840)
PESCA_FRAZIONE_GALLEGGIANTE = 0.035
# Quanta parte del galleggiante sta SOTT'ACQUA: sotto questa riga non si disegna,
# e il pezzo mancante e' quello che lo fa leggere immerso invece che appoggiato
# sull'acqua come una pallina (richiesta di Riccardo, 31 agosto 2026). Il taglio
# sta sotto l'equatore apposta: a meta' esatta resterebbe fuori solo la calotta
# rossa, e il galleggiante perderebbe le sue due fasce, che sono quello che lo fa
# riconoscere.
PESCA_GALLEGGIANTE_IMMERSO = 0.32

# --- Nessun movimento continuo ----------------------------------------------------
# La scena e' ferma. C'era una schiuma che scorreva ai piedi della cascata,
# chiesta da Riccardo il 31 agosto 2026 e fatta togliere da lui lo stesso giorno
# ("animazione cascata e confondente e brutta a livello grafico"). Le sue
# costanti, il codice e le misure che ci stanno dietro -- fra cui il perche' i
# tre "fotogrammi" del ricalco non sono alternabili -- sono in
# `archivio/pesca_schiuma.py`. A muoversi restano solo il salto e il tuffo del
# salmone, che stanno dentro DURATA_ANIMAZIONE_MS.

# --- Tre preset regolabili dall'educatrice ----------------------------------------
# Stesse due chiavi delle marmotte e dell'aquila (timer invisibile). Qui non c'e'
# salita automatica dentro la partita: la difficolta' la alza l'educatrice, come
# nell'aquila.
PESCA_VELOCITA_DEFAULT = "medio"
PESCA_VELOCITA = {
    "lento":  {"tempo_visibile_s": 6.0, "intervallo_spawn_s": 1.2},
    "medio":  {"tempo_visibile_s": 4.2, "intervallo_spawn_s": 0.9},
    "veloce": {"tempo_visibile_s": 2.8, "intervallo_spawn_s": 0.6},
}

# --- Layout -----------------------------------------------------------------------
# Campo e barra vite sono quelli di orso, marmotte e aquila: i sei giochi devono
# leggersi come una famiglia.
PESCA_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)      # x, y, largh., alt. (schermo)
PESCA_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)
# Aria fra la testa del salmone e il cartellino, e mezza base della sua punta.
PESCA_CARTELLO_SOPRA = 0.020
PESCA_CARTELLO_MARGINE = 0.35
PESCA_CARTELLO_PUNTA = 0.018
# Il pannello della fase "pronti": vedi GIOCO_ISTRUZIONI_PRONTI.
PESCA_ISTRUZIONI_PRONTI = (
    "Digita la lettera che appare sopra il salmone.\n"
    "Digita BARRA SPAZIATRICE per cominciare."
)
PESCA_SLUG_PRONTI = "pesca_pronti"
# Il salmone della schermata finale, in ALTEZZE di schermo -- non in larghezze
# come negli altri giochi, e il nome lo dice apposta. Il ritaglio del salmone e'
# piu' ALTO che largo (639x757), al contrario dell'aquila (1461x784): scalato
# sulla larghezza al valore degli altri (0.26) veniva alto 591 px su 1080 e
# arrivava a meta' schermo, sopra il titolo di fine partita e "Salmoni presi". Segnalato da
# Riccardo il 31 agosto 2026.
PESCA_ALTEZZA_FINALE = 0.26


# --- Settimo minigioco: "Il maglione del pastore" -----------------------------
# Il pastore che tosa le pecore (1 settembre 2026, descritto da Riccardo). Il
# pastore sta seduto sullo sgabello con le forbici in mano e davanti a lui c'e'
# una FILA DI DUE PECORE, una dietro l'altra. La lettera ce l'ha una sola, la
# prima: digitarla la fa vedere tosata, sbagliarla la fa scappare. In tutti e due
# i casi la prima esce, la seconda avanza al suo posto e una terza entra in coda
# -- in scena ce ne sono sempre due, e' uno stato fisso della scena.
#
# Bersaglio FERMO, come marmotte, aquila e pesca: la pecora sta immobile per
# tutto il tempo in cui la lettera e' leggibile, e il cartellino si SPEGNE ogni
# volta che la fila si muove. Nessun indicatore del tempo che resta: e' un timer
# invisibile, la lettera non sfuma (e' il punto su cui Riccardo ha corretto
# l'aquila il 30 agosto 2026).
PASTORE_VITE = 5
# Una vita per ogni lettera sbagliata E per ogni lettera scaduta: la regola di
# orso, lupo, aquila e pesca. A differenza di quei giochi pero' la lettera NON
# resta: la pecora sbagliata scappa e ne arriva un'altra, come l'ha descritto
# Riccardo. E' la stessa cosa che fa la marmotta quando rientra nella buca.
PASTORE_VITA_SU_ERRORE = True
PASTORE_PUNTI_PECORA = {"lento": 1, "medio": 2, "veloce": 3}
# Il traguardo: venti pecore tosate e il pastore ha la lana per il maglione.
PASTORE_PECORE_PER_MAGLIONE = 20
# Il premio del traguardo, come LUPO_BONUS_BRANCO e SILVIA_BONUS_RIFUGIO.
PASTORE_BONUS_MAGLIONE = 10

# --- Tre preset regolabili dall'educatrice ------------------------------------
# Stesse due chiavi di marmotte, aquila e pesca (timer invisibile).
#
# La sfida dopo il maglione (scelta di Riccardo: "tutto continua, si sale") sale
# di un GRADINO DI QUESTA SCALA, come nel lupo e in Silvia -- non c'e' nessuna
# costante di salita, ed e' voluto. Il primo assetto accorciava i tempi di un
# fattore 0,85: cambiava del 15 % senza dirlo a nessuno (pulsante fermo su
# "Medio", punti per pecora fermi), e Riccardo l'ha giustamente letto come "la
# velocita' non aumenta". Un gradino della scala si sente (4,2 s -> 2,8 s) e
# soprattutto SI VEDE, perche' il pulsante acceso si sposta e la voce lo dice.
# Arrivati a "veloce" la scala finisce ma le tornate no.
PASTORE_VELOCITA_DEFAULT = "medio"
PASTORE_VELOCITA = {
    "lento":  {"tempo_visibile_s": 6.0, "intervallo_spawn_s": 1.2},
    "medio":  {"tempo_visibile_s": 4.2, "intervallo_spawn_s": 0.9},
    "veloce": {"tempo_visibile_s": 2.8, "intervallo_spawn_s": 0.6},
}

# --- Tempi delle animazioni ---------------------------------------------------
# Tutte dentro DURATA_ANIMAZIONE_MS tranne la reazione, che non e' un movimento:
# e' quanto la pecora tosata resta ferma a farsi guardare prima di uscire.
PASTORE_AVANZA_S = DURATA_ANIMAZIONE_MS / 1000   # la fila che scorre di un posto
PASTORE_FUGA_S = DURATA_ANIMAZIONE_MS / 1000     # la pecora sbagliata che scappa
PASTORE_REAZIONE_S = 0.45
# Quanto si aspetta dopo una clip prima di passare da sola alla fase seguente:
# si somma a `suoni.durata_voce`, che da' la durata vera del file.
PASTORE_ATTESA_VOCE_S = 0.6

# --- Layout -------------------------------------------------------------------
# Campo e barra vite sono quelli degli altri sei: i sette giochi devono leggersi
# come una famiglia.
PASTORE_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)     # x, y, largh., alt. (schermo)
PASTORE_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)
# Il pastore nella SCENA (non nel campo): a sinistra, perche' la baita del
# ricalco sta a destra fra x 0.61 e x 0.95, e la fila di pecore gli deve stare
# davanti. La base e' il piede dello sgabello.
PASTORE_X = 0.185
PASTORE_BASE_Y = 0.945
PASTORE_FRAZIONE_ALTEZZA = 0.52        # in altezze di scena: "bello grande"
# I due posti FISSI della fila, in frazioni di scena. A muoversi sono le pecore
# fra un posto e l'altro, mai i posti. Il secondo sta prima della baita.
PASTORE_PECORE_X = (0.455, 0.700)
PASTORE_PECORA_BASE_Y = 0.945
PASTORE_FRAZIONE_PECORA = 0.200        # in larghezze di scena
# Da dove entra una pecora nuova e dove esce quella che se ne va, in frazioni di
# scena: fuori dal campo da tutte e due le parti.
PASTORE_INGRESSO_X = 1.12
PASTORE_USCITA_X = -0.18
# Il cartellino della lettera: le misure della pesca e dell'aquila.
PASTORE_CARTELLO_SOPRA = 0.020
PASTORE_CARTELLO_MARGINE = 0.35
PASTORE_CARTELLO_PUNTA = 0.018
# Il fumetto del pastore, in frazioni del CAMPO -- non della scena, che e' piu'
# alta del campo e sborda in cima: una frazione della scena poteva cadere sopra il
# bordo superiore e farsi tagliare. Sta in alto e a destra, dalla parte opposta al
# pastore, e la punta scende verso di lui. L'altezza e' lo spazio in cui si MISURA
# il corpo del carattere, e con il centro a 0,22 il pannello resta dentro il campo
# anche quando la battuta e' di tre righe.
PASTORE_FUMETTO_CENTRO = (0.505, 0.220)
PASTORE_FUMETTO_LARGHEZZA = 0.56
PASTORE_FUMETTO_ALTEZZA = 0.26
# L'invito alla sfida sta in BASSO e a destra invece che al centro del campo come
# i pannelli della fase "pronti": sotto di lui c'e' il pastore che si e' appena
# messo il maglione, cioe' il premio delle venti pecore, e un pannello centrato lo
# copriva tutto -- nascondeva proprio la cosa per cui il bambino ha giocato.
PASTORE_SFIDA_CENTRO = (0.635, 0.685)
PASTORE_SFIDA_LARGHEZZA = 0.66
PASTORE_SFIDA_ALTEZZA = 0.32
# Il pastore della schermata finale, in ALTEZZE di schermo: il suo ritaglio e'
# piu' alto che largo (1080x1380), come il salmone e al contrario dell'aquila.
PASTORE_ALTEZZA_FINALE = 0.26

# --- I testi, che sono anche le clip vocali -----------------------------------
# Vanno in bocca a SAPI oltre che a schermo, e li' l'apostrofo al posto
# dell'accento non e' affidabile: "velocita'" va scritto accentato vero (stessa
# questione dei Crediti e delle battute di Silvia).
PASTORE_FUMETTO_INTRO = (
    "Ho bisogno di un bel maglione\n"
    "per scaldarmi per l'inverno.\n"
    "Tosiamo le pecore!"
)
PASTORE_ISTRUZIONI_PRONTI = (
    "Digita la lettera che appare sopra la pecora.\n"
    "Digita BARRA SPAZIATRICE per cominciare."
)
PASTORE_FUMETTO_MAGLIONE = (
    "Adesso con questo maglione\n"
    "va meglio!"
)
PASTORE_ISTRUZIONI_SFIDA = (
    "Vuoi sfidare il pastore a una velocità maggiore?\n"
    "Digita BARRA SPAZIATRICE.\n"
    "Altrimenti premi Esc."
)
# Lo slug che finisce in `_pronti` cade da solo nel gruppo lento di
# genera_voci.ps1; gli altri tre ci sono stati messi a mano (`pastore_*`).
PASTORE_SLUG_INTRO = "pastore_intro"
PASTORE_SLUG_PRONTI = "pastore_pronti"
PASTORE_SLUG_MAGLIONE = "pastore_maglione"
# Si ACCODA a `pastore_maglione`: due clip sono esattamente il massimo che il
# canale voce monofonico riesce a mettere in fila, una terza taglierebbe le prime.
PASTORE_SLUG_SFIDA = "pastore_sfida"

# --- Ottavo minigioco: "Il piccolo arrampicatore" (2 settembre 2026) ----------
# Un bambino raggiunge il rifugista in cima a una parete di
# roccia. Ogni lettera indovinata lo fa salire di una presa; ogni lettera
# sbagliata gli costa una vita E una presa. Venti prese e si arriva in cima.
#
# Due cose che nessuno degli altri sette ha:
#   * il mondo scorre in VERTICALE (nel lupo scorreva in orizzontale);
#   * sbagliare fa perdere terreno, non solo una vita. E' l'unica volta in cui
#     l'errore toglie qualcosa che si vede, ed e' la richiesta di Riccardo.
#
# Bersaglio FERMO come marmotte, aquila, pesca e pastore: la parete NON scorre di
# continuo: si muove solo mentre il bambino sale o scende, e il cartellino si
# accende solo a movimento finito. Dentro una schermata il bambino salta fra tre
# prese ferme; la parete scorre di una schermata ogni tre prese.
PARETE_VITE = 5
PARETE_VITA_SU_ERRORE = True
PARETE_PUNTI_PRESA = {"lento": 1, "medio": 2, "veloce": 3}
# Il traguardo: venti prese e il programmatore e' li' che aspetta.
PARETE_PRESE_PER_VETTA = 20
# Il premio del traguardo, come PASTORE_BONUS_MAGLIONE e LUPO_BONUS_BRANCO.
PARETE_BONUS_VETTA = 10

# --- Tre preset regolabili dall'educatrice ------------------------------------
# Stessa chiave dei quattro giochi col timer invisibile. I tempi sono piu'
# larghi di quelli del pastore perche' qui sbagliare costa DUE cose (una vita e
# una presa): la stessa fretta peserebbe il doppio.
#
# La sfida dopo la vetta sale di un GRADINO DI QUESTA SCALA, come pastore, lupo
# e Silvia -- niente fattore di accorciamento, che cambierebbe i tempi senza
# dirlo a nessuno. Arrivati a "veloce" la scala finisce ma le tornate no.
PARETE_VELOCITA_DEFAULT = "medio"
PARETE_VELOCITA = {
    "lento":  {"tempo_visibile_s": 7.0},
    "medio":  {"tempo_visibile_s": 5.0},
    "veloce": {"tempo_visibile_s": 3.4},
}

# --- Tempi delle animazioni ---------------------------------------------------
# Salita e scorrimento sono la STESSA animazione e hanno per forza la stessa
# durata: il bambino resta fermo nel campo e a muoversi e' la parete sotto di lui.
# Due costanti separate avrebbero permesso di scriverle diverse, e allora il
# bambino sarebbe scivolato rispetto alla roccia.
PARETE_SALITA_S = DURATA_ANIMAZIONE_MS / 1000
PARETE_ATTESA_VOCE_S = 0.6   # margine dopo una clip, prima di passare da soli

# --- Layout -------------------------------------------------------------------
# Campo e barra vite sono quelli degli altri sette: la famiglia si legge da qui.
PARETE_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)     # x, y, largh., alt. (schermo)
PARETE_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)
# I quattro fogli, dal BASSO in alto: parete_1 porta il terreno da cui si parte,
# parete_4 il bordo della cima e il cielo. Impilati e scalati alla larghezza del
# campo fanno una striscia alta ~3,9 larghezze di campo.
PARETE_FOGLI = ("parete_1.svg", "parete_2.svg", "parete_3.svg", "parete_4.svg")
# Dove sta il terreno dentro parete_1 e dove il bordo della cima dentro parete_4,
# in frazioni dell'altezza del rispettivo foglio. Misurati sui ricalchi: sono i
# due estremi fra cui si distribuiscono le venti prese, quindi il PASSO fra una
# presa e l'altra non si sceglie, si RICAVA dalla parete. Viene ~0,179 larghezze
# di campo, cioe' poco piu' di un terzo dell'altezza del campo: nell'inquadratura
# stanno due o tre prese, che e' quello che aveva chiesto Riccardo.
PARETE_TERRENO_IN_FOGLIO = 0.913
PARETE_BORDO_IN_FOGLIO = 0.425
# Dove il bambino appoggia i PIEDI quando e' ancora a terra, sempre in frazioni
# dell'altezza di `parete_1`. E' una misura a parte da `PARETE_TERRENO_IN_FOGLIO`
# e non lo stesso numero, perche' sono due cose diverse: quello e' il filo fra la
# roccia e l'erba, cioe' la base della scala delle prese e il riferimento della
# telecamera; questo e' il punto in cui i piedi si posano.
#
# Confonderli e' costato un giro: appoggiando i piedi al filo della roccia il
# bambino restava in piedi SOPRA la striscia verde invece che dentro, e sembrava
# sospeso nel vuoto (segnalato da Riccardo il 2 settembre 2026). Ma spostare il
# TERRENO li' sotto sposta anche la scala e la telecamera, e a 4:3 mandava il
# bambino fuori dal campo alla prima presa. La fascia d'erba comincia a 0,928 e
# arriva a 0,99, misurata contando i pixel verdi riga per riga: 0,955 e' il suo
# mezzo.
PARETE_PIEDI_IN_FOGLIO = 0.955
# L'ultima presa sta appena sotto il bordo, non sopra: da li' il bambino si issa.
PARETE_ULTIMA_SOTTO_BORDO = 0.038      # in larghezze di campo
# Le ascisse delle prese, in frazioni della larghezza del campo. Sono CINQUE e
# non tre: si ripetono ogni cinque prese invece che ogni tre, quindi la salita
# non forma una scaletta regolare e non si legge come un motivo.
PARETE_PRESE_X = (0.30, 0.62, 0.42, 0.68, 0.36)
PARETE_FRAZIONE_APPIGLIO = 0.075       # in larghezze di campo
# Dove la telecamera tiene il bambino dentro il campo, in altezze di campo. Sotto
# la meta': sopra di lui deve restare lo spazio per vedere la presa successiva e
# quella dopo ancora. Agli estremi della parete la telecamera si blocca contro il
# fondo e contro la cima, e li' il bambino si sposta da questa quota -- e' giusto
# cosi': e' il muro che finisce, non la telecamera che sbaglia.
# Era 0,575 fino al 7 novembre 2026. Con l'inquadratura avvicinata
# (`PARETE_INGRANDIMENTO`) il passo fra le prese e' mezzo campo, la presa dopo
# quella della lettera non entra comunque, e a 0,575 l'appiglio con la lettera
# finiva contro il bordo alto: a 0,680 sta a un quinto del campo, col cartellino
# tutto dentro e lo spazio sotto i piedi che prima avanzava.
PARETE_BAMBINO_NEL_CAMPO = 0.680
# Il bambino: in altezze di campo. Le quattro pose di spalle stanno in un
# ritaglio unico da 430x780 ancorato sul centro del sacchetto della magnesite
# (`giochi/parete.py::_RITAGLI_BAMBINO`). Il ritaglio e' stato misurato perche'
# l'inchiostro ci stia nella stessa proporzione del disegno di prima (701 su 780
# contro 660 su 735), quindi col bambino ridisegnato il 30 ottobre 2026 questo
# numero e `PARETE_PIEDI_SOPRA_PRESA` non sono cambiati.
PARETE_FRAZIONE_BAMBINO = 0.420
# L'inquadratura AVVICINATA alla parete (7 novembre 2026, l'educatrice: "il
# ragazzo sulla parete e' un po' piccolino"). Moltiplica tutto cio' che sta sulla
# parete -- fogli, cenge, appigli, bambino, programmatore, distanza fra le prese
# -- e lascia com'e' il cartellino della lettera, che si misura sul campo vero.
# Le frazioni del bambino qui sopra e sotto restano tarate sull'inquadratura di
# prima: e' questo numero che le ingrandisce, cosi' la taratura fra il bambino
# sulla parete e quello a terra non si rifa'. Il perche' di uno zoom e non del
# solo bambino: `giochi/parete.py::PiccoloArrampicatore.unita`.
PARETE_INGRANDIMENTO = 1.25
# I PIEDI, non le mani, sono l'ancora sulla parete (secondo giro, 2 settembre
# 2026: il primo ancorava le mani e lasciava i piedi pendere ~380 px sotto
# qualunque appiglio -- vedi `bambino_rect`). Quanto SOPRA il centro
# dell'appiglio della presa che il bambino tiene cadono i piedi, in
# larghezze di campo: misurato sull'appiglio vero (`presa_rect`), non scelto
# a occhio -- e' il punto in cui i piedi affondano per il 35% della sua
# altezza, cosi' si leggono come appoggiati SOPRA e non incollati davanti.
PARETE_PIEDI_SOPRA_PRESA = -0.0048
# Il bambino a terra, prima della prima presa: in piedi di profilo sull'erba.
# L'ascissa e' una frazione del campo, l'ordinata NO -- e' la linea del terreno
# dentro la parete, che scorre con lei. Cosi' resta appoggiato all'erba anche
# quando la telecamera si muove.
PARETE_TERRA_X = 0.30
# Quanto e' alto il bambino a terra, in altezze di campo. NON e' lo stesso
# numero di `PARETE_FRAZIONE_BAMBINO` e non deve esserlo: quella scala il
# ritaglio da 780 delle pose di spalle, dentro cui l'inchiostro ne occupa 701,
# mentre la posa di profilo ha un ritaglio aderente (596 su 596).
# L'8 settembre 2026, col disegno di prima, un valore sbagliato faceva sembrare
# il bambino a terra un altro bambino, piu' piccolo del 21% (segnalato da
# Riccardo, primo punto della revisione grafica).
#
# Il valore e' TARATO, non scelto, e non sulle altezze totali: le pose di
# arrampicata hanno le braccia alzate e il totale comprende anche quelle. Si
# confrontano due misure dello stesso corpo fra la posa "ferma" (quella che si
# vede mentre si aspetta una lettera) e "profilo", sui pezzi gia' scalati: la
# distanza dalla cima del caschetto al centro del sacchetto e la larghezza del
# caschetto. Col valore di prima (0,380) a terra venivano 1,102 e 1,087 volte
# quelle sulla parete, cioe' 0,345 e 0,350 (misurate con un ritaglio di 600,
# poi diventato aderente da 596): **0,345** (taratura del 30 ottobre 2026,
# bambino ridisegnato). La larghezza del sacchetto non vale: di profilo
# il sacchetto si vede di taglio.
PARETE_FRAZIONE_BAMBINO_TERRA = 0.345
# L'aria minima fra il caschetto del bambino a terra e il primo appiglio, in
# altezze di campo. E' il freno di `giochi/parete.py::_prepara_asset`, che entra
# in funzione solo a 4:3 (7 novembre 2026).
PARETE_TERRA_ARIA = 0.010
# Il programmatore che aspetta in cima, sul filo del bordo della settima
# schermata. Il bordo del ricalco sta a un terzo dell'altezza di parete_4, che a
# telecamera in cima cade a ~0,40 dell'altezza del campo.
PARETE_PROGRAMMATORE_X = 0.72
PARETE_PROGRAMMATORE_BASE_Y = 0.42
PARETE_FRAZIONE_PROGRAMMATORE = 0.290
# Il cartellino della lettera. A differenza di tutti gli altri giochi sta di
# FIANCO al bersaglio e non sopra, ed e' una misura che ha deciso la geometria:
# sopra non ci stava a nessuna proporzione. Il conto e' semplice -- fra una presa
# e l'altra c'e' circa 0,38 di campo e il corpo del bambino ne occupa altrettanto,
# quindi in verticale non entrano insieme. Le vie d'uscita erano rimpicciolire
# la lettera (su un ipovedente, la cosa da non fare) o spostarla: di fianco alla
# presa lo spazio c'e', perche' le prese vanno a zigzag e ne lasciano sempre
# libero un lato. `PARETE_CARTELLO_ACCANTO` e' la distanza dal fianco
# dell'appiglio, in larghezze di campo.
#
# QUALE dei due lati non si sceglie piu' guardando il campo ma il BAMBINO: si va
# dalla parte opposta a lui (`cartello_rect`). Fino all'8 settembre 2026 si
# andava "verso il centro del campo", che e' la stessa cosa solo finche' la presa
# da prendere sta a destra di quella tenuta -- nelle quattro transizioni in cui
# sta a sinistra il centro del campo e' il bambino, e il cartellino gli finiva
# addosso. E' anche cio' che ha liberato lo spazio per ingrandire la lettera:
# vedi `FRAZIONE_FONT_PARETE_LETTERA`.
PARETE_CARTELLO_ACCANTO = 0.018
PARETE_CARTELLO_MARGINE = 0.30
PARETE_CARTELLO_PUNTA = 0.018
# L'aria minima che si pretende fra il fianco del cartellino e il bambino, in
# larghezze di campo, quando i due si sovrappongono in verticale. Non e' un
# vincolo che si puo' sempre rispettare -- a terra il bambino aspetta proprio
# SOTTO la prima presa e nessuno dei due lati e' "opposto" a lui -- quindi e' la
# soglia sotto la quale si prova l'altro lato e si tiene il migliore dei due, non
# una garanzia. La garanzia (non si toccano mai) la tiene un test.
PARETE_CARTELLO_ARIA = 0.020
# I due personaggi della schermata d'ingresso, su fondo pieno: il bambino a
# sinistra di profilo (guarda verso destra, cioe' verso di lui) e il
# programmatore a destra. Frazioni dello SCHERMO, non del campo: qui campo non
# ce n'e', la schermata e' solo i due e il fumetto.
#
# Misure prese sul rendering vero (`fumetto_pannello` e `intro_rect`), non
# stimate: sotto ai piedi restava lo 0,120 dell'altezza schermo inutilizzato, e
# fra la testa e il fumetto lo 0,095 (segnalato da Riccardo, 2 settembre 2026 --
# "hai ampio spazio sotto le due figure"). Il margine di sicurezza (0,015 sotto,
# 0,025 sopra, il fumetto ha una coda a punta che vuole piu' respiro) resta
# uguale alle due risoluzioni: sono entrambe 16:9, quindi le frazioni non
# cambiano da un rendering all'altro.
PARETE_INTRO_BAMBINO = (0.255, 0.985)      # centro x, base y
PARETE_INTRO_PROGRAMMATORE = (0.745, 0.985)
PARETE_INTRO_ALTEZZA = 0.575               # in altezze di schermo
PARETE_INTRO_MARGINE = 0.030
# Il fumetto della battuta, in frazioni dello schermo. Sta in ALTO e al centro,
# fra le due teste: le battute se le scambiano in tre giri e un fumetto che
# saltasse da destra a sinistra costringerebbe a ricercarlo ogni volta.
PARETE_FUMETTO_CENTRO = (0.500, 0.230)
PARETE_FUMETTO_LARGHEZZA = 0.80
PARETE_FUMETTO_ALTEZZA = 0.30
# In cima il fumetto NON puo' stare al centro: li' il programmatore e' in piedi
# sul bordo a 0,72 della larghezza, e un pannello centrato largo 0,80 gli lascia
# fuori solo gli scarponi -- cioe' copre la cosa che il bambino ha appena
# guadagnato. Spostato a sinistra e stretto a 0,60 arriva a 0,66 e lo lascia
# libero. Sotto ci passa il bambino, che all'ultima presa sta a 0,36.
PARETE_FUMETTO_VETTA_CENTRO = (0.330, 0.150)
PARETE_FUMETTO_VETTA_LARGHEZZA = 0.56
PARETE_FUMETTO_VETTA_ALTEZZA = 0.24

# --- La schermata della CIMA (`cima.svg`, 2 settembre 2026) -------------------
# La scena finale: la piattaforma della vetta vista di lato, lo strapiombo a
# sinistra, il cielo con tre nuvole e le cime lontane a destra. E' un foglio a
# scena intera come `pascolo.svg` del pastore, e sostituisce l'ultima
# inquadratura della parete nelle fasi "vetta" e "sfida".
#
# `PARETE_CIMA_LINEA` e' dove sta il piano della piattaforma DENTRO il foglio,
# misurato cercando la prima riga non-cielo colonna per colonna: fra x 0,50 e
# x 0,72 e' piatto a 0,568, ed e' li' che si appoggiano i due personaggi.
# `PARETE_CIMA_IN_CAMPO` e' dove quel piano cade nel campo: il foglio si scala
# alla LARGHEZZA (se no non lo coprirebbe) e viene piu' alto del campo, quindi
# sborda sopra e sotto -- sopra e' altro cielo, sotto altra roccia, e il ritaglio
# del campo li taglia senza che si veda niente. Piu' e' alto il numero, piu'
# cielo si rivela sopra E piu' spazio si apre per ingrandire i due personaggi
# (scendono con lui). Il limite e' dove il bordo alto del foglio scalato
# risale sopra il campo: a 16:9 viene ~0,688, e 0,685 (misurato, non stimato,
# con `cima_rect`) ci sta appena sotto su 1920x1080 E 1280x720. **Non regge a
# 4:3**: la' il campo e' relativamente piu' alto (la larghezza scala meno
# rispetto all'altezza) e il limite scende a ~0,52, quindi sopra il foglio
# resta una fascia di `parete` (il fondo del campo, dipinto comunque prima di
# tutto) invece che di cielo -- non rotto, solo una fascia grigia in cima
# invece che azzurra. Stessa famiglia del difetto noto e non sistemato della
# barra SENTIERO delle marmotte: l'app gira a schermo intero su un 16:9.
PARETE_CIMA_LINEA = 0.568
PARETE_CIMA_IN_CAMPO = 0.685
# I due personaggi, in frazioni della SCENA: x del centro e y della base. Il
# bambino a sinistra, appena risalito dallo strapiombo, e il programmatore a
# destra dove il piano e' piatto. La base e' poco sotto il filo del piano, cosi'
# i piedi si appoggiano invece di sfiorarlo.
PARETE_CIMA_BAMBINO = (0.400, 0.605)
PARETE_CIMA_PROGRAMMATORE = (0.700, 0.605)
# Il bambino e' il piu' vincolato dei due: il fumetto della vetta gli sta
# sopra la testa, e oltre 0,37 le due sagome si toccano (misurato con
# `fumetto_pannello` e `cima_bambino_rect`, non a occhio -- protetto da
# `tests/test_parete.py::test_il_fumetto_della_cima_non_copre_i_due_personaggi`,
# gia' esistente, che l'ha fatto cadere davvero al primo tentativo, 0,40).
# Il programmatore non ha questo vincolo (sta fuori dalla larghezza del
# fumetto) e puo' crescere di piu'.
PARETE_CIMA_ALTEZZA_BAMBINO = 0.370          # in altezze di scena
PARETE_CIMA_ALTEZZA_PROGRAMMATORE = 0.500
# L'invito alla sfida non ha piu' misure sue: dall'8 settembre 2026 usa il
# pannello grande centrato della fase "pronti" (`disegna_pronti`, tarato da
# GIOCO_PRONTI_MARGINE), come Elena. Le tre costanti che stavano qui --
# PARETE_SFIDA_CENTRO/LARGHEZZA/ALTEZZA -- descrivevano un pannello piccolo in
# basso a sinistra, messo li' per non coprire la cima appena raggiunta; era la
# scritta piu' piccola dei dieci giochi e Riccardo l'ha bocciata guardando
# l'app. Il premio resta sotto il pannello e torna visibile appena si passa.
# Il bambino della schermata finale, in altezze di schermo.
PARETE_ALTEZZA_FINALE = 0.26

# --- I testi, che sono anche le clip vocali -----------------------------------
# Le cinque battute sono state riscritte il 30 ottobre 2026 (E7 del piano di
# ottobre, scelte da Riccardo): via il soprannome e la presa in giro, il
# rifugista aspetta in cima e incoraggia. Le prime, del 2 settembre, erano di
# Riccardo parola per parola.
#
# Vanno in bocca alla voce oltre che a schermo, e li' l'apostrofo al posto
# dell'accento non e' affidabile: "velocita'" va scritto accentato vero (stessa
# questione dei Crediti e delle battute dello zaino).
PARETE_INTRO_1 = (
    "Ciao! Cosa ci fai\n"
    "ai piedi della parete?"
)
PARETE_INTRO_2 = (
    "Sono qui perché voglio\n"
    "diventare un arrampicatore!"
)
PARETE_INTRO_3 = (
    "Che bello! Io ti aspetto lassù:\n"
    "raggiungimi in cima a questa parete!"
)
PARETE_ISTRUZIONI_PRONTI = (
    "Premi le lettere che vedi sulla parete,\n"
    "ma attenzione: se sbagli scendi di un livello.\n"
    "Premi BARRA SPAZIATRICE per cominciare."
)
PARETE_VETTA_1 = (
    "Bravissimo, ce l'hai fatta!\n"
    "Adesso prova a rifarlo\n"
    "a una velocità maggiore."
)
PARETE_VETTA_2 = (
    "Evviva!\n"
    "Sono un vero arrampicatore!"
)
PARETE_ISTRUZIONI_SFIDA = (
    "Se vuoi continuare a velocità maggiore\n"
    "premi BARRA SPAZIATRICE.\n"
    "Altrimenti premi Esc."
)
# Gli slug cominciano tutti per "parete_" (o finiscono in "_pronti"), e per
# questo genera_voci.ps1 li legge alla velocita' della PROSA e non a quella
# delle etichette. Il prefisso e' stato aggiunto li' a mano, come "silvia_" e
# "pastore_": senza, le battute uscirebbero lette in fretta.
PARETE_SLUG_INTRO_1 = "parete_intro_1"
PARETE_SLUG_INTRO_2 = "parete_intro_2"
PARETE_SLUG_INTRO_3 = "parete_intro_3"
PARETE_SLUG_PRONTI = "parete_pronti"
PARETE_SLUG_VETTA_1 = "parete_vetta_1"
# Si ACCODA a `parete_vetta_1`: due clip sono il massimo che il canale voce
# monofonico riesce a mettere in fila, una terza taglierebbe le prime. Per lo
# stesso motivo l'invito alla sfida e' una fase a parte e non una terza clip.
PARETE_SLUG_VETTA_2 = "parete_vetta_2"
PARETE_SLUG_SFIDA = "parete_sfida"
# La schermata di fine partita usa TITOLO_FINE_PARTITA e SLUG_FINE_PARTITA, come
# gli altri nove (10 settembre 2026). Le due costanti che stavano qui -- nate
# perche' questo gioco diceva "Ottimo lavoro!" mentre otto dicevano "Bravo!" --
# non servono piu' da quando la scritta e' la stessa dappertutto; e la clip
# `parete_finito`, per giunta, non era mai stata generata, quindi qui si sentiva
# il ripiego `fine` e non una voce.

# --- Gioco "L'ululato del lupo" (Fase 3; tema montagna) -- nono minigioco -----
# Il lupo ulula alla luna, ferma sopra di lui: non e' un bersaglio che si sposta
# o che scompare, e' un traguardo che CRESCE. Ogni lettera indovinata scopre un
# pezzo di luna in piu' (una vera falce crescente -- "vedersi uno spicchio di
# luna" e' il modo italiano di dire "una falce di luna", non uno spicchio a
# fetta di torta); a `LUNA_TRAGUARDO` lettere la luna e' piena e parte
# l'ululato di ricompensa (`gioco_luna_piena`, il piu' forte di tutta l'app --
# richiesta esplicita di Riccardo). Resta nel quartetto "difficile" con orso,
# lupo e aquila: errore o scadenza costano una vita, bersaglio fermo mentre la
# lettera e' leggibile (confermato da Riccardo, 6 settembre 2026).
LUNA_VITE = 5
LUNA_VITA_SU_ERRORE = True
LUNA_TRAGUARDO = 20
# Punti per lettera, come `AQUILA_PUNTI_PRESA`: premia la velocita' anche a
# traguardo raggiunto, per un record che non satura sempre allo stesso valore.
LUNA_PUNTI_LETTERA = {"lento": 1, "medio": 2, "veloce": 3}
LUNA_VELOCITA_DEFAULT = "medio"
LUNA_VELOCITA = {
    "lento":  {"tempo_visibile_s": 6.0, "intervallo_spawn_s": 1.2},
    "medio":  {"tempo_visibile_s": 4.2, "intervallo_spawn_s": 0.9},
    "veloce": {"tempo_visibile_s": 2.8, "intervallo_spawn_s": 0.6},
}
# Stesso layout di orso/lupo/aquila: barra vite e pulsanti velocita' sulla
# stessa riga in fondo.
LUNA_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)      # x, y, larghezza, altezza (schermo)
LUNA_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)  # x, y, largh., alt. (schermo)

# --- La scenografia notturna ---------------------------------------------------
# Il foglio nativo e' 2750x1536 (aspetto 1,79, quasi il 16:9 dello schermo). Il
# ritaglio taglia la cengia rocciosa sotto le zampe del lupo -- stessa tecnica
# di `AQUILA_FOGLIO_NIDO`: il foglio piu' corto, scalato alla LARGHEZZA del
# campo, risulta piu' vicino all'aspetto del campo e libera piu' cielo sopra,
# invece di sbordare tutto fuori dal bordo superiore. Richiesta di Riccardo (6
# settembre 2026): "allarga il cielo, togli la parte bassa, non tagliare il
# lupo".
#
# Misurato sul raster RICOLORATO (non sull'SVG grezzo, che aveva fatto
# sbagliare una prima stima): scandagliando i pixel del ruolo `lupo`, il corpo
# pieno del lupo finisce a 0,842 dell'altezza (1294 px), con qualche pixel
# sparso di coda/ombra fino a 0,892 (1370 px). Il taglio a 1420 px (0,925)
# lascia ~50 px di margine oltre l'ultimo pixel del lupo -- il primo taglio
# (1290 px) cadeva quasi esattamente sul bordo del corpo e lo tagliava
# (segnalato da Riccardo su una resa vera).
LUNA_FOGLIO_NOTTE = (2750, 1420)         # (larghezza, altezza) del pezzo RITAGLIATO
# Il disco lunare: centro e raggio in FRAZIONI DI CAMPO (non della scenografia:
# e' disegnato separatamente, sopra di lei, cosi' puo' crescere senza toccare
# un solo pixel dell'illustrazione sottostante). Verso cui il lupo guarda,
# misurato sul render della scenografia: testa alzata verso l'alto a destra.
# Ancora da confermare su una resa vera a 1920x1080 e 1280x720 (misura, non
# stima -- vedi CLAUDE.md).
# INGRANDITA e spostata il 6 settembre 2026, su un mock disegnato da Riccardo
# sopra una schermata vera (un cerchio rosso a dire dove e quanto grande): il
# raggio passa da 0,14 a 0,208 di altezza di campo, il centro da (0,80; 0,20) a
# (0,845; 0,242). La X e' 0,016 piu' a destra del suo segno, e non e' una
# licenza: e' quello che apre il varco fra il lupo e la luna quanto basta al
# CARTELLINO PIU' LARGO POSSIBILE. Misurato alle due risoluzioni, sul raster
# vero: nella banda di altezza del cartellino il lupo arriva a 1033 px (1920x1080)
# e la luna del mock comincia a 1380, cioe' un varco di 347 contro i 298 del
# cartellino peggiore -- 24 px di margine per parte, che a 1280x720 scendono a
# 18. Con questa X diventano 39 e 28.
LUNA_CENTRO = (0.845, 0.242)
LUNA_RAGGIO_FRAZIONE = 0.208             # raggio, in altezze di campo
# Le due posizioni del cartellino, mai nello stesso punto due volte di fila --
# richiesta di Riccardo. Devono stare libere da DUE soggetti: la luna e il lupo.
# Storia delle correzioni, tutte da rese vere (misura, non stima):
#   - 6 settembre 2026, prima resa: (0.52, 0.12)/(0.44, 0.24) -- la prima
#     sfiorava il bordo superiore del campo, alzate a 0.17/0.29;
#   - 6 settembre 2026, dopo aver ripristinato piu' sfondo in basso
#     (`LUNA_FOGLIO_NOTTE`, vedi sopra) il lupo e' apparso piu' alto nel campo e
#     la seconda posizione (0.44, 0.29) gli finiva sopra la testa. Spostata a
#     sinistra, fra i due monti: (0.30, 0.17);
#   - 6 settembre 2026, su una schermata vera fotografata da Riccardo: la PRIMA
#     posizione (0.52, 0.17) cadeva ancora sul muso del lupo. Non era una
#     svista di un pixel, era la geometria: il cartellino e' alto 0,326 di campo
#     nel caso peggiore (Atkinson, il glifo `%`) e il lupo comincia a 0,293 di
#     campo, quindi qualunque cartellino appeso in alto arriva a toccarlo se sta
#     nella sua colonna. Spostate tutte e due a sinistra del lupo (0,250 e
#     0,112), perche' col varco fra lupo e luna di allora non ci stavano;
#   - 6 settembre 2026, mock di Riccardo: le rivuole una per parte del lupo,
#     nel cielo. Si puo' perche' nello stesso mock la LUNA e' ingrandita e
#     spostata (vedi `LUNA_CENTRO`), e col suo nuovo posto il varco fra il lupo
#     e lei tiene il cartellino peggiore con 39 px di margine per parte a
#     1920x1080 e 28 a 1280x720. I due centri NON sono quelli disegnati a mano
#     sul mock (0,408 e 0,643): sono ricavati mettendo il cartellino peggiore in
#     MEZZO allo spazio libero, che e' l'unico modo perche' il margine sia lo
#     stesso da tutte e due le parti. La Y (0,208) e' quella del mock.
# Nessuna di queste misure dipende da quale font l'educatrice ha scelto: sono
# tutte tarate sul cartellino piu' largo dei due font, non su quello attivo.
# Dal 24 ottobre 2026 i font sono Liberation, Luciole e DejaVu Sans: i
# cartellini di Liberation e DejaVu ci stanno, quello di Luciole (il suo "%")
# ci sta grazie a LUNA_LETTERA_LARGA_MAX, che ne abbassa il corpo.
# 7 novembre 2026, lupo bianco (terzo ricalco): la prima X da 0,645 a 0,652. Il
# test del cartellino cercava il lupo per colore del corpo e non vedeva il muso,
# che era della tinta della roccia; ora lo vede (pelo grigio), e a 0,645 il muso
# entrava di 15-20 px nel margine del cartellino peggiore di Luciole. Il varco e'
# stretto: a 0,650 il muso resta nel margine, a 0,655 il cartellino tocca il
# margine della luna. 0,652 tiene i due margini a tutti e tre i caratteri.
LUNA_CARTELLINO_POSIZIONI = ((0.652, 0.208), (0.390, 0.208))
LUNA_CARTELLO_MARGINE = 0.35             # bordo interno del cartellino, in corpi di lettera
# La luna della schermata finale (piena se vinta, ferma al punto raggiunto se
# la partita e' finita per le vite). E' un disco, non una sagoma larga e bassa
# come l'aquila o il salmone: alla stessa frazione di larghezza degli altri
# giochi (0,26-0,30) toccava il titolo sotto (misurato su una resa vera, 6
# settembre 2026). Tenuta piu' piccola apposta.
LUNA_FRAZIONE_FINALE = 0.17

# Il pannello della fase "pronti": vedi GIOCO_ISTRUZIONI_PRONTI. Testo VERBATIM
# di Riccardo (6 settembre 2026), non il formato standard a due righe degli
# altri otto giochi -- qui la frase resta quella dettata da lui, spezzata solo
# per l'a capo visivo.
# L'ULULATO: quanto resta a schermo la scena del lupo e della luna piena prima
# di passare ai risultati. Richiesta di Riccardo (6 settembre 2026): la
# ricompensa si ascolta guardando il lupo e la luna, non la tabella dei punti.
# L'attesa NON e' un numero scelto a mano: e' la durata vera della clip
# (`suoni.durata_evento`) piu' questa coda, cosi' cambiare il file dell'ululato
# ritara l'attesa da se' -- stessa regola gia' usata dalla clip d'ingresso
# protetta e dall'attesa di Silvia. Il MINIMO serve alle macchine mute (mixer
# spento: la durata torna 0), dove la luna piena si deve vedere lo stesso.
LUNA_ULULATO_CODA_S = 0.4
LUNA_ULULATO_MINIMO_S = 1.5

LUNA_ISTRUZIONI_PRONTI = (
    "Aiuta il lupo a comunicare con il suo branco,\n"
    "premi BARRA SPAZIATRICE per cominciare"
)
LUNA_SLUG_PRONTI = "luna_pronti"

# --- Gioco "Pulisci il bosco" (Fase 3; tema montagna) -- decimo minigioco -----
# Elena l'ecologista (una bambina plogger) ripulisce un bosco: a ogni giro
# compare un rifiuto con una lettera sopra in uno di TRE punti fissi del
# sentiero, indovinarla lo manda nel sacco.
#
# La scena e' FISSA (`bosco_elena.svg`, un ricalco di Riccardo): non scorre
# niente, non si muove niente. Il primo giro del gioco ricalcava
# `giochi/lupo.py` -- mondo che scorre, camera che insegue, un corridoio di
# tronchi seminato a caso lungo il percorso -- ed e' stato bocciato il
# 7 settembre 2026 (vedi `note/giochi/elena.md`): il modello giusto era
# `giochi/pastore.py`, una scena unica a pieno campo con i soggetti in punti
# fissi. Un foglio con un punto di fuga al centro non si puo' nemmeno far
# scorrere: non si affianca a se stesso.
#
# Il rifiuto SCADE come il bersaglio degli altri nove: timer invisibile, e a
# tempo finito se ne va da solo costando una vita. Fino all'11 settembre 2026
# non scadeva, e la cosa era scritta qui e in CLAUDE.md come una scelta voluta:
# Riccardo ha chiarito che era un ERRORE, non una semplificazione. Il decimo
# gioco resta il piu' semplice dei dieci per quello che chiede a schermo (scena
# ferma, tre punti fissi), non perche' regali tempo infinito.
ELENA_VITE = 5
ELENA_VITA_SU_ERRORE = True
ELENA_RIFIUTI_PER_TAPPA = 20    # rifiuti raccolti prima della pausa "festa"
ELENA_PUNTI_RIFIUTO = {"lento": 1, "medio": 2, "veloce": 3}
ELENA_BONUS_TAPPA = 10          # punti in piu' a ogni tappa raggiunta
ELENA_REAZIONE_S = 0.45         # durata della posa contenta
ELENA_DELUSIONE_S = 0.35        # durata della posa delusa dopo un errore

# Tre preset regolabili dall'educatrice, persistiti nella STESSA impostazione
# degli altri nove giochi (`impostazioni.velocita_gioco`). Due tempi:
#   - `tempo_visibile_s`: quanto il rifiuto aspetta prima di andarsene da solo;
#   - `pausa_s`: quanto passa fra un rifiuto e la comparsa del successivo.
# I tempi di visibilita' sono gli stessi di aquila, pesca, pastore e luna --
# i quattro giochi con la forma identica a questo (bersaglio fermo in punti
# fissi, timer invisibile, lettera su un cartellino annunciata alla comparsa).
# Un quarto assetto tutto suo avrebbe reso il decimo arbitrario. La pausa resta
# quella scelta quando il rifiuto non scadeva (la stessa del lupo).
ELENA_VELOCITA_DEFAULT = "medio"
ELENA_VELOCITA = {
    "lento":  {"tempo_visibile_s": 6.0, "pausa_s": 0.7},
    "medio":  {"tempo_visibile_s": 4.2, "pausa_s": 0.5},
    "veloce": {"tempo_visibile_s": 2.8, "pausa_s": 0.3},
}

# Stesso layout campo/barra vite degli altri nove giochi: le dieci scene
# devono leggersi come una famiglia.
ELENA_FRAZIONE_CAMPO = (0.03, 0.115, 0.94, 0.77)        # x, y, larghezza, altezza (schermo)
ELENA_FRAZIONE_BARRA_VITE = (0.03, 0.905, 0.60, 0.075)  # x, y, largh., alt. (schermo)

# --- Elena nella scena -------------------------------------------------------
# Scalata sull'ALTEZZA del campo, mai sulla larghezza: e' una figura umana due
# volte e mezzo piu' alta che larga, e scalarla sulla larghezza (copiando
# `LUPO_LUPO_SU_CAMPO`, che sta addosso a un quadrupede basso e largo) le
# tagliava la testa col `set_clip` del campo. E' il difetto che ha fatto
# bocciare il primo giro.
ELENA_FRAZIONE_ALTEZZA = 0.62   # altezza di Elena (altezza di campo)
# Sulla schermata finale Elena e' piu' piccola, e non e' una scelta di stile: li'
# non c'e' nessun campo di gioco, la sua altezza si misura sullo SCHERMO, e a
# 0,62 del campo (0,477 dello schermo) partendo da 0,11 arrivava a 0,587 --
# esattamente sopra la prima riga di testo, che sta a 0,46. Riccardo l'ha vista
# sovrapposta l'8 settembre 2026.
ELENA_FINALE_ALTEZZA = 0.32     # altezza di Elena sulla schermata finale (SCHERMO)
ELENA_FINALE_CIMA = 0.07        # dove comincia (schermo)
ELENA_FINALE_TITOLO = 0.46      # la prima riga di testo (schermo)
# Dove appoggia, in DUE sistemi di riferimento diversi, e non e' una svista:
#   x = frazione di CAMPO. Elena e' un personaggio di gioco e deve essere sempre
#       tutta visibile; la scena invece viene ritagliata ai lati quando lo
#       schermo e' meno largo (a 4:3 il 13% per lato), e ancorarla alla scena la
#       faceva uscire mezza dal campo -- misurato a 1440x1080.
#   y = frazione di SCENA. La quota, al contrario, deve stare sul sentiero
#       DIPINTO: la fascia di terra battuta in primo piano attraversa tutta la
#       larghezza del foglio, quindi la x non la vincola, ma la y si'.
ELENA_PIEDI = (0.19, 0.92)

# --- I tre punti del rifiuto -------------------------------------------------
# Fissi e in rotazione vicino -> medio -> lontano: un bambino ipovedente impara
# dove guardare, e una rotazione si testa (un caso solo non si testa). Le prime
# due frazioni sono coordinate di SCENA -- dove il sentiero passa nel ricalco,
# misurate sulla resa con una griglia al 5% -- e la terza e' l'altezza del
# rifiuto in frazioni di ALTEZZA DI CAMPO: il rifiuto rimpicciolisce con la
# distanza, il cartellino con la lettera NO.
ELENA_PUNTI = (
    (0.72, 0.90, 0.13),   # vicino: la fascia di terra battuta in primo piano
    (0.55, 0.84, 0.10),   # medio
    (0.51, 0.70, 0.07),   # lontano: il sentiero che si stringe verso il fuga
)

# La lattina che fa da segno di vita nella barra in fondo. Misura sua e non una
# delle tre di `ELENA_PUNTI`: quelle sono la prospettiva della scena, questa e'
# un'icona di interfaccia, e legarle vorrebbe dire che cambiare la prospettiva
# del punto vicino cambia anche le vite.
ELENA_VITA_SU_CAMPO = 0.12       # altezza del segno di vita (altezza di campo)

# Seme per la scelta del TIPO di rifiuto (lattina/cartaccia/bottiglia/
# sacchetto): la lettera e' l'unica cosa che conta, il tipo e' varieta' visiva
# pura, come le sei impronte del lupo scelte a caso fra loro.
ELENA_RIFIUTO_SEME = 29

# Il cartellino sopra il rifiuto: stesso corpo di marmotte/aquila/pesca/
# pastore/luna (FRAZIONE_FONT_ELENA_LETTERA), stessa ricetta col fumetto a
# punta rivolto verso il basso (`giochi/aquila.py::_disegna_cartello`).
ELENA_CARTELLO_SOPRA = 0.020     # aria fra il rifiuto e il cartellino
ELENA_CARTELLO_MARGINE = 0.35    # bordo interno del cartellino, in corpi di lettera
ELENA_CARTELLO_PUNTA = 0.018     # mezza base della punta verso il rifiuto (altezza campo)

ELENA_ISTRUZIONI_PRONTI = (
    "Aiuta Elena l'ecologista a ripulire il bosco.\n"
    "Per cominciare premi\n"
    "la BARRA SPAZIATRICE."
)
ELENA_SLUG_PRONTI = "elena_pronti"
# I due annunci della tappa (ogni ELENA_RIFIUTI_PER_TAPPA rifiuti), in
# sequenza -- stesso schema a due messaggi di PASTORE_SLUG_MAGLIONE poi
# PASTORE_SLUG_SFIDA (`giochi/pastore.py`): prima la reazione, poi l'invito a
# proseguire piu' veloce.
ELENA_FRASE_TAPPA = "Ottimo lavoro! Fallo anche tu a casa."
ELENA_SLUG_TAPPA = "elena_tappa"
ELENA_ISTRUZIONI_SFIDA = (
    "Vuoi aiutare ancora Elena a velocita' maggiore?\n"
    "Premi la BARRA SPAZIATRICE."
)
ELENA_SLUG_SFIDA = "elena_sfida"
# La schermata di fine partita usa TITOLO_FINE_PARTITA e SLUG_FINE_PARTITA, come
# gli altri nove: dal 10 settembre 2026 dicono tutti "Ottimo lavoro!", che qui
# era arrivato per primo.
