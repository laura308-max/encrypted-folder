"""
fake_vault.py - un seif FALS, doar pentru testare.

Are aceleași funcții ca vault.py (același contract), dar NU criptează nimic:
- fișierele sunt copiate simplu în data/, cu nume aleatorii
- index.json (necriptat) face legătura între calea din seif și numele aleatoriu
- parola e ținută în clar în vault.json (doar ca să putem testa WrongPassword)

Structura pe disc:
    seif/
        vault.json    {"password": "..."}
        index.json    {"docs/cv.pdf": "a1b2c3....bin"}
        data/         fișierele copiate, cu nume aleatorii

În main.py:
    import fake_vault as vault   # acum
    # import vault               # când e gata vault.py real
"""

import json
import os
import shutil
import uuid


class WrongPassword(Exception):
    """Se ridică atunci când parola dată nu este cea corectă."""


def _cale(vault_dir, *parti):
    return os.path.join(vault_dir, *parti)


def _citeste_json(cale):
    with open(cale, "r", encoding="utf-8") as f:
        return json.load(f)


def _scrie_json(cale, date):
    with open(cale, "w", encoding="utf-8") as f:
        json.dump(date, f, indent=2)


def _verifica_parola(vault_dir, password):
    date = _citeste_json(_cale(vault_dir, "vault.json"))
    if date["password"] != password:
        raise WrongPassword("Parola este greșită.")


def _citeste_index(vault_dir, password):
    """Verifică parola și returnează indexul (dicționarul cale -> nume.bin)."""
    _verifica_parola(vault_dir, password)
    return _citeste_json(_cale(vault_dir, "index.json"))


def create_vault(vault_dir, password):
    os.makedirs(_cale(vault_dir, "data"), exist_ok=True)
    _scrie_json(_cale(vault_dir, "vault.json"), {"password": password})
    _scrie_json(_cale(vault_dir, "index.json"), {})


def add_file(vault_dir, password, real_file, path_in_vault):
    index = _citeste_index(vault_dir, password)

    # Dacă există deja o cale la fel, ștergem vechea copie (suprascriem)
    if path_in_vault in index:
        veche = _cale(vault_dir, "data", index[path_in_vault])
        if os.path.exists(veche):
            os.remove(veche)

    nume_aleator = uuid.uuid4().hex + ".bin"
    shutil.copyfile(real_file, _cale(vault_dir, "data", nume_aleator))

    index[path_in_vault] = nume_aleator
    _scrie_json(_cale(vault_dir, "index.json"), index)


def list_files(vault_dir, password):
    index = _citeste_index(vault_dir, password)
    return sorted(index.keys())


def read_file(vault_dir, password, path_in_vault):
    index = _citeste_index(vault_dir, password)
    if path_in_vault not in index:
        raise FileNotFoundError(f"Nu există '{path_in_vault}' în seif.")
    with open(_cale(vault_dir, "data", index[path_in_vault]), "rb") as f:
        return f.read()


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
        print(list_files(seif, "parola123"))                      # ['docs/exemplu.txt']
        print(read_file(seif, "parola123", "docs/exemplu.txt"))   # b'salut!'

        try:
            list_files(seif, "parola_gresita")
        except WrongPassword:
            print("WrongPassword a funcționat corect")