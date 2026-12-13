"""Caricamento e interrogazione di dati/lezioni.json.

Logica pura (nessun import pygame). Responsabilita':
- caricare e validare le 15 lezioni;
- tokenizzare le frasi gestendo il simbolo ® (= pressione INVIO);
- derivare, DAL CAMPO `nuovi` DI OGNI LEZIONE, il pool di caratteri disponibili
  fino a una lezione, i caratteri nuovi di una lezione e la mappa
  carattere -> lezione che lo introduce.

Perche' il dato e' DICHIARATO e non piu' dedotto dalle frasi: fino alle 62
lezioni la prima apparizione di un carattere nelle frasi coincideva, per come era
costruito il corpus, con la lezione che lo introduceva. Con le 15 lezioni non
coincide piu', perche' molti simboli sono MAIUSC + un tasto gia' noto e
risulterebbero disponibili molto prima di quando si insegnano: '?' e' MAIUSC + '
(disponibile dalla 9, ma si insegna alla 10) e '£ $ % & /' sono MAIUSC + cifra
(disponibili dalla 11-12, ma si insegnano alla 14). Dedurli dalle frasi svuotava
la lezione 14. L'elenco dell'educatrice e' esplicito: si legge, non si indovina.

Il campo `nuovi` contiene caratteri da digitare piu' cinque voci speciali
(VOCI_SPECIALI) per i tasti che caratteri non sono. I due MAIUSC non aggiungono
un carattere: abilitano le MAIUSCOLE delle lettere della mano opposta, gia'
insegnate o che arriveranno dopo. Dal 24 ottobre 2026 tutte le lettere vengono
prima dei MAIUSC (w x j k y alla 7, E12), ma il caso di una lettera che nasce
gia' maiuscolabile resta gestito, e protetto da un test con dati finti.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import config
from core import dita

# Sentinella interna per il token "premi INVIO" restituita da tokenizza_frase.
# Usiamo "\n": non compare mai come carattere da digitare nelle frasi, quindi e'
# una rappresentazione non ambigua.
TOKEN_INVIO = "\n"

# Voci speciali ammesse nel campo `nuovi`: tasti che non producono un carattere
# da digitare. Tutto il resto e' un carattere.
NUOVO_SPAZIO = "spazio"
NUOVO_INVIO = "invio"
NUOVO_MAIUSC_DX = "maiusc_dx"
NUOVO_MAIUSC_SX = "maiusc_sx"
NUOVO_ALTGR = "altgr"
VOCI_SPECIALI = frozenset(
    {NUOVO_SPAZIO, NUOVO_INVIO, NUOVO_MAIUSC_DX, NUOVO_MAIUSC_SX, NUOVO_ALTGR}
)

# Quante voci puo' avere al massimo `nuovi`: e' il numero di pulsanti che la
# schermata Istruzioni affianca (ui/scena_tutorial.py::_zone_bottoni), oltre il
# quale i pulsanti si stringono fino a diventare illeggibili. Il tetto vale 6 da
# quando i pulsanti erano sette (TUTTI + sei tasti): tolto TUTTI c'e' un po' piu'
# di spazio, ma il tetto NON si alza -- e' un'invariante di dati/lezioni.json
# (tests/test_lezioni.py), non una misura di layout.
MAX_TASTI_NUOVI = 6


@dataclass(frozen=True)
class Lezione:
    numero: int
    tasti_introdotti: str  # stringa breve, solo per visualizzazione
    frasi: tuple[str, ...]
    nuovi: tuple[str, ...] = field(default=())


def tokenizza_frase(frase: str) -> list[str]:
    """Trasforma una frase in lista di token da digitare.

    Ogni token e' un singolo carattere da digitare, tranne il simbolo ®
    (config.SIMBOLO_INVIO) che diventa TOKEN_INVIO ("premi Invio").
    """
    token: list[str] = []
    for carattere in frase:
        if carattere == config.SIMBOLO_INVIO:
            token.append(TOKEN_INVIO)
        else:
            token.append(carattere)
    return token


# --- traduzione di una voce di `nuovi` in qualcosa da mostrare ----------------
# I token speciali coincidono con i codici tasto di dati/tastiera_iso.json,
# tranne INVIO. Le tre funzioni qui sotto sono l'unico punto in cui il Tutorial e
# il Percorso traducono una voce: una scena non deve sapere se sta guardando un
# carattere o un tasto.
# L'INVIO non sta qui: e' l'unico codice che cambia con la geometria di tastiera
# (a L o rettangolare), quindi va chiesto a `dita.tasto_invio()` al momento e non
# congelato in un dizionario letto all'import. Gli altri quattro sono identici su
# tutte e tre le geometrie.
_TASTO_DEL_TOKEN = {
    NUOVO_SPAZIO: dita.TASTO_SPAZIO,
    NUOVO_MAIUSC_DX: dita.TASTO_MAIUSC_DX,
    NUOVO_MAIUSC_SX: dita.TASTO_MAIUSC_SX,
    NUOVO_ALTGR: dita.TASTO_ALTGR,
}
_ETICHETTA_DEL_TOKEN = {
    NUOVO_SPAZIO: "SPAZIO",
    NUOVO_INVIO: "INVIO",
    NUOVO_MAIUSC_DX: "MAIUSC",
    NUOVO_MAIUSC_SX: "MAIUSC",
    NUOVO_ALTGR: "ALT GR",
    # Lo spazio arriva anche come carattere " " (clic sulla barra nel Tutorial):
    # senza questa voce l'etichetta del pulsante sarebbe una stringa vuota.
    " ": "SPAZIO",
}
# Clip vocali dei tasti che una lettera non sono (slug in assets/audio/voce/).
_VOCE_DEL_TOKEN = {
    NUOVO_SPAZIO: "spazio",
    NUOVO_INVIO: "tasto_invio",
    # Due clip diverse per due tasti diversi: la lezione 8 insegna il MAIUSC
    # destro e la 9 il sinistro, e con un solo "maiuscolo" le due lezioni
    # annunciavano la stessa cosa (segnalato dall'educatrice). Da qui il nome
    # arriva sia alle clip "Lezione N. Tasti nuovi: ..." sia al Tutorial.
    NUOVO_MAIUSC_DX: "maiuscolo_destro",
    NUOVO_MAIUSC_SX: "maiuscolo_sinistro",
    NUOVO_ALTGR: "tasto_altgr",
    " ": "spazio",
}


def tasto_di(voce: str) -> str | None:
    """Codice del tasto da accendere per una voce di `nuovi`."""
    if voce == NUOVO_INVIO:
        return dita.tasto_invio()
    if voce in _TASTO_DEL_TOKEN:
        return _TASTO_DEL_TOKEN[voce]
    codice, _ = dita.tasto_e_modificatore(voce)
    return codice


def etichetta_di(voce: str) -> str:
    """Testo del pulsante per una voce di `nuovi`."""
    return _ETICHETTA_DEL_TOKEN.get(voce, voce.upper())


def voce_di(voce: str) -> str | None:
    """Slug della clip vocale che nomina una voce di `nuovi`, o None se ignoto."""
    return _VOCE_DEL_TOKEN.get(voce)


def dita_di(voce: str) -> dict[str, str]:
    """Dita coinvolte da una voce di `nuovi`: id dito -> tasto da raggiungere.

    Il codice del tasto lo chiede a `tasto_di` e NON a `_TASTO_DEL_TOKEN`:
    l'INVIO in quella mappa non c'e' (il suo codice dipende dalla disposizione,
    `dita.tasto_invio()`), quindi indicizzarla direttamente alzava un KeyError su
    'invio' -- cioe' la schermata Istruzioni della lezione 6 cadeva appena si
    chiedeva quel tasto. Trovato il 10 settembre 2026.
    """
    if voce in VOCI_SPECIALI:
        codice = tasto_di(voce)
        return dita.dita_per_tasto(codice) if codice else {}
    return dita.dita_per(voce)


def _maiusc_richiesto(carattere: str) -> str | None:
    """Quale dei due MAIUSC serve per la maiuscola di `carattere`.

    Sempre quello della mano opposta alla lettera (core/dita.py): il mignolo
    destro tiene MAIUSC per le lettere di sinistra, e viceversa.
    """
    id_dito = dita.dito_di(carattere)
    if id_dito is None:
        return None
    return NUOVO_MAIUSC_DX if dita.dito_maiusc(id_dito) == "mignolo_dx" else NUOVO_MAIUSC_SX


class Lezioni:
    """Raccolta delle lezioni con le derivazioni sui caratteri."""

    def __init__(self, lezioni: list[Lezione]):
        if not lezioni:
            raise ValueError("Nessuna lezione caricata.")
        self._lezioni: dict[int, Lezione] = {lez.numero: lez for lez in lezioni}
        self.numeri: list[int] = sorted(self._lezioni)
        # Mappa carattere -> numero della lezione che lo introduce. Esclude il
        # simbolo INVIO (non e' un carattere). Include lo spazio, che e' un tasto
        # della lezione 1 anche se poi l'esercizio Tasti non lo propone mai.
        self._prima_apparizione: dict[str, int] = {}
        disponibili: set[str] = set()
        maiusc_attivi: set[str] = set()
        for numero in self.numeri:
            nuovi_caratteri: set[str] = set()
            for voce in self._lezioni[numero].nuovi:
                if voce in (NUOVO_MAIUSC_DX, NUOVO_MAIUSC_SX):
                    maiusc_attivi.add(voce)
                elif voce == NUOVO_SPAZIO:
                    nuovi_caratteri.add(" ")
                elif voce in (NUOVO_INVIO, NUOVO_ALTGR):
                    continue  # tasti, non caratteri da digitare
                else:
                    nuovi_caratteri.add(voce)
            # Maiuscole: solo delle lettere a-z e delle accentate elencate a mano.
            # NON si generalizza al carattere MAIUSC di ogni tasto, che darebbe
            # anche ° § ^ ç ! " £ $ % (maiuscole di à ù ì ò e delle cifre) molto
            # prima delle lezioni che li insegnano.
            for carattere in sorted(disponibili | nuovi_caratteri):
                if "a" <= carattere <= "z" and _maiusc_richiesto(carattere) in maiusc_attivi:
                    nuovi_caratteri.add(carattere.upper())
            for carattere in nuovi_caratteri:
                self._prima_apparizione.setdefault(carattere, numero)
            disponibili |= nuovi_caratteri

    # --- accesso -------------------------------------------------------------
    def __len__(self) -> int:
        return len(self._lezioni)

    def lezione(self, numero: int) -> Lezione:
        if numero not in self._lezioni:
            raise KeyError(f"Lezione {numero} inesistente.")
        return self._lezioni[numero]

    def tutte(self) -> list[Lezione]:
        return [self._lezioni[n] for n in self.numeri]

    # --- derivazioni sui caratteri ------------------------------------------
    @property
    def mappa_carattere_lezione(self) -> dict[str, int]:
        """Per ogni carattere, il numero della lezione che lo introduce."""
        return dict(self._prima_apparizione)

    def lezione_di(self, carattere: str) -> int | None:
        """Lezione che introduce `carattere`, o None se non compare in nessuna."""
        return self._prima_apparizione.get(carattere)

    def caratteri_fino_a(self, numero: int, *, escludi_spazi: bool = True) -> set[str]:
        """Caratteri gia' introdotti nelle lezioni 1..numero (incluse)."""
        pool = {c for c, n in self._prima_apparizione.items() if n <= numero}
        if escludi_spazi:
            pool = {c for c in pool if not c.isspace()}
        return pool

    def caratteri_nuovi(self, numero: int, *, escludi_spazi: bool = True) -> set[str]:
        """Caratteri che la lezione `numero` introduce (maiuscole comprese)."""
        nuovi = {c for c, n in self._prima_apparizione.items() if n == numero}
        if escludi_spazi:
            nuovi = {c for c in nuovi if not c.isspace()}
        return nuovi

    def tasti_da_mostrare(self, numero: int) -> list[str]:
        """I TASTI nuovi della lezione, per il Tutorial e il Percorso.

        Non e' `caratteri_nuovi`: sono cose diverse. Alla lezione 8 i caratteri
        nuovi sono quindici (tutte le maiuscole che il MAIUSC destro sblocca),
        ma i tasti da mostrare sono tre: MAIUSC, punto e virgola. E' l'elenco
        dell'educatrice, al massimo MAX_TASTI_NUOVI voci.
        """
        return list(self.lezione(numero).nuovi)


