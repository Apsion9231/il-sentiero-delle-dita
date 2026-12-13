"""Classe base delle scene (macchina a stati con stack).

Ogni scena implementa gestisci_evento/aggiorna/disegna. La radice dello stack
e' sostituibile: in Fase 2 il menu provvisorio viene rimpiazzato dalla catena
Profili senza toccare le altre scene.
"""
from __future__ import annotations

import pygame


class Scena:
    def __init__(self, app):
        self.app = app  # riferimento all'App per push/pop/esci e risorse condivise

    def entra(self) -> None:
        """Chiamata quando la scena diventa attiva (in cima allo stack)."""

    def esce(self) -> None:
        """Chiamata quando la scena viene rimossa o coperta."""

    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        """Gestisce un singolo evento pygame."""

    def aggiorna(self, dt: float) -> None:
        """Aggiorna lo stato; dt in secondi."""

    def disegna(self, superficie: pygame.Surface) -> None:
        """Disegna la scena sulla superficie fornita."""

    # --- aggancio col pulsante "Indietro" globale (main.py) -------------------
    # Contratto opzionale a due metodi: di default nessuna scena cede il focus
    # a Indietro (comportamento identico a prima). Le scene che vogliono
    # renderlo raggiungibile da TAB li ridefiniscono (vedi MenuMouseMixin per
    # l'implementazione generica delle scene a elenco di voci).
    def al_confine(self) -> bool:
        """True se il prossimo TAB deve uscire verso il pulsante Indietro."""
        return False

    def assumi_focus(self) -> None:
        """Richiamata quando il focus rientra da Indietro: la scena si porta
        sulla propria prima voce."""

    def mostra_indietro(self) -> bool:
        """False se il pulsante Indietro globale va nascosto su questa schermata.

        Serve alle schermate che ne hanno gia' uno proprio, grande e al centro:
        i riepiloghi di fine esercizio (segnalazione dell'educatrice, 23 agosto
        2026 -- due Indietro nella stessa schermata confondono, e quello in alto
        e' il piu' piccolo dei due). Esc continua comunque a tornare indietro:
        e' gestito in App.gestisci_eventi prima di qualunque pulsante.
        """
        return True

    def protegge_da_esc(self) -> bool:
        """True se Esc, qui, deve chiedere "Vuoi uscire?" prima di uscire.

        Vale per le partite e gli esercizi in corso (revisore R8, decisione D9 di
        Riccardo, 21 ottobre 2026): Esc sta in alto a sinistra, vicino all'1, e
        un bambino che lo sfiorava buttava la partita. Nei menu e nelle
        schermate di fine partita o di riepilogo, dove non c'e' niente da
        perdere, Esc esce subito come prima: e' il default.
        """
        return False
