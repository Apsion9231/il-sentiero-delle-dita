"""Tastiera virtuale ISO italiana, disegnata con pygame.draw.

La GEOMETRIA non sta piu' qui: viene da `dati/tastiera_iso.json` tramite
core/tastiera.py (63 tasti, posizione e larghezza in unita'-tasto, serigrafie,
diteggiatura). Questo modulo fa due cose sole: converte le unita'-tasto in pixel
dentro il riquadro che la scena gli passa, e disegna.

Cosa cambia rispetto al layout costruito a mano della Fase 2:

- **stagger ISO reale** (righe rientrate di 1.5u / 1.75u / 2.25u) invece di
  quattro righe allineate a sinistra;
- **riga inferiore vera**: CTRL, ALT, barra spaziatrice, ALT GR, i tasti Windows
  e il menu. La barra spaziatrice non ha piu' una riga tutta sua;
- **tre serigrafie per tasto** (base, MAIUSC, Alt Gr), come su una tastiera vera:
  senza, i simboli delle lezioni 33+ non si trovavano da nessuna parte;
- **Backspace** al posto del vecchio CANC, che portava il nome di un tasto che
  fisicamente sta altrove.

`rect` e' lo spazio DISPONIBILE, non una forma da riempire: il passo e' uno solo
(orizzontale = verticale) e il blocco si centra, cosi' la tastiera non si deforma
in nessuna scena.

Codifica visiva (sempre coppia colore + forma, mai solo colore):
  - tasto normale      -> contorno primario, serigrafie primario su sfondo;
  - tasto senza dito   -> contorno BLOCCATO (Windows, menu: sono li' solo perche'
    la geometria torni, non si premono mai);
  - tasto evidenziato  -> riempimento pieno EVIDENZA, serigrafie nel colore di sfondo;
  - tasto bersaglio    -> come evidenziato + bordo ingrossato.
"""
from __future__ import annotations

import pygame

import config
from core import tastiera as _tastiera
from ui import tema

# Ri-esportati: le scene e le mani parlano per codice di tasto, non per carattere.
CODICE_SPAZIO = _tastiera.CODICE_SPAZIO
CODICE_ALTGR = _tastiera.CODICE_ALTGR

# Serigrafie gia' renderizzate e RITAGLIATE sull'inchiostro (chiave: testo, corpo,
# colore, palette, font). Senza cache sarebbero fino a 189 render per fotogramma
# -- tre livelli per 63 tasti -- contro i 51 di prima; ritagliate perche'
# l'ancoraggio agli angoli del tasto sia sull'inchiostro e non sull'interlinea.
# Il FONT sta nella chiave perche' l'educatrice lo puo' cambiare a runtime
# (Impostazioni -> Carattere): senza, le serigrafie resterebbero nel font vecchio.
_glifi: dict[tuple, pygame.Surface] = {}


def _glifo(testo: str, px: int, colore) -> pygame.Surface:
    chiave = (testo, px, tuple(colore[:3]), tema.PALETTE_CORRENTE, tema.FONT_CORRENTE)
    pronto = _glifi.get(chiave)
    if pronto is None:
        img = tema.crea_font(px).render(testo, True, colore)
        ritaglio = img.get_bounding_rect()
        pronto = img.subsurface(ritaglio).copy() if ritaglio.width and ritaglio.height else img
        if len(_glifi) > 900:  # cambio di risoluzione o di palette: si riparte
            _glifi.clear()
        _glifi[chiave] = pronto
    return pronto


def _posa(glifi, corpi, kr: pygame.Rect, colore) -> list[tuple[pygame.Surface, pygame.Rect]]:
    """Ogni serigrafia del tasto `kr` col suo corpo, e dove va: `principale` al
    centro, `base` in basso a sinistra, `maiusc` in alto a sinistra, `altgr` in
    basso a destra. La usano il disegno e la misura dei corpi, che cosi' non
    possono dire due cose diverse."""
    margine = round(kr.height * config.MARGINE_SERIGRAFIA) + config.BORDO_TASTO_PX
    posati = []
    for (ruolo, testo), px in zip(glifi, corpi):
        img = _glifo(testo, px, colore)
        if ruolo == "principale":
            pos = img.get_rect(center=kr.center)
        elif ruolo == "base":
            pos = img.get_rect(bottomleft=(kr.left + margine, kr.bottom - margine))
        elif ruolo == "maiusc":
            pos = img.get_rect(topleft=(kr.left + margine, kr.top + margine))
        else:
            pos = img.get_rect(bottomright=(kr.right - margine, kr.bottom - margine))
        posati.append((img, pos))
    return posati


