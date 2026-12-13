"""Classe base dei minigiochi (FASE-2 §9).

Un gioco e' una scena a tutti gli effetti (stessa interfaccia entra/esce/
gestisci_evento/aggiorna/disegna) con in piu' `on_fine(risultato)`, chiamata al
termine del giro. In Fase 2 il "risultato" del gioco non da' punti di sblocco (il
gioco e' il premio): serve solo a chiudere in modo pulito e tornare al Percorso.

Contiene anche il pannello della fase "pronti" (29 agosto 2026), condiviso dai
quattro giochi che lo usano (marmotte, orso, lupo, aquila): la schermata di gioco
compare gia' ferma, e ci si legge sopra cosa si digita e come si comincia, finche'
il bambino non preme la BARRA SPAZIATRICE. E' la stessa ricetta gia' scritta in
`giochi/silvia.py` (`_disegna_pronti` / `_font_righe` / `_disegna_pannello`), spostata
qui perche' la usano in quattro: scriverla di nuovo in ognuno sarebbe la stessa
trappola gia' costata cara al confronto dell'input (vedi CLAUDE.md, "la logica di
confronto e' scritta cinque volte").
"""
from __future__ import annotations

import random
import time

import pygame

import config
from audio.suoni import slugs_lettera
from core import estrazione, impostazioni
from ui import tema, widget
from ui.scena import Scena

# Ordine dei tre pulsanti velocita', identico al `_VELOCITA_ORDINE` privato che
# ognuno degli otto giochi definisce nel proprio modulo (stesse tre chiavi,
# stesso ordine: solo il preset numerico dietro ciascuna cambia da gioco a
# gioco, in config.py). Sta anche qui perche' GiocoBase.gestisci_evento_velocita
# deve tradurre un indice in un nome senza importare la costante privata di chi
# lo chiama.
_VELOCITA_ORDINE = ("lento", "medio", "veloce")


