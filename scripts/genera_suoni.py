"""Prepara OFFLINE tutti i suoni dell'app (nessuna sintesi a runtime).

Sostituisce sia i cinque WAV ereditati dal programma originale (Avvio, Conferma,
Errore, avviso1, avviso2) sia il vecchio scripts/genera_suoni_gioco.py.

Le clip nascono in due modi:

  * TRE VENGONO DA FILE scelti da Riccardo (`sorgenti/suoni/`): la musichetta d'avvio a campanacci di montagna e i due suoni
    della digitazione, giusta e sbagliata. Lo script li rifila, normalizza e
    smussa; il file originale non si tocca mai.
  * LE ALTRE SEI SONO SINTETIZZATE qui sotto, perche' non c'era un campione
    adatto e serviva un timbro coerente con quei tre.

Perche': l'educatrice ha segnalato che musichetta d'avvio e feedback
giusto/sbagliato erano troppo simili a quelli del programma originale. Lo erano
davvero -- quei file VENIVANO da li' -- e i tre suoni del gioco, pur nostri,
erano sinusoidi che salgono e scendono, cioe' lo stesso cliche'.

L'identita' sonora nuova e' quella del tema di tutto il software, la MONTAGNA:
campanacci all'ingresso e a ogni traguardo, legno nei passaggi neutri, corno
quando si completa un sentiero.

Tecnicamente la differenza con le vecchie clip non e' la melodia ma il TIMBRO:
qui ogni suono e' una somma di parziali INARMONICI (rapporti 1.48, 1.97, 2.66...
invece di 2, 3, 4) con un decadimento esponenziale diverso per ciascuno. E'
quello che distingue un campanaccio o un pezzo di legno da un fischio, e nessuna
sinusoide con glissato puo' imitarlo.

Vincoli rispettati (specifica): fade-in >= 10 ms su ogni nota (mai un clic in
attacco), durate brevi, nessuna dissonanza sull'errore, niente di ansiogeno. Il
suono di `cambio_schermata` e' il piu' frequente dell'app (ogni spostamento del
focus) ed e' il piu' corto e il piu' piano di tutti.

Uso:
    python scripts/genera_suoni.py              # scrive il set in assets/audio/
    python scripts/genera_suoni.py --varianti   # candidate d'ascolto, altrove
"""
from __future__ import annotations

import array
import math
import struct
import sys
import wave
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
USCITA = RADICE / "assets" / "audio"
USCITA_VARIANTI = RADICE / "Mock Giochi" / "Prototipi Suoni"
SORGENTI = RADICE / "sorgenti" / "suoni"

FREQUENZA = 44100
AMPIEZZA = 32767
ATTACCO_S = 0.010          # >= 10 ms: elimina il clic d'attacco (specifica)
CODA_S = 0.008             # fade-out finale: nessun taglio netto a fine clip

# --- timbri -------------------------------------------------------------------
# Ogni parziale e' (rapporto sulla fondamentale, ampiezza, tempo di decadimento).
# I rapporti non interi sono il punto: rendono il suono metallico o legnoso
# invece che "elettronico".

# Campanaccio da mucca: metallico, corto, allegro senza essere squillante.
CAMPANACCIO = [
    (1.00, 1.00, 0.170),
    (1.48, 0.62, 0.115),
    (1.97, 0.45, 0.080),
    (2.66, 0.28, 0.055),
    (3.41, 0.16, 0.038),
]
# Variante piu' brillante per il gioco, che ha bisogno di essere piu' presente.
CAMPANACCIO_BRILLANTE = [
    (1.00, 1.00, 0.150),
    (1.48, 0.78, 0.105),
    (1.97, 0.60, 0.075),
    (2.66, 0.40, 0.052),
    (3.41, 0.26, 0.036),
    (4.52, 0.14, 0.026),
]
# Legno: quasi nessuna coda, e' un colpo. Non e' un rimprovero, e' un "no".
LEGNO = [
    (1.00, 1.00, 0.048),
    (2.72, 0.50, 0.028),
    (4.36, 0.22, 0.018),
]
# Corno delle Alpi: parziali armonici (e' cosi' che suona un corno naturale),
# attacco morbido e coda lunga.
CORNO = [
    (1.00, 1.00, 0.90),
    (2.00, 0.55, 0.70),
    (3.00, 0.30, 0.55),
    (4.00, 0.16, 0.42),
    (5.00, 0.08, 0.32),
]

# Note usate (Hz).
DO4, MI4, SOL4, DO5, MI5, SOL5, LA5, DO6, RE6 = (
    261.63, 329.63, 392.00, 523.25, 659.26, 784.00, 880.00, 1046.50, 1174.66
)


