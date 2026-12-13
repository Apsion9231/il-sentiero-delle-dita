"""Motore dell'esercizio sui caratteri (FASE-1 §4.1).

Logica pura (nessun import pygame). Comportamento replicato dall'originale:
- propone un carattere alla volta, scelto a caso tra quelli gia' introdotti
  fino alla lezione corrente inclusa;
- i caratteri NUOVI della lezione corrente, tutti insieme, escono la quota
  della lezione (`estrazione.quota_della_lezione`, di norma meta' delle
  lettere): la stessa dei giochi (R10 del piano di ottobre 2026);
- digitazione corretta -> avanza; errata -> resta sullo stesso carattere e
  memorizza il carattere realmente digitato;
- termina al 20o carattere corretto (config.CARATTERI_PER_ESERCIZIO);
- opzione "tutto maiuscolo" (config.LEZIONI_MAIUSCOLO_DISPONIBILE):
  FUORI USO dall'11 agosto 2026, nessuna schermata viva la accende piu'
  (vedi la nota accanto al confronto, in `digita`).

Il tempo e' iniettabile (parametro `orologio`) per test deterministici; il
generatore casuale e' iniettabile (parametro `rng`).
"""
from __future__ import annotations

import random
import time
from typing import Callable

import config
from core.estrazione import pesi_con_quota, quota_della_lezione
from core.lezioni import Lezioni
from core.statistiche import Risultato, calcola_bpm

# Esiti di una battuta.
CORRETTO = "corretto"
ERRATO = "errato"


class MotoreCaratteri:
    def __init__(
        self,
        lezioni: Lezioni,
        numero_lezione: int,
        *,
        rng: random.Random | None = None,
        orologio: Callable[[], float] = time.monotonic,
        quota_nuovi: float | None = None,
        obiettivo: int = config.CARATTERI_PER_ESERCIZIO,
        maiuscolo: bool = False,
    ):
        self.numero_lezione = numero_lezione
        self._rng = rng or random.Random()
        self._orologio = orologio
        self._obiettivo = obiettivo
        self.maiuscolo = maiuscolo

        pool = lezioni.caratteri_fino_a(numero_lezione)
        if not pool:
            raise ValueError(f"Lezione {numero_lezione}: nessun carattere disponibile.")
        nuovi = lezioni.caratteri_nuovi(numero_lezione) & pool

        # Popolazione e pesi per l'estrazione: i nuovi, tutti insieme, escono
        # `quota_nuovi` delle volte (di norma la quota della lezione, la stessa dei
        # giochi). Ordinata per determinismo con seed fisso.
        self._popolazione: list[str] = sorted(pool)
        self._pesi: list[float] = pesi_con_quota(
            self._popolazione, nuovi,
            quota_della_lezione(numero_lezione) if quota_nuovi is None else quota_nuovi)

        self.corretti = 0
        self.errori = 0
        self.ultimo_errato: str | None = None  # carattere sbagliato piu' recente
        self._inizio: float | None = None
        self._fine: float | None = None
        self._fuori_tempo = 0  # battute giuste prima che partisse il cronometro
        self.corrente: str = self._estrai()

    # --- forma di visualizzazione -------------------------------------------
    def _forma(self, carattere: str) -> str:
        return carattere.upper() if self.maiuscolo else carattere

    @property
    def carattere_mostrato(self) -> str:
        """Il carattere da mostrare a schermo (maiuscolo se opzione attiva)."""
        return self._forma(self.corrente)

    # --- estrazione ----------------------------------------------------------
    def _estrai(self) -> str:
        return self._rng.choices(self._popolazione, weights=self._pesi, k=1)[0]

    def _estrai_diverso(self, precedente: str) -> str:
        """Estrae un carattere evitando `precedente`: mai due uguali di fila.

        Se il pool ha un solo carattere distinto, non c'e' scelta e lo ripete.
        """
        if len(self._popolazione) <= 1:  # gia' senza doppioni: viene da un set
            return self._estrai()
        estratto = self._estrai()
        for _ in range(20):
            if estratto != precedente:
                break
            estratto = self._estrai()
        return estratto

    # --- interazione ---------------------------------------------------------
    def digita(self, carattere: str) -> str:
        """Registra una battuta. Ritorna CORRETTO o ERRATO.

        Ignorata (ritorna l'ultimo esito neutro) se l'esercizio e' gia' finito.
        """
        if self.finito:
            return CORRETTO

        atteso = self._forma(self.corrente)
        # In modalita' maiuscolo il display e' maiuscolo ma il bambino preme il
        # tasto senza Shift (che produce la minuscola): l'accettazione e' quindi
        # case-insensitive. Non e' una deroga alla regola del confronto esatto,
        # e' il senso stesso di quella modalita' -- renderlo esatto la
        # renderebbe impossibile da superare.
        #
        # ATTENZIONE, a chi rivede questo codice: `maiuscolo=True` NON E'
        # RAGGIUNGIBILE dall'app viva. L'unico che lo accende e'
        # `archivio/scena_esercizio_scelta.py`, una scena di Fase 1 che nessuno
        # metteva piu' sullo stack e che dal 9 settembre 2026 sta in archivio
        # (vedi la nota su LEZIONI_MAIUSCOLO_DISPONIBILE in config.py). Segnalato come difetto due volte da revisori automatici il
        # 5 settembre 2026: e' codice dormiente, non un bug in esercizio. Se un
        # giorno l'opzione torna, il conflitto con il confronto esatto va deciso
        # con l'educatrice, non risolto qui.
        #
        # Nelle lezioni normali il confronto resta esatto (maiuscole e minuscole
        # sono bersagli distinti).
        corretto = carattere == atteso or (self.maiuscolo and carattere.upper() == atteso)
        if self._inizio is None:
            # Il cronometro parte con la prima battuta: se e' giusta, il suo tempo
            # non si misura, quindi non conta nelle battute al minuto. Prima
            # contava, e n battute finivano divise su n-1 intervalli: +11 % su 10
            # caratteri, +25 % su 5 (R25 del piano di ottobre 2026).
            self._inizio = self._orologio()
            self._fuori_tempo = 1 if corretto else 0
        if corretto:
            self.corretti += 1
            self.ultimo_errato = None
            if self.finito:
                self._fine = self._orologio()
            else:
                self.corrente = self._estrai_diverso(self.corrente)
            return CORRETTO

        self.errori += 1
        self.ultimo_errato = carattere
        return ERRATO

    # --- stato ---------------------------------------------------------------
    @property
    def finito(self) -> bool:
        return self.corretti >= self._obiettivo

    @property
    def durata_s(self) -> float:
        if self._inizio is None:
            return 0.0
        fine = self._fine if self._fine is not None else self._orologio()
        return fine - self._inizio

    def risultato(self) -> Risultato:
        durata = self.durata_s
        return Risultato(
            tipo="caratteri",
            lezione=self.numero_lezione,
            corretti=self.corretti,
            errori=self.errori,
            bpm=calcola_bpm(self.corretti - self._fuori_tempo, durata),
            durata_s=durata,
        )
