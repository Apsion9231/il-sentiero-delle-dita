"""Gioco "L'ululato del lupo" (Fase 3, tema montagna) — nono minigioco.

Il lupo del terzo gioco (`giochi/lupo.py`) torna qui in una scena diversa: seduto
su una cresta di notte, ulula verso uno spazio vuoto nel cielo. Il bambino digita
lettere; ogni lettera esatta scopre un pezzo di luna in piu' — una vera falce
crescente, non uno spicchio a fetta di torta ("vedersi uno spicchio di luna" e' il
modo italiano di dire "una falce di luna"). A `config.LUNA_TRAGUARDO` lettere la
luna e' piena e parte l'ululato di ricompensa, il suono piu' forte di tutta l'app
(richiesta esplicita di Riccardo, 6 settembre 2026).

**Il bersaglio e' la luna stessa, non una creatura che si sposta.** Non ci sono
posizioni multiple da scegliere come nell'aquila o nella pesca: la luna sta
SEMPRE nello stesso punto (`config.LUNA_CENTRO`). A muoversi e' solo il
CARTELLINO della lettera, che alterna fra due posizioni fisse a sinistra della
luna (mai sovrapposto a lei, mai nello stesso punto due volte di fila) --
richiesta di Riccardo, per non far comparire la lettera sempre nello stesso
posto. Come nel pulcino dell'aquila, la posizione cambia solo quando la lettera
viene INDOVINATA: su errore o scadenza il cartellino resta dov'era, cosi' il
bambino puo' riprovare senza cercarlo altrove.

**La ricompensa si ascolta guardando il lupo, non la tabella dei punti.** A luna
piena la partita non salta ai risultati: passa per una fase "ululato" che tiene a
schermo esattamente la scena di gioco (lupo, luna piena, monti) finche' la clip
non e' finita, e solo allora mostra il riepilogo (richiesta di Riccardo, 6
settembre 2026). L'attesa e' la durata VERA del file (`suoni.durata_evento`) piu'
`config.LUNA_ULULATO_CODA_S`, con un minimo per le macchine mute: cambiare la
clip ritara la schermata da se'. Nessun tasto la salta. A ululato finito, e solo
li', la voce dice "Nuovo record!" se il record e' caduto (`_fine_ululato`): il
complimento parlato degli altri nove a luna piena resta escluso apposta.

**Resta nel quartetto "difficile"** insieme a orso, lupo e aquila (confermato da
Riccardo): un errore o una scadenza costano una vita, a vite zero la partita
finisce senza ricompensa (nessun ululato, luna ferma a quanto rivelato). Il
bersaglio e' fermo mentre la lettera e' leggibile — stesso principio degli
altri otto: un timer invisibile (`tempo_visibile_s`), il cartellino a piena
leggibilita' che sparisce di colpo, mai un conto alla rovescia.

**La luna cresce con un terminatore geometrico, non con asset nuovi.** La
tecnica e' quella delle fasi lunari vere: due semi-ellissi che si spostano da un
bordo all'altro del disco al crescere della frazione rivelata (`_maschera_fase`
qui sotto). Un solo disco piatto (`lupo_luna_disco.svg`, senza crateri sopra i
14 gia' disegnati) regge tutte le 21 fasi (0..20 lettere), niente da
vettorializzare in piu'.

Grafica: due fogli. `lupo_luna_notte.svg` (la scena intera: lupo, monti, abeti,
cielo notturno, ritagliata sul fondo per lasciare piu' cielo — vedi
`config.LUNA_FOGLIO_NOTTE`) e `lupo_luna_disco.svg` (il disco lunare, un solo
soggetto). Dal 30 ottobre 2026 il cielo e' in un blu solo, e molto scuro, perche'
il lupo se ne stacchi (vedi `_RUOLI_NOTTE` e `ui/tema.py`). Dal 7 novembre 2026
il lupo e' BIANCO coi bordi neri e il pelo grigio chiarissimo (terzo ricalco).
"""
from __future__ import annotations

import random

import pygame

import config
from audio.suoni import slugs_lettera
from core import profili
from giochi.gioco_base import GiocoBase, disegna_pronti
from ui import grafica, tema, widget

