"""Scena GIOCHI (educatrice): quali giochi compaiono in "Scegli il gioco".

E11 del piano di ottobre (24 ottobre 2026), concordata al telefono con
l'educatrice: a un bambino che si fissa su un gioco, o che un gioco non lo legge
per ragioni di vista, l'educatrice deve poter togliere gli altri dalla scelta.
I giochi spenti in "Scegli il gioco" SPARISCONO e il sentiero si ricompatta,
senza buchi (`ui/scena_scelta_gioco.py::impagina`). Record giochi resta con
tutte e dieci le righe: un record non si perde perche' un gioco e' spento.

Ogni card e' quella che vede il bambino -- lo stesso disegno, le stesse due
funzioni di `ui/scena_scelta_gioco.py` -- con sotto il titolo e lo stato:
"Acceso" con un quadratino pieno e la spunta, "Spento" col quadratino vuoto. Lo
stato e' scritto e ha una forma; il colore non porta niente da solo.

Clic o Invio sulla card la accende o la spegne, e la scelta si salva SUBITO:
non c'e' un "conferma" da premere, ed Esc o Indietro escono senza perdere
niente. L'ultimo gioco acceso non si spegne: suona il blocco, si sente e si
legge "Deve restare almeno un gioco".

Due pagine da cinque (decisione di Riccardo, 24 ottobre 2026), sfogliate con le
frecce di `ui/paginazione.py` come l'hub e "Profili salvati".
"""
from __future__ import annotations

import pygame

import config
from giochi import elenco
from ui import avatar, tema, widget
from ui.menu import MenuMouseMixin
from ui.paginazione import PaginaMixin
from ui.scena import Scena
from ui.scena_scelta_gioco import _CARD_DEDICATE, disegna_su_pannello, illustrazione_dedicata

_TITOLO = "Giochi"
_STATI = ("Acceso", "Spento")


def giochi() -> list[elenco.Posto]:
    """I giochi che si possono accendere e spegnere: quelli che esistono."""
    return [p for p in elenco.GIOCHI if p.esiste]


