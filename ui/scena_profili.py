"""Scena PROFILI: prima schermata dell'app (FASE-2 §3, §4).

Radice dell'app: due sole tessere grandi, "Nuovo profilo" e "Chi si allena oggi?"
(rinominate da "Nuovo profilo"/"Profili salvati" il 3 settembre 2026, richiesta
di Riccardo -- il nome interno resta "profilo", vedi core/profili.py), piu' il
pulsante dell'educatrice "Impostazioni" in basso. La scelta e la gestione dei
singoli profili (compresa la cancellazione di quelli obsoleti da parte
dell'educatrice) vivono dentro "Profili salvati" (ui/scena_profili_salvati).
Il pulsante "Crediti", tolto lo stesso giorno, e' diventato una riga fissa
in fondo alla schermata (vedi `_disegna_credito` piu' sotto).
Navigazione con frecce/Tab o mouse, annuncio sonoro a ogni cambio di focus.

In cima non c'e' piu' la domanda "Chi gioca oggi?" ma il NOME del software,
"Il sentiero delle dita", col sottotitolo che dice a cosa serve. Il sottotitolo
e' solo una scritta: non e' selezionabile e non viene letto a voce.

Grafica (Fase 3): al posto del "+" e delle tre barrette da menu hamburger --
convenzioni d'interfaccia adulte, illeggibili per un bambino di 6 anni -- due
soggetti illustrati del tema montagna, ricalcati da `assets/grafica/home.svg`:
una marmotta con lo zaino che saluta (si parte) e un segnavia CAI (l'elenco dei
sentieri gia' battuti). I colori arrivano da `tema.palette_illustrazione()`:
pieni in quattro palette su cinque, ripiegati sul primario nella "Monocromatica
giallo su nero", per i bambini a cui la tinta non dice niente.
"""
from __future__ import annotations

import pygame

import config
from ui import grafica, tema, widget
from ui.menu import MenuMouseMixin
from ui.scena import Scena

# --- Asset -------------------------------------------------------------------
# Foglio con i due soggetti affiancati; i ritagli sono nello spazio del foglio
# rasterizzato a _FOGLIO_HOME (rettangoli dati da controlla_ricalco.py).
_FOGLIO_HOME = (2814, 1536)
_RITAGLI_HOME = {
    "nuovo": (300, 173, 1021, 1218),      # marmotta con lo zaino che saluta
    "profili": (1516, 124, 1204, 1266),   # segnavia con due cartelli
}
# I codici colore del ricalco non hanno significato: qui diventano ruoli. Le
# tinte sotto l'1% sono frange di antialiasing del vettorializzatore e vanno
# sullo stesso ruolo della tinta vicina, mai su un ruolo proprio.
_RUOLI_HOME = {
    "#090504": "tratto", "#26100d": "tratto", "#676159": "tratto",
    "#432018": "tratto", "#7f6955": "tratto", "#9b7756": "tratto",
    "#f921e1": "tratto",
    "#a75c24": "pelo",
    "#e3a56a": "pelo_chiaro",
    "#b03527": "accento",   # zaino della marmotta E punte del segnavia
    "#556065": "legno",     # palo del segnavia
}


# Voci che in fondo alla schermata sono pulsanti dell'educatrice, non tessere
# illustrate: etichetta scritta a schermo e slug della clip vocale.
_BOTTONI = {"impostazioni": "Impostazioni"}

# Le due tessere. Pubblico: `tests/test_scena_profili.py` misura queste stesse
# stringhe, invece di riscriverle nel test.
NOMI_TESSERA = {"nuovo": "Nuovo profilo", "profili": "Chi si allena oggi?"}


