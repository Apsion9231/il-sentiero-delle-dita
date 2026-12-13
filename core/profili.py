"""Profili utente: modello dati, persistenza JSON atomica, recupero (FASE-2 §4).

Logica pura (nessun import pygame), testabile con pytest come gli altri motori.

Storage: un file JSON per profilo (`profilo_<slug>.json`) in una cartella dati
scrivibile (vedi core/percorsi_utente.py). Scrittura ATOMICA: si scrive su file
temporaneo e poi si rinomina (os.replace), cosi' una chiusura brutale dell'app a
meta' salvataggio non lascia mai un JSON troncato. Se un file e' corrotto, non si
crasha: lo si rinomina in `.bak` e si prosegue con gli altri profili.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import config
from core import percorsi_utente, punteggio
from core.statistiche import Risultato

# Versione 2 (Fase 3): il percorso e' passato da 62 lezioni accorpate a 15. I
# numeri di lezione salvati nella versione 1 indicano contenuti diversi -- la
# vecchia lezione 12 e la nuova non insegnano gli stessi tasti -- quindi il
# progresso non e' convertibile e va azzerato. Nome, avatar, data di creazione e
# storico delle sessioni restano: si perde il punteggio, non il bambino.
VERSIONE_SCHEMA = 2
_PREFISSO_FILE = "profilo_"


# --- Modello ------------------------------------------------------------------
# Chiave del primo minigioco dentro `StatoLezione.record_giochi`. E' anche la
# chiave sotto cui si rileggono i record salvati quando il gioco era uno solo.
GIOCO_STORICO = "marmotte"


@dataclass
class StatoLezione:
    """Progressi del bambino su una singola lezione."""

    punti: int = 0
    frasi_sbloccate: bool = False
    gioco_sbloccato: bool = False
    completata: bool = False
    # Miglior punteggio per OGNI minigioco: da quando i giochi sono piu' di uno,
    # un record solo per lezione li faceva sovrascrivere a vicenda.
    record_giochi: dict[str, int] = field(default_factory=dict)

    @property
    def record_gioco(self) -> int:
        """Record del primo gioco (marmotte), per i chiamanti di prima."""
        return self.record_giochi.get(GIOCO_STORICO, 0)

    def record(self, gioco: str) -> int:
        return self.record_giochi.get(gioco, 0)

    def a_dict(self) -> dict:
        return {
            "punti": self.punti,
            "frasi_sbloccate": self.frasi_sbloccate,
            "gioco_sbloccato": self.gioco_sbloccato,
            "completata": self.completata,
            "record_giochi": dict(self.record_giochi),
        }

    @classmethod
    def da_dict(cls, d: dict) -> "StatoLezione":
        # I profili gia' sul disco dell'educatrice hanno un solo `record_gioco`:
        # e' il record delle marmotte, e va conservato (azzerarlo non varrebbe
        # niente in cambio). Nessun bump di VERSIONE_SCHEMA: il dato si converte.
        record_giochi = {
            str(nome): int(punti)
            for nome, punti in (d.get("record_giochi") or {}).items()
        }
        vecchio = int(d.get("record_gioco", 0))
        if vecchio and GIOCO_STORICO not in record_giochi:
            record_giochi[GIOCO_STORICO] = vecchio
        return cls(
            punti=int(d.get("punti", 0)),
            frasi_sbloccate=bool(d.get("frasi_sbloccate", False)),
            gioco_sbloccato=bool(d.get("gioco_sbloccato", False)),
            completata=bool(d.get("completata", False)),
            record_giochi=record_giochi,
        )


@dataclass
class Sessione:
    """Una riga di storico esercizio (per statistiche ed export CSV)."""

    data: str
    lezione: int
    tipo: str            # "caratteri" | "frasi"
    corretti: int
    errori: int
    bpm: float | None = None

    def a_dict(self) -> dict:
        return {
            "data": self.data,
            "lezione": self.lezione,
            "tipo": self.tipo,
            "corretti": self.corretti,
            "errori": self.errori,
            "bpm": self.bpm,
        }

    @classmethod
    def da_dict(cls, d: dict) -> "Sessione":
        bpm = d.get("bpm")
        return cls(
            data=str(d.get("data", "")),
            lezione=int(d.get("lezione", 0)),
            tipo=str(d.get("tipo", "")),
            corretti=int(d.get("corretti", 0)),
            errori=int(d.get("errori", 0)),
            bpm=None if bpm is None else float(bpm),
        )


@dataclass
class Profilo:
    """Un bambino: identita', avatar e tutti i suoi progressi."""

    nome: str
    avatar: str
    creato: str = field(default_factory=lambda: date.today().isoformat())
    ultima_lezione: int = 1
    lezioni: dict[int, StatoLezione] = field(default_factory=dict)
    sessioni: list[Sessione] = field(default_factory=list)
    slug: str = ""  # nome file (senza prefisso/estensione); derivato, non nel JSON

    def stato_lezione(self, numero: int) -> StatoLezione:
        """Stato della lezione, creato vuoto la prima volta che serve."""
        if numero not in self.lezioni:
            self.lezioni[numero] = StatoLezione()
        return self.lezioni[numero]

    def record_massimo(self, gioco: str) -> int:
        """Miglior punteggio di sempre in un gioco, su TUTTE le lezioni.

        I record si tengono per lezione, e lo stesso gioco si puo' giocare a
        qualunque lezione (dal 27 agosto 2026 lo sceglie chi gioca, in
        `ui/scena_scelta_gioco.py`; prima era un ciclo a decidere quale toccasse
        a quale lezione). Il record "del gioco" e' quindi il massimo fra quelli.
        Zero se non e' mai stato giocato -- e chi lo mostra scrive un trattino.
        """
        return max((s.record(gioco) for s in self.lezioni.values()), default=0)

    def a_dict(self) -> dict:
        return {
            "versione_schema": VERSIONE_SCHEMA,
            "nome": self.nome,
            "avatar": self.avatar,
            "creato": self.creato,
            "ultima_lezione": self.ultima_lezione,
            "lezioni": {str(n): s.a_dict() for n, s in sorted(self.lezioni.items())},
            "sessioni": [s.a_dict() for s in self.sessioni],
        }

    @classmethod
    def da_dict(cls, d: dict, *, slug: str = "") -> "Profilo":
        versione = int(d.get("versione_schema", 1))
        obsoleto = versione < VERSIONE_SCHEMA
        lezioni_grezze = {} if obsoleto else (d.get("lezioni", {}) or {})
        lezioni = {
            int(n): StatoLezione.da_dict(s) for n, s in lezioni_grezze.items()
        }
        # Le sessioni restano anche da uno schema vecchio: sono un registro
        # storico di quanto il bambino ha lavorato, non uno stato di gioco. I
        # loro numeri di lezione si riferiscono al percorso di allora.
        sessioni = [Sessione.da_dict(s) for s in d.get("sessioni", []) or []]
        # Un avatar che il bambino non puo' piu' scegliere -- la guida e il
        # rifugista dal 24 ottobre 2026 -- diventa la marmotta GIA' QUI, e non
        # al momento di disegnarlo: cosi' tessera, voce e pagina della lezione
        # dicono tutte la stessa cosa senza che ognuna debba ricordarsene.
        avatar = str(d.get("avatar", ""))
        if avatar not in config.AVATAR_PROFILI:
            avatar = config.AVATAR_PROFILO_DEFAULT
        return cls(
            nome=str(d.get("nome", "")),
            avatar=avatar,
            creato=str(d.get("creato", date.today().isoformat())),
            ultima_lezione=1 if obsoleto else int(d.get("ultima_lezione", 1)),
            lezioni=lezioni,
            sessioni=sessioni,
            slug=slug,
        )


