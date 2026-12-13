"""Come si legge a voce una FRASE dell'esercizio, segni di punteggiatura compresi.

Fino al 23 agosto 2026 il testo di una frase arrivava a SAPI nudo: `5>3 e 3<5`
perdeva i due segni e `tre quarti fa 3/4` veniva letta "tre quarti fa tre
quarti". Non era un difetto della voce, era che nessuno le diceva cosa fare dei
simboli, e l'euristica interna del motore decideva da sola.

Qui la decisione e' esplicita: ogni carattere che non e' una lettera o una cifra
si sostituisce col proprio NOME PARLATO, cosi' il bambino sente esattamente i
tasti che deve battere. I nomi non si riscrivono, si prendono da
`core/nomi_caratteri.py`, che e' gia' la tabella unica del progetto: la parola
che sente dentro la frase e' la stessa che sente quando l'esercizio Tasti gli
propone quel carattere da solo.

Vale SOLO per le frasi delle lezioni. Il brano dei Crediti, le battute della
guida e le parole del gioco restano prosa da ascoltare: sentire "punto" venti
volte in un minuto di crediti sarebbe assurdo.

Modulo di sola logica: nessun pygame. Lo usa `scripts/genera_manifesto_voci.py`
in fase di build; a runtime l'app riproduce i WAV gia' pronti.
"""
from __future__ import annotations

import re

import config
from core import nomi_caratteri

# Caratteri che NON si nominano, pur avendo un nome in `nomi_caratteri.NOMI`:
#
#   * l'apostrofo, perche' sta dentro le parole ("dell'acqua", "un po'"): letto
#     spezzerebbe la parola in due, e la voce italiana lo gestisce gia' bene
#     (decisione di Riccardo, 23 agosto 2026). Resta esercitato dalla clip
#     `let_apostrofo` dell'esercizio Tasti;
#   * lo spazio, che nella tabella c'e' perche' e' un bersaglio dell'esercizio
#     Frasi, ma dentro un testo e' la separazione fra le parole.
MUTI = frozenset("' ")

# Il `*` fra due cifre e' una moltiplicazione e si legge "per"; altrove e' il
# nome del tasto (richiesta dell'educatrice, 23 agosto 2026). Oggi nel corpus
# capita solo il primo caso, la regola c'e' per il secondo.
TESTO_PER = "per"

# Davanti al nome del segno CHE CHIUDE la frase ci va una piccola pausa: senza,
# "Il gatto dorme punto" si sente come una parola in piu' della frase invece che
# come il nome dell'ultimo tasto da battere (richiesta di Riccardo, 23 agosto
# 2026). La pausa e' una VIRGOLA VERA nel testo dato al sintetizzatore, non una
# parola: SAPI la usa come segno di prosodia e non la pronuncia.
#
# Misurato sulla voce italiana a rate -3, sulla stessa frase: senza niente 3,05
# s, con la virgola 3,55 s (+0,50 s, la pausa che serve), con un punto 4,38 s
# (+1,33 s -- troppo, e per giunta SAPI ricomincia l'intonazione da capo come se
# fosse una frase nuova). Un `<break>` SSML da 350 ms dava 3,64 s, cioe' lo
# stesso risultato al prezzo di passare tutto il manifesto per SpeakSsml.
#
# ATTENZIONE: e' l'UNICA virgola che puo' comparire nel testo parlato -- le
# virgole vere della frase sono gia' diventate la parola "virgola". C'e' un test
# che lo verifica sul corpus, ed e' quello che impedisce alla pausa di diventare
# un modo per lasciarsi indietro un segno non letto.
PAUSA = ","


def _nome(carattere: str) -> str | None:
    """Nome parlato di un segno, in minuscolo perche' sta dentro una frase."""
    voce = nomi_caratteri.NOMI.get(carattere)
    return voce[1].lower() if voce else None


def _e_moltiplicazione(frase: str, i: int) -> bool:
    """Vero se il `*` in posizione `i` sta fra due cifre (spazi ignorati)."""
    prima = frase[:i].rstrip()
    dopo = frase[i + 1:].lstrip()
    return bool(prima) and prima[-1].isdigit() and bool(dopo) and dopo[0].isdigit()


def _dillo(nome: str, *, finale: bool) -> str:
    """Il nome di un segno dentro la frase; se chiude la frase, con la pausa."""
    return f"{PAUSA} {nome}" if finale else f" {nome} "


def testo_per_voce(frase: str) -> str:
    """Il testo da dare al sintetizzatore per leggere `frase` a un bambino.

    Lettere, cifre e accentate restano com'erano (`a`, `7`, `citta'` con la
    `à` sono alfanumerici e non vanno nominati); ogni altro segno diventa il
    proprio nome. Il simbolo INVIO, che un carattere non e', sparisce.
    """
    ultimo = len(frase.rstrip()) - 1  # il segno che chiude la frase, se c'e'
    pezzi: list[str] = []
    for i, carattere in enumerate(frase):
        if carattere == config.SIMBOLO_INVIO:
            pezzi.append(" ")
        elif carattere.isalnum() or carattere in MUTI:
            pezzi.append(carattere)
        elif carattere == "*":
            nome = TESTO_PER if _e_moltiplicazione(frase, i) else _nome("*")
            pezzi.append(_dillo(nome, finale=i == ultimo))
        elif (nome := _nome(carattere)) is not None:
            pezzi.append(_dillo(nome, finale=i == ultimo))
        else:
            pezzi.append(carattere)
    detto = re.sub(r"\s+", " ", "".join(pezzi)).strip()
    return detto.replace(f" {PAUSA}", PAUSA)