class GiocoBase(Scena):
    # Da dove si legge l'ora per l'attesa della schermata finale: un attributo e
    # non una chiamata fissa, cosi' i test lo sostituiscono con un orologio finto
    # (la stessa convenzione di `core/motore_caratteri.py`).
    orologio = staticmethod(time.monotonic)

    def __init__(self, app, numero_lezione: int):
        super().__init__(app)
        self.numero = numero_lezione
        # Pulsante velocita' (Lento/Medio/Veloce) col focus da TAB, -1 = nessuno.
        # Gratis per ognuno degli otto giochi, che condividono tutti la stessa
        # convenzione _zone_velocita/_indice_velocita/_imposta_velocita: vedi
        # gestisci_evento_velocita/al_confine/assumi_focus qui sotto. Sta in
        # GiocoBase e non in ogni file apposta -- e' la stessa trappola gia'
        # descritta in CLAUDE.md a proposito del confronto dell'input, scritto
        # sette volte invece che una.
        self._focus_vel: int = -1

    def on_fine(self, risultato=None) -> None:
        """Chiude il gioco e torna alla scena precedente (il Percorso)."""
        self.app.pop()

    # --- la fase, e quando e' cominciata la fine ------------------------------
    @property
    def fase(self) -> str:
        return self._fase

    @fase.setter
    def fase(self, valore: str) -> None:
        """Ogni gioco scrive la sua fase come sempre; qui si annota in piu' l'ora
        in cui si entra in "finito".

        Una proprieta' e non una riga in ognuno dei dieci `_finisci` (la luna ne
        ha due): un gioco che dimenticasse la riga avrebbe una schermata finale
        che non aspetta, senza far cadere niente.
        """
        if valore == "finito" and getattr(self, "_fase", None) != "finito":
            self._fine_dal = self.orologio()
        self._fase = valore

    def gestisci_evento_fine(self, evento: pygame.event.Event) -> None:
        """La schermata di fine partita: un tasto o un clic torna indietro, ma solo
        passati `GIOCO_FINE_ATTESA_S` secondi (R5 del piano di ottobre 2026).

        Prima chiudeva al primo tasto, e il primo tasto era spesso quello che il
        bambino stava gia' battendo quando la partita e' finita: non vedeva
        punteggio e record, e la voce veniva tagliata dalla schermata dopo. Un
        tasto che arriva durante l'attesa si perde, non resta in coda.
        """
        if evento.type not in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return
        if self.orologio() - self._fine_dal < config.GIOCO_FINE_ATTESA_S:
            return
        self.on_fine()

    # --- la voce di fine partita (comune ai dieci giochi) --------------------
    def vite_finite(self) -> bool:
        """True se la partita e' finita perche' le vite sono a zero.

        Chi non ha vite non le finisce mai. Dal 30 ottobre 2026 (E19) le hanno
        tutti e dieci i giochi: e' rimasto per un gioco futuro che non le avesse.
        """
        return getattr(self, "vite", None) == 0

    def _fine(self) -> tuple[str, str]:
        """(titolo, slug) della schermata di fine partita, uguali nei dieci giochi.

        "Riprovaci!" quando le vite sono finite, "Ottimo lavoro!" altrimenti -- e
        anche a vite finite se il record e' caduto, perche' un record e' un
        successo (E16, deciso da Riccardo il 22 ottobre 2026).
        """
        if self.vite_finite() and not self.record_battuto:
            return config.TITOLO_RIPROVA, config.SLUG_RIPROVA
        return config.TITOLO_FINE_PARTITA, config.SLUG_FINE_PARTITA

    def titolo_fine(self) -> str:
        """La scritta grande della schermata di fine partita."""
        return self._fine()[0]

    def annuncia_fine(self) -> None:
        """Il titolo di fine partita, e "Nuovo record!" dietro se il record e' caduto.

        Due clip sono esattamente quante il canale voce monofonico ne accoda: una
        terza taglierebbe le prime. Quando il record non e' caduto la seconda e'
        la stringa vuota, che `annuncia` scarta da se'.

        Sta qui e non dieci volte apposta: la schermata di fine partita e' identica
        in tutti e dieci, e dieci copie della stessa riga sono la trappola che ha
        gia' fatto divergere in silenzio il confronto dell'input (vedi CLAUDE.md).
        Il titolo viene da `_fine`, lo stesso che `titolo_fine` da' alla scritta:
        il bambino legge e sente la stessa frase.
        """
        self.app.suoni.annuncia(
            self._fine()[1],
            config.SLUG_NUOVO_RECORD if self.record_battuto else "",
            fallback="fine",
        )

    def protegge_da_esc(self) -> bool:
        """Esc chiede conferma in ogni fase tranne la fine della partita.

        Anche in "pronti" e nei dialoghi iniziali di parete e pastore (deciso
        da Riccardo il 21 ottobre 2026): una regola sola. Nella schermata di
        fine la partita e' gia' salvata, e quelle schermate dicono "altrimenti
        premi Esc": li' Esc esce subito come prima. I dieci giochi chiamano la
        fine "finito"; la luna ha anche l'ululato, e lo dice da se'.
        """
        return getattr(self, "fase", None) != "finito"

    # --- quale carattere esce (comune ai nove giochi a lettera) ----------------
    def estrai_carattere(self) -> str:
        """Il prossimo bersaglio, dal pool del gioco (`self.pool`).

        Non piu' tutti con la stessa probabilita': i tasti nuovi della lezione
        escono la quota della lezione, di norma meta' (R10 del piano di
        ottobre 2026, la regola in `core/estrazione.py`). I pesi si ricalcolano
        a ogni lettera: costano meno di una lettera ogni secondo, e cosi' un test
        che cambia `self.pool` non trova pesi vecchi.
        """
        nuovi = self.app.lezioni.caratteri_nuovi(self.numero)
        pesi = estrazione.pesi_con_quota(
            self.pool, nuovi, estrazione.quota_della_lezione(self.numero))
        return random.choices(self.pool, weights=pesi)[0]

    # --- F1 ripete il bersaglio (comune ai dieci giochi) -----------------------
    def bersaglio(self) -> str | None:
        """Il carattere da battere adesso, o None se a schermo non ce n'e' uno.

        Ogni gioco lo ridefinisce: e' l'unica cosa che sa solo lui (la marmotta,
        la mela piu' bassa, la zampata...). Il resto di F1 sta qui.
        """
        return None

    def slugs_bersaglio(self) -> tuple[str, ...]:
        """Le clip che dicono il bersaglio: le stesse di quando e' comparso.

        Silvia la ridefinisce, perche' il suo bersaglio e' una parola.
        """
        carattere = self.bersaglio()
        return slugs_lettera(carattere) if carattere else ()

    def gestisci_f1(self, evento: pygame.event.Event) -> bool:
        """F1 ridice il bersaglio (R11 del piano di ottobre 2026). True se l'evento
        e' suo.

        La stessa convenzione delle Frasi: se la voce si perde (rumore in classe,
        un'altra voce sopra) al bambino restava solo leggere, che e' proprio la
        cosa difficile. Senza bersaglio a schermo F1 non fa niente, e non e' mai
        un errore: non produce un TEXTINPUT, quindi non arriva al confronto.
        Ogni gioco lo chiama nel punto dove gia' chiama
        `gestisci_evento_velocita`, cioe' solo a partita in corso.
        """
        if evento.type != pygame.KEYDOWN or evento.key != pygame.K_F1:
            return False
        slugs = self.slugs_bersaglio()
        if slugs:
            self.app.suoni.annuncia(*slugs)
        return True

    # --- la velocita' scelta coi pulsanti (comune ai dieci giochi) -------------
    def salva_velocita(self, nome: str) -> None:
        """Salva la velocita' scelta e la dice a voce (R7 del piano di ottobre 2026).

        Ogni `_imposta_velocita` decide da se' QUANDO c'e' un cambio e cosa
        cambia dentro il gioco; il salvataggio e l'annuncio invece sono uguali
        per tutti e stanno qui. Erano scritti dieci volte, e in tre giochi la
        voce si era persa: nel lupo e in Silvia la riga era finita in fondo a
        `_velocita_attiva`, dopo il `return`, quindi non partiva mai; in Elena
        mancava. Premendo Lento/Medio/Veloce non si sentiva niente, contro la
        regola del feedback ridondante.
        """
        self.app.impostazioni.velocita_gioco = nome
        impostazioni.salva(self.app.impostazioni)
        self.app.suoni.annuncia(nome, fallback="cambio_schermata")

    # --- TAB fra i pulsanti velocita' (comune agli otto giochi) --------------
    def _velocita_attiva(self) -> bool:
        """True nella fase in cui i pulsanti velocita' sono a schermo e vivi.

        Di norma e' "gioca"; lupo.py (che li tiene attivi anche in "festa", fra
        una corsa e l'altra) e silvia.py (dove la fase si chiama "cammino") la
        ridefiniscono.
        """
        return getattr(self, "fase", None) == "gioca"

    def gestisci_evento_velocita(self, evento: pygame.event.Event) -> bool:
        """TAB/Invio/Spazio sui pulsanti velocita'. True se l'evento e' suo.

        Ogni gioco lo richiama a inizio del blocco che gestisce mouse e
        tastiera sui pulsanti velocita' (dopo aver scartato le fasi in cui non
        sono attivi -- lo stesso punto dove oggi legge MOUSEMOTION). Il TAB
        avanza SENZA girare in tondo: dall'ultimo pulsante il prossimo TAB esce
        verso Indietro, intercettato da App._evento_tab_indietro PRIMA di
        arrivare qui (vedi al_confine/assumi_focus sotto) -- lo stesso
        contratto gia' usato da ScenaFrasi per i suoi due pulsanti in fondo.
        Un evento di mouse o di digitazione toglie sempre il focus da
        tastiera (il mouse ha la precedenza, convenzione del progetto) ma non
        e' "suo": prosegue verso la gestione gia' scritta in ogni gioco.
        """
        if evento.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.TEXTINPUT):
            self._focus_vel = -1
            return False
        if evento.type != pygame.KEYDOWN:
            return False
        n = len(self._zone_velocita(self.app.schermo.get_size()))
        if n == 0:
            return False
        if evento.key == pygame.K_TAB:
            self._focus_vel = min(self._focus_vel + 1, n - 1)
            return True
        if (evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
                and self._focus_vel >= 0):
            self._imposta_velocita(_VELOCITA_ORDINE[self._focus_vel])
            return True
        return False

    def al_confine(self) -> bool:
        if not self._velocita_attiva():
            return False
        n = len(self._zone_velocita(self.app.schermo.get_size()))
        return n > 0 and self._focus_vel >= n - 1

    def assumi_focus(self) -> None:
        if not self._velocita_attiva():
            return
        if self._zone_velocita(self.app.schermo.get_size()):
            self._focus_vel = 0


