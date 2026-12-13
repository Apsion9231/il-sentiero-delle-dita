"""La cartella dati porta il nome dell'app.

Fino al 17 ottobre 2026 qui c'erano anche i test dello spostamento della cartella
col nome vecchio, tolto il 17 ottobre 2026 con la funzione che lo faceva: i profili
dell'educatrice erano gia' passati sotto il nome nuovo.
"""
from core import percorsi_utente


def test_la_cartella_dati_porta_il_nome_dell_app(tmp_path, monkeypatch):
    monkeypatch.delenv("SENTIERO_DATI", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert percorsi_utente.cartella_dati_app() == tmp_path / "Il sentiero delle dita"


# --- una copia sola dell'app (R9) ---------------------------------------------
_PROVA_LUCCHETTO = (
    "import sys; from core import percorsi_utente as p; "
    "sys.exit(0 if p.prendi_lucchetto() else 3)"
)


def _un_altra_copia(cartella):
    """Lancia un secondo processo, come un secondo doppio clic, e dice se ha
    ottenuto il lucchetto. Un processo vero e non una seconda chiamata qui
    dentro: e' fra processi che il lucchetto deve reggere."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    ambiente = dict(os.environ, SENTIERO_DATI=str(cartella))
    radice = Path(__file__).resolve().parent.parent
    esito = subprocess.run([sys.executable, "-c", _PROVA_LUCCHETTO],
                           cwd=radice, env=ambiente, timeout=60)
    return esito.returncode == 0


def test_la_seconda_copia_trova_il_lucchetto_preso(tmp_path, monkeypatch):
    monkeypatch.setenv("SENTIERO_DATI", str(tmp_path))
    monkeypatch.setattr(percorsi_utente, "_lucchetto", None)
    assert percorsi_utente.prendi_lucchetto()
    try:
        assert not _un_altra_copia(tmp_path)
    finally:
        percorsi_utente._lucchetto.close()


def test_chiusa_la_prima_copia_la_seconda_si_apre(tmp_path, monkeypatch):
    """Il lucchetto non resta incastrato: quando il processo che lo tiene se ne
    va, il file sul disco c'e' ancora ma non blocca piu' nessuno."""
    monkeypatch.setenv("SENTIERO_DATI", str(tmp_path))
    monkeypatch.setattr(percorsi_utente, "_lucchetto", None)
    assert percorsi_utente.prendi_lucchetto()
    percorsi_utente._lucchetto.close()
    assert (tmp_path / percorsi_utente.NOME_LUCCHETTO).is_file()
    assert _un_altra_copia(tmp_path)


def test_un_altra_cartella_dati_non_e_bloccata(tmp_path, monkeypatch):
    """I test girano con una cartella dati loro: un'app aperta non li ferma."""
    monkeypatch.setenv("SENTIERO_DATI", str(tmp_path / "app"))
    monkeypatch.setattr(percorsi_utente, "_lucchetto", None)
    assert percorsi_utente.prendi_lucchetto()
    try:
        assert _un_altra_copia(tmp_path / "test")
    finally:
        percorsi_utente._lucchetto.close()


# --- salvataggio rifiutato da Windows (R6) ------------------------------------
def _replace_che_rifiuta(volte):
    """Un os.replace che rifiuta le prime `volte` chiamate, come un antivirus
    che tiene il file per un attimo."""
    import os
    vero = os.replace
    contatore = {"n": 0}

    def finto(sorgente, destinazione):
        contatore["n"] += 1
        if contatore["n"] <= volte:
            raise PermissionError(13, "Accesso negato")
        return vero(sorgente, destinazione)

    return finto, contatore


def test_un_rifiuto_di_un_attimo_si_supera_riprovando(tmp_path, monkeypatch):
    finto, contatore = _replace_che_rifiuta(2)
    monkeypatch.setattr(percorsi_utente.os, "replace", finto)
    monkeypatch.setattr(percorsi_utente, "PAUSA_FRA_TENTATIVI_S", 0)
    destinazione = tmp_path / "profilo.json"
    assert percorsi_utente.scrivi_atomico(destinazione, "{}") == destinazione
    assert destinazione.read_text(encoding="utf-8") == "{}"
    assert contatore["n"] == 3


def test_un_rifiuto_che_dura_non_chiude_l_app(tmp_path, monkeypatch):
    """Il caso del revisore: il salvataggio non riesce mai. Niente eccezione,
    None a chi chiama, il file vecchio intatto e nessun temporaneo lasciato."""
    finto, contatore = _replace_che_rifiuta(10**6)
    monkeypatch.setattr(percorsi_utente.os, "replace", finto)
    monkeypatch.setattr(percorsi_utente, "PAUSA_FRA_TENTATIVI_S", 0)
    destinazione = tmp_path / "profilo.json"
    destinazione.write_text("vecchio", encoding="utf-8")
    assert percorsi_utente.scrivi_atomico(destinazione, "nuovo") is None
    assert destinazione.read_text(encoding="utf-8") == "vecchio"
    assert contatore["n"] == percorsi_utente.TENTATIVI_SALVATAGGIO
    assert list(tmp_path.iterdir()) == [destinazione]


def test_il_profilo_e_le_impostazioni_non_cadono_se_il_disco_rifiuta(tmp_path, monkeypatch):
    """Arrivando dai due moduli che salvano davvero, non dalla funzione sola."""
    from core import impostazioni, profili

    finto, _ = _replace_che_rifiuta(10**6)
    monkeypatch.setattr(percorsi_utente.os, "replace", finto)
    monkeypatch.setattr(percorsi_utente, "PAUSA_FRA_TENTATIVI_S", 0)
    assert profili.salva_profilo(profili.Profilo(nome="Ada", avatar="marmotta"),
                                 tmp_path) is None
    assert impostazioni.salva(impostazioni.Impostazioni(), tmp_path) is None
