"""Impostazioni dell'app, gestite dall'educatrice (FASE-2 §13).

Logica pura (nessun import pygame). Sono impostazioni GLOBALI della macchina
(non per bambino): la palette colore, il font, la geometria di tastiera, se la
riproduzione vocale dei testi e' accesa e quali giochi sono tolti dalla scelta,
predisposto per altre in futuro.
Persistenza JSON atomica nella cartella dati utente, robusta ai file corrotti.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import config
from core import percorsi_utente

VERSIONE_SCHEMA = 1
# Bianco su nero: il contrasto piu' alto fra le palette con i disegni a colori.
# Era "giallo_nero", che in Fase 3 e' diventata la sola palette monocromatica
# (illustrazioni comprese) e non va bene come punto di partenza per tutti.
PALETTE_DEFAULT = "bianco_nero"
# Liberation Sans (metricamente identico ad Arial): l'educatrice ha segnalato che
# Atkinson non le va bene su alcune lettere in italiano e che lo standard che usa
# a scuola e' Arial. Gli id validi stanno in config.FONT_DISPONIBILI; qui c'e' la
# sola stringa, come per PALETTE_DEFAULT, perche' core/ non importa ne' pygame ne'
# ui/tema.py.
FONT_DEFAULT = "arial"
# Geometria della tastiera virtuale. L'ISO e' la piu' diffusa in Italia: sette
# delle nove tastiere vere fotografate il 25 agosto 2026 erano ISO, e tutti e
# cinque i desktop. Gli id validi stanno in config.TASTIERE_DISPONIBILI.
TASTIERA_DEFAULT = "iso"
VELOCITA_GIOCO_DEFAULT = "medio"
# Riproduzione vocale dei testi (Impostazioni -> Sonoro, 10 settembre 2026).
# Accesa: l'app e' quella di sempre. Spenta: tacciono lettere, frasi, etichette al
# focus, annunci e dialoghi, mentre i suoni NON parlati restano tutti -- i
# campanacci dell'avvio, l'ululato del nono gioco, il giusto e lo sbagliato della
# digitazione. Nasce da richieste dell'app per bambini NON ipovedenti, a cui la
# voce non serve; per un ipovedente resta accesa, ed e' per questo che il default
# e' True.
VOCE_ATTIVA_DEFAULT = True
# Schermo intero o finestra (Impostazioni -> Schermo, 11 settembre 2026).
# True: l'app si apre a schermo intero esclusivo, com'era all'inizio. False: si
# apre come una normale finestra di Windows gia' massimizzata, con barra del
# titolo, riducibile a icona e spostabile -- quello che l'educatrice ha chiesto
# per poterla mandare giu' quando serve.
#
# Il default e' la FINESTRA dal 12 settembre 2026 (deciso da Riccardo). Il giorno
# prima era lo schermo intero, "perche' la modalita' di sempre non deve cambiare
# da sola a nessuno": e' proprio quella ragione a essere stata girata: la finestra
# e' come l'app va usata sul computer dell'educatrice, e sceglierla non deve
# essere il primo lavoro di chi la installa. Le due voci in Impostazioni ->
# Schermo restano tutte e due, quindi lo schermo intero e' sempre a un clic.
#
# Il default vale anche per un'installazione GIA' esistente il cui file non ha
# ancora la chiave (l'educatrice non ha mai aperto Impostazioni -> Schermo): al
# prossimo avvio si apre in finestra. E' deciso, non un effetto collaterale --
# chi ha scelto davvero ha la chiave scritta nel file, e quella non la tocca
# nessuno.
#
# Si legge all'avvio -- prima del `set_mode`, che e' la prima cosa che `App` fa --
# ma si applica anche A CALDO: `main.App.applica_schermo` rifa' il `set_mode` con
# le scene vive, misurato pixel-identico e senza rallentamenti. Il primo giro la
# rimandava alla riapertura, e la schermata portava un avviso: tutti e due tolti
# l'11 settembre 2026.
SCHERMO_INTERO_DEFAULT = False
# I giochi tolti dalla schermata "Scegli il gioco" (Impostazioni -> Giochi, E11
# del piano di ottobre, 24 ottobre 2026). Si salvano gli SPENTI, non gli accesi:
# cosi' un gioco nuovo, il giorno che nasce, compare da solo invece di nascere
# nascosto. Sono le chiavi dei record (`NOME_GIOCO` di ogni modulo), che non
# cambiano mai; una chiave che non corrisponde a nessun gioco non fa niente.
# Che ne resti acceso almeno uno lo garantisce la schermata, e se il file li
# spegne tutti la scelta li mostra tutti (ui/scena_scelta_gioco.py::posti).
GIOCHI_SPENTI_DEFAULT: tuple[str, ...] = ()
# Se la domanda "Vuoi l'icona sul desktop?" ha gia' avuto una risposta, qualunque sia
# (15 dicembre 2026, solo versione dello Store: core/collegamento.py). Si ricorda la
# DOMANDA e non l'icona: che l'icona ci sia lo si guarda sul desktop, e chi ha detto
# no non deve sentirselo chiedere a ogni apertura. Nei file di prima la chiave manca,
# quindi chi aggiorna la versione 1.0 la domanda la vede, una volta.
ICONA_CHIESTA_DEFAULT = False
_NOME_FILE = "impostazioni.json"


_VELOCITA_VALIDE = ("lento", "medio", "veloce")


def _font_valido(valore) -> str:
    """Id di font noto, altrimenti il default (robustezza ai file manomessi).

    Gli id li conosce config, che e' logica pura come questo modulo (nessun
    import pygame): la tabella di verita' resta una sola.
    """
    testo = str(valore) if valore is not None else FONT_DEFAULT
    return testo if testo in config.FONT_DISPONIBILI else FONT_DEFAULT


def _tastiera_valida(valore) -> str:
    """Id di geometria nota, altrimenti il default (come `_font_valido`)."""
    testo = str(valore) if valore is not None else TASTIERA_DEFAULT
    return testo if testo in config.TASTIERE_DISPONIBILI else TASTIERA_DEFAULT


def _interruttore(valore, default: bool) -> bool:
    """Vero/falso SOLO da un vero booleano, altrimenti il default.

    Non e' `bool(valore)`, ed e' la differenza che conta: `bool` accetta
    qualunque cosa e ne ricava un senso suo, quindi un file manomesso o scritto
    a mano ribaltava l'impostazione in silenzio. `null` diventava False (la voce
    si spegneva da sola sulla macchina di un ipovedente, l'app si apriva in
    finestra), e la stringa "false" diventava True perche' non e' vuota.

    E' la stessa lezione delle altre due funzioni qui sopra: l'`except` del
    carico copre il parsing del JSON, non il senso di quello che c'e' dentro.
    """
    return valore if isinstance(valore, bool) else default


def _chiavi_giochi(valore) -> list[str]:
    """Un elenco di chiavi di gioco, altrimenti nessuna (tutti accesi).

    Stessa prudenza di `_interruttore`: da un file manomesso si tiene solo cio'
    che ha la forma giusta -- un elenco di testi -- senza doppioni. Su qualunque
    altra cosa si torna al default, che e' il piu' innocuo: tutti i giochi.
    """
    if not isinstance(valore, list):
        return list(GIOCHI_SPENTI_DEFAULT)
    return list(dict.fromkeys(v for v in valore if isinstance(v, str)))


@dataclass
class Impostazioni:
    palette: str = PALETTE_DEFAULT
    font: str = FONT_DEFAULT
    tastiera: str = TASTIERA_DEFAULT
    velocita_gioco: str = VELOCITA_GIOCO_DEFAULT
    voce_attiva: bool = VOCE_ATTIVA_DEFAULT
    schermo_intero: bool = SCHERMO_INTERO_DEFAULT
    giochi_spenti: list[str] = field(default_factory=lambda: list(GIOCHI_SPENTI_DEFAULT))
    icona_chiesta: bool = ICONA_CHIESTA_DEFAULT

    def a_dict(self) -> dict:
        return {
            "versione_schema": VERSIONE_SCHEMA,
            "palette": self.palette,
            "font": self.font,
            "tastiera": self.tastiera,
            "velocita_gioco": self.velocita_gioco,
            "voce_attiva": self.voce_attiva,
            "schermo_intero": self.schermo_intero,
            "giochi_spenti": list(self.giochi_spenti),
            "icona_chiesta": self.icona_chiesta,
        }

    @classmethod
    def da_dict(cls, d: dict) -> "Impostazioni":
        velocita = str(d.get("velocita_gioco", VELOCITA_GIOCO_DEFAULT))
        if velocita not in _VELOCITA_VALIDE:
            velocita = VELOCITA_GIOCO_DEFAULT
        # Nessun bump di VERSIONE_SCHEMA ne' per il font, ne' per la tastiera, ne'
        # per la voce, ne' per lo schermo: nei file gia' sul disco dell'educatrice
        # la chiave manca e prende il default, esattamente come fece
        # record_giochi. Nessun progresso azzerato, e quelle installazioni restano
        # sulla geometria ISO -- che e' quella che vedevano prima che le tastiere
        # diventassero tre -- e con la voce accesa, che e' quello che sentivano
        # prima che si potesse spegnere. Sullo schermo la cosa e' diversa e
        # voluta: dal 12 settembre 2026 il default e' la finestra, quindi quelle
        # installazioni CAMBIANO modo di aprirsi (vedi SCHERMO_INTERO_DEFAULT).
        return cls(
            palette=str(d.get("palette", PALETTE_DEFAULT)),
            font=_font_valido(d.get("font")),
            tastiera=_tastiera_valida(d.get("tastiera")),
            velocita_gioco=velocita,
            voce_attiva=_interruttore(d.get("voce_attiva"), VOCE_ATTIVA_DEFAULT),
            schermo_intero=_interruttore(d.get("schermo_intero"),
                                         SCHERMO_INTERO_DEFAULT),
            giochi_spenti=_chiavi_giochi(d.get("giochi_spenti")),
            icona_chiesta=_interruttore(d.get("icona_chiesta"), ICONA_CHIESTA_DEFAULT),
        )


def _percorso(cartella: Path | None = None) -> Path:
    """Dove sta il file. NON crea la cartella: la crea chi scrive.

    La creava anche in lettura, quindi un `carica()` su una cartella inesistente
    la materializzava invece di lasciarla stare. Il mkdir vive ora dentro
    `percorsi_utente.scrivi_atomico`, cioe' nel solo punto che ne ha bisogno.
    """
    base = Path(cartella) if cartella is not None else percorsi_utente.cartella_dati_app()
    return base / _NOME_FILE


def carica(cartella: Path | None = None) -> Impostazioni:
    """Carica le impostazioni; se il file manca o e' corrotto, torna i default."""
    percorso = _percorso(cartella)
    if not percorso.exists():
        return Impostazioni()
    try:
        with percorso.open(encoding="utf-8") as f:
            dati = json.load(f)
        # Un JSON puo' essere validissimo e non essere un oggetto: `[1,2,3]`,
        # `"ciao"`, `null`. Li' `da_dict` chiamava `.get` su una lista e alzava
        # AttributeError, che non e' un errore di parsing e sfuggiva all'except:
        # e siccome le impostazioni si leggono all'avvio, prima di qualunque
        # schermata, l'app non si apriva affatto. Il controllo e' lo stesso che
        # `profili.carica_profili` fa gia' sui profili.
        if not isinstance(dati, dict):
            return Impostazioni()
        return Impostazioni.da_dict(dati)
    except (json.JSONDecodeError, OSError, ValueError):
        return Impostazioni()


def salva(impostazioni: Impostazioni, cartella: Path | None = None) -> Path | None:
    """Scrive le impostazioni in modo atomico (temp + rename)."""
    testo = json.dumps(impostazioni.a_dict(), ensure_ascii=False, indent=2)
    return percorsi_utente.scrivi_atomico(_percorso(cartella), testo)