def font_righe(rect: pygame.Rect, testo: str, *, frazione: float = 0.92):
    """Il corpo piu' grande con cui tutte le righe di `testo` stanno in `rect`.

    `testo` porta gia' i suoi a capo (righe spezzate a mano): si misura ogni riga
    contro la larghezza di `rect` e vince quella che chiede il corpo piu' piccolo.

    Pubblica dal 1 settembre 2026: serve anche al fumetto del pastore, che e' un
    pannello a piu' righe come questo ma non sta al centro del campo. Era privata,
    e la terza copia della stessa misura -- Silvia ne ha gia' una sua -- sarebbe
    stata la solita divergenza silenziosa.
    """
    righe = testo.split("\n")
    una = pygame.Rect(0, 0, rect.width,
                      max(8, int(rect.height / (len(righe) * tema.INTERLINEA))))
    scelto = None
    for riga in righe:
        prova = widget.font_nel_riquadro(una, riga, frazione=frazione)
        if scelto is None or prova.get_height() < scelto.get_height():
            scelto = prova
    return scelto


def rettangolo_pannello(testo: str, centro: tuple[int, int], *,
                        font: pygame.font.Font) -> pygame.Rect:
    """Quanto grande viene il pannello di `disegna_pannello_istruzioni`.

    Estratta dal disegno il 2 settembre 2026 perche' serviva anche fuori: un test
    dell'ottavo gioco deve sapere se il fumetto copre il programmatore, e la
    risposta la da' il pannello VERO, non il riquadro in cui il corpo si misura
    -- quello e' molto piu' largo, e confrontando lui il test diceva "lo copre"
    anche quando a schermo non lo sfiorava.

    Sta qui e non nel test apposta: una formula sola, usata dal disegno e da chi
    la deve verificare. Rifarla nel test avrebbe collaudato il test.
    """
    righe = testo.split("\n")
    pad = max(8, int(font.get_height() * config.GIOCO_PANNELLO_MARGINE))
    passo = int(font.get_height() * tema.INTERLINEA)
    pannello = pygame.Rect(0, 0, max(font.size(r)[0] for r in righe) + pad * 2,
                           passo * len(righe) + pad * 2)
    pannello.center = centro
    return pannello