class ScenaProfili(MenuMouseMixin, Scena):
    SUONO_FOCUS = "profilo_focus"

    def __init__(self, app):
        super().__init__(app)
        self.selezione = 0
        # Due tessere + il pulsante dell'educatrice in fondo.
        self.voci = [("nuovo", None), ("profili", None), ("impostazioni", None)]
        self._misura = None   # (dimensione schermo, palette) per cui i disegni sono pronti
        self._disegni: dict[str, pygame.Surface] = {}

    def entra(self) -> None:
        # Protetta: il nome del software non si fa tagliare a meta' dall'etichetta
        # della tessera su cui il puntatore si trova per caso.
        self.app.suoni.annuncia("il_sentiero_delle_dita", fallback="cambio_schermata",
                                protetta=True)
        if self.app.profili_corrotti:
            self.app.suoni.riproduci("errore")

    # --- eventi --------------------------------------------------------------
    def gestisci_evento(self, evento: pygame.event.Event) -> None:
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
        tipo, _ = self.voci[indice]
        return {"nuovo": "nuovo_profilo", "profili": "chi_si_allena_oggi",
                "impostazioni": "impostazioni"}[tipo]

    def _attiva(self) -> None:
        tipo, _ = self.voci[self.selezione]
        if tipo == "nuovo":
            from ui.scena_crea_profilo import ScenaCreaProfilo

            self.app.push(ScenaCreaProfilo(self.app))
        elif tipo == "profili":
            from ui.scena_profili_salvati import ScenaProfiliSalvati

            self.app.push(ScenaProfiliSalvati(self.app))
        elif tipo == "impostazioni":
            from ui.scena_impostazioni import ScenaImpostazioni

            self.app.push(ScenaImpostazioni(self.app))

    # --- layout condiviso (disegno + mouse) ----------------------------------
    def _zone(self, size):
        larghezza, altezza = size
        zone = []
        # Due tessere quadrate affiancate.
        tessere = [i for i, (t, _) in enumerate(self.voci) if t not in _BOTTONI]
        colonne = len(tessere)
        area_top = int(altezza * 0.26)
        cella_w = int(larghezza * 0.9 / colonne)
        lato = int(min(cella_w, int(altezza * 0.52)) * 0.86)
        x0 = (larghezza - cella_w * colonne) // 2
        for pos, i in enumerate(tessere):
            rect = pygame.Rect(0, 0, lato, lato)
            rect.center = (x0 + pos * cella_w + cella_w // 2, area_top + lato // 2)
            zone.append((rect, i))
        # Il/i pulsante/i dell'educatrice in fondo, affiancati e centrati (oggi
        # uno solo, "Impostazioni": la formula regge comunque N bottoni).
        bottoni = [i for i, (t, _) in enumerate(self.voci) if t in _BOTTONI]
        larg = int(larghezza * config.LARGHEZZA_BOTTONE_HOME)
        gap = int(larghezza * config.GAP_BOTTONI_HOME)
        alt = int(altezza * config.ALTEZZA_BOTTONE_HOME)
        cy = int(altezza * config.CENTRO_Y_BOTTONI_HOME)
        totale = larg * len(bottoni) + gap * (len(bottoni) - 1)
        bx = (larghezza - totale) // 2
        for pos, i in enumerate(bottoni):
            rect = pygame.Rect(0, 0, larg, alt)
            rect.center = (bx + pos * (larg + gap) + larg // 2, cy)
            zone.append((rect, i))
        return zone

    # --- asset ---------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        """Ritaglia e scala le illustrazioni (una volta per schermo e colori).

        `tema.chiave_illustrazione()` sta nella chiave perche' passare alla
        palette monocromatica cambia i colori del ricalco; le quattro palette a
        colori condividono la stessa chiave e quindi una sola rasterizzazione.
        `grafica.foglio` tiene la sua cache sulla stessa chiave, quindi tornare
        a una combinazione gia' vista non ricalcola.
        """
        chiave = (size, tema.chiave_illustrazione())
        if self._misura == chiave:
            return
        P = tema.palette_illustrazione()
        pezzi = grafica.foglio(
            "home.svg", _RUOLI_HOME, P, _RITAGLI_HOME, _FOGLIO_HOME,
            chiave_palette=tema.chiave_illustrazione(),
            # Il ricalco ha tolto il bianco ovunque: occhi, denti e faccia dei
            # cartelli sono aree chiuse trasparenti da richiudere.
            con_fori=tuple(_RITAGLI_HOME), colore_fori=P["bianco"],
        )
        lato = self._lato_illustrazione(size)
        self._disegni = {n: grafica.scala_ad_altezza(img, lato) for n, img in pezzi.items()}
        self._misura = chiave

    def _lato_illustrazione(self, size) -> int:
        rect = self._zone(size)[0][0]
        return int(rect.width * config.FRAZIONE_ILLUSTRAZIONE_TESSERA)

    # --- disegno -------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        superficie.fill(tema.COLORE_SFONDO)
        larghezza, altezza = superficie.get_size()
        self._prepara_asset((larghezza, altezza))
        # Il titolo e' lungo: si misura invece di fidarsi di font_titolo, cosi' a
        # 1280x720 non puo' sbordare dai lati.
        fascia = pygame.Rect(0, 0, int(larghezza * config.FRAZIONE_LARGHEZZA_TITOLO_HOME),
                             self.app.font_titolo.get_height())
        widget.disegna_testo_centrato(
            superficie, config.TITOLO_FINESTRA,
            widget.font_nel_riquadro(fascia, config.TITOLO_FINESTRA, frazione=1.0),
            tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_TITOLO_HOME)),
        )
        # Sottotitolo: dice a cosa serve il programma. NON e' una voce di menu --
        # non ha zona, non prende il focus e non viene mai letto a voce.
        widget.disegna_testo_centrato(
            superficie, config.SOTTOTITOLO_APP, self.app.font_piccolo,
            tema.COLORE_PRIMARIO,
            (larghezza // 2, int(altezza * config.CENTRO_Y_SOTTOTITOLO_HOME)),
        )
        if self.app.profili_corrotti:
            y_avviso = int(altezza * config.CENTRO_Y_AVVISO_HOME)
            widget.disegna_testo_centrato(
                superficie, "Un profilo danneggiato e' stato messo da parte",
                self.app.font_piccolo, tema.COLORE_ERRORE, (larghezza // 2, y_avviso),
            )
        self._disegna_credito(superficie, (larghezza, altezza))
        for rect, i in self._zone((larghezza, altezza)):
            tipo, _ = self.voci[i]
            if tipo in _BOTTONI:
                widget.disegna_pulsante(
                    superficie, rect, _BOTTONI[tipo], self.app.font_corpo,
                    selezionato=(i == self.selezione),
                )
            else:
                self._disegna_tessera(superficie, rect, tipo, i == self.selezione)

    def _disegna_tessera(self, superficie, rect, tipo, selezionato) -> None:
        P = tema.palette_illustrazione()
        cy = rect.top + int(rect.height * config.CENTRO_PANNELLO_TESSERA)
        # Pannello chiaro sotto l'illustrazione: da' al contorno nero qualcosa su
        # cui mordere quando i colori sono pieni. Nelle palette monocromatiche
        # pannello e contorno valgono il colore di sfondo, quindi spariscono da
        # soli e la tessera resta identica a prima: nessun ramo da tenere in piedi.
        larg_f, alt_f = config.FRAZIONE_PANNELLO_TESSERA
        pannello = pygame.Rect(0, 0, int(rect.width * larg_f), int(rect.height * alt_f))
        pannello.center = (rect.centerx, cy)
        pygame.draw.rect(superficie, P["fondo_tessera"], pannello, border_radius=12)
        pygame.draw.rect(superficie, P["tratto"], pannello, width=4, border_radius=12)

        pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, rect, width=3, border_radius=12)
        if selezionato:
            widget.disegna_focus(superficie, rect, raggio=14)
        disegno = self._disegni[tipo]
        superficie.blit(disegno, disegno.get_rect(center=(rect.centerx, cy)))
        widget.disegna_testo_centrato(
            superficie, NOMI_TESSERA[tipo], self.font_etichetta_tessera(rect),
            tema.COLORE_PRIMARIO,
            (rect.centerx, rect.bottom - int(rect.height * 0.13)),
        )

    def font_etichetta_tessera(self, rect: pygame.Rect) -> pygame.font.Font:
        """Il corpo dell'etichetta sotto l'illustrazione: UNO SOLO per tutte e due.

        "Chi si allena oggi?" non ci sta a `font_corpo` -- misurata il 10
        settembre 2026: 519 px contro i 482 della tessera a 1920x1080, 348
        contro 321 a 1280x720 -- quindi si misura invece di stimarla, come gia'
        fa il titolo della home.

        Il corpo e' il PIU' PICCOLO dei due perche' le tessere stanno
        affiancate: misurando ognuna per conto suo, "Nuovo profilo" resterebbe
        grande accanto a una vicina rimpicciolita, e la differenza si vedrebbe.
        L'altezza della fascia e' quella di `font_corpo`, quindi il corpo non
        puo' mai CRESCERE rispetto a prima: la larghezza morde e basta.
        """
        fascia = pygame.Rect(0, 0,
                             int(rect.width * config.FRAZIONE_LARGHEZZA_ETICHETTA_TESSERA),
                             self.app.font_corpo.get_height())
        return min((widget.font_nel_riquadro(fascia, nome, frazione=1.0)
                    for nome in NOMI_TESSERA.values()),
                   key=lambda f: f.get_height())

    def _disegna_credito(self, superficie, size) -> None:
        """Riga fissa che sostituisce il pulsante "Crediti" (tolto il 3
        settembre 2026). Stesso trattamento del sottotitolo: SOLO una scritta,
        non selezionabile e non letta a voce.

        E' una frase lunga (nome, cognome e indirizzo): si misura come il
        titolo invece di fidarsi di font_piccolo, cosi' a 1280x720 non sbordi.
        """
        larghezza, altezza = size
        # Il tetto d'altezza sta SOTTO font_piccolo (0.72x): e' una riga sola,
        # fitta contro il bordo inferiore dello schermo sotto "Impostazioni",
        # non ha lo spazio di un sottotitolo qualunque.
        alt_max = int(self.app.font_piccolo.get_height() * 0.72)
        fascia = pygame.Rect(0, 0, int(larghezza * 0.92), alt_max)
        font = widget.font_nel_riquadro(fascia, config.TESTO_CREDITO_HOME, frazione=1.0)
        widget.disegna_testo_centrato(
            superficie, config.TESTO_CREDITO_HOME, font,
            tema.COLORE_PRIMARIO, (larghezza // 2, int(altezza * config.CENTRO_Y_CREDITO_HOME)),
        )
