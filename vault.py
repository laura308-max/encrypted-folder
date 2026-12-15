# vault.py - Persoana A
# Seiful: un folder care contine fisiere criptate si un index criptat.
#
# Structura seifului pe disc:
#   seif/
#     vault.json   <- salt-ul (necriptat, nu e secret)
#     index.enc    <- dictionar criptat {"cale/in/seif.txt": "nume_aleator.bin"}
#     data/        <- fisierele criptate, cu nume aleatorii
#
# CONTRACTUL (Persoana B foloseste doar aceste functii):
#   WrongPassword, create_vault, add_file, list_files, read_file
#
# Etapa 1: create_vault, add_file
# Etapa 2: list_files, read_file

import json
import os
import secrets

from cryptography.fernet import InvalidToken

from crypto_utils import decrypt_bytes, derive_key, encrypt_bytes, genereaza_salt

FISIER_CONFIG = "vault.json"
FISIER_INDEX = "index.enc"
FOLDER_DATE = "data"


class WrongPassword(Exception):
    """Aruncata cand parola introdusa este gresita."""
    pass


# ---------- Functii ajutatoare (folosite doar in acest fisier) ----------

def _obtine_cheie(vault_dir, password):
    """Citeste salt-ul din vault.json si calculeaza cheia din parola."""
    cale_config = os.path.join(vault_dir, FISIER_CONFIG)
    with open(cale_config, "r", encoding="utf-8") as f:
        config = json.load(f)
    salt = bytes.fromhex(config["salt"])
    return derive_key(password, salt)


def _salveaza_index(vault_dir, key, index):
    """Transforma dictionarul index in text JSON, il cripteaza si il scrie in index.enc."""
    text = json.dumps(index, ensure_ascii=False)
    criptat = encrypt_bytes(key, text.encode("utf-8"))
    with open(os.path.join(vault_dir, FISIER_INDEX), "wb") as f:
        f.write(criptat)


def _incarca_index(vault_dir, key):
    """Citeste index.enc, il decripteaza si returneaza dictionarul.
    Daca parola e gresita, arunca WrongPassword."""
    with open(os.path.join(vault_dir, FISIER_INDEX), "rb") as f:
        criptat = f.read()
    try:
        text = decrypt_bytes(key, criptat)
    except InvalidToken:
        raise WrongPassword("Parola este gresita.")
    return json.loads(text.decode("utf-8"))


# ---------- Functiile din contract ----------

def create_vault(vault_dir, password):
    """Creeaza un seif nou si gol in folderul vault_dir."""
    if os.path.exists(vault_dir) and os.listdir(vault_dir):
        raise FileExistsError(f"Folderul '{vault_dir}' exista deja si nu este gol.")

    os.makedirs(os.path.join(vault_dir, FOLDER_DATE), exist_ok=True)

    salt = genereaza_salt()
    with open(os.path.join(vault_dir, FISIER_CONFIG), "w", encoding="utf-8") as f:
        json.dump({"versiune": 1, "salt": salt.hex()}, f)

    key = derive_key(password, salt)
    _salveaza_index(vault_dir, key, {})


def add_file(vault_dir, password, real_file, path_in_vault):
    """Cripteaza fisierul real_file si il salveaza in seif sub numele path_in_vault."""
    key = _obtine_cheie(vault_dir, password)
    index = _incarca_index(vault_dir, key)  # aici se verifica si parola

    # Folosim mereu "/" in index, ca sa arate la fel pe Windows si Linux.
    path_in_vault = path_in_vault.replace("\\", "/").strip("/")

    with open(real_file, "rb") as f:
        continut = f.read()

    if path_in_vault in index:
        nume_blob = index[path_in_vault]  # fisierul exista deja: il inlocuim
    else:
        nume_blob = secrets.token_hex(16) + ".bin"  # nume nou, aleator

    with open(os.path.join(vault_dir, FOLDER_DATE, nume_blob), "wb") as f:
        f.write(encrypt_bytes(key, continut))

    index[path_in_vault] = nume_blob
    _salveaza_index(vault_dir, key, index)


def list_files(vault_dir, password):
    """Returneaza lista cu toate fisierele din seif, in ordine alfabetica.
    Exemplu: ["docs/notite.txt", "salut.txt"]"""
    key = _obtine_cheie(vault_dir, password)
    index = _incarca_index(vault_dir, key)  # aici se verifica si parola
    return sorted(index.keys())