class ScenaGiochi(PaginaMixin, MenuMouseMixin, Scena):
    PER_PAGINA = config.GIOCHI_PER_PAGINA_IMPOSTAZIONI

    def __init__(self, app):
        super().__init__(app)
        self.pagina = 0
        self.selezione = 0
        self.voci: list[tuple[str, object]] = []
        self.spenti = set(app.impostazioni.giochi_spenti)
        # L'avviso "Deve restare almeno un gioco" resta a schermo fino al
        # prossimo gesto: e' la parte scritta del suono di blocco.
        self.avviso = False
        # Le illustrazioni dedicate gia' scalate: nome -> ((lato, colori), disegno).
        self._disegni: dict[str, tuple[tuple, pygame.Surface]] = {}
        self._costruisci_voci()
        self.selezione = self._prima_tessera()

    def _totale(self) -> int:
        return len(giochi())

    def _costruisci_voci(self) -> None:
        self.voci = self._con_frecce([("gioco", p) for p in self._fetta(giochi())])
        if self.selezione >= len(self.voci):
            self.selezione = max(0, len(self.voci) - 1)

    def entra(self) -> None:
        self.app.suoni.riproduci("cambio_schermata")

    def acceso(self, posto) -> bool:
        return posto.chiave not in self.spenti

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if evento.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.avviso = False
        if self.gestisci_mouse(evento):
            return
        if evento.type != pygame.KEYDOWN:
            return
        n = len(self.voci)
        if evento.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB):
            self.selezione = (self.selezione + 1) % n
            self.annuncia_focus()
        elif evento.key in (pygame.K_LEFT, pygame.K_UP):
            self.selezione = (self.selezione - 1) % n
            self.annuncia_focus()
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._attiva()

    def _etichetta_vocale(self, indice):
        tipo, dato = self.voci[indice]
        if tipo == "gioco":
            return f"gioco_{dato.chiave}"
        return {"sx": "indietro", "dx": "avanti"}[tipo]

    def _attiva(self) -> None:
        tipo, posto = self.voci[self.selezione]
        if tipo in ("sx", "dx"):
            self._gira(+1 if tipo == "dx" else -1)
            return
        if self.acceso(posto):
            if all(not self.acceso(p) for p in giochi() if p is not posto):
                self.avviso = True
                self.app.suoni.riproduci("elemento_bloccato")
                self.app.suoni.annuncia("resta_un_gioco")
                return
            self.spenti.add(posto.chiave)
            clip = "gioco_spento"
        else:
            self.spenti.discard(posto.chiave)
            clip = "gioco_acceso"
        # Nell'ordine dei giochi, non in quello dei clic: il file resta leggibile.
        self.app.imposta_giochi_spenti(
            [p.chiave for p in giochi() if p.chiave in self.spenti])
        self.app.suoni.annuncia(clip)

    # --- layout --------------------------------------------------------------
    def _cella(self, size) -> int:
        return int(size[0] * self._banda() / self._colonne())

    def _lato(self, size) -> int:
        return int(min(self._cella(size) * config.FRAZIONE_CARD_GIOCHI,
                       size[1] * config.FRAZIONE_ALTEZZA_CARD_GIOCHI))

    def _top(self, size) -> int:
        """Il bordo alto delle card: il blocco card + titolo + stato sta
        CENTRATO su `config.CENTRO_Y_BLOCCO_GIOCHI`, qualunque sia il suo lato.
        Fino al 24 ottobre 2026 il bordo era fisso al 22 % dell'altezza, e il
        blocco restava spinto in alto con un vuoto grande sotto (Riccardo)."""
        altezza = size[1]
        alto = (self._lato(size)
                + int(altezza * config.GAP_TITOLO_GIOCHI)
                + int(altezza * config.FRAZIONE_ALTEZZA_TITOLO_GIOCHI)
                + int(altezza * config.FRAZIONE_ALTEZZA_STATO_GIOCHI))
        return int(altezza * config.CENTRO_Y_BLOCCO_GIOCHI - alto / 2)

    def carte(self, size) -> list[tuple[pygame.Rect, int]]:
        """Il riquadro DISEGNATO di ogni card, con l'indice della sua voce."""
        larghezza = size[0]
        cella = self._cella(size)
        lato = self._lato(size)
        top = self._top(size)
        indici = [i for i, (t, _) in enumerate(self.voci) if t == "gioco"]
        x0 = (larghezza - cella * len(indici)) // 2
        carte = []
        for posto, i in enumerate(indici):
            rect = pygame.Rect(0, 0, lato, lato)
            rect.midtop = (x0 + posto * cella + cella // 2, top)
            carte.append((rect, i))
        return carte

    def _zone(self, size):
        """Le zone del MOUSE: di ogni card tutta la colonna, disegno, titolo e
        stato. Prima era il solo disegno, e il clic sul quadratino "Acceso" --
        il gesto che viene naturale -- non faceva niente (Riccardo, 24 ottobre
        2026). Larga quanto la card, cosi' non tocca le frecce."""
        zone = []
        for card, i in self.carte(size):
            stato = self.rect_stato(card, size)
            zone.append((pygame.Rect(card.left, card.top, card.width,
                                     stato.bottom - card.top), i))
        lato = self._lato(size)
        return zone + self._zone_frecce(size, self._top(size) + lato // 2)

    def rect_titolo(self, card: pygame.Rect, size) -> pygame.Rect:
        altezza = size[1]
        rect = pygame.Rect(0, 0, int(self._cella(size) * 0.96),
                           int(altezza * config.FRAZIONE_ALTEZZA_TITOLO_GIOCHI))
        rect.midtop = (card.centerx, card.bottom + int(altezza * config.GAP_TITOLO_GIOCHI))
        return rect

    def rect_stato(self, card: pygame.Rect, size) -> pygame.Rect:
        titolo = self.rect_titolo(card, size)
        rect = pygame.Rect(0, 0, titolo.width,
                           int(size[1] * config.FRAZIONE_ALTEZZA_STATO_GIOCHI))
        rect.midtop = titolo.midbottom
        return rect

    def font_titoli(self, size) -> pygame.font.Font:
        """UN corpo per tutti i titoli, il piu' piccolo che li tiene, mai piu'
        grande di quello del corpo del testo: dieci corpi diversi si
        leggerebbero come dieci cose di importanza diversa (la lezione di Record
        giochi e di "Scegli il gioco")."""
        rect = self.rect_titolo(pygame.Rect(0, 0, 1, 1), size)
        font = self.app.font_corpo
        for posto in giochi():
            prova = widget.font_nel_riquadro_avvolto(rect, posto.titolo, righe_max=2)
            if prova.get_height() < font.get_height():
                font = prova
        return font

    def font_stato(self, size) -> pygame.font.Font:
        """Il corpo delle parole "Acceso" / "Spento", lo stesso per tutte e due,
        accanto al quadratino (che e' alto quanto la riga)."""
        rect = self.rect_stato(pygame.Rect(0, 0, 1, 1), size)
        testo = pygame.Rect(0, 0, rect.width - rect.height * 2, rect.height)
        font = self.app.font_corpo
        for parola in _STATI:
            prova = widget.font_nel_riquadro(testo, parola)
            if prova.get_height() < font.get_height():
                font = prova
        return font

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        size = superficie.get_size()
        larghezza, altezza = size
        widget.disegna_testo_centrato(
            superficie, _TITOLO, self.app.font_titolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_TITOLO_IMPOSTAZIONI)),
        )
        font_titoli, font_stato = self.font_titoli(size), self.font_stato(size)
        carte = self.carte(size)
        for rect, i in carte:
            self._disegna_card(superficie, rect, self.voci[i][1], i == self.selezione,
                               font_titoli, font_stato)
        for rect, i in self._zone(size)[len(carte):]:
            self._disegna_freccia(superficie, rect, self.voci[i][0], i == self.selezione)
        if self.avviso:
            fascia = pygame.Rect(0, 0, int(larghezza * 0.9), self.app.font_corpo.get_height())
            font = self.app.font_corpo
            if font.size(config.TESTO_AVVISO_GIOCHI)[0] > fascia.width:
                font = widget.font_nel_riquadro(fascia, config.TESTO_AVVISO_GIOCHI, frazione=1.0)
            widget.disegna_testo_centrato(
                superficie, config.TESTO_AVVISO_GIOCHI, font, tema.COLORE_ERRORE,
                (larghezza // 2, int(altezza * config.CENTRO_Y_AVVISO_GIOCHI)),
            )
        widget.disegna_testo_centrato(
            superficie, "Invio o clic: accende e spegne   -   Esc per uscire",
            self.app.font_piccolo, tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * 0.94)),
        )

    def _disegna_card(self, superficie, rect, posto, selezionato, font_titoli,
                      font_stato) -> None:
        size = superficie.get_size()
        if posto.card in _CARD_DEDICATE:
            disegna_su_pannello(superficie, rect, self._illustrazione(posto.card, rect))
        else:
            avatar.disegna_avatar(superficie, posto.avatar, rect)
        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=12)
        if selezionato:
            widget.disegna_focus(superficie, rect, raggio=14)

        titolo = self.rect_titolo(rect, size)
        righe = widget.avvolgi(posto.titolo, font_titoli, int(titolo.width * 0.92))
        widget.disegna_paragrafo(
            superficie, righe, font_titoli, tema.COLORE_PRIMARIO, titolo.centerx,
            titolo.top + font_titoli.get_height() // 2,
        )
        self._disegna_stato(superficie, self.rect_stato(rect, size),
                            self.acceso(posto), font_stato)

    def _disegna_stato(self, superficie, rect, acceso: bool, font) -> None:
        """Quadratino e parola, centrati insieme nella riga."""
        parola = _STATI[0] if acceso else _STATI[1]
        lato = int(rect.height * 0.70)
        spazio = lato // 2
        largo = lato + spazio + font.size(parola)[0]
        casella = pygame.Rect(0, 0, lato, lato)
        casella.midleft = (rect.centerx - largo // 2, rect.centery)
        spessore = max(3, lato // 8)
        if acceso:
            pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, casella, border_radius=4)
            # La spunta nel colore di FONDO, cioe' "scavata" nel quadratino pieno:
            # resta leggibile in tutte le palette, monocromatica compresa.
            pygame.draw.lines(superficie, tema.COLORE_SFONDO, False, [
                (casella.left + lato * 0.22, casella.top + lato * 0.52),
                (casella.left + lato * 0.42, casella.top + lato * 0.72),
                (casella.left + lato * 0.78, casella.top + lato * 0.28),
            ], max(3, lato // 6))
        else:
            pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, casella,
                             width=spessore, border_radius=4)
        testo = font.render(parola, True, tema.COLORE_PRIMARIO)
        superficie.blit(testo, testo.get_rect(midleft=(casella.right + spazio, rect.centery)))

    def _illustrazione(self, nome: str, rect: pygame.Rect) -> pygame.Surface:
        """L'illustrazione dedicata della card, scalata una volta per misura e colori."""
        lato = int(rect.width * config.FRAZIONE_ILLUSTRAZIONE_AVATAR)
        chiave = (lato, tema.chiave_illustrazione())
        memo = self._disegni.get(nome)
        if memo is None or memo[0] != chiave:
            memo = (chiave, illustrazione_dedicata(nome, lato))
            self._disegni[nome] = memo
        return memo[1]