# --- Slug e nomi file ---------------------------------------------------------
def slugifica(nome: str) -> str:
    """Nome -> slug ASCII sicuro per un nome file (minuscolo, solo a-z0-9-)."""
    normalizzato = unicodedata.normalize("NFKD", nome)
    ascii_ = normalizzato.encode("ascii", "ignore").decode("ascii")
    ascii_ = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_).strip("-").lower()
    return ascii_ or "bambino"


def _nome_file(slug: str) -> str:
    return f"{_PREFISSO_FILE}{slug}.json"


def _slug_da_file(percorso: Path) -> str:
    return percorso.stem[len(_PREFISSO_FILE):]


def _slug_libero(cartella: Path, base: str) -> str:
    """Primo slug disponibile a partire da `base` (aggiunge -2, -3, ... se serve)."""
    slug = base
    contatore = 2
    while (cartella / _nome_file(slug)).exists():
        slug = f"{base}-{contatore}"
        contatore += 1
    return slug


# --- Persistenza --------------------------------------------------------------
def salva_profilo(profilo: Profilo, cartella: Path | None = None) -> Path | None:
    """Scrive il profilo su disco in modo ATOMICO (temp + os.replace).

    None se Windows ha rifiutato la scrittura: vedi `percorsi_utente.scrivi_atomico`.
    """
    cartella = Path(cartella) if cartella is not None else percorsi_utente.cartella_profili()
    cartella.mkdir(parents=True, exist_ok=True)
    if not profilo.slug:
        profilo.slug = _slug_libero(cartella, slugifica(profilo.nome))
    destinazione = cartella / _nome_file(profilo.slug)
    testo = json.dumps(profilo.a_dict(), ensure_ascii=False, indent=2)
    return percorsi_utente.scrivi_atomico(destinazione, testo)


