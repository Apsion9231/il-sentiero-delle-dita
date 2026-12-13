"""Elenco ordinato dei minigiochi: quelli che esistono piu' i posti che mancano.

Sostituisce `giochi/registro.py` (ora in `archivio/`), che assegnava un gioco a
ogni lezione con un ciclo lungo cinque. Dal 27 agosto 2026 **il gioco lo sceglie
chi gioca**: il pulsante GIOCO del Percorso apre `ui/scena_scelta_gioco.py`, che
mostra tutti e dieci i posti, e l'educatrice prende quello che il bambino legge
meglio (molti si fissano su un gioco solo, o ne vedono uno meglio degli altri).

Il gioco continua ad **adattarsi alla lezione** senza che qui ci sia niente da
fare: ogni gioco riceve `numero_lezione` e ricava il proprio pool da
`Lezioni.caratteri_fino_a(numero)`, che e' CUMULATIVA. Marmotte scelto alla
lezione 4 gioca con le lettere delle lezioni 1-4. Anche il record resta per
lezione (`StatoLezione.record`), quindi la scelta libera non cambia nulla.

Nel gioco della guida, che serve PAROLE e non lettere, lo stesso insieme filtra
il corpus di `dati/parole.json` invece del pool: una parola compare solo se ogni
suo carattere e' gia' insegnato. Fino al 29 agosto 2026 quel filtro non c'era e
questa riga qui sopra era falsa proprio per lui -- l'unico dei cinque.

I nomi NON si riscrivono, si DERIVANO: `cls.__module__` da' il modulo di ogni
classe -- gia' importato, quindi sta in `sys.modules` -- e da li' si leggono
`NOME_GIOCO` (la chiave del record nel profilo), `TITOLO_GIOCO` (il nome a
schermo) e `AVATAR_GIOCO` (l'animale protagonista, un id di
`ui.avatar.AVATAR_DISEGNI`). Cosi' la schermata che apre il gioco, la tabella che lo
nomina e la clip che lo dice non possono divergere: e' la stessa regola dei nomi
dei tasti, una fonte sola.

I posti che mancano hanno tutto a None tranne il titolo -- non e' un buco, e' il
modo di dire che quel gioco non esiste ancora. `ui/scena_record.py` ci scrive il
trattino, `ui/scena_scelta_gioco.py` ci disegna il quadrato vuoto. Il 31 agosto
2026 e' nato il sesto ("Il salto del salmone"): e' bastato aggiungerlo a
`_GIOCHI` e il segnaposto e' sparito da solo, come previsto.

Dal sesto gioco c'e' un campo in piu', `card`, letto dal modulo come gli altri
(`CARD_GIOCO`, opzionale). Serve perche' due giochi possono avere lo STESSO
animale protagonista -- l'orso pesca nel sesto ed e' gia' il protagonista del
secondo -- e due card con lo stesso avatar sono indistinguibili per un bambino
che il titolo non lo legge ancora.
"""
from __future__ import annotations

import sys
from typing import NamedTuple

import config
from giochi.aquila import VoloAquila
from giochi.elena import PuliziaBosco
from giochi.luna import UlulatoLupo
from giochi.lupo import TracceLupo
from giochi.marmotte import MarmotteMontagna
from giochi.orso import PranzoOrso
from giochi.parete import PiccoloArrampicatore
from giochi.pastore import TosaturaPastore
from giochi.pesca import PescaOrso
from giochi.silvia import ZainoSilvia

# L'ordine e' quello del sentiero, dal rifugio alla vetta: e' l'ordine in cui i
# giochi compaiono nella schermata di scelta e nella pagina dei record. Gli
# ultimi tre posti sono fissati (deciso l'11 settembre 2026): "Lo zaino della
# guida" chiude il sentiero, in vetta, perche' e' il piu' difficile -- l'unico
# in cui si digitano parole intere invece di lettere singole; "Il piccolo
# arrampicatore" e' il penultimo; "Pulisci il bosco" il terzultimo.
_GIOCHI: list[type] = [
    MarmotteMontagna, PranzoOrso, TracceLupo, VoloAquila, PescaOrso,
    TosaturaPastore, UlulatoLupo, PuliziaBosco, PiccoloArrampicatore, ZainoSilvia,
]


class Posto(NamedTuple):
    """Un posto del sentiero: un gioco vero, oppure un segnaposto vuoto."""

    classe: type | None      # la scena da aprire (None: il gioco non esiste)
    chiave: str | None       # chiave del record nel profilo
    titolo: str              # nome a schermo e testo della clip vocale
    avatar: str | None       # id dell'animale protagonista (ui.avatar)
    # Illustrazione dedicata della card, al posto dell'avatar semplice: None per
    # quasi tutti. Serve quando due giochi hanno lo STESSO animale protagonista
    # -- "Il pranzo dell'orso" e "Il salto del salmone" sono tutti e due
    # dell'orso -- perche' due card con lo stesso avatar diventano
    # indistinguibili per chi non sa ancora leggere il titolo. Le ricette stanno
    # in `ui/scena_scelta_gioco.py::_CARD_DEDICATE`.
    card: str | None = None

    @property
    def esiste(self) -> bool:
        return self.classe is not None


def _posto(cls: type) -> Posto:
    modulo = sys.modules[cls.__module__]
    return Posto(cls, modulo.NOME_GIOCO, modulo.TITOLO_GIOCO, modulo.AVATAR_GIOCO,
                 getattr(modulo, "CARD_GIOCO", None))


def _elenco() -> tuple[Posto, ...]:
    fatti = tuple(_posto(cls) for cls in _GIOCHI)
    attesa = tuple(
        Posto(None, None, f"Gioco {n}", None)
        for n in range(len(fatti) + 1, config.TOTALE_GIOCHI + 1)
    )
    return (fatti + attesa)[: config.TOTALE_GIOCHI]


GIOCHI: tuple[Posto, ...] = _elenco()
