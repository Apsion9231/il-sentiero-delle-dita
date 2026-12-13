"""Geometria e serigrafie delle tastiere italiane (dati/tastiera_*.json).

Logica pura (nessun import pygame): qui vive la tastiera come DATO -- una
sessantina di tasti con posizione in unita'-tasto, i tre livelli di serigrafia
(base / MAIUSC / Alt Gr) e il dito assegnato. La conversione in pixel la fa
ui/widget_tastiera.py, il disegno delle mani ui/mani.py: tutti e due leggono
da qui.

Dal 25 agosto 2026 le geometrie sono TRE e le sceglie l'educatrice
(Impostazioni -> Tastiera), perche' la sua non era quella che disegnavamo. Si
distinguono in due punti soli: se l'Invio e' a L o rettangolare, e se il tasto
`<>` sta accanto alla Z o in basso vicino ad ALT GR. Le lettere invece stanno
alle IDENTICHE coordinate su tutte e tre -- sull'ISO il Maiusc corto piu' il
`<>` misurano quanto il Maiusc lungo dell'ANSI -- ed e' la ragione per cui
ui/mani.py non ha avuto bisogno di una riga.

Nessun carattere cambia fra le tre, quindi `dati/lezioni.json`, le frasi e le
clip vocali non ne sanno niente. Il file lo genera scripts/genera_tastiere.py.

Funziona come la palette e come il font: uno stato globale (TASTIERA_CORRENTE)
che le scene NON leggono mai da se', perche' tutto passa da `carica()`.

Sostituisce il layout costruito a mano che stava dentro il widget. Le differenze
che contano per il bambino:

- **stagger ISO reale** (1.5u / 1.75u / 2.25u): il layout precedente allineava
  tutte le righe a sinistra, quindi la Z cadeva 1.87 lati-tasto a destra della A
  invece di 0.5. Chi impara la mappa spaziale della tastiera da questo pannello
  la imparava distorta;
- **tasti fisici che mancavano**: `\\|`, `<>` e **Alt Gr**, tutti richiesti dalle
  lezioni 53-62;
- **serigrafie complete**: ogni tasto porta anche cio' che ci sta sopra con
  MAIUSC e con Alt Gr, come una tastiera vera.

Il file dei dati e' la fonte unica anche per la DITEGGIATURA: `dati/dita.json`
(mappa carattere -> dito della Fase 2) non viene piu' letto da nessuno.
"""
from __future__ import annotations

import functools
import json
from dataclasses import dataclass
from pathlib import Path

import config

# Modificatori possibili di un carattere.
MOD_MAIUSC = "maiusc"
MOD_ALTGR = "altgr"

# Codici dei tasti che servono per nome al resto del programma.
CODICE_MAIUSC_SX = "maiusc_sx"
CODICE_MAIUSC_DX = "maiusc_dx"
CODICE_ALTGR = "altgr"
CODICE_SPAZIO = "spazio"

# L'INVIO non ha un codice fisso, perche' non ha nemmeno una forma fissa: sulla
# ISO e' a L e nei dati sta come DUE tasti, uno per riga; sulle altre due e' un
# rettangolo su una fila sola. Ogni file dichiara quindi il proprio blocco
# "invio", con il tasto che fa da BERSAGLIO (dove il mignolo arriva) e le altre
# meta' da accendere INSIEME -- senza, sulla ISO si illuminerebbe mezzo tasto.
# Si leggono da `Tastiera.codice_invio` / `codici_invio`, mai per costante.
_INVIO_PREDEFINITO = {"bersaglio": "invio_alto", "insieme": ["invio_basso"]}


@dataclass(frozen=True)
class Tasto:
    """Un tasto fisico. `x` e `larghezza` sono in unita'-tasto, non in pixel.

    `base`, `maiusc` e `altgr` sono SEMANTICI -- servono a sapere che MAIUSC + 'a'
    fa 'A' e quale dito preme cosa -- e non sono istruzioni di disegno. Cosa
    stampare sul tasto lo dicono `stile` e `glifi`, che arrivano gia' pronti dal
    file dei dati: sui tasti lettera, per esempio, il glifo e' UNO SOLO (la
    maiuscola), come su una tastiera vera, anche se `base` contiene la minuscola.
    """

    codice: str
    riga: int
    x: float
    larghezza: float
    base: str | None
    maiusc: str | None
    altgr: str | None
    dito: str | None
    etichetta: str | None
    bersagliabile: bool
    stile: str
    glifi: tuple[tuple[str, str], ...]   # (ruolo, testo), nell'ordine del file


@dataclass(frozen=True)
class Tastiera:
    tasti: tuple[Tasto, ...]
    larghezza_u: float
    altezza_u: float
    frazione_lato: float          # lato disegnato del tasto, in frazioni del passo
    corpi_relativi: dict[str, float]   # ruolo di serigrafia -> corpo relativo
    per_codice: dict[str, Tasto]
    # carattere -> (codice del tasto, modificatore o None)
    per_carattere: dict[str, tuple[str, str | None]]
    # Il tasto INVIO che fa da bersaglio, e TUTTI i pezzi da accendere insieme
    # (due sulla ISO, che ce l'ha a L; uno sulle altre).
    codice_invio: str
    codici_invio: tuple[str, ...]

    def tasto(self, codice: str) -> Tasto | None:
        return self.per_codice.get(codice)

    def cerca(self, carattere: str) -> tuple[str | None, str | None]:
        """Tasto e modificatore che producono `carattere`. (None, None) se ignoto."""
        if not carattere:
            return None, None
        return self.per_carattere.get(carattere, (None, None))

    def carattere_base(self, codice: str) -> str | None:
        """Il carattere serigrafato in basso a sinistra, cioe' il tasto "nudo"."""
        tasto = self.per_codice.get(codice)
        return tasto.base if tasto else None

    def codici_di(self, caratteri) -> set[str]:
        """Codici dei tasti che producono i caratteri dati (modificatori esclusi)."""
        codici = set()
        for carattere in caratteri:
            codice, _ = self.cerca(carattere)
            if codice is not None:
                codici.add(codice)
        return codici


