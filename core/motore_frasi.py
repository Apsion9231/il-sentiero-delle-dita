"""Motore dell'esercizio sulle frasi (FASE-1 §4.2).

Logica pura (nessun import pygame). Comportamento replicato dall'originale:
- le frasi della lezione vengono proposte in ordine;
- si digita carattere per carattere; i token gia' corretti restano acquisiti
  (la scena li colora col colore "fatto");
- errore -> segnale, il cursore NON avanza (si ripete lo stesso token);
- il token ® richiede la pressione di INVIO;
- a fine frase: media battute/minuto e totale errori;
- navigazione avanti/indietro tra le frasi della lezione.

Il tempo e' iniettabile (parametro `orologio`) per test deterministici.
"""
from __future__ import annotations

import random
import time
from typing import Callable

from core.lezioni import TOKEN_INVIO, Lezioni, tokenizza_frase
from core.statistiche import Risultato, calcola_bpm

CORRETTO = "corretto"
ERRATO = "errato"


class MotoreFrasi:
    def __init__(
        self,
        lezioni: Lezioni,
        numero_lezione: int,
        *,
        orologio: Callable[[], float] = time.monotonic,
        rng: random.Random | None = None,
        mescola: bool = False,
        evita: str | None = None,
    ):
        """`mescola`: propone le frasi in ordine casuale (per non ripetere la
        sequenza a ogni rientro). `evita`: se possibile la prima frase è diversa
        da questa (l'ultima mostrata la volta precedente)."""
        self.numero_lezione = numero_lezione
        self._orologio = orologio
        frasi = list(lezioni.lezione(numero_lezione).frasi)
        if mescola:
            (rng or random.Random()).shuffle(frasi)
            if evita is not None and len(frasi) > 1 and frasi[0] == evita:
                for i in range(1, len(frasi)):
                    if frasi[i] != evita:
                        frasi[0], frasi[i] = frasi[i], frasi[0]
                        break
        self._frasi: tuple[str, ...] = tuple(frasi)
        self._indice_frase = 0
        self._carica_frase()

    # --- gestione della frase corrente --------------------------------------
    def _carica_frase(self) -> None:
        self._token = tokenizza_frase(self._frasi[self._indice_frase])
        self.posizione = 0
        self.corretti = 0
        self.errori = 0
        self.ultimo_errato: str | None = None
        self._inizio: float | None = None
        self._fuori_tempo = 0  # battute giuste prima che partisse il cronometro
        self._fine: float | None = None

    @property
    def frase_testo(self) -> str:
        """Il testo grezzo della frase corrente (® incluso)."""
        return self._frasi[self._indice_frase]

    @property
    def token(self) -> list[str]:
        """I token della frase corrente (carattere singolo o TOKEN_INVIO)."""
        return list(self._token)

    @property
    def indice_frase(self) -> int:
        return self._indice_frase

    @property
    def numero_frasi(self) -> int:
        return len(self._frasi)

    @property
    def token_corrente(self) -> str | None:
        """Token atteso ora, o None se la frase e' completata."""
        if self.posizione >= len(self._token):
            return None
        return self._token[self.posizione]

    @property
    def attende_invio(self) -> bool:
        return self.token_corrente == TOKEN_INVIO

    # --- interazione ---------------------------------------------------------
    def premi_carattere(self, carattere: str) -> str:
        """Digita un carattere stampabile (da pygame.TEXTINPUT nella scena)."""
        return self._verifica(carattere)

    def premi_invio(self) -> str:
        """Preme il tasto Invio (da KEYDOWN nella scena)."""
        return self._verifica(TOKEN_INVIO)

    def _verifica(self, ricevuto: str) -> str:
        if self.frase_completata:
            return CORRETTO
        atteso = self._token[self.posizione]
        if self._inizio is None:
            # Il cronometro parte con la prima battuta: se e' giusta, il suo tempo
            # non si misura, quindi non conta nelle battute al minuto. Prima
            # contava, e n battute finivano divise su n-1 intervalli: +11 % su 10
            # caratteri, +25 % su 5 (R25 del piano di ottobre 2026).
            self._inizio = self._orologio()
            self._fuori_tempo = 1 if ricevuto == atteso else 0

        if ricevuto == atteso:
            self.corretti += 1
            self.ultimo_errato = None
            self.posizione += 1
            if self.frase_completata:
                self._fine = self._orologio()
            return CORRETTO

        self.errori += 1
        # Per un token INVIO l'errore e' "non hai premuto Invio": nessun
        # carattere sbagliato specifico da mostrare.
        self.ultimo_errato = None if ricevuto == TOKEN_INVIO else ricevuto
        return ERRATO

    # --- stato ---------------------------------------------------------------
    @property
    def frase_completata(self) -> bool:
        return self.posizione >= len(self._token)

    @property
    def durata_s(self) -> float:
        if self._inizio is None:
            return 0.0
        fine = self._fine if self._fine is not None else self._orologio()
        return fine - self._inizio

    def risultato_frase(self) -> Risultato:
        durata = self.durata_s
        return Risultato(
            tipo="frasi",
            lezione=self.numero_lezione,
            corretti=self.corretti,
            errori=self.errori,
            bpm=calcola_bpm(self.corretti - self._fuori_tempo, durata),
            durata_s=durata,
        )

    # --- navigazione ---------------------------------------------------------
    def prossima_frase(self) -> bool:
        """Passa alla frase successiva. Ritorna False se era gia' l'ultima."""
        if self._indice_frase >= len(self._frasi) - 1:
            return False
        self._indice_frase += 1
        self._carica_frase()
        return True

    def frase_precedente(self) -> bool:
        """Torna alla frase precedente. Ritorna False se era gia' la prima."""
        if self._indice_frase <= 0:
            return False
        self._indice_frase -= 1
        self._carica_frase()
        return True
