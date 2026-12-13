"""Attribuzione punti e stato degli sblocchi per lezione (FASE-2 §5).

Logica pura (nessun import pygame). Tutti i coefficienti vivono in config.py:
qui non c'e' nessun numero di gioco hardcoded, cosi' l'educatrice puo' tarare la
progressione modificando solo config.py.

Barra del Percorso a DUE tratti (decisione educatrice), punti accumulati fino a
un tetto:
    LETTERE (0 punti)  ->  FRASI (SOGLIA_FRASI=50)  ->  fine (SOGLIA_GIOCO=100)
La lezione e' "completata" quando la barra e' piena (frasi completate): li' si
sblocca il gioco, che e' il premio finale e ha una sua barra SENTIERO interna
(non accredita punti alla barra del Percorso).
"""
from __future__ import annotations

import config
from core.statistiche import Risultato


def punti_giro_caratteri(errori: int) -> int:
    """Punti per un giro caratteri completato: perfetto = PUNTI_GIRO_PERFETTO,
    con una penalita' per errore, mai sotto PUNTI_MIN_GIRO.

    Dal 23 ottobre 2026 PUNTI_MIN_GIRO e' la soglia delle frasi (E14): ogni giro
    finito le sblocca, con qualunque numero di errori.
    """
    grezzi = config.PUNTI_GIRO_PERFETTO - config.PENALITA_ERRORE * max(0, errori)
    return max(config.PUNTI_MIN_GIRO, grezzi)


def punti_frase(errori: int) -> int:
    """Punti per una frase completata, con bonus se senza errori."""
    punti = config.PUNTI_FRASE
    if errori == 0:
        punti += config.BONUS_FRASE_PERFETTA
    return punti


def punti_da_risultato(risultato: Risultato) -> int:
    """Punti guadagnati da un esercizio, in base al suo tipo."""
    if risultato.tipo == "caratteri":
        return punti_giro_caratteri(risultato.errori)
    if risultato.tipo == "frasi":
        return punti_frase(risultato.errori)
    return 0


def tetto_per_tipo(tipo: str) -> int:
    """Fin dove puo' spingersi la barra con un dato tipo di esercizio.

    L'esercizio caratteri (LETTERE) riempie solo il primo tratto (fino a
    SOGLIA_FRASI=50): ripeterlo oltre non fa avanzare la barra. Le frasi riempiono
    il secondo tratto fino in fondo (SOGLIA_GIOCO=100) e li' si fermano: a barra
    piena la lezione e' completata e il gioco e' sbloccato.
    """
    if tipo == "caratteri":
        return config.SOGLIA_FRASI
    return config.SOGLIA_GIOCO


def accumula(punti_correnti: int, guadagno: int, tetto: int = config.PUNTI_MAX_LEZIONE) -> int:
    """Somma i punti guadagnati senza superare `tetto`; mai sotto i punti attuali."""
    nuovo = min(tetto, punti_correnti + max(0, guadagno))
    return max(punti_correnti, nuovo)


def frasi_sbloccate(punti: int) -> bool:
    return punti >= config.SOGLIA_FRASI


def gioco_sbloccato(punti: int) -> bool:
    return punti >= config.SOGLIA_GIOCO


def lezione_completata(punti: int) -> bool:
    """La lezione e' completata a barra piena (= sblocco del gioco, FASE-2 §5)."""
    return punti >= config.SOGLIA_GIOCO