def _traccia(durata_s: float) -> list[float]:
    return [0.0] * int(FREQUENZA * durata_s)


def _nota(traccia: list[float], inizio_s: float, frequenza: float,
          timbro: list[tuple[float, float, float]], durata_s: float,
          volume: float = 1.0, attacco_s: float = ATTACCO_S,
          decadimento: float = 1.0) -> None:
    """Somma una nota nella traccia, cosi' le code possono sovrapporsi.

    `decadimento` moltiplica i tempi del timbro: >1 allunga la coda (una nota
    tenuta), <1 la accorcia (un colpo secco) senza cambiare il timbro.
    """
    inizio = int(FREQUENZA * inizio_s)
    n = min(int(FREQUENZA * durata_s), len(traccia) - inizio)
    n_attacco = max(1, int(FREQUENZA * attacco_s))
    for i in range(n):
        t = i / FREQUENZA
        # Attacco lineare corto, poi ogni parziale decade per conto suo.
        salita = min(1.0, i / n_attacco)
        valore = 0.0
        for rapporto, ampiezza, tau in timbro:
            valore += ampiezza * math.exp(-t / (tau * decadimento)) * math.sin(
                2.0 * math.pi * frequenza * rapporto * t
            )
        traccia[inizio + i] += valore * salita * volume


def _rifinisci(traccia: list[float], picco: float) -> array.array:
    """Normalizza al picco voluto e chiude con un fade-out breve."""
    massimo = max((abs(v) for v in traccia), default=0.0)
    fattore = (picco / massimo) if massimo > 0 else 0.0
    n_coda = max(1, int(FREQUENZA * CODA_S))
    ultimo = len(traccia) - 1
    campioni = array.array("h")
    for i, valore in enumerate(traccia):
        v = valore * fattore
        if ultimo - i < n_coda:
            v *= (ultimo - i) / n_coda
        campioni.append(int(max(-1.0, min(1.0, v)) * AMPIEZZA))
    return campioni


