"""Scena CREA PROFILO: nome + scelta avatar (FASE-2 §4.1).

Due fasi in sequenza, poche cose per schermata:
  1. "nome"   -> campo di testo gigante (pygame.TEXTINPUT), Invio per confermare;
  2. "avatar" -> un avatar grande alla volta, frecce per cambiarlo, Invio per creare.
Alla creazione: salva il profilo, lo rende attivo e apre il suo menu.
"""
from __future__ import annotations

import pygame

import config
from core import profili
from ui import avatar, tema, widget
from ui.scena import Scena

_NOME_MAX = 12


class ScenaCreaProfilo(Scena):
    def __init__(self, app):
        super().__init__(app)
        self.fase = "nome"       # "nome" | "avatar"
        self.nome = ""
        self.sel_avatar = 0
        # Zona col focus in fase "avatar", da TAB o dal puntatore del mouse:
        # -1 = nessuna (le frecce fisiche muovono l'avatar comunque), 0 = freccia
        # sx, 1 = freccia dx, 2 = avatar stesso (Invio conferma). Indici
        # allineati a _zone_avatar().
        self.focus_avatar = -1

    def entra(self) -> None:
        self.app.suoni.annuncia("come_ti_chiami", fallback="cambio_schermata")
        pygame.key.start_text_input()

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- aggancio col pulsante "Indietro" globale (main.py) -------------------
    def al_confine(self) -> bool:
        """In fase "nome" non c'e' nient'altro da scorrere (si scrive e basta):
        il TAB esce subito verso Indietro. In fase "avatar" il TAB scorre prima
        le due frecce e l'avatar (_zone_avatar): solo dall'ultima zona esce."""
        if self.fase != "avatar":
            return True
        n = len(self._zone_avatar(self.app.schermo.get_size()))
        return self.focus_avatar >= n - 1

    def assumi_focus(self) -> None:
        """Richiamata quando il focus rientra da Indietro: in fase "avatar"
        riparte dalla prima zona (freccia sinistra)."""
        if self.fase == "avatar":
            self.focus_avatar = 0
            self._annuncia_focus_avatar()

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "nome":
            self._eventi_nome(evento)
        else:
            self._eventi_avatar(evento)

    def _eventi_nome(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.TEXTINPUT:
            for carattere in evento.text:
                if carattere.isprintable() and len(self.nome) < _NOME_MAX:
                    self.nome += carattere
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_BACKSPACE:
                self.nome = self.nome[:-1]
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.nome.strip():
                    self.fase = "avatar"
                    self.app.suoni.annuncia("scegli_avatar", fallback="cambio_schermata")
                else:
                    self.app.suoni.riproduci("errore")

    def _eventi_avatar(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.MOUSEMOTION:
            # Hover = focus, come in ogni altra scena (regola di Fase 2): la
            # cornice si accende sulla zona sotto il puntatore e si SPEGNE
            # appena la lascia, cosi' non restano accese due cornici insieme
            # quando il puntatore passa su Indietro. L'annuncio parte solo
            # quando la zona cambia, non a ogni pixel di movimento -- stesso
            # schema di ScenaFrasi._hover_comando, che ha lo stesso stato "-1
            # = nessuna zona".
            precedente = self.focus_avatar
            self.focus_avatar = -1
            for i, (rect, _azione) in enumerate(
                    self._zone_avatar(self.app.schermo.get_size())):
                if rect.collidepoint(evento.pos):
                    self.focus_avatar = i
                    break
            if self.focus_avatar >= 0 and self.focus_avatar != precedente:
                self._annuncia_focus_avatar()
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, (rect, azione) in enumerate(
                    self._zone_avatar(self.app.schermo.get_size())):
                if rect.collidepoint(evento.pos):
                    # Il mouse ha sempre la precedenza sul focus da TAB, ma la
                    # cornice resta dov'e' il puntatore (la zona appena cliccata).
                    self.focus_avatar = i
                    self._muovi_avatar(azione)
                    return
            return
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key == pygame.K_TAB:
            n = len(self._zone_avatar(self.app.schermo.get_size()))
            self.focus_avatar = min(self.focus_avatar + 1, n - 1)
            self._annuncia_focus_avatar()
            return
        if evento.key in (pygame.K_RIGHT, pygame.K_DOWN):
            self.focus_avatar = -1  # le frecce fisiche muovono l'avatar comunque
            self._muovi_avatar("dx")
        elif evento.key in (pygame.K_LEFT, pygame.K_UP):
            self.focus_avatar = -1
            self._muovi_avatar("sx")
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.focus_avatar >= 0:
                # Invio/Spazio attiva la zona col focus da TAB (freccia o avatar),
                # esattamente come farebbe un clic sulla stessa zona.
                zone = self._zone_avatar(self.app.schermo.get_size())
                self._muovi_avatar(zone[self.focus_avatar][1])
            else:
                self._crea()

    def _muovi_avatar(self, azione: str) -> None:
        n = len(avatar.AVATAR_SCELTA)
        if azione == "dx":
            self.sel_avatar = (self.sel_avatar + 1) % n
        elif azione == "sx":
            self.sel_avatar = (self.sel_avatar - 1) % n
        elif azione == "ok":
            self._crea()
            return
        # Annuncio vocale dell'animale a ogni spostamento del focus.
        self.app.suoni.annuncia(avatar.AVATAR_SCELTA[self.sel_avatar], fallback="profilo_focus")

    def _annuncia_focus_avatar(self) -> None:
        """Voce del focus, da TAB o dal puntatore. Le due frecce non hanno una
        clip dedicata -- come le frecce lezione di ScenaPercorso -- resta il
        suono di spostamento; sull'ultima zona (l'avatar) si legge il nome
        dell'animale, gia' esistente."""
        if self.focus_avatar == 2:
            self.app.suoni.annuncia(avatar.AVATAR_SCELTA[self.sel_avatar], fallback="profilo_focus",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True)
        else:
            self.app.suoni.annuncia(fallback="cambio_schermata",
                                    antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True)

    def _zone_avatar(self, size):
        larghezza, altezza = size
        lato = int(min(larghezza, altezza) * 0.42)
        centro = pygame.Rect(0, 0, lato, lato)
        centro.center = (larghezza // 2, int(altezza * 0.48))
        sx = pygame.Rect(0, 0, int(larghezza * 0.12), int(altezza * 0.2))
        sx.center = (int(larghezza * 0.16), int(altezza * 0.48))
        dx = pygame.Rect(0, 0, int(larghezza * 0.12), int(altezza * 0.2))
        dx.center = (int(larghezza * 0.84), int(altezza * 0.48))
        return [(sx, "sx"), (dx, "dx"), (centro, "ok")]

    def _crea(self) -> None:
        id_avatar = avatar.AVATAR_SCELTA[self.sel_avatar]
        profilo = profili.crea_profilo(self.nome.strip(), id_avatar)
        self.app.ricarica_profili()
        self.app.profilo_attivo = profilo
        # Al posto di questa schermata si apre subito il menu del bambino, e la
        # home sotto NON rientra: rientrando direbbe "Il sentiero delle dita",
        # clip protetta, che copriva il "Benvenuto" (R16, 24 ottobre 2026). Il
        # benvenuto parte DOPO l'ingresso del menu, ed e' protetto lui: i nomi
        # dei pulsanti sotto il puntatore aspettano che sia finito.
        from ui.scena_profilo import ScenaProfilo

        self.app.sostituisci(ScenaProfilo(self.app))
        self.app.suoni.annuncia("benvenuto", fallback="profilo_creato", protetta=True)

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        if self.fase == "nome":
            self._disegna_nome(superficie)
        else:
            self._disegna_avatar(superficie)

    def _disegna_nome(self, superficie: pygame.Surface) -> None:
        larghezza, altezza = superficie.get_size()
        widget.disegna_testo_centrato(
            superficie, "Come ti chiami?", self.app.font_titolo,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.20)),
        )
        # Riquadro del campo di testo.
        campo = pygame.Rect(0, 0, int(larghezza * 0.7), int(altezza * 0.22))
        campo.center = (larghezza // 2, int(altezza * 0.50))
        # Il campo e' sempre attivo (non c'e' altro da selezionare), quindi la
        # cornice sta sul rettangolo stesso invece che fuori: non deve dire
        # "sei qui fra tanti", deve dire "si scrive dentro".
        pygame.draw.rect(superficie, tema.COLORE_FOCUS, campo,
                         width=tema.FOCUS_BORDO_PX, border_radius=10)
        # Cursore lampeggiante? NO (WCAG 2.3.1): trattino fisso come indicatore.
        mostra = self.nome + "_"
        widget.disegna_testo_centrato(
            superficie, mostra, self.app.font_titolo, tema.COLORE_PRIMARIO, campo.center,
        )
        widget.disegna_testo_centrato(
            superficie, "Scrivi il nome, poi premi Invio",
            self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * 0.72)),
        )

    def _disegna_avatar(self, superficie: pygame.Surface) -> None:
        larghezza, altezza = superficie.get_size()
        id_avatar = avatar.AVATAR_SCELTA[self.sel_avatar]
        # Corpo doppio di font_corpo (config.FRAZIONE_FONT_AVATAR_SCELTA). Il
        # titolo porta dentro il nome scritto dal bambino: si misura invece di
        # fidarsi del corpo, come il titolo della home, cosi' un nome lungo a
        # 1280x720 non sbordi dai lati.
        titolo = f"Ciao {self.nome}! Scegli l'avatar"
        fascia = pygame.Rect(0, 0, int(larghezza * 0.92),
                             int(altezza * config.FRAZIONE_FONT_AVATAR_SCELTA))
        widget.disegna_testo_centrato(
            superficie, titolo, widget.font_nel_riquadro(fascia, titolo, frazione=1.0),
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.13)),
        )
        # Avatar grande al centro, con frecce ai lati.
        lato = int(min(larghezza, altezza) * 0.42)
        reg = pygame.Rect(0, 0, lato, lato)
        reg.center = (larghezza // 2, int(altezza * 0.48))
        widget.disegna_focus(superficie, reg, raggio=14)
        avatar.disegna_avatar(superficie, id_avatar, reg)

        # Cornice di focus sulla freccia col focus da TAB (indici di _zone_avatar:
        # 0 = sx, 1 = dx). L'avatar (indice 2) ha gia' la sua cornice permanente
        # sopra, quindi non serve accenderne una seconda.
        zone = self._zone_avatar((larghezza, altezza))
        if self.focus_avatar in (0, 1):
            widget.disegna_focus(superficie, zone[self.focus_avatar][0], raggio=10)
        freccia_h = int(altezza * 0.12)
        widget.disegna_freccia(
            superficie, (int(larghezza * 0.16), int(altezza * 0.48)), "sx",
            freccia_h, tema.COLORE_PRIMARIO,
        )
        widget.disegna_freccia(
            superficie, (int(larghezza * 0.84), int(altezza * 0.48)), "dx",
            freccia_h, tema.COLORE_PRIMARIO,
        )
        font_nome = tema.crea_font(int(altezza * config.FRAZIONE_FONT_AVATAR_SCELTA))
        widget.disegna_testo_centrato(
            superficie, avatar.nome_avatar(id_avatar), font_nome,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * 0.78)),
        )
        widget.disegna_testo_centrato(
            superficie, f"{self.sel_avatar + 1} / {len(avatar.AVATAR_SCELTA)}   -   Invio per confermare",
            self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * 0.90)),
        )