def carica_lezioni(percorso: str | Path = config.FILE_LEZIONI) -> Lezioni:
    """Carica e valida le lezioni da un file JSON."""
    percorso = Path(percorso)
    with percorso.open(encoding="utf-8") as f:
        dati = json.load(f)

    if "lezioni" not in dati or not isinstance(dati["lezioni"], list):
        raise ValueError("JSON lezioni non valido: manca la lista 'lezioni'.")

    lezioni: list[Lezione] = []
    for voce in dati["lezioni"]:
        numero = voce["numero"]
        frasi = voce.get("frasi", [])
        nuovi = voce.get("nuovi", [])
        if not isinstance(numero, int):
            raise ValueError(f"Numero lezione non intero: {numero!r}.")
        if not frasi:
            raise ValueError(f"Lezione {numero} senza frasi.")
        if not nuovi:
            raise ValueError(f"Lezione {numero} senza tasti nuovi.")
        if len(nuovi) > MAX_TASTI_NUOVI:
            raise ValueError(
                f"Lezione {numero}: {len(nuovi)} tasti nuovi, il massimo e' {MAX_TASTI_NUOVI}."
            )
        lezioni.append(
            Lezione(
                numero=numero,
                tasti_introdotti=voce.get("tasti_introdotti", ""),
                frasi=tuple(frasi),
                nuovi=tuple(nuovi),
            )
        )
    raccolta = Lezioni(lezioni)

    # Una frase non puo' chiedere un tasto che il bambino non ha ancora visto.
    # E' l'invariante che tiene insieme le due meta' del file: senza, un ritocco
    # alle frasi passerebbe inosservato fino a schermo.
    for lezione in raccolta.tutte():
        disponibili = raccolta.caratteri_fino_a(lezione.numero, escludi_spazi=False)
        for frase in lezione.frasi:
            mancanti = {
                c for c in frase
                if c != config.SIMBOLO_INVIO and c not in disponibili
            }
            if mancanti:
                elenco = " ".join(sorted(mancanti))
                raise ValueError(
                    f"Lezione {lezione.numero}: la frase {frase!r} usa "
                    f"caratteri non ancora introdotti ({elenco})."
                )
    return raccolta