def disegna_pannello_istruzioni(superficie: pygame.Surface, testo: str,
                                 centro: tuple[int, int], *,
                                 font: pygame.font.Font) -> pygame.Rect:
    """Un pannello opaco con una o piu' righe, leggibile sopra la scenografia.

    Fondo color crema (ruolo `cartello`, lo stesso del cartellino delle lettere):
    nero sul crema fa 18,4:1, ben sopra la redline. Righe centrate una sotto
    l'altra, con l'interlinea del tema.
    """
    P = tema.PALETTE_GIOCO
    righe = testo.split("\n")
    pad = max(8, int(font.get_height() * config.GIOCO_PANNELLO_MARGINE))
    passo = int(font.get_height() * tema.INTERLINEA)
    pannello = rettangolo_pannello(testo, centro, font=font)
    raggio = max(8, pad)
    pygame.draw.rect(superficie, P["cartello"], pannello, border_radius=raggio)
    pygame.draw.rect(superficie, P["bordo"], pannello, width=max(3, pad // 3),
                     border_radius=raggio)
    y = pannello.top + pad + passo // 2
    for riga in righe:
        widget.disegna_testo_centrato(superficie, riga, font, P["testo_accento"],
                                      (pannello.centerx, y))
        y += passo
    return pannello


def disegna_pronti(superficie: pygame.Surface, campo: pygame.Rect,
                    testo: str) -> pygame.Rect:
    """Il pannello della fase "pronti", centrato nel campo di gioco (gia' fermo).

    Il corpo si MISURA nel campo deflazionato di `GIOCO_PRONTI_MARGINE`, come in
    Silvia: e' l'unica manopola che decide quanto diventano grandi le righe, e un
    test verifica che il pannello resti dentro il campo a ogni proporzione.
    """
    pad = int(campo.height * config.GIOCO_PRONTI_MARGINE)
    dentro = campo.inflate(-2 * pad, -2 * pad)
    font = font_righe(dentro, testo)
    return disegna_pannello_istruzioni(superficie, testo, campo.center, font=font)