def read_file(vault_dir, password, path_in_vault):
    """Returneaza continutul decriptat (bytes) al unui fisier din seif."""
    key = _obtine_cheie(vault_dir, password)
    index = _incarca_index(vault_dir, key)  # aici se verifica si parola

    path_in_vault = path_in_vault.replace("\\", "/").strip("/")

    if path_in_vault not in index:
        raise FileNotFoundError(f"Fisierul '{path_in_vault}' nu exista in seif.")

    nume_blob = index[path_in_vault]
    with open(os.path.join(vault_dir, FOLDER_DATE, nume_blob), "rb") as f:
        criptat = f.read()

    return decrypt_bytes(key, criptat)


# ---------- Demonstratie (Etapa 1 + Etapa 2) ----------
# Ruleaza doar cand scrii "python vault.py" in terminal.
if __name__ == "__main__":
    import shutil

    DEMO = "demo_etapa1"
    SEIF = os.path.join(DEMO, "seif")
    PAROLA = "parola123"

    # Pornim de la zero la fiecare rulare.
    if os.path.exists(DEMO):
        shutil.rmtree(DEMO)
    os.makedirs(os.path.join(DEMO, "originale", "docs"))

    # Facem doua fisiere de proba.
    fisier1 = os.path.join(DEMO, "originale", "salut.txt")
    fisier2 = os.path.join(DEMO, "originale", "docs", "notite.txt")
    with open(fisier1, "w", encoding="utf-8") as f:
        f.write("Acesta este un fisier secret.")
    with open(fisier2, "w", encoding="utf-8") as f:
        f.write("Notite importante pentru proiect.")

    # ===== ETAPA 1: punem fisiere in seif =====
    print("===== ETAPA 1: criptare =====")
    print("1. Creez seiful...")
    create_vault(SEIF, PAROLA)

    print("2. Adaug doua fisiere...")
    add_file(SEIF, PAROLA, fisier1, "salut.txt")
    add_file(SEIF, PAROLA, fisier2, "docs/notite.txt")

    print("3. Ce se vede in folderul data/ (nume aleatorii):")
    for nume in os.listdir(os.path.join(SEIF, FOLDER_DATE)):
        print("   ", nume)

    print("4. Cum arata un fisier criptat:")
    primul = os.listdir(os.path.join(SEIF, FOLDER_DATE))[0]
    with open(os.path.join(SEIF, FOLDER_DATE, primul), "rb") as f:
        print("   ", f.read()[:60], "...")

    print("5. Incerc sa adaug un fisier cu parola gresita:")
    try:
        add_file(SEIF, "parola_gresita", fisier1, "altul.txt")
    except WrongPassword as eroare:
        print("    Eroare prinsa:", eroare)

    # ===== ETAPA 2: citim din seif =====
    print()
    print("===== ETAPA 2: citire si decriptare =====")
    print("6. Lista fisierelor din seif (list_files):")
    for cale in list_files(SEIF, PAROLA):
        print("   ", cale)

    print("7. Citesc un singur fisier din seif (read_file):")
    continut = read_file(SEIF, PAROLA, "docs/notite.txt")
    print("    docs/notite.txt contine:", continut.decode("utf-8"))

    print("8. Incerc sa citesc un fisier care nu exista:")
    try:
        read_file(SEIF, PAROLA, "nu_exista.txt")
    except FileNotFoundError as eroare:
        print("    Eroare prinsa:", eroare)

    print("9. Incerc sa listez cu parola gresita:")
    try:
        list_files(SEIF, "parola_gresita")
    except WrongPassword as eroare:
        print("    Eroare prinsa:", eroare)

    print("10. Decriptez tot seiful in demo_etapa1/decriptate/:")
    DECRIPTATE = os.path.join(DEMO, "decriptate")
    for cale in list_files(SEIF, PAROLA):
        destinatie = os.path.join(DECRIPTATE, cale)
        os.makedirs(os.path.dirname(destinatie), exist_ok=True)
        with open(destinatie, "wb") as f:
            f.write(read_file(SEIF, PAROLA, cale))
        print("    scris:", destinatie)

    print("11. Verific ca fisierele decriptate sunt identice cu originalele:")
    for cale in list_files(SEIF, PAROLA):
        with open(os.path.join(DEMO, "originale", cale), "rb") as f:
            original = f.read()
        with open(os.path.join(DECRIPTATE, cale), "rb") as f:
            decriptat = f.read()
        print("   ", cale, "-> identice?", original == decriptat)