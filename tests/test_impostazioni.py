"""Test di core/impostazioni.py (palette, font e velocita' gioco dell'educatrice)."""
import json

import config
from core import impostazioni


def test_default_senza_file(tmp_path):
    imp = impostazioni.carica(tmp_path)
    assert imp.palette == impostazioni.PALETTE_DEFAULT
    assert imp.font == impostazioni.FONT_DEFAULT


def test_salva_e_ricarica(tmp_path):
    impostazioni.salva(impostazioni.Impostazioni(palette="bianco_nero"), tmp_path)
    imp = impostazioni.carica(tmp_path)
    assert imp.palette == "bianco_nero"


def test_file_corrotto_torna_default(tmp_path):
    (tmp_path / "impostazioni.json").write_text("non json", encoding="utf-8")
    imp = impostazioni.carica(tmp_path)
    assert imp.palette == impostazioni.PALETTE_DEFAULT
    assert imp.font == impostazioni.FONT_DEFAULT
    assert imp.velocita_gioco == impostazioni.VELOCITA_GIOCO_DEFAULT


def test_font_persistito_e_validato(tmp_path):
    for id_font in config.FONT_IDS:
        impostazioni.salva(impostazioni.Impostazioni(font=id_font), tmp_path)
        assert impostazioni.carica(tmp_path).font == id_font
    # Un id ignoto ripiega sul default (robustezza ai file manomessi).
    impostazioni.salva(impostazioni.Impostazioni(font="comic-sans"), tmp_path)
    assert impostazioni.carica(tmp_path).font == impostazioni.FONT_DEFAULT


def test_chi_aveva_scelto_atkinson_torna_a_liberation(tmp_path):
    """Atkinson e' uscito dall'app il 24 ottobre 2026 (E5, decisione D4): un
    file che lo dice ancora apre l'app col carattere di default, senza perdere
    il resto delle impostazioni."""
    (tmp_path / "impostazioni.json").write_text(
        json.dumps({"versione_schema": impostazioni.VERSIONE_SCHEMA,
                    "palette": "nero_bianco", "font": "atkinson"}), encoding="utf-8")
    imp = impostazioni.carica(tmp_path)
    assert "atkinson" not in config.FONT_DISPONIBILI
    assert imp.font == impostazioni.FONT_DEFAULT == "arial"
    assert imp.palette == "nero_bianco"


def test_il_font_di_default_e_uno_di_quelli_disponibili():
    assert impostazioni.FONT_DEFAULT in config.FONT_DISPONIBILI


def test_un_file_senza_la_chiave_font_resta_leggibile(tmp_path):
    """E' il file che l'educatrice ha gia' sul disco: il font e' arrivato dopo,
    e NON c'e' stato bump di VERSIONE_SCHEMA. Senza questo, un campo nuovo
    azzererebbe palette e velocita' gia' scelte."""
    (tmp_path / "impostazioni.json").write_text(
        json.dumps({"versione_schema": 1, "palette": "nero_bianco",
                    "velocita_gioco": "veloce"}),
        encoding="utf-8",
    )
    imp = impostazioni.carica(tmp_path)
    assert imp.palette == "nero_bianco"
    assert imp.velocita_gioco == "veloce"
    assert imp.font == impostazioni.FONT_DEFAULT


def test_velocita_gioco_persistita_e_validata(tmp_path):
    impostazioni.salva(impostazioni.Impostazioni(velocita_gioco="veloce"), tmp_path)
    assert impostazioni.carica(tmp_path).velocita_gioco == "veloce"
    # Un valore ignoto ripiega sul default (robustezza ai file manomessi).
    impostazioni.salva(impostazioni.Impostazioni(velocita_gioco="turbo"), tmp_path)
    assert impostazioni.carica(tmp_path).velocita_gioco == impostazioni.VELOCITA_GIOCO_DEFAULT


def test_la_voce_e_accesa_per_default():
    """Il default e' per l'ipovedente, che la voce ce l'ha sempre avuta: chi non
    la vuole la spegne (Impostazioni -> Sonoro)."""
    assert impostazioni.VOCE_ATTIVA_DEFAULT is True
    assert impostazioni.Impostazioni().voce_attiva is True


def test_la_scelta_sulla_voce_si_persiste(tmp_path):
    impostazioni.salva(impostazioni.Impostazioni(voce_attiva=False), tmp_path)
    assert impostazioni.carica(tmp_path).voce_attiva is False


def test_un_file_senza_la_chiave_voce_resta_leggibile(tmp_path):
    """I file gia' sul disco dell'educatrice non hanno la chiave e devono
    continuare a caricarsi, prendendo il default -- come fecero il font, la
    tastiera e i record dei giochi. VERSIONE_SCHEMA non si alza."""
    vecchio = {
        "versione_schema": impostazioni.VERSIONE_SCHEMA,
        "palette": "bianco_nero",
        "font": "luciole",
        "tastiera": "iso",
        "velocita_gioco": "veloce",
    }
    (tmp_path / "impostazioni.json").write_text(json.dumps(vecchio), encoding="utf-8")
    imp = impostazioni.carica(tmp_path)
    assert imp.voce_attiva is impostazioni.VOCE_ATTIVA_DEFAULT
    assert imp.palette == "bianco_nero"       # e il resto del file non si perde
    assert imp.velocita_gioco == "veloce"


def test_un_json_valido_ma_non_oggetto_torna_default(tmp_path):
    """Un file sintatticamente corretto la cui RADICE non e' un oggetto.

    Non lo prendeva l'except di `carica`, che copre gli errori del parsing ma non
    quelli che arrivano DOPO: `Impostazioni.da_dict` chiama `d.get(...)` e su una
    lista alza AttributeError. Le impostazioni si leggono all'avvio, prima di
    qualunque schermata, quindi l'app non si apriva affatto.
    """
    for contenuto in ("[1, 2, 3]", '"ciao"', "42", "null"):
        (tmp_path / "impostazioni.json").write_text(contenuto, encoding="utf-8")
        imp = impostazioni.carica(tmp_path)
        assert imp.palette == impostazioni.PALETTE_DEFAULT, contenuto
        assert imp.font == impostazioni.FONT_DEFAULT, contenuto


def test_un_interruttore_del_tipo_sbagliato_torna_al_default(tmp_path):
    """Le due impostazioni booleane non si ricavano con `bool()`.

    `bool` accetta qualunque cosa e ne ricava un senso suo: `null` diventava
    False e la stringa "false" diventava True perche' non e' vuota. Il primo caso
    e' quello che pesa -- la voce si spegneva da sola sulla macchina di un
    ipovedente, e l'app si apriva in finestra -- e non faceva cadere niente.
    E' la stessa lezione di `_font_valido`: l'except di `carica` copre il
    parsing, non il senso di quello che c'e' dentro.
    """
    sballati = (None, "false", "no", 0, 1, "", [], {"a": 1}, 2.5)
    for valore in sballati:
        (tmp_path / "impostazioni.json").write_text(
            json.dumps({"versione_schema": impostazioni.VERSIONE_SCHEMA,
                        "voce_attiva": valore, "schermo_intero": valore}),
            encoding="utf-8")
        imp = impostazioni.carica(tmp_path)
        assert imp.voce_attiva is impostazioni.VOCE_ATTIVA_DEFAULT, valore
        assert imp.schermo_intero is impostazioni.SCHERMO_INTERO_DEFAULT, valore


def test_un_interruttore_vero_passa_com_e(tmp_path):
    """La guardia non deve mangiarsi anche le scelte buone: un booleano vero
    arriva intatto, nei due versi."""
    for voce, schermo in ((False, False), (True, True), (False, True)):
        (tmp_path / "impostazioni.json").write_text(
            json.dumps({"versione_schema": impostazioni.VERSIONE_SCHEMA,
                        "voce_attiva": voce, "schermo_intero": schermo}),
            encoding="utf-8")
        imp = impostazioni.carica(tmp_path)
        assert imp.voce_attiva is voce
        assert imp.schermo_intero is schermo