def crea_profilo(nome: str, avatar: str, cartella: Path | None = None) -> Profilo:
    """Crea, salva e restituisce un nuovo profilo con slug univoco."""
    cartella = Path(cartella) if cartella is not None else percorsi_utente.cartella_profili()
    cartella.mkdir(parents=True, exist_ok=True)
    profilo = Profilo(nome=nome.strip() or "Bambino", avatar=avatar)
    profilo.slug = _slug_libero(cartella, slugifica(profilo.nome))
    salva_profilo(profilo, cartella)
    return profilo


def elimina_profilo(profilo_o_slug, cartella: Path | None = None) -> bool:
    """Elimina il file JSON di un profilo (per l'educatrice: pulizia archivio).

    Accetta un `Profilo` o direttamente lo slug. Ritorna True se il file esiste ed
    e' stato rimosso, False se non c'era. Non tocca eventuali backup `.bak`.
    """
    slug = profilo_o_slug.slug if isinstance(profilo_o_slug, Profilo) else str(profilo_o_slug)
    if not slug:
        return False
    cartella = Path(cartella) if cartella is not None else percorsi_utente.cartella_profili()
    percorso = cartella / _nome_file(slug)
    try:
        percorso.unlink()
        return True
    except OSError:
        # FileNotFoundError compresa: il file che non c'e' e' un OSError come
        # gli altri, e la risposta e' la stessa.
        return False


def carica_profili(
    cartella: Path | None = None, *, corrotti: list[Path] | None = None
) -> list[Profilo]:
    """Carica tutti i profili da `cartella`, ordinati per nome.

    Robusto: un file illeggibile o malformato non fa crashare l'app; viene
    rinominato in `<file>.bak` e la lista dei recuperati, se fornita in
    `corrotti`, viene popolata (per l'avviso visivo+sonoro in UI).
    """
    cartella = Path(cartella) if cartella is not None else percorsi_utente.cartella_profili()
    if not cartella.is_dir():
        return []
    profili: list[Profilo] = []
    for percorso in sorted(cartella.glob(f"{_PREFISSO_FILE}*.json")):
        try:
            with percorso.open(encoding="utf-8") as f:
                dati = json.load(f)
            if not isinstance(dati, dict) or "nome" not in dati:
                raise ValueError("schema profilo non valido")
            profilo = Profilo.da_dict(dati, slug=_slug_da_file(percorso))
            if int(dati.get("versione_schema", 1)) < VERSIONE_SCHEMA:
                # Si riscrive subito, cosi' la conversione avviene una volta sola
                # e non a ogni avvio.
                salva_profilo(profilo, cartella)
            profili.append(profilo)
        except (json.JSONDecodeError, ValueError, OSError, KeyError,
                TypeError, AttributeError):
            # TypeError e AttributeError non sono errori del PARSING ma delle
            # conversioni che vengono dopo: `int(None)` su un campo a null,
            # `.get` su una stringa dove il file dichiara una lista. Senza di
            # loro un solo file rovinato non finiva in .bak e si portava dietro
            # tutti gli altri profili, che e' l'opposto di cio' che questo
            # blocco esiste per fare.
            _metti_da_parte(percorso, corrotti)
    profili.sort(key=lambda p: p.nome.lower())
    return profili


