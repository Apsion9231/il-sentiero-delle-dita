"""Statistiche di esercizio e struttura del risultato.

Logica pura (nessun import pygame). La dataclass Risultato e' l'hook per la
Fase 2 (FASE-1 §4.5): a fine esercizio i motori la restituiscono e in Fase 2
alimentera' punteggio e persistenza senza toccare le scene.
"""
from __future__ import annotations

from dataclasses import dataclass


def calcola_bpm(battute: int, durata_s: float) -> float:
    """Battute corrette al minuto. 0.0 se la durata non e' misurabile.

    'battute' = numero di caratteri digitati correttamente (keystroke netti
    produttivi) DENTRO la durata: gli errori non avanzano e sono contati a parte,
    e una battuta che fa partire il cronometro non ha durata, quindi il motore
    non la passa (R25 del piano di ottobre 2026).
    """
    if durata_s <= 0 or battute <= 0:
        return 0.0
    return battute / (durata_s / 60.0)


@dataclass
class Risultato:
    """Esito di un esercizio (caratteri o frasi)."""

    tipo: str          # "caratteri" | "frasi"
    lezione: int
    corretti: int      # battute corrette
    errori: int
    bpm: float = 0.0   # battute corrette al minuto
    durata_s: float = 0.0

    @property
    def totale_battute(self) -> int:
        """Battute totali digitate, corrette + errate."""
        return self.corretti + self.errori

    @property
    def accuratezza(self) -> float:
        """Frazione di battute corrette sul totale (0.0-1.0). 1.0 se nessuna battuta."""
        tot = self.totale_battute
        return 1.0 if tot == 0 else self.corretti / tot