# I corpi delle serigrafie di ogni tasto, MISURATI (24 ottobre 2026). Il corpo
# del 100 % (config.FRAZIONE_FONT_SERIGRAFIA) era tarato sull'inchiostro di
# Liberation, ma con Luciole i simboli impilati si accavallavano: "!" sul "1",
# "(" dentro l'"8", l'accento della "é" sulla "è", la "|" attraverso la "\"
# (fino a 15 px sul tasto da 101). Un po' anche con Liberation, sulla "|".
# Rimpicciolire TUTTE le serigrafie per colpa di pochi tasti avrebbe tolto un
# quinto alle lettere; cosi' scende solo il tasto che ne ha bisogno, e di quanto
# basta. Chiave: tutto cio' che decide la misura (il colore no: l'inchiostro e'
# lo stesso). Il valore e' una tupla nuova per voce, come vuole la sentinella
# delle chiavi di cache (tests/sentinella_cache.py), che riconosce le voci per
# identita'.
_CORPI_TASTO: dict[tuple, tuple[int, ...]] = {}


def corpi_serigrafie(glifi, dimensione: tuple[int, int], corpo: int,
                     corpi_relativi: dict) -> tuple[int, ...]:
    """Il corpo di ogni serigrafia di un tasto grande `dimensione`, in ordine.

    Parte da `corpo` (il 100 %) per i ruoli coi loro corpi relativi, e scende di
    un pixel alla volta finche' l'inchiostro di ogni coppia di serigrafie resta
    staccato di almeno `config.SPAZIO_SERIGRAFIE` del lato. Un tasto con una sola
    incisione (le lettere) non scende mai.
    """
    glifi = tuple(glifi)
    chiave = (glifi, tuple(dimensione), corpo, tuple(sorted(corpi_relativi.items())),
              tema.FONT_CORRENTE)
    pronti = _CORPI_TASTO.get(chiave)
    if pronti is None:
        kr = pygame.Rect((0, 0), dimensione)
        spazio = max(2, round(kr.height * config.SPAZIO_SERIGRAFIE))
        while True:
            pronti = tuple(max(8, int(corpo * corpi_relativi.get(ruolo, 1.0)))
                           for ruolo, _ in glifi)
            if corpo <= 8 or not _si_toccano(glifi, pronti, kr, spazio):
                break
            corpo -= 1
        if len(_CORPI_TASTO) > 900:  # come _glifi: cambio di misura o di font
            _CORPI_TASTO.clear()
        _CORPI_TASTO[chiave] = pronti
    return pronti


def _si_toccano(glifi, corpi, kr: pygame.Rect, spazio: int) -> bool:
    """True se l'inchiostro di due serigrafie sta a meno di `spazio` px.

    Si misura sull'inchiostro vero, non sui rettangoli: "|" e "\\" hanno i
    rettangoli accavallati anche quando i tratti non si toccano. Ogni maschera
    si allarga di `spazio` in tutte le direzioni (la convoluzione con un
    quadrato pieno) e si guarda se tocca l'altra."""
    if len(glifi) < 2:
        return False
    posati = [(pygame.mask.from_surface(img, 1), pos)
              for img, pos in _posa(glifi, corpi, kr, (255, 255, 255))]
    quadrato = pygame.mask.Mask((2 * spazio + 1, 2 * spazio + 1), fill=True)
    for n, (maschera, pos) in enumerate(posati):
        larga = maschera.convolve(quadrato)
        for altra, pos_altra in posati[n + 1:]:
            if larga.overlap(altra, (pos_altra.x - pos.x + spazio,
                                     pos_altra.y - pos.y + spazio)):
                return True
    return False


