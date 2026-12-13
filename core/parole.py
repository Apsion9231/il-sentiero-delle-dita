"""Corpus delle parole del minigioco "Lo zaino di Silvia" (dati/parole.json).

Logica pura: qui dentro non entra pygame.

Le parole sono un DATO, non codice, come le lezioni: il file si valida al
caricamento e le invarianti stanno in tests/test_parole.py. Ogni parola compare
gia' in una frase delle lezioni 1-5, quindi per costruzione non chiede un tasto
che il bambino non abbia ancora visto.

Le parole si servono a FASCE DI LUNGHEZZA: il primo viaggio del gioco e' lento e
usa le corte, i successivi salgono di velocita' e di lunghezza insieme. E' l'unica
cosa che rende il terzo viaggio davvero piu' duro del primo, perche' vite e regole
restano le stesse.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import config


# Accenti e apostrofo ripiegati sul loro carattere semplice. Non e' vezzo: il
# nome del file deve restare leggibile nella cartella, e un apostrofo dentro un
# nome di file su Windows e' una grana che non vale la pena di correre.
_RIPIEGHI = str.maketrans({
    "à": "a", "è": "e", "é": "e", "ì": "i",
    "ò": "o", "ù": "u", "'": "_",
})


def slug_parola(parola: str) -> str:
    """Slug della clip che legge una parola del minigioco della guida.

    Qui lo slug e' la parola stessa e non un hash come per le frasi: sono parole
    corte, quindi il nome del file resta leggibile e un WAV mancante si riconosce
    a colpo d'occhio nella cartella.

    Dal 29 agosto 2026 il corpus non e' piu' tutto minuscolo e senza accenti: il
    gioco si adatta alla lezione, quindi dalla 6 arrivano le accentate e dalla 8
    le parole con la maiuscola iniziale. Lo slug le ripiega tutte, e le due
    ragioni sono la stessa: **Windows e' case-insensitive**, percio' "Alpi" e
    "alpi" sarebbero lo stesso file e una delle due clip resterebbe muta. Perche'
    il ripiegamento non possa nascondere una collisione, `carica_parole` rifiuta
    due parole che producono lo stesso slug: l'invariante e' garantita al
    caricamento, non dall'attenzione di chi aggiunge una parola.

    Una clip sola per parola, e dev'essere una: il canale voce ne accoda al massimo
    una in piu', quindi una parola letta a pezzi non sarebbe riproducibile.

    Sta in core/ e non in audio/suoni.py perche' la usa anche
    scripts/genera_manifesto_voci.py, che non deve importare pygame: generazione e
    runtime pescano dalla stessa funzione. Tenerne due copie e' gia' costato venti
    caratteri muti.
    """
    return f"par_{parola.lower().translate(_RIPIEGHI)}"


class Parole:
    """Il corpus, interrogabile per lunghezza massima."""

    def __init__(self, parole: list[str]):
        self.tutte = tuple(parole)

    def __len__(self) -> int:
        return len(self.tutte)

    def fino_a(
        self, lunghezza_max: int, ammessi: set[str] | None = None
    ) -> tuple[str, ...]:
        """Le parole lunghe al massimo `lunghezza_max` e scrivibili con `ammessi`.

        `ammessi` sono i caratteri gia' insegnati, cioe' `caratteri_fino_a` della
        lezione da cui il gioco e' partito. Il confronto e' sui caratteri VERI
        della parola, non abbassati: "Alpi" deve restare fuori finche' il MAIUSC
        non e' insegnato (lezione 8), e alla 7 il pool contiene "a" ma non "A".
        """
        parole = (p for p in self.tutte if len(p) <= lunghezza_max)
        if ammessi is None:
            return tuple(parole)
        return tuple(p for p in parole if set(p) <= ammessi)

    def sorteggia(
        self,
        quante: int,
        lunghezza_max: int,
        rng: random.Random | None = None,
        ammessi: set[str] | None = None,
    ) -> list[str]:
        """`quante` parole distinte della fascia, in ordine sparso.

        Distinte: dentro un viaggio la stessa parola non deve ricapitare, se no
        il bambino la riconosce a memoria invece di leggerla. Se la fascia non ne
        ha abbastanza si ricomincia da capo con un secondo giro mescolato, cosi'
        il gioco non si pianta mai per colpa del corpus. Alle lezioni 1-2 il caso
        SI PRESENTA per forza -- con "a d f l s" non esistono venti parole
        italiane -- e ripetere e' comunque meglio che chiedere una lettera che il
        bambino non ha ancora visto, che e' quello che il gioco faceva fino al
        29 agosto 2026.

        Quando la fascia e' vuota si allenta la LUNGHEZZA, mai `ammessi`: e' il
        filtro che tiene il gioco dentro la lezione, e allentarlo qui
        rimetterebbe in circolo di soppiatto proprio le parole fuori lezione.
        """
        casuale = rng or random
        disponibili = list(self.fino_a(lunghezza_max, ammessi))
        if not disponibili:
            disponibili = list(self.fino_a(config.SILVIA_LUNGHEZZA_MAX, ammessi))
        if not disponibili:
            # Nessuna parola della lezione, di nessuna lunghezza: col corpus vero
            # non succede (c'e' un test per ogni lezione). Fino al 30 ottobre 2026
            # (R18 del piano di ottobre) qui c'era un'ultima riserva che lasciava
            # cadere `ammessi`, cioe' proprio il filtro della lezione: meglio
            # nessuna parola che una con lettere mai insegnate. Il gioco regge la
            # lista vuota (`giochi/silvia.py::_genera`).
            #
            # Torna vuota anche su un corpus vuoto, e deve tornare SUBITO: il ciclo
            # qui sotto estenderebbe `scelte` con fette di una lista vuota, cioe'
            # con niente, e non uscirebbe mai -- un blocco totale dell'app davanti
            # a un bambino.
            return []
        scelte: list[str] = []
        while len(scelte) < quante:
            giro = list(disponibili)
            casuale.shuffle(giro)
            scelte.extend(giro[: quante - len(scelte)])
        return scelte


def carica_parole(percorso: Path = config.FILE_PAROLE) -> Parole:
    """Legge e valida dati/parole.json."""
    dati = json.loads(Path(percorso).read_text(encoding="utf-8"))
    if not isinstance(dati, dict) or "parole" not in dati:
        raise ValueError("JSON parole non valido: manca la lista 'parole'.")

    parole = dati["parole"]
    if not parole:
        raise ValueError("Il corpus delle parole e' vuoto.")

    viste: set[str] = set()
    slug_visti: dict[str, str] = {}
    for parola in parole:
        if not isinstance(parola, str) or not parola:
            raise ValueError(f"Parola non valida: {parola!r}.")
        # La maiuscola NON si rifiuta piu' (29 agosto 2026). A tenere fuori dal
        # gioco cio' che il bambino non sa ancora premere non e' piu' una regola
        # sul dato ma il filtro per lezione di `Parole.fino_a`: "Alpi" esiste nel
        # corpus e semplicemente non esce prima della lezione 8, che e' quella
        # che insegna il MAIUSC. La redline "testo esercizi sempre minuscolo"
        # riguarda il non RENDERE maiuscolo un testo minuscolo (l'opzione tolta
        # l'11 agosto 2026), non il vietare la maiuscola dove la lezione la
        # insegna: le frasi delle lezioni 8+ ne contengono gia'.
        if len(parola) > config.SILVIA_LUNGHEZZA_MAX:
            raise ValueError(
                f"La parola {parola!r} e' lunga {len(parola)} lettere, "
                f"il massimo e' {config.SILVIA_LUNGHEZZA_MAX}."
            )
        if parola in viste:
            raise ValueError(f"La parola {parola!r} compare due volte.")
        viste.add(parola)
        # Due parole con lo stesso slug sarebbero lo stesso WAV, e una delle due
        # resterebbe muta senza che niente cada: e' il motivo per cui il
        # controllo sta qui e non in un test. Casi tipici: "alpi"/"Alpi" (Windows
        # e' case-insensitive) e "papa"/"papa'" (accento ripiegato).
        slug = slug_parola(parola)
        if slug in slug_visti:
            raise ValueError(
                f"Le parole {slug_visti[slug]!r} e {parola!r} producono lo stesso "
                f"slug {slug!r}: avrebbero una clip vocale sola."
            )
        slug_visti[slug] = parola

    return Parole(list(parole))
