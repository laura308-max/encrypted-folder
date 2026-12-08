"""
fake_vault.py - un seif FALS, doar pentru testare.

Are exact aceleași funcții ca vault.py (același contract), dar NU criptează
nimic. Parola și conținutul fișierelor stau într-un fișier JSON obișnuit.
Scopul: să poți scrie și testa main.py și navigation.py fără să aștepți
vault.py adevărat.

Cum îl folosești în main.py:
    import fake_vault as vault      # acum, cât lucrezi
    # import vault                  # mai târziu, când e gata vault.py real

Restul codului tău rămâne neschimbat, pentru că ambele module au aceleași
funcții.
"""

import base64
import json
import os

NUME_FISIER = "fake_vault.json"


class WrongPassword(Exception):
    """Se ridică atunci când parola dată nu este cea corectă."""


def _cale_fisier(vault_dir):
    return os.path.join(vault_dir, NUME_FISIER)


def _incarca(vault_dir, password):
    """Citește seiful de pe disc și verifică parola."""
    with open(_cale_fisier(vault_dir), "r", encoding="utf-8") as f:
        date = json.load(f)
    if date["password"] != password:
        raise WrongPassword("Parola este greșită.")
    return date


def _salveaza(vault_dir, date):
    """Scrie seiful pe disc."""
    with open(_cale_fisier(vault_dir), "w", encoding="utf-8") as f:
        json.dump(date, f, indent=2)


def create_vault(vault_dir, password):
    os.makedirs(vault_dir, exist_ok=True)
    _salveaza(vault_dir, {"password": password, "files": {}})


def add_file(vault_dir, password, real_file, path_in_vault):
    date = _incarca(vault_dir, password)
    with open(real_file, "rb") as f:
        continut = f.read()
    # JSON nu poate ține bytes, așa că îi transformăm în text cu base64
    date["files"][path_in_vault] = base64.b64encode(continut).decode("ascii")
    _salveaza(vault_dir, date)


def list_files(vault_dir, password):
    date = _incarca(vault_dir, password)
    return sorted(date["files"].keys())


def read_file(vault_dir, password, path_in_vault):
    date = _incarca(vault_dir, password)
    if path_in_vault not in date["files"]:
        raise FileNotFoundError(f"Nu există '{path_in_vault}' în seif.")
    return base64.b64decode(date["files"][path_in_vault])


if __name__ == "__main__":
    # Mic test: rulează `python fake_vault.py`
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        seif = os.path.join(folder, "seif")
        create_vault(seif, "parola123")

        exemplu = os.path.join(folder, "exemplu.txt")
        with open(exemplu, "wb") as f:
            f.write(b"salut!")

        add_file(seif, "parola123", exemplu, "docs/exemplu.txt")
        print(list_files(seif, "parola123"))               # ['docs/exemplu.txt']
        print(read_file(seif, "parola123", "docs/exemplu.txt"))  # b'salut!'

        try:
            list_files(seif, "parola_gresita")
        except WrongPassword:
            print("WrongPassword a funcționat corect")