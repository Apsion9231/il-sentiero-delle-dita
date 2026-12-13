"""Quanto spesso esce ogni carattere della lezione (R10 del piano di ottobre 2026).

Logica pura (nessun import pygame). Una regola sola per l'esercizio Tasti e per i
nove giochi a lettera: i tasti nuovi della lezione, tutti insieme, escono una
parte fissa delle volte (`config.QUOTA_TASTI_NUOVI`, meta', con le eccezioni di
`config.QUOTA_TASTI_NUOVI_PER_LEZIONE`), divisi in parti uguali.

Prima i giochi pescavano ogni carattere alla pari (alla lezione 15 la @ era una
lettera su 88, e nelle marmotte mancava in circa 6 partite su 10) e i Tasti davano
ai nuovi un peso fisso 4. Un peso fisso dipende da quanti caratteri ha la lezione
(76 % dei nuovi alla lezione 2, 4 % alla 15); una quota no, e resta giusta anche se
le lezioni cambiano ordine. Come ci si e' arrivati, in tre prove a mano di
Riccardo: `note/giochi/comuni.md`, R10.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

import config


def quota_della_lezione(numero: int) -> float:
    """La quota dei tasti nuovi alla lezione `numero`: quella della lezione se
    ne ha una sua (`config.QUOTA_TASTI_NUOVI_PER_LEZIONE`), altrimenti la comune.

    Giochi ed esercizio Tasti la chiedono tutti qui, cosi' una lezione non puo'
    avere due quote diverse nei due posti.
    """
    return config.QUOTA_TASTI_NUOVI_PER_LEZIONE.get(numero, config.QUOTA_TASTI_NUOVI)


def pesi_con_quota(popolazione: Sequence[str], nuovi: Iterable[str],
                   quota: float) -> list[float]:
    """I pesi per `random.choices(popolazione, weights=...)`.

    I caratteri vecchi pesano 1 e i nuovi tutti uguale fra loro, quanto basta
    perche' insieme siano esattamente `quota` delle uscite. Senza nuovi, o senza
    vecchi (la lezione 1), l'estrazione resta uniforme.
    """
    nuovi = set(nuovi)
    n_nuovi = sum(1 for c in popolazione if c in nuovi)
    n_vecchi = len(popolazione) - n_nuovi
    if n_nuovi == 0 or n_vecchi == 0:
        return [1.0] * len(popolazione)
    # Il peso che porta i nuovi esattamente alla quota:
    # n_nuovi * peso / (n_nuovi * peso + n_vecchi) = quota
    peso = quota * n_vecchi / ((1.0 - quota) * n_nuovi)
    return [peso if c in nuovi else 1.0 for c in popolazione]