# --- Geometria corrente (la sceglie l'educatrice in Impostazioni -> Tastiera) --
TASTIERA_CORRENTE = config.TASTIERE_IDS[0]


def applica_tastiera(nome: str) -> None:
    """Imposta la geometria globale dall'id `nome` (default: la prima, l'ISO).

    Le tre cache che dipendono dalla geometria si comportano in due modi diversi,
    ed e' bene saperlo: `carica` e `combinazioni_altgr` sono `lru_cache` chiavate
    sul PERCORSO, quindi cambiano file da sole e non c'e' niente da svuotare; i
    glifi e la disposizione di ui/widget_tastiera.py invece si portano la
    geometria nella chiave, che e' meglio perche' non c'e' niente da ricordarsi.
    E' la stessa trappola gia' sanata due volte su `grafica.foglio` (i nomi dei
    ritagli, poi `con_fori`): un pezzo disegnato con la chiave di un altro.
    """
    global TASTIERA_CORRENTE

    if nome not in config.TASTIERE_DISPONIBILI:
        nome = config.TASTIERE_IDS[0]
    TASTIERA_CORRENTE = nome


def file_corrente() -> Path:
    """Percorso del JSON della geometria in uso."""
    return config.TASTIERE_DISPONIBILI[TASTIERA_CORRENTE]["file"]


@functools.lru_cache(maxsize=None)
def _carica_file(percorso: str) -> Tastiera:
    return _leggi(Path(percorso))


def carica(percorso: str | Path | None = None) -> Tastiera:
    """La tastiera in uso, o quella di un percorso preciso.

    Senza argomenti segue `TASTIERA_CORRENTE`, che e' come la chiamano tutte le
    scene: cambiare geometria ridisegna l'app intera senza toccarne nessuna.
    """
    if percorso is None:
        percorso = file_corrente()
    return _carica_file(str(percorso))


def _leggi(percorso: Path) -> Tastiera:
    """Carica la tastiera dal JSON. In cache: il file non cambia a runtime."""
    with Path(percorso).open(encoding="utf-8") as f:
        dati = json.load(f)
    voci = dati.get("tasti")
    if not isinstance(voci, list) or not voci:
        raise ValueError(f"{percorso.name} non valido: manca la lista 'tasti'.")

    tasti = tuple(
        Tasto(
            codice=str(v["codice"]),
            riga=int(v["riga"]),
            x=float(v["x"]),
            larghezza=float(v["larghezza"]),
            base=v.get("base"),
            maiusc=v.get("maiusc"),
            altgr=v.get("altgr"),
            dito=v.get("dito"),
            etichetta=v.get("etichetta"),
            bersagliabile=bool(v.get("bersagliabile", False)),
            stile=str(v.get("stile", "speciale")),
            glifi=tuple((str(g["ruolo"]), str(g["testo"])) for g in v.get("glifi", [])),
        )
        for v in voci
    )

    # Il primo tasto che porta un carattere vince: le serigrafie non si ripetono,
    # ma se un giorno succedesse e' meglio una regola prevedibile di un caso.
    per_carattere: dict[str, tuple[str, str | None]] = {}
    for tasto in tasti:
        for attributo, modificatore in (("base", None), ("maiusc", MOD_MAIUSC),
                                        ("altgr", MOD_ALTGR)):
            carattere = getattr(tasto, attributo)
            if carattere:
                per_carattere.setdefault(carattere, (tasto.codice, modificatore))

    invio = dati.get("invio") or _INVIO_PREDEFINITO
    bersaglio_invio = str(invio["bersaglio"])
    pezzi_invio = (bersaglio_invio, *(str(c) for c in invio.get("insieme", ())))

    return Tastiera(
        tasti=tasti,
        larghezza_u=float(dati.get("larghezza_totale_u", 15.0)),
        altezza_u=float(dati.get("altezza_totale_u", 5.0)),
        frazione_lato=float(dati.get("frazione_lato_su_passo", 0.868)),
        corpi_relativi=dict(dati.get("serigrafia", {}).get("corpi_relativi", {})),
        per_codice={t.codice: t for t in tasti},
        per_carattere=per_carattere,
        codice_invio=bersaglio_invio,
        codici_invio=pezzi_invio,
    )


@functools.lru_cache(maxsize=None)
def combinazioni_altgr(percorso: str | Path = config.FILE_ALTGR) -> dict[str, dict]:
    """Carattere -> voce di dati/dita_altgr.json (diteggiatura delle 5 combinazioni).

    Il JSON e' ridondante rispetto alla tastiera (il dito si ricava dal tasto),
    ma porta un'informazione che li' non c'e': `stessa_mano`, cioe' se il tasto e
    il modificatore tocchino a due dita della STESSA mano. Succede per @ # [ ]:
    Alt Gr e' pollice destro e il carattere e' mignolo destro. E' scomodo ed e'
    la diteggiatura corretta, quindi si mostra cosi'.
    """
    percorso = Path(percorso)
    if not percorso.exists():
        return {}
    with percorso.open(encoding="utf-8") as f:
        dati = json.load(f)
    return {str(v["carattere"]): v for v in dati.get("combinazioni", [])}