# Nome sotto cui il record di questo gioco sta nel profilo (vedi core/profili.py).
# NON "lupo": e' gia' la chiave di `TracceLupo` (terzo gioco).
NOME_GIOCO = "luna"
# Titolo leggibile: pagina Record giochi, card della schermata di scelta e testo
# della sua clip vocale.
TITOLO_GIOCO = "L'ululato del lupo"
# Animale protagonista, per la card della schermata di scelta. E' un id di
# ui.avatar.AVATAR_DISEGNI: qui e' lecito riusare "lupo" (gia' avatar del terzo
# gioco) perche' CARD_GIOCO sotto da' a questo gioco un'illustrazione dedicata,
# diversa dall'avatar semplice (stessa ricetta di orso/pesca).
AVATAR_GIOCO = "lupo"
# Illustrazione dedicata della card: la luna piena con la sagoma del lupo che
# ulula davanti. La ricetta sta in ui/scena_scelta_gioco.py::_CARD_DEDICATE.
CARD_GIOCO = "lupo_luna"

_VELOCITA_ORDINE = ["lento", "medio", "veloce"]
_VELOCITA_ETICHETTE = {"lento": "Lento", "medio": "Medio", "veloce": "Veloce"}

# --- Asset ---------------------------------------------------------------------
_FOGLIO_NOTTE = "lupo_luna_notte.svg"
_FOGLIO_NOTTE_MISURA = (2750, 1536)
_RITAGLI_NOTTE = {"notte": (0, 0, 2750, config.LUNA_FOGLIO_NOTTE[1])}
# Il foglio e' il SECONDO ricalco della scena, del 30 ottobre 2026 (E24 del piano di
# ottobre). Il primo aveva il cielo in DUE blu (`#062856`, `#0b3667`) incastrati a
# zig-zag a meta' altezza, e fra i due, nell'ordine dei livelli del ricalco, c'era il
# lupo: lungo i loro bordi traspariva il suo colore. Finche' lupo e cielo avevano la
# stessa luminosita' non si vedeva; scurendo il cielo per staccare il lupo compariva
# una fascia di ghirigori. Riccardo ha ricalcato un'immagine col cielo in un blu solo
# (`Mock Giochi/Prototipi Luna/cielo_unico.py`), e le tinte sono quelle di prima
# spostate di un'unita' da Inkscape, piu' il BIANCO (stelle e cuspidi), che ora e'
# un tracciato e non piu' un buco. Le due frange sotto l'1% non ci sono piu': erano
# gia' state fuse nell'immagine da ricalcare.
#
# I ruoli li dice il foglio a contatto (6 settembre 2026, "i colori delle montagne
# fatti male": tre ruoli su cinque stavano sul soggetto sbagliato), e i valori di
# palette restano quelli del ricalco, tranne il cielo, molto piu' scuro.
#
# TERZO ricalco, 7 novembre 2026 (l'educatrice: "poco contrasto tra il lupo e il
# cielo"; Riccardo: lupo chiaro coi bordi neri). Riccardo ha ricalcato con 9
# scansioni l'anteprima di `Mock Giochi/Prototipi Luna/lupo_pulito.py`, cioe'
# l'immagine gia' nei colori del gioco: quindi il CORPO del lupo e' nello stesso
# tracciato del bianco di stelle e cime (`neve`), e il cielo e' `#05112d`. Il pelo
# chiaro ha finalmente una tinta sua, separata dall'ombra della roccia, e dentro il
# pelo non ci sono piu' schegge d'abete. Perche' il corpo non sta piu' SOTTO i
# contorni: `note/giochi/luna.md`, 7 novembre 2026.
_RUOLI_NOTTE = {
    "#000000": "tratto",
    "#05112d": "cielo_notte",
    "#fefefe": "neve",                # stelle, cime E il corpo del lupo
    "#bac2ca": "neve_notte",
    "#939ca3": "monte_notte",
    "#879b92": "abete_notte", "#778882": "abete_notte_scuro",
    "#747c82": "roccia_notte_ombra",  # solo la roccia sotto il lupo, ora
    "#ccd1d6": "lupo_notte_pelo",     # collo, petto, muso
}

_FOGLIO_DISCO = "lupo_luna_disco.svg"
_FOGLIO_DISCO_MISURA = (2752, 1536)
_RITAGLI_DISCO = {"disco": (844, 234, 1064, 1068)}
_RUOLI_DISCO = {
    "#13110d": "tratto",
    "#f0e5d1": "luna",
    "#d6c5a7": "cratere_luna",
    "#ccbd9d": "cratere_luna_scuro",
    "#a09277": "luna_orlo",
}