def _metti_da_parte(percorso: Path, corrotti: list[Path] | None) -> None:
    """Rinomina un file corrotto in `.bak` (senza mai sovrascrivere un .bak esistente)."""
    backup = percorso.with_suffix(".json.bak")
    contatore = 2
    while backup.exists():
        backup = percorso.with_suffix(f".json.bak{contatore}")
        contatore += 1
    try:
        os.replace(percorso, backup)
        if corrotti is not None:
            corrotti.append(backup)
    except OSError:
        pass  # se non si riesce a spostarlo, lo si ignora comunque senza crashare


# --- Aggiornamento progressi (usa core/punteggio) -----------------------------
def registra_risultato(
    profilo: Profilo, risultato: Risultato, *, data: str | None = None
) -> dict[str, bool]:
    """Accredita i punti di un esercizio, aggiorna sblocchi e storico sessioni.

    Ritorna gli sblocchi APPENA avvenuti: {"sblocco_frasi": bool, "sblocco_gioco": bool},
    cosi' la scena puo' riprodurre la clip giusta solo al momento del passaggio.
    NON salva su disco: il salvataggio atomico e' responsabilita' del chiamante,
    a fine esercizio (mai a meta').
    """
    stato = profilo.stato_lezione(risultato.lezione)
    prima_frasi = stato.frasi_sbloccate
    prima_gioco = stato.gioco_sbloccato

    stato.punti = punteggio.accumula(
        stato.punti,
        punteggio.punti_da_risultato(risultato),
        punteggio.tetto_per_tipo(risultato.tipo),
    )
    stato.frasi_sbloccate = punteggio.frasi_sbloccate(stato.punti)
    stato.gioco_sbloccato = punteggio.gioco_sbloccato(stato.punti)
    stato.completata = punteggio.lezione_completata(stato.punti)
    profilo.ultima_lezione = risultato.lezione

    bpm = None if risultato.tipo == "caratteri" else round(risultato.bpm, 1)
    profilo.sessioni.append(
        Sessione(
            data=data or date.today().isoformat(),
            lezione=risultato.lezione,
            tipo=risultato.tipo,
            corretti=risultato.corretti,
            errori=risultato.errori,
            bpm=bpm,
        )
    )
    return {
        "sblocco_frasi": stato.frasi_sbloccate and not prima_frasi,
        "sblocco_gioco": stato.gioco_sbloccato and not prima_gioco,
    }


def registra_record_gioco(
    profilo: Profilo, lezione: int, punteggio_partita: int, gioco: str = GIOCO_STORICO
) -> bool:
    """Registra il punteggio di una partita come record della lezione.

    I minigiochi non accreditano punti alla barra del Percorso (ognuno ha il suo
    avanzamento interno): tengono solo il MIGLIOR punteggio del bambino su quella
    lezione, e ognuno il proprio. Aggiorna il record della lezione solo se il nuovo
    punteggio e' maggiore. NON tocca `stato.punti`, NON salva su disco (il
    salvataggio atomico e' del chiamante) e non aggiunge una sessione allo storico
    (i giochi non entrano nelle statistiche).

    Ritorna True -- "Nuovo record!" a fine partita -- solo se il punteggio batte il
    migliore del gioco su TUTTE le lezioni (`record_massimo`), lo stesso numero che
    mostra la pagina Record giochi. Fino al 30 ottobre 2026 bastava battere il
    record della lezione, e la prima partita a ogni lezione nuova batteva lo zero:
    77 all'orso alla lezione 2, poi 12 alla lezione 10 era "Nuovo record!"
    (segnalato da Riccardo su piu' giochi). La primissima partita a un gioco con
    almeno un punto resta un record: e' un incoraggiamento (Riccardo).
    """
    massimo = profilo.record_massimo(gioco)
    stato = profilo.stato_lezione(lezione)
    if punteggio_partita > stato.record(gioco):
        stato.record_giochi[gioco] = punteggio_partita
    return punteggio_partita > massimo