def _sagoma_a_L(superficie: pygame.Surface, alto: pygame.Rect,
                basso: pygame.Rect, raggio: int, colore) -> None:
    """Riempie la sagoma dell'INVIO a L: due rettangoli arrotondati e un ponte.

    Il ponte copre il gap fra le due file -- senza, il tasto si vedrebbe tagliato
    a meta' -- e si ferma a `raggio` dal bordo alto e da quello basso, cosi' i
    quattro angoli esterni restano quelli arrotondati dei due rettangoli. I suoi
    angoli vivi cadono tutti su spigoli interni, dove non si vedono.

    Si disegna con `pygame.draw`, che SCRIVE i pixel invece di comporli: passando
    un colore con alfa zero la sagoma si svuota, ed e' cosi' che si ricava il
    contorno di un tasto spento.
    """
    if alto.width <= 0 or basso.width <= 0:
        return
    pygame.draw.rect(superficie, colore, alto, border_radius=raggio)
    pygame.draw.rect(superficie, colore, basso, border_radius=raggio)
    cima, fondo = alto.top + raggio, basso.bottom - raggio
    if fondo > cima:
        pygame.draw.rect(superficie, colore,
                         pygame.Rect(basso.left, cima, basso.width, fondo - cima))


class TastieraVirtuale:
    def __init__(self) -> None:
        # Memo dell'ultima disposizione calcolata. Senza, la ricalcolerebbero
        # disegna, tasto_a e le mani: 3-4 volte per fotogramma.
        self._memo: tuple[tuple, list[tuple[str, pygame.Rect]]] | None = None

    @property
    def tastiera(self) -> _tastiera.Tastiera:
        """La geometria in uso, riletta a ogni accesso invece che all'__init__.

        Costa un `lru_cache` hit e toglie di mezzo tutta una classe di bug:
        l'educatrice puo' cambiare geometria a runtime (Impostazioni ->
        Tastiera), e un'istanza che si fosse tenuta la tastiera vecchia
        disegnerebbe l'Invio di un'altra tastiera senza che niente cada.
        """
        return _tastiera.carica()

    # --- geometria -----------------------------------------------------------
    def passo(self, rect: pygame.Rect) -> float:
        """Passo fra i centri di due tasti da 1u, in pixel. Uguale nei due assi."""
        return min(rect.width / self.tastiera.larghezza_u,
                   rect.height / self.tastiera.altezza_u)

    def disposizione(self, rect: pygame.Rect) -> list[tuple[str, pygame.Rect]]:
        """Lista (codice tasto, rettangolo) per ogni tasto dentro `rect`."""
        # La GEOMETRIA sta nella chiave insieme al rettangolo: l'educatrice la
        # puo' cambiare a runtime, e senza si continuerebbe a disegnare la
        # disposizione vecchia dentro un rettangolo identico. E' la trappola gia'
        # sanata due volte su `grafica.foglio` -- il pezzo sbagliato disegnato in
        # silenzio, che non fa cadere niente.
        chiave = (rect.left, rect.top, rect.width, rect.height,
                  _tastiera.TASTIERA_CORRENTE)
        if self._memo is not None and self._memo[0] == chiave:
            return self._memo[1]

        tastiera = self.tastiera
        passo = self.passo(rect)
        lato = passo * tastiera.frazione_lato
        gap = passo - lato
        larg_blocco = tastiera.larghezza_u * passo - gap
        alt_blocco = tastiera.altezza_u * passo - gap
        x0 = rect.left + (rect.width - larg_blocco) / 2
        y0 = rect.top + (rect.height - alt_blocco) / 2

        tasti = [
            (t.codice, pygame.Rect(
                round(x0 + t.x * passo),
                round(y0 + t.riga * passo),
                round(t.larghezza * passo - gap),
                round(lato),
            ))
            for t in tastiera.tasti
        ]
        self._memo = (chiave, tasti)
        return tasti

    def rettangoli(self, rect: pygame.Rect) -> dict[str, pygame.Rect]:
        """Stessa disposizione, indicizzata per codice del tasto.

        E' l'aggancio che serve alle mani (ui/mani.py): le nocche stanno sotto il
        tasto di riposo di ogni dito, quindi le mani seguono la tastiera da sole.
        """
        return dict(self.disposizione(rect))

    def tasto_a(self, rect: pygame.Rect, pos) -> str | None:
        """Codice del tasto sotto la posizione `pos`, o None."""
        for codice, kr in self.disposizione(rect):
            if kr.collidepoint(pos):
                return codice
        return None

    def codici_di(self, caratteri) -> set[str]:
        """Codici dei tasti che producono quei caratteri (per `evidenziati`).

        Maiuscola e minuscola cadono sullo stesso tasto, quindi la traduzione non
        e' uno a uno: e' il motivo per cui le scene non possono passare caratteri.
        """
        return self.tastiera.codici_di(caratteri)

    def carattere_a(self, rect: pygame.Rect, pos) -> str | None:
        """Carattere base del tasto sotto `pos` (per il clic che salta a lezione)."""
        codice = self.tasto_a(rect, pos)
        if codice is None:
            return None
        tasto = self.tastiera.tasto(codice)
        return tasto.base if tasto and tasto.bersagliabile else None

    # --- disegno -------------------------------------------------------------
    def disegna(
        self,
        superficie: pygame.Surface,
        rect: pygame.Rect,
        font: pygame.font.Font,
        *,
        evidenziati: set[str] = frozenset(),
        bersaglio: str | None = None,
    ) -> None:
        """Disegna la tastiera. `evidenziati` e `bersaglio` sono CODICI di tasto."""
        raggio = config.RAGGIO_TASTO_PX
        # L'INVIO a L e' UN tasto solo anche se nei dati sta come due: si disegna
        # a parte, come un poligono unico. Disegnandone i due rettangoli si
        # vedeva il gap che li separa, cioe' due tasti INVIO invece di uno.
        composto = self.tastiera.codici_invio if len(self.tastiera.codici_invio) > 1 else ()
        for codice, kr in self.disposizione(rect):
            if codice in composto:
                continue
            tasto = self.tastiera.tasto(codice)
            acceso = codice in evidenziati or codice == bersaglio
            if acceso:
                pygame.draw.rect(superficie, tema.COLORE_EVIDENZA, kr, border_radius=raggio)
                spess = config.BORDO_BERSAGLIO_PX if codice == bersaglio else config.BORDO_TASTO_PX
                pygame.draw.rect(superficie, tema.COLORE_PRIMARIO, kr,
                                 width=spess, border_radius=raggio)
                colore = tema.COLORE_SFONDO
            else:
                # I tasti senza dito (Windows, menu) non si premono mai: stanno
                # li' perche' la geometria della tastiera vera torni.
                colore = tema.COLORE_BLOCCATO if tasto.dito is None else tema.COLORE_PRIMARIO
                pygame.draw.rect(superficie, colore, kr,
                                 width=config.BORDO_TASTO_PX, border_radius=raggio)
            if tasto.stile == "speciale":
                if tasto.etichetta:
                    self._etichetta(superficie, kr, tasto.etichetta, colore)
            else:
                self._serigrafie(superficie, kr, tasto, colore, font)

        if composto:
            self._disegna_composto(superficie, rect, composto, evidenziati, bersaglio)

    def _disegna_composto(self, superficie, rect, codici, evidenziati, bersaglio) -> None:
        """L'INVIO a L: un tasto solo, disegnato come un poligono unico.

        Nei dati sta come DUE tasti, uno per riga, e deve restarci -- servono a
        sapere dove il mignolo arriva e quale meta' accendere. Ma a schermo sono
        un tasto solo: disegnandoli come due rettangoli si vedeva in mezzo il gap
        che separa ogni tasto dal vicino, e la tastiera mostrava due INVIO.

        Il poligono si costruisce dai rettangoli VERI, non da coordinate scritte
        a mano: cosi' regge a qualunque risoluzione e a un eventuale ricalcolo
        della geometria. La gamba bassa dell'INVIO ISO e' rientrata a sinistra
        (1.25u contro 1.5u), ed e' proprio quel rientro a fare la L.
        """
        posti = self.rettangoli(rect)
        alto, basso = sorted((posti[c] for c in codici), key=lambda r: r.top)
        unione = alto.union(basso)
        acceso = bersaglio in codici or any(c in evidenziati for c in codici)
        spess = (config.BORDO_BERSAGLIO_PX if bersaglio in codici
                 else config.BORDO_TASTO_PX)
        colore = tema.COLORE_SFONDO if acceso else tema.COLORE_PRIMARIO

        # Il contorno si ottiene disegnando la sagoma DUE VOLTE su una superficie
        # propria -- piena, poi svuotata di uno spessore -- invece che con un
        # poligono a spessore. Costa una superficie in piu' e in cambio gli
        # angoli restano ARROTONDATI come su ogni altro tasto: con un poligono
        # sarebbero vivi, e l'unico tasto spigoloso della tastiera si nota.
        strato = pygame.Surface(unione.size, pygame.SRCALPHA)
        a = alto.move(-unione.left, -unione.top)
        b = basso.move(-unione.left, -unione.top)
        _sagoma_a_L(strato, a, b, config.RAGGIO_TASTO_PX, tema.COLORE_PRIMARIO)
        _sagoma_a_L(
            strato,
            a.inflate(-2 * spess, -2 * spess), b.inflate(-2 * spess, -2 * spess),
            max(1, config.RAGGIO_TASTO_PX - spess),
            tema.COLORE_EVIDENZA if acceso else (0, 0, 0, 0),
        )
        superficie.blit(strato, unione.topleft)
        # L'etichetta una volta sola, nella gamba bassa: e' la fila di riposo,
        # cioe' dove l'occhio cade. Scriverla in tutte e due le meta' era l'altra
        # meta' del difetto.
        etichetta = self.tastiera.tasto(codici[0]).etichetta
        if etichetta:
            self._etichetta(superficie, basso, etichetta, colore)

    def _serigrafie(self, superficie, kr: pygame.Rect, tasto, colore,
                    font: pygame.font.Font) -> None:
        """Stampa i glifi che il file dei dati ha gia' scelto, e nient'altro.

        Ogni ruolo ha il suo posto sul tasto: `principale` al centro (i tasti
        lettera portano UNA sola incisione, la maiuscola, come una tastiera vera),
        `base` in basso a sinistra, `maiusc` in alto a sinistra, `altgr` in basso
        a destra. I corpi relativi vengono dal file, non da qui.
        """
        corpo = min(int(kr.height * config.FRAZIONE_FONT_SERIGRAFIA), font.get_height())
        corpi = corpi_serigrafie(tasto.glifi, kr.size, corpo, self.tastiera.corpi_relativi)
        for img, pos in _posa(tasto.glifi, corpi, kr, colore):
            superficie.blit(img, pos)

    def _etichetta(self, superficie, kr: pygame.Rect, testo: str, colore) -> None:
        """Parola centrata (TAB, MAIUSC, INVIO...), rimpicciolita finche' ci sta.

        Il Backspace fa eccezione: la sua freccia e' disegnata, non scritta,
        perche' Atkinson Hyperlegible non ha il glifo U+2190 e uscirebbe un
        riquadro vuoto (stesso motivo per cui esiste widget.disegna_freccia).
        """
        if testo == "←":
            _freccia_sinistra(superficie, kr.center, int(kr.height * 0.42), colore)
            return
        px = max(8, int(kr.height * config.FRAZIONE_FONT_ETICHETTA_TASTO))
        while px > 8 and tema.crea_font(px).size(testo)[0] > kr.width * 0.86:
            px -= 2
        img = _glifo(testo, px, colore)
        superficie.blit(img, img.get_rect(center=kr.center))


def _freccia_sinistra(superficie, centro, altezza: int, colore) -> None:
    cx, cy = centro
    h = max(8, altezza)
    w = int(h * 1.1)
    pygame.draw.polygon(superficie, colore, [
        (cx - w // 2, cy), (cx + w // 2, cy - h // 2), (cx + w // 2, cy + h // 2),
    ])