def _maschera_fase(diametro: int, frazione: float) -> pygame.Surface:
    """Alpha mask della fase lunare: bianco opaco dove il disco va rivelato.

    Tecnica standard delle fasi lunari (il "terminatore" a due semi-ellissi):
    a `frazione` 0 il disco resta invisibile (luna nuova), a 1 e' rivelato per
    intero. Cresce da DESTRA (falce crescente che si allarga verso sinistra):
    il cartellino sta sempre a sinistra della luna, cosi' la parte che cresce
    per prima non gli passa mai vicino.
    """
    frazione = max(0.0, min(1.0, frazione))
    maschera = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
    if frazione <= 0.0:
        return maschera
    raggio = diametro / 2.0
    disco = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
    pygame.draw.circle(disco, (255, 255, 255, 255), (raggio, raggio), raggio)
    if frazione >= 1.0:
        return disco
    meta = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
    pygame.draw.rect(meta, (255, 255, 255, 255),
                     (raggio, 0, diametro - raggio, diametro))
    semiasse = raggio * abs(1.0 - 2.0 * frazione)
    if semiasse >= 1.0:
        ellisse = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
        pygame.draw.ellipse(ellisse, (255, 255, 255, 255), (
            raggio - semiasse, 0, semiasse * 2, diametro))
        if frazione <= 0.5:
            # Falce: la meta' MENO l'ellisse (che a frazione 0 copre tutta la
            # meta' e si restringe fino a sparire a frazione 0,5).
            meta.blit(ellisse, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        else:
            # Gibbosa: la meta' PIU' l'ellisse (che cresce da zero a
            # frazione 0,5 fino a coprire quasi tutto il disco a frazione 1).
            meta.blit(ellisse, (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
    meta.blit(disco, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return meta


class UlulatoLupo(GiocoBase):
    def __init__(self, app, numero_lezione: int):
        super().__init__(app, numero_lezione)
        pool = sorted(app.lezioni.caratteri_fino_a(numero_lezione))
        self.pool = pool or list("asdf")
        self.carattere: str | None = None
        self.posizione: int | None = None      # 0/1, quale delle due posizioni
        self.ultima_posizione: int | None = None
        self.eta_lettera = 0.0                 # secondi da quando e' comparsa
        self.tempo_spawn = 0.0
        self.corrette = 0                      # lettere indovinate, 0..LUNA_TRAGUARDO
        self.punteggio = 0
        self.vite = config.LUNA_VITE
        # "pronti" | "gioca" | "ululato" | "finito". "ululato" e' la scena del
        # lupo e della luna piena tenuta a schermo mentre suona la ricompensa.
        self.fase = "pronti"
        self.attesa_ululato = 0.0              # secondi che restano alla fase "ululato"
        self.vinta = False                     # solo per la schermata finale
        self.record_battuto = False
        self._hover_vel: int | None = None
        self._misura = None
        self._pezzi: dict[str, pygame.Surface] = {}
        self._font_lettera: pygame.font.Font | None = None
        self._maschere: dict[tuple[int, int], pygame.Surface] = {}

    def entra(self) -> None:
        # Asset pesanti (la scenografia notturna e' un foglio grande quanto
        # quelli degli altri giochi): si caricano QUI, prima di annunciare, non
        # al primo `disegna` -- altrimenti la voce della fase "pronti" parte su
        # schermata ancora vecchia (stessa correzione di giochi/parete.py).
        self._prepara_asset(self.app.schermo.get_size())
        self.app.suoni.riproduci("cambio_schermata")
        pygame.key.start_text_input()
        if self.fase == "pronti":
            self.app.suoni.annuncia(config.LUNA_SLUG_PRONTI)

    def esce(self) -> None:
        pygame.key.stop_text_input()

    # --- velocita' -------------------------------------------------------------
    def _nome_velocita(self) -> str:
        nome = self.app.impostazioni.velocita_gioco
        return nome if nome in config.LUNA_VELOCITA else config.LUNA_VELOCITA_DEFAULT

    def _preset(self) -> dict:
        return config.LUNA_VELOCITA[self._nome_velocita()]

    def _punti_lettera(self) -> int:
        return config.LUNA_PUNTI_LETTERA.get(
            self._nome_velocita(), config.LUNA_PUNTI_LETTERA[config.LUNA_VELOCITA_DEFAULT])

    def _imposta_velocita(self, nome: str) -> None:
        if nome == self.app.impostazioni.velocita_gioco:
            return
        self.salva_velocita(nome)

    # --- geometria ---------------------------------------------------------------
    def _campo(self, size) -> pygame.Rect:
        return widget.riquadro(config.LUNA_FRAZIONE_CAMPO, size)

    def _bordo(self, campo: pygame.Rect) -> int:
        return max(4, int(campo.height * 0.013))

    def _corpo_lettera(self, size) -> int:
        """Il corpo della lettera, abbassato se il carattere scelto ha nel pool
        una lettera piu' larga di `LUNA_LETTERA_LARGA_MAX` corpi (oggi solo il
        "%" di Luciole). Uno solo per tutta la partita, misurato sul pool."""
        base = tema.px_da_frazione(size[1], config.FRAZIONE_FONT_LUNA_LETTERA)
        tetto = base * config.LUNA_LETTERA_LARGA_MAX
        px = base
        while px > 8 and max(tema.crea_font(px).size(c)[0] for c in self.pool) > tetto:
            px -= 1
        return px

    def _notte_rect(self, campo: pygame.Rect) -> pygame.Rect:
        """Rettangolo della scenografia, scalata alla LARGHEZZA del campo e
        ANCORATA IN BASSO (il lupo resta a terra): stessa tecnica di
        `VoloAquila._nido_rect`. Il foglio ritagliato e' proporzionalmente piu'
        stretto del campo (aspetto ~2,13 contro ~2,17-2,37 secondo risoluzione),
        quindi l'eccedenza in alto -- gia' solo cielo -- puo' sporgere di poco
        oltre il bordo superiore: il ritaglio del campo la toglie, ed e' voluto
        (la tinta e' comunque `cielo_notte`, dipinta anche sotto: nessuna
        cucitura visibile)."""
        largo, alto = config.LUNA_FOGLIO_NOTTE
        altezza_scalata = int(campo.width * alto / largo)
        return pygame.Rect(campo.left, campo.bottom - altezza_scalata,
                           campo.width, altezza_scalata)

    def _luna_rect(self, campo: pygame.Rect) -> pygame.Rect:
        cx = campo.left + int(config.LUNA_CENTRO[0] * campo.width)
        cy = campo.top + int(config.LUNA_CENTRO[1] * campo.height)
        raggio = max(4, int(campo.height * config.LUNA_RAGGIO_FRAZIONE))
        return pygame.Rect(cx - raggio, cy - raggio, raggio * 2, raggio * 2)

    def _cartello_centro(self, campo: pygame.Rect, indice: int) -> tuple[int, int]:
        fx, fy = config.LUNA_CARTELLINO_POSIZIONI[indice]
        return (campo.left + int(fx * campo.width), campo.top + int(fy * campo.height))

    def _fascia_fondo(self, size) -> tuple[pygame.Rect, int, int, int]:
        """Riga di fondo: (banda della barra vite, x0, larg, gap) -- stessa
        ricetta di orso/lupo/aquila (barra vite e pulsanti velocita' insieme)."""
        larghezza, altezza = size
        banda = widget.riquadro(config.LUNA_FRAZIONE_BARRA_VITE, size)
        piu_lunga = max(self.app.font_piccolo.size(e)[0]
                        for e in _VELOCITA_ETICHETTE.values())
        larg = piu_lunga + int(larghezza * 0.018)
        gap = int(larghezza * 0.01)
        x0 = larghezza - int(larghezza * 0.03) - (larg * 3 + gap * 2)
        return banda, x0, larg, gap

    def _barra_vite(self, size) -> pygame.Rect:
        banda, x0, _, gap = self._fascia_fondo(size)
        banda.width = min(banda.width, max(1, x0 - gap - banda.left))
        return banda

    def _zone_velocita(self, size):
        banda, x0, larg, gap = self._fascia_fondo(size)
        alt = int(size[1] * 0.055)
        y = banda.y + (banda.height - alt) // 2
        return [
            (pygame.Rect(x0 + i * (larg + gap), y, larg, alt), i)
            for i in range(len(_VELOCITA_ORDINE))
        ]

    def _indice_velocita(self, pos):
        for rect, i in self._zone_velocita(self.app.schermo.get_size()):
            if rect.collidepoint(pos):
                return i
        return None

    # --- asset ---------------------------------------------------------------------
    def _prepara_asset(self, size) -> None:
        if self._misura == size:
            return
        P = tema.PALETTE_GIOCO
        notte_pezzi = grafica.foglio(
            _FOGLIO_NOTTE, _RUOLI_NOTTE, P, _RITAGLI_NOTTE, _FOGLIO_NOTTE_MISURA,
            chiave_palette="luna-notte",
        )
        # `su_fondo` e non `chiudi_fori`: la scenografia e' un foglio a PIENO
        # FOGLIO, dove ogni pixel trasparente e' un bianco che il "Rimuovi
        # sfondo" di Inkscape ha portato via, non uno sfondo da tenere. Con
        # `chiudi_fori` restava fuori apposta l'unica area chiusa che TOCCA IL
        # BORDO -- il versante innevato del monte a destra, 29358 px -- che
        # lasciava vedere il `cielo_notte` sotto: la "montagna blu sulla destra"
        # segnalata da Riccardo il 6 settembre 2026, l'ultima delle tre cime blu
        # del suo mock. E' esattamente la trappola di `pascolo.svg` e di
        # `cima.svg` (vedi CLAUDE.md), qui alla terza occorrenza.
        notte_pezzi = {"notte": grafica.su_fondo(notte_pezzi["notte"], P["neve"])}
        disco_pezzi = grafica.foglio(
            _FOGLIO_DISCO, _RUOLI_DISCO, P, _RITAGLI_DISCO, _FOGLIO_DISCO_MISURA,
            chiave_palette="luna-disco", con_fori=("disco",), colore_fori=P["luna"],
        )
        campo = self._campo(size)
        self._font_lettera = tema.crea_font(self._corpo_lettera(size))
        diametro_luna = self._luna_rect(campo).width
        self._pezzi = {
            "notte": grafica.scala_a_larghezza(
                notte_pezzi["notte"], campo.width).convert_alpha(),
            "disco": pygame.transform.smoothscale(
                disco_pezzi["disco"], (diametro_luna, diametro_luna)).convert_alpha(),
            "vita": pygame.transform.smoothscale(
                disco_pezzi["disco"],
                (int(size[1] * config.LUNA_FRAZIONE_BARRA_VITE[3] * 0.70),) * 2
            ).convert_alpha(),
            "finale": pygame.transform.smoothscale(
                disco_pezzi["disco"], (int(size[0] * config.LUNA_FRAZIONE_FINALE),) * 2
            ).convert_alpha(),
        }
        self._maschere = {}
        self._misura = size

    def _maschera(self, diametro: int, corrette: int) -> pygame.Surface:
        chiave = (diametro, corrette)
        m = self._maschere.get(chiave)
        if m is None:
            m = _maschera_fase(diametro, corrette / config.LUNA_TRAGUARDO)
            self._maschere[chiave] = m
        return m

    # --- eventi --------------------------------------------------------------------
    def protegge_da_esc(self) -> bool:
        """Come gli altri nove, piu' l'ululato: arriva a partita gia' finita e
        salvata (vedi `_finisci`), quindi li' Esc esce subito."""
        return self.fase not in ("finito", "ululato")

    def bersaglio(self) -> str | None:
        """Per F1 (GiocoBase.gestisci_f1): il carattere da battere adesso."""
        return self.carattere

    def gestisci_evento(self, evento: pygame.event.Event) -> None:
        if self.fase == "finito":
            self.gestisci_evento_fine(evento)
            return
        if self.fase == "ululato":
            # Nessun tasto la salta: Riccardo vuole che la scena resti finche'
            # l'ululato non e' finito. A farla passare e' solo il tempo.
            return
        if (self.fase == "pronti" and evento.type == pygame.KEYDOWN
                and evento.key == pygame.K_SPACE):
            self.fase = "gioca"
            return
        if self.fase != "gioca":
            return
        if self.gestisci_f1(evento):
            return
        if self.gestisci_evento_velocita(evento):
            return
        if evento.type == pygame.MOUSEMOTION:
            self._hover_vel = self._indice_velocita(evento.pos)
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            i = self._indice_velocita(evento.pos)
            if i is not None:
                self._imposta_velocita(_VELOCITA_ORDINE[i])
            return
        if evento.type == pygame.TEXTINPUT:
            # La barra spaziatrice arriva anche come TEXTINPUT(" "), un
            # fotogramma dopo il KEYDOWN che fa partire la fase "gioca":
            # scartarla qui evita che conti come lettera sbagliata (stessa
            # trappola gia' vista su marmotte/orso, vedi note/giochi.md).
            for ch in evento.text:
                if ch != " ":
                    self._digita(ch)

    def _digita(self, carattere: str) -> None:
        if self.fase != "gioca" or self.carattere is None:
            return
        # Confronto ESATTO, maiuscola compresa (regola di progetto): una
        # lettera maiuscola e' un tasto che si preme col MAIUSC, non la stessa
        # lettera scritta in un altro modo.
        if carattere != self.carattere:
            self._sbaglia()
            return
        self._cattura()

    def _sbaglia(self) -> None:
        """Lettera sbagliata: suono d'errore, vita persa, ma la lettera RESTA
        -- non c'e' nulla da cui possa fuggire, essendo ferma (come in
        aquila/lupo)."""
        self.app.suoni.riproduci("gioco_sbagliato")
        if config.LUNA_VITA_SU_ERRORE:
            self._perdi_vita()

    def _scaduto(self) -> None:
        self.posizione = None
        self.carattere = None
        self.tempo_spawn = 0.0
        self.app.suoni.riproduci("gioco_sbagliato")
        self._perdi_vita()

    def _perdi_vita(self) -> None:
        self.vite = max(0, self.vite - 1)
        if self.vite == 0:
            self._finisci(vinta=False)

    def _cattura(self) -> None:
        self.ultima_posizione = self.posizione
        self.posizione = None
        self.carattere = None
        self.tempo_spawn = 0.0
        self.corrette += 1
        self.punteggio += self._punti_lettera()
        self.app.suoni.riproduci("gioco_preso")
        if self.corrette >= config.LUNA_TRAGUARDO:
            self._finisci(vinta=True)

    def _finisci(self, *, vinta: bool) -> None:
        """Fine partita: punteggio definitivo, salvato come record del profilo.

        Vinta (luna piena): suona SOLO l'ululato -- e' il momento della
        ricompensa, "bello forte" (richiesta di Riccardo), e non deve essere
        smorzato dal ducking che la voce di fine partita gli farebbe scattare sopra --
        e la scena del lupo con la luna piena RESTA a schermo per tutta la
        durata della clip (fase "ululato"): i risultati arrivano dopo.
        Non vinta (vite a zero prima del traguardo): la solita voce di fine partita,
        nessun ululato, risultati subito.
        """
        self.vinta = vinta
        self.carattere = None
        self.posizione = None
        if self.app.profilo_attivo is not None:
            self.record_battuto = profili.registra_record_gioco(
                self.app.profilo_attivo, self.numero, self.punteggio, NOME_GIOCO
            )
            self.app.salva_profilo_attivo()
        if vinta:
            self.app.suoni.riproduci("gioco_luna_piena")
            durata = self.app.suoni.durata_evento("gioco_luna_piena")
            self.attesa_ululato = max(config.LUNA_ULULATO_MINIMO_S,
                                      durata + config.LUNA_ULULATO_CODA_S)
            self.fase = "ululato"
        else:
            self.fase = "finito"
            self.annuncia_fine()

    def _fine_ululato(self) -> None:
        """L'ululato e' finito: si passa ai risultati, e la voce puo' parlare.

        Dice SOLO "Nuovo record!", e solo se il record e' caduto. Non e' la
        `annuncia_fine()` degli altri nove: il complimento parlato a luna piena
        resta escluso apposta, perche' la ricompensa qui e' l'ululato (vedi
        `_finisci`). Quello che NON puo' piu' succedere e' che la schermata
        scriva "Nuovo record!" e la voce taccia -- era cosi' fino all'11
        settembre 2026, perche' il ramo vinto non annunciava niente ne' qui ne'
        in `_finisci`.

        Il momento e' questo e non `_finisci`: li' la clip dell'ululato sta
        partendo, e una voce sopra la smorzerebbe col ducking. Qui e' gia'
        finita (l'attesa vale la sua durata piu' la coda), quindi non c'e'
        niente da sovrapporre -- e la clip e' UNA sola, dentro il limite del
        canale voce monofonico.
        """
        self.fase = "finito"
        if self.record_battuto:
            self.app.suoni.annuncia(config.SLUG_NUOVO_RECORD, fallback="fine")

    # --- aggiornamento -------------------------------------------------------------
    def aggiorna(self, dt: float) -> None:
        if self.fase == "ululato":
            # La scena e' ferma (luna piena, nessun cartellino): a scorrere e'
            # solo l'attesa, che vale quanto la clip dell'ululato.
            self.attesa_ululato -= dt
            if self.attesa_ululato <= 0.0:
                self._fine_ululato()
            return
        if self.fase != "gioca":
            # "pronti": la schermata resta ferma finche' non si preme la barra
            # spaziatrice (niente movimento nella scena). "finito": niente da
            # aggiornare.
            return
        if self.carattere is not None:
            self.eta_lettera += dt
            if self.eta_lettera >= self._preset()["tempo_visibile_s"]:
                self._scaduto()
            self.tempo_spawn = 0.0
            return
        self.tempo_spawn += dt
        if self.tempo_spawn >= self._preset()["intervallo_spawn_s"]:
            self.tempo_spawn = 0.0
            self._genera()

    def _genera(self) -> None:
        """Sceglie una posizione per il cartellino (mai la stessa due volte di
        fila) e una lettera."""
        scelte = [i for i in (0, 1) if i != self.ultima_posizione]
        self.posizione = random.choice(scelte or [0, 1])
        self.carattere = self.estrai_carattere()
        self.eta_lettera = 0.0
        slugs = slugs_lettera(self.carattere)
        if slugs:
            self.app.suoni.annuncia(*slugs)

    # --- disegno ---------------------------------------------------------------------
    def disegna(self, superficie: pygame.Surface) -> None:
        P = tema.PALETTE_GIOCO
        superficie.fill(P["sfondo"])
        self._prepara_asset(superficie.get_size())
        if self.fase == "finito":
            self._disegna_finito(superficie)
            return
        self._disegna_header(superficie)
        campo = self._campo(superficie.get_size())
        raggio = max(6, int(campo.height * 0.04))
        # Tinta unica di base: la scenografia, scalata alla larghezza del
        # campo, puo' sporgere di poco oltre il bordo superiore (vedi
        # _notte_rect) -- sotto c'e' comunque lo stesso `cielo_notte`, quindi
        # nessuna cucitura si vede.
        pygame.draw.rect(superficie, P["cielo_notte"], campo, border_radius=raggio)
        precedente = superficie.get_clip()
        superficie.set_clip(campo)
        self._disegna_notte(superficie, campo)
        self._disegna_luna(superficie, campo)
        self._disegna_cartello(superficie, campo)
        superficie.set_clip(precedente)
        pygame.draw.rect(superficie, P["bordo"], campo,
                         width=self._bordo(campo), border_radius=raggio)
        self._disegna_vite(superficie)
        self._disegna_velocita(superficie)
        if self.fase == "pronti":
            disegna_pronti(superficie, campo, config.LUNA_ISTRUZIONI_PRONTI)

    def _disegna_header(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        pygame.draw.rect(superficie, P["intestazione"],
                         pygame.Rect(0, 0, larghezza, int(altezza * 0.095)))
        widget.disegna_testo(
            superficie, "L'ULULATO DEL LUPO", self.app.font_corpo, P["testo"],
            (int(larghezza * 0.24), int(altezza * 0.022)),
        )
        img = self.app.font_corpo.render(f"PUNTI {self.punteggio}", True, P["testo_accento"])
        pad = int(altezza * 0.012)
        badge = img.get_rect()
        badge.inflate_ip(pad * 4, pad * 2)
        badge.topright = (int(larghezza * 0.97), int(altezza * 0.018))
        pygame.draw.rect(superficie, P["accento"], badge, border_radius=badge.height // 2)
        pygame.draw.rect(superficie, P["bordo"], badge, width=max(3, pad // 2),
                         border_radius=badge.height // 2)
        superficie.blit(img, img.get_rect(center=badge.center))

    def _disegna_notte(self, superficie, campo: pygame.Rect) -> None:
        img = self._pezzi["notte"]
        superficie.blit(img, self._notte_rect(campo).topleft)

    def _disegna_luna(self, superficie, campo: pygame.Rect) -> None:
        """La luna cresce a falce: sotto `LUNA_TRAGUARDO` lettere non e' ancora
        piena, a zero lettere non c'e' proprio (richiesta di Riccardo:
        "inizialmente la luna non c'e'")."""
        if self.corrette <= 0:
            return
        rect = self._luna_rect(campo)
        disco = self._pezzi["disco"]
        maschera = self._maschera(rect.width, self.corrette)
        strato = disco.copy()
        strato.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        superficie.blit(strato, rect.topleft)

    def _rettangolo_cartello(self, campo: pygame.Rect) -> tuple[pygame.Rect, pygame.Surface]:
        P = tema.PALETTE_GIOCO
        img = self._font_lettera.render(self.carattere, True, P["testo_accento"])
        pad = max(6, int(img.get_height() * config.LUNA_CARTELLO_MARGINE))
        cartello = img.get_rect().inflate(pad * 2, pad)
        cartello.center = self._cartello_centro(campo, self.posizione)
        return cartello, img

    def _disegna_cartello(self, superficie, campo: pygame.Rect) -> None:
        """Cartellino con la lettera, a fianco della luna. A PIENA leggibilita'
        sempre: sparisce di colpo, non sfuma mai."""
        if self.posizione is None or self._font_lettera is None:
            return
        P = tema.PALETTE_GIOCO
        cartello, img = self._rettangolo_cartello(campo)
        pad = max(6, int(img.get_height() * config.LUNA_CARTELLO_MARGINE))
        raggio = max(6, pad)
        pygame.draw.rect(superficie, P["cartello"], cartello, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], cartello, width=max(3, pad // 3),
                         border_radius=raggio)
        superficie.blit(img, img.get_rect(center=cartello.center))

    def _disegna_vite(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        size = superficie.get_size()
        barra = self._barra_vite(size)
        raggio = max(6, barra.height // 3)
        pygame.draw.rect(superficie, P["barra"], barra, border_radius=raggio)
        pygame.draw.rect(superficie, P["bordo"], barra, width=max(3, int(size[1] * 0.005)),
                         border_radius=raggio)
        widget.disegna_testo_centrato(
            superficie, "VITE", self.app.font_piccolo, P["testo_accento"],
            (barra.left + int(size[0] * 0.045), barra.centery))
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        x0 = barra.left + int(size[0] * 0.085)
        for i in range(config.LUNA_VITE):
            centro = (x0 + i * passo + icona.get_width() // 2, barra.centery)
            if i < self.vite:
                superficie.blit(icona, icona.get_rect(center=centro))
            else:
                pygame.draw.circle(superficie, P["vita_vuota"], centro,
                                   int(icona.get_height() * 0.34),
                                   width=max(3, icona.get_height() // 8))
        testo, font, sinistra, _ = self.conto_vite(size)
        widget.disegna_testo(superficie, testo, font, P["testo_accento"],
                             (sinistra, barra.centery - font.get_height() // 2))

    def conto_vite(self, size):
        """Il conto scritto nella barra: (testo, font, x di partenza, spazio).

        Il corpo si MISURA nello spazio che resta fra le lune e il bordo destro
        della barra, come negli altri giochi (`giochi/marmotte.py`): a 4:3 la barra
        si blocca contro i pulsanti della velocita' ed e' piu' corta, e col corpo
        fisso "LETTERE" finiva sotto il pulsante "Lento" (visto il 30 ottobre 2026).

        Pubblica perche' la collauda un test.
        """
        barra = self._barra_vite(size)
        icona = self._pezzi["vita"]
        passo = int(icona.get_width() * 1.15)
        sinistra = (barra.left + int(size[0] * 0.085)
                    + config.LUNA_VITE * passo + passo // 3)
        testo = f"{self.vite} su {config.LUNA_VITE}   LETTERE {self.corrette}"
        resto = pygame.Rect(sinistra, barra.top,
                            max(1, barra.right - int(size[0] * 0.012) - sinistra),
                            barra.height)
        font = self.app.font_piccolo
        if font.size(testo)[0] > resto.width:
            font = widget.font_nel_riquadro(resto, testo, frazione=0.86)
        return testo, font, sinistra, resto

    def _disegna_velocita(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        corrente = self._nome_velocita()
        for rect, i in self._zone_velocita(superficie.get_size()):
            nome = _VELOCITA_ORDINE[i]
            attivo = nome == corrente
            colore = P["accento"] if attivo else P["testo"]
            pygame.draw.rect(superficie, colore, rect, width=3, border_radius=6)
            if i == self._hover_vel or i == self._focus_vel:
                widget.disegna_focus(superficie, rect, raggio=8, colore=P["accento"])
            etichetta = _VELOCITA_ETICHETTE[nome]
            widget.disegna_testo_centrato(superficie, etichetta, self.app.font_piccolo,
                                          colore, rect.center)

    def _disegna_finito(self, superficie) -> None:
        P = tema.PALETTE_GIOCO
        larghezza, altezza = superficie.get_size()
        record = self.punteggio
        if self.app.profilo_attivo is not None:
            record = self.app.profilo_attivo.record_massimo(NOME_GIOCO)
        finale = self._pezzi["finale"]
        maschera = self._maschera(finale.get_width(),
                                  config.LUNA_TRAGUARDO if self.vinta else self.corrette)
        disco = finale.copy()
        disco.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        superficie.blit(disco, disco.get_rect(midtop=(larghezza // 2, int(altezza * 0.06))))
        titolo = "Luna piena!" if self.vinta else self.titolo_fine()
        widget.disegna_testo_centrato(superficie, titolo, self.app.font_titolo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.46)))
        widget.disegna_testo_centrato(superficie, f"Lettere indovinate: {self.corrette}",
                                      self.app.font_corpo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.58)))
        widget.disegna_testo_centrato(superficie, f"Punteggio: {self.punteggio}",
                                      self.app.font_corpo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.66)))
        riga_record = "Nuovo record!" if self.record_battuto else f"Record: {record}"
        widget.disegna_testo_centrato(superficie, riga_record, self.app.font_corpo,
                                      P["accento"], (larghezza // 2, int(altezza * 0.74)))
        widget.disegna_testo_centrato(superficie, "Premi un tasto per tornare",
                                      self.app.font_piccolo, P["testo"],
                                      (larghezza // 2, int(altezza * 0.85)))