def _scrivi(cartella: Path, nome: str, campioni: array.array) -> Path:
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / nome
    with wave.open(str(percorso), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(FREQUENZA)
        f.writeframes(struct.pack(f"<{len(campioni)}h", *campioni))
    return percorso


# --- le clip ------------------------------------------------------------------
# Il picco di ciascuna e' una scelta di equilibrio, non un caso: `cambio` sta
# sotto a tutto perche' suona di continuo, l'errore sta sotto al giusto perche'
# non deve spaventare, l'avvio e' il piu' pieno perche' e' un momento solo.

def _avvio() -> array.array:
    """Corno delle Alpi: do - sol - do. NON e' piu' la musichetta dell'app.

    Riccardo ha scelto i campanacci registrati; questa resta come candidata
    d'ascolto, per non ripartire da zero se un giorno si volesse cambiare.
    """
    t = _traccia(2.05)
    _nota(t, 0.00, DO4, CORNO, 0.70, 0.75, attacco_s=0.045)
    _nota(t, 0.42, SOL4, CORNO, 0.75, 0.80, attacco_s=0.045)
    _nota(t, 0.90, DO5, CORNO, 1.15, 0.95, attacco_s=0.055, decadimento=1.3)
    return _rifinisci(t, 0.85)


def _corretto() -> array.array:
    """Campanaccio singolo. Candidata scartata: nell'app c'e' la registrazione."""
    t = _traccia(0.20)
    _nota(t, 0.0, LA5, CAMPANACCIO, 0.20, 1.0)
    return _rifinisci(t, 0.70)


def _errore() -> array.array:
    """Legno grave. Candidata scartata: nell'app c'e' la registrazione."""
    t = _traccia(0.20)
    _nota(t, 0.0, 175.0, LEGNO, 0.20, 1.0, decadimento=1.6)
    return _rifinisci(t, 0.55)


def _fine() -> array.array:
    """Tre campanacci in salita: esercizio finito."""
    t = _traccia(0.95)
    _nota(t, 0.00, MI5, CAMPANACCIO, 0.30, 0.85)
    _nota(t, 0.16, SOL5, CAMPANACCIO, 0.30, 0.90)
    _nota(t, 0.34, DO6, CAMPANACCIO, 0.60, 1.00, decadimento=1.8)
    return _rifinisci(t, 0.80)


def _cambio() -> array.array:
    """Il tock del cambio schermata: la clip piu' frequente dell'app."""
    t = _traccia(0.07)
    _nota(t, 0.0, 420.0, LEGNO, 0.07, 1.0, decadimento=0.7)
    return _rifinisci(t, 0.35)


def _sblocco() -> array.array:
    """Campanacci e corno: frasi o gioco sbloccati, il traguardo grosso."""
    t = _traccia(1.55)
    _nota(t, 0.00, DO5, CAMPANACCIO, 0.30, 0.80)
    _nota(t, 0.15, MI5, CAMPANACCIO, 0.30, 0.85)
    _nota(t, 0.30, SOL5, CAMPANACCIO, 0.40, 0.90)
    _nota(t, 0.48, DO6, CAMPANACCIO, 0.50, 1.00, decadimento=1.6)
    _nota(t, 0.48, DO5, CORNO, 1.05, 0.55, attacco_s=0.050)
    return _rifinisci(t, 0.85)


def _gioco_preso() -> array.array:
    """Marmotta presa: due campanacci brillanti, gratificante e corto."""
    t = _traccia(0.34)
    _nota(t, 0.00, LA5, CAMPANACCIO_BRILLANTE, 0.18, 0.85)
    _nota(t, 0.09, RE6, CAMPANACCIO_BRILLANTE, 0.25, 1.00)
    return _rifinisci(t, 0.75)


def _gioco_sbagliato() -> array.array:
    """Tasto sbagliato nel gioco: legno piu' sordo e piu' piano dell'errore."""
    t = _traccia(0.18)
    _nota(t, 0.0, 148.0, LEGNO, 0.18, 1.0, decadimento=1.4)
    return _rifinisci(t, 0.52)


def _gioco_sentiero() -> array.array:
    """Sentiero completato: frammento di corno, traguardo intermedio."""
    t = _traccia(0.75)
    _nota(t, 0.00, SOL4, CORNO, 0.30, 0.80, attacco_s=0.030)
    _nota(t, 0.22, DO5, CORNO, 0.53, 1.00, attacco_s=0.030)
    return _rifinisci(t, 0.80)


# --- clip che vengono da un file ----------------------------------------------
# Riccardo ha portato tre registrazioni e sono meglio di qualunque sintesi: dei
# campanacci veri per l'ingresso e i due suoni della digitazione. Qui si fa solo
# il lavoro di rifinitura, quello che serve perche' stiano insieme alle altre:
# via il silenzio (il campione dei campanacci ne ha 386 ms in testa, e l'app
# sembrerebbe partire in ritardo), attacco smussato, picco portato al livello
# voluto. Il file di partenza resta intatto in Mock Giochi/Prototipi Suoni/.

SILENZIO = 0.01  # frazione del picco sotto la quale il campione e' silenzio


def _da_file(nome: str, picco: float, attacco_s: float = ATTACCO_S) -> array.array:
    percorso = SORGENTI / nome
    if not percorso.is_file():
        raise SystemExit(f"manca il sorgente {percorso}")
    with wave.open(str(percorso), "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, FREQUENZA):
            raise SystemExit(
                f"{nome}: serve mono 16 bit {FREQUENZA} Hz, trovato "
                f"{f.getnchannels()} ch / {f.getsampwidth() * 8} bit / {f.getframerate()} Hz"
            )
        grezzi = array.array("h")
        grezzi.frombytes(f.readframes(f.getnframes()))

    massimo = max((abs(v) for v in grezzi), default=0)
    if massimo == 0:
        raise SystemExit(f"{nome}: file muto")
    soglia = massimo * SILENZIO
    primo = 0
    while primo < len(grezzi) and abs(grezzi[primo]) < soglia:
        primo += 1
    ultimo = len(grezzi) - 1
    while ultimo > primo and abs(grezzi[ultimo]) < soglia:
        ultimo -= 1

    n_attacco = max(1, int(FREQUENZA * attacco_s))
    traccia = [
        v / AMPIEZZA * min(1.0, i / n_attacco)
        for i, v in enumerate(grezzi[primo:ultimo + 1])
    ]
    return _rifinisci(traccia, picco)


CLIP = {
    # scelte da Riccardo, da registrazione
    "avvio_montagna.wav": lambda: _da_file("campanacci_avvio.wav", 0.85),
    # Il "giusto" e' l'unico suono che si sente a ogni singola battuta: a parita'
    # di picco con gli altri risultava invadente (segnalazione di Riccardo). Sta
    # molto sotto all'errore, che invece capita di rado e va notato.
    # Sceso in tre passi (0.85 -> 0.55 -> 0.28 -> 0.15): i primi due tagli
    # Riccardo non li ha sentiti abbastanza. Un dimezzamento di volume percepito
    # vuole circa -6 dB, e da 0.85 a 0.15 sono -15: qui il suono e' appena
    # accennato, ed e' quello che serve a un rumore che si ripete a ogni tasto.
    "corretto.wav": lambda: _da_file("digitazione_corretta.wav", 0.15),
    "errore.wav": lambda: _da_file("digitazione_scorretta.wav", 0.75),
    # Ricompensa del nono minigioco (la luna piena): scelta da Riccardo da libreria
    # free, gia' convertita in WAV. E' il picco piu' alto di tutta l'app -- "bello
    # forte" era la richiesta esplicita, ed e' un suono che capita una volta sola
    # a fine partita, non a ogni battuta come "corretto".
    "gioco_luna_piena.wav": lambda: _da_file("ululato_lupo.wav", 0.92),
    # sintetizzate
    "fine.wav": _fine,
    "cambio.wav": _cambio,
    "sblocco.wav": _sblocco,
    "gioco_preso.wav": _gioco_preso,
    "gioco_sbagliato.wav": _gioco_sbagliato,
    "gioco_sentiero.wav": _gioco_sentiero,
}


# --- candidate d'ascolto ------------------------------------------------------
# Non finiscono in assets/audio: si ascoltano, si sceglie, e la scelta diventa
# la funzione qui sopra. Cosi' l'app non contiene mai un suono non approvato.

def _avvio_var_quinta() -> array.array:
    """Musichetta B: corno, quinta piena tenuta (piu' solenne, meno mossa)."""
    t = _traccia(2.05)
    _nota(t, 0.00, DO4, CORNO, 1.00, 0.85, attacco_s=0.060, decadimento=1.4)
    _nota(t, 0.55, SOL4, CORNO, 1.45, 1.00, attacco_s=0.060, decadimento=1.5)
    return _rifinisci(t, 0.85)


def _avvio_var_campanacci() -> array.array:
    """Musichetta C: campanacci di mandria e poi il corno (piu' giocosa)."""
    t = _traccia(2.10)
    for i, nota in enumerate((SOL5, DO6, MI5, SOL5)):
        _nota(t, 0.06 * i, nota, CAMPANACCIO, 0.40, 0.55 + 0.10 * i)
    _nota(t, 0.55, DO5, CORNO, 1.50, 1.00, attacco_s=0.055, decadimento=1.4)
    return _rifinisci(t, 0.85)


def _corretto_var_doppio() -> array.array:
    """Giusto B: due campanacci vicinissimi, piu' "allegro" ma piu' lungo."""
    t = _traccia(0.30)
    _nota(t, 0.00, SOL5, CAMPANACCIO, 0.16, 0.80)
    _nota(t, 0.07, DO6, CAMPANACCIO, 0.23, 1.00)
    return _rifinisci(t, 0.70)


def _errore_var_grave() -> array.array:
    """Errore B: legno ancora piu' grave e sordo (piu' discreto)."""
    t = _traccia(0.22)
    _nota(t, 0.0, 128.0, LEGNO, 0.22, 1.0, decadimento=2.0)
    return _rifinisci(t, 0.50)


VARIANTI = {
    # Livelli del "giusto" da confrontare a orecchio. I passi sono larghi apposta:
    # fra 0.55 e 0.40 ci sono 2,8 dB e non si sentono.
    "giusto_1_originale.wav": lambda: _da_file("digitazione_corretta.wav", 0.85),
    "giusto_2_meta.wav": lambda: _da_file("digitazione_corretta.wav", 0.28),
    "giusto_3_in_uso_appena_accennato.wav": lambda: _da_file("digitazione_corretta.wav", 0.15),
    "avvio_A_do_sol_do.wav": _avvio,
    "avvio_B_quinta_tenuta.wav": _avvio_var_quinta,
    "avvio_C_campanacci_corno.wav": _avvio_var_campanacci,
    "corretto_A_singolo.wav": _corretto,
    "corretto_B_doppio.wav": _corretto_var_doppio,
    "errore_A.wav": _errore,
    "errore_B_piu_grave.wav": _errore_var_grave,
}


def genera(varianti: bool = False) -> list[Path]:
    cartella = USCITA_VARIANTI if varianti else USCITA
    da_fare = VARIANTI if varianti else CLIP
    return [_scrivi(cartella, nome, fai()) for nome, fai in da_fare.items()]


if __name__ == "__main__":
    solo_varianti = "--varianti" in sys.argv
    for p in genera(solo_varianti):
        durata = (p.stat().st_size - 44) / (FREQUENZA * 2)
        print(f"scritto {p.relative_to(RADICE)}  ({durata:.2f} s)")
    sys.exit(0)
