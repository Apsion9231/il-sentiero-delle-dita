"""Sentinella delle chiavi di cache: se ne accorge da sola quando ne manca un pezzo.

La chiave di cache incompleta e' il difetto piu' ricorrente del progetto (CLAUDE.md,
"Trappole"): tre volte su `grafica.foglio`, una su `widget_tastiera.disposizione`.
Non fa cadere niente: due chiamate diverse finiscono sulla stessa chiave e la
seconda riceve, in silenzio, i pezzi della prima. Finora lo si scopriva guardando
lo schermo; i test che c'erano proteggevano ognuno il SUO caso.

Qui il controllo e' uno solo e guarda tutta la famiglia. Avvolge la funzione con
la cache e, per ogni chiamata, si annota la FIRMA: cio' che decide davvero il
risultato, ricavato dagli argomenti e non dalla chiave. Quando la funzione
restituisce una voce che era gia' in cache, la firma di oggi deve essere uguale a
quella con cui la voce era nata; se non lo e', la chiave non distingueva due
chiamate diverse, e il test cade dicendo quale argomento manca.

Due scelte che contano:

- **la chiave non si ricopia qui.** La voce restituita si riconosce per IDENTITA'
  (`is`) fra i valori della cache vera. Ricopiare la formula della chiave nel test
  vorrebbe dire collaudare la copia: tolto un pezzo dalla chiave vera, la copia lo
  avrebbe ancora, e la sentinella tacerebbe (la trappola "un test che rifa' la
  formula collauda se stesso");
- **la firma dice cosa conta per il risultato, non cosa c'e' nella chiave.** Per
  `foglio` contano i colori che finiscono nel disegno, i rettangoli dei ritagli e
  le rifiniture dei pezzi che esistono; non conta `chiave_palette`, che e' solo
  un'etichetta.

La attiva per tutta la suite `tests/conftest.py`; `tests/test_sentinella_cache.py`
la collauda.
"""
from __future__ import annotations

import functools
import inspect


class ChiaveDiCacheIncompleta(AssertionError):
    """Due chiamate diverse hanno ricevuto la stessa voce di cache."""


def sorveglia(funzione, cache: dict, firma, *, nome: str | None = None):
    """Avvolge `funzione`, che tiene i suoi risultati nel dizionario `cache`.

    `firma(*args, **kwargs)` restituisce un dizionario {argomento: valore
    normalizzato} con tutto cio' che decide il risultato.
    """
    nome = nome or funzione.__qualname__
    firme: dict = {}  # chiave della cache vera -> firma con cui la voce e' nata

    @functools.wraps(funzione)
    def sorvegliata(*args, **kwargs):
        prima = set(cache)
        risultato = funzione(*args, **kwargs)
        chiave = next((k for k, v in cache.items() if v is risultato), None)
        if chiave is None:
            return risultato  # la funzione non ha usato la cache: niente da dire
        adesso = firma(*args, **kwargs)
        if chiave not in prima or chiave not in firme:
            firme[chiave] = adesso
            return risultato
        nata = firme[chiave]
        diversi = sorted(k for k in nata.keys() | adesso.keys() if nata.get(k) != adesso.get(k))
        if diversi:
            raise ChiaveDiCacheIncompleta(
                f"{nome}: chiave di cache incompleta. Due chiamate diverse hanno "
                f"ricevuto la stessa voce {chiave!r}; differiscono in: "
                + "; ".join(f"{k}: {nata.get(k)!r} -> {adesso.get(k)!r}" for k in diversi)
            )
        return risultato

    sorvegliata.sentinella_firme = firme
    return sorvegliata


def firma_foglio(*args, **kwargs) -> dict:
    """Cio' che decide i pezzi restituiti da `ui.grafica.foglio`."""
    from ui import grafica

    # `signature` segue da sola `__wrapped__`: e' la firma di `foglio` vero.
    legati = inspect.signature(grafica.foglio).bind(*args, **kwargs)
    legati.apply_defaults()
    a = legati.arguments
    pezzi = set(a["ritagli"])
    con_fori = tuple(sorted(pezzi & set(a["con_fori"])))
    return {
        "nome_file": a["nome_file"],
        # Il colore che finisce davvero nel disegno, codice per codice.
        "colori": tuple(sorted((codice, grafica.esadecimale(a["palette"][ruolo]))
                               for codice, ruolo in a["ruoli"].items())),
        "ritagli": tuple(sorted((n, tuple(r)) for n, r in a["ritagli"].items())),
        "dimensione": tuple(a["dimensione"]),
        "ripulisci": tuple(sorted(pezzi & set(a["ripulisci"]))),
        "con_fori": con_fori,
        # Il colore dei fori conta solo se c'e' un pezzo da richiudere.
        "colore_fori": grafica.esadecimale(a["colore_fori"]) if con_fori else None,
    }


def firma_corpi_serigrafie(glifi, dimensione, corpo, corpi_relativi) -> dict:
    """Cio' che decide i corpi di `ui.widget_tastiera.corpi_serigrafie`: le
    incisioni, la misura del tasto, il corpo di partenza, i corpi relativi dei
    ruoli e il FILE del carattere corrente (l'inchiostro che si misura)."""
    from ui import tema

    return {
        "glifi": tuple(glifi),
        "dimensione": tuple(dimensione),
        "corpo": corpo,
        "corpi_relativi": tuple(sorted(corpi_relativi.items())),
        "font": str(tema._dati_font(tema.FONT_CORRENTE)["file"]),
    }
