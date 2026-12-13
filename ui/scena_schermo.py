"""Scena SCHERMO (educatrice): schermo intero oppure finestra di Windows.

Nasce da una richiesta dell'educatrice: l'app si apriva a schermo intero
esclusivo e non c'era modo di mandarla giu' un momento per fare altro. Ora puo'
aprirsi come una normale finestra **gia' massimizzata**, con barra del titolo,
riducibile a icona nella barra delle applicazioni, ripristinabile e spostabile.
L'esperienza normale resta "occupa tutto lo schermo": quello che si aggiunge e'
la possibilita' di rimpicciolirla.

Il default resta lo schermo intero, perche' la modalita' di sempre non deve
cambiare da sola a nessuno.

Il primo giro la modalita' si applicava alla PROSSIMA apertura, e la schermata
portava in fondo la riga "Si applica alla prossima apertura". Riccardo l'ha
provata e si aspettava il cambio immediato (11 settembre 2026); misurando, il
passaggio a caldo si e' rivelato pulito -- disegno pixel-identico e stessa
velocita', vedi `main.App.applica_schermo` -- quindi la rinuncia non aveva
ragione di esistere e l'avviso e' stato tolto insieme a lei.

Elenco di righe, frecce/Tab o mouse, Invio conferma e salva: tutto questo sta in
`ui/scena_scelta.py`, insieme alla gemella "Sonoro". Come li', niente anteprima
dal vivo: si applica all'Invio.
"""
from __future__ import annotations

from ui.scena_scelta import ScenaScelta

# (schermo_intero, testo a schermo, slug della clip). L'ordine e' quello che
# l'educatrice legge: prima l'opzione di sempre, che e' anche il default.
_VOCI = (
    (True, "Schermo intero", "schermo_intero"),
    (False, "Finestra", "finestra"),
)


class ScenaSchermo(ScenaScelta):
    TITOLO = "Schermo"
    VOCI = _VOCI

    def _valore_corrente(self) -> bool:
        return self.app.impostazioni.schermo_intero

    def _applica(self, valore: bool) -> None:
        self.app.imposta_schermo(valore)
