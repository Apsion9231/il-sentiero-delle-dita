"""Scena SONORO (educatrice): la riproduzione vocale dei testi si puo' spegnere.

Nasce da una richiesta arrivata all'educatrice: il software le e' stato chiesto
anche per bambini NON ipovedenti, a cui la voce che legge ogni etichetta non
serve e anzi rallenta. Per un ipovedente resta accesa, ed e' per questo che il
default e' "attivata".

Spenta, tacciono lettere, frasi, etichette al focus, annunci e dialoghi;
restano invece TUTTI i suoni non parlati -- i campanacci dell'avvio, l'ululato
del nono gioco, il giusto e lo sbagliato della digitazione, dentro e fuori dai
giochi. L'interruttore e' uno solo, in `audio/suoni.py`: la voce passa tutta da
`annuncia`, gli effetti da `riproduci`.

Elenco di righe, frecce/Tab o mouse, Invio conferma e salva: tutto questo sta in
`ui/scena_scelta.py`, insieme alla gemella "Schermo". Qui restano le due righe,
il titolo e il metodo di `App` da chiamare -- cioe' le sole cose che erano
davvero diverse fra le due copie.
"""
from __future__ import annotations

from ui.scena_scelta import ScenaScelta

# (voce_attiva, testo a schermo, slug della clip). L'ordine e' quello che
# l'educatrice legge: prima l'opzione accesa, che e' anche il default.
_VOCI = (
    (True, "Riproduzione vocale testi attivata", "voce_testi_attivata"),
    (False, "Riproduzione vocale testi disattivata", "voce_testi_disattivata"),
)


class ScenaSonoro(ScenaScelta):
    TITOLO = "Sonoro"
    VOCI = _VOCI

    def _valore_corrente(self) -> bool:
        return self.app.impostazioni.voce_attiva

    def _applica(self, valore: bool) -> None:
        self.app.imposta_voce(valore)
