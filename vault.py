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
#   WrongPassword, create_vault, add_file, list_files, read_file,
#   remove_file, rename_file, change_password, vault_info
#
# Etapa 1: create_vault, add_file
# Etapa 2: list_files, read_file, remove_file, rename_file,
#          change_password, vault_info, lungimea minima a parolei

import json
import os
import secrets

from cryptography.fernet import InvalidToken

from crypto_utils import decrypt_bytes, derive_key, encrypt_bytes, genereaza_salt

FISIER_CONFIG = "vault.json"
FISIER_INDEX = "index.enc"
FOLDER_DATE = "data"
LUNGIME_MINIMA_PAROLA = 6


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


def _verifica_parola_noua(password):
    """Opreste programul daca parola noua este prea scurta."""
    if len(password) < LUNGIME_MINIMA_PAROLA:
        raise ValueError(
            f"Parola trebuie sa aiba cel putin {LUNGIME_MINIMA_PAROLA} caractere."
        )


# ---------- Functiile din contract ----------

def create_vault(vault_dir, password):
    """Creeaza un seif nou si gol in folderul vault_dir."""
    _verifica_parola_noua(password)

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


def remove_file(vault_dir, password, path_in_vault):
    """Sterge un fisier din seif: fisierul criptat din data/ si randul din inventar."""
    key = _obtine_cheie(vault_dir, password)
    index = _incarca_index(vault_dir, key)

    path_in_vault = path_in_vault.replace("\\", "/").strip("/")
    if path_in_vault not in index:
        raise FileNotFoundError(f"Fisierul '{path_in_vault}' nu exista in seif.")

    nume_blob = index.pop(path_in_vault)  # il scoatem din inventar
    os.remove(os.path.join(vault_dir, FOLDER_DATE, nume_blob))  # stergem fisierul criptat
    _salveaza_index(vault_dir, key, index)


def rename_file(vault_dir, password, old_path, new_path):
    """Redenumeste sau muta un fisier in seif. Se schimba doar inventarul:
    fisierul criptat din data/ ramane neatins."""
    key = _obtine_cheie(vault_dir, password)
    index = _incarca_index(vault_dir, key)

    old_path = old_path.replace("\\", "/").strip("/")
    new_path = new_path.replace("\\", "/").strip("/")

    if old_path not in index:
        raise FileNotFoundError(f"Fisierul '{old_path}' nu exista in seif.")
    if new_path in index:
        raise FileExistsError(f"Exista deja un fisier '{new_path}' in seif.")

    index[new_path] = index.pop(old_path)  # acelasi fisier criptat, nume nou
    _salveaza_index(vault_dir, key, index)


def change_password(vault_dir, old_password, new_password):
    """Schimba parola seifului: decripteaza totul cu cheia veche
    si cripteaza din nou cu o cheie noua (si un salt nou)."""
    _verifica_parola_noua(new_password)

    cheie_veche = _obtine_cheie(vault_dir, old_password)
    index = _incarca_index(vault_dir, cheie_veche)  # verifica parola veche

    # 1. Decriptam toate fisierele in memorie, cu cheia veche.
    continuturi = {}
    for nume_blob in index.values():
        with open(os.path.join(vault_dir, FOLDER_DATE, nume_blob), "rb") as f:
            continuturi[nume_blob] = decrypt_bytes(cheie_veche, f.read())

    # 2. Facem un salt nou si o cheie noua.
    salt_nou = genereaza_salt()
    cheie_noua = derive_key(new_password, salt_nou)

    # 3. Criptam din nou fiecare fisier, cu cheia noua.
    for nume_blob, continut in continuturi.items():
        with open(os.path.join(vault_dir, FOLDER_DATE, nume_blob), "wb") as f:
            f.write(encrypt_bytes(cheie_noua, continut))

    # 4. Salvam salt-ul nou si inventarul criptat cu cheia noua.
    with open(os.path.join(vault_dir, FISIER_CONFIG), "w", encoding="utf-8") as f:
        json.dump({"versiune": 1, "salt": salt_nou.hex()}, f)
    _salveaza_index(vault_dir, cheie_noua, index)


def vault_info(vault_dir, password):
    """Returneaza un dictionar cu informatii despre seif:
    numarul de fisiere si cati bytes ocupa fisierele criptate."""
    key = _obtine_cheie(vault_dir, password)
    index = _incarca_index(vault_dir, key)

    total_bytes = 0
    for nume_blob in index.values():
        total_bytes += os.path.getsize(os.path.join(vault_dir, FOLDER_DATE, nume_blob))

    return {"numar_fisiere": len(index), "bytes_criptati": total_bytes}

# ---------- Lucrul cu foldere intregi ----------

def add_folder(vault_dir, password, folder, prefix=""):
    """Adauga in seif toate fisierele dintr-un folder, pastrand subfolderele.
    prefix = unde sa apara in seif (ex: "poze/"); "" inseamna radacina seifului.
    Returneaza lista cailor adaugate."""
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"Folderul '{folder}' nu exista.")

    prefix = prefix.replace("\\", "/").strip("/")
    if prefix != "":
        prefix = prefix + "/"

    adaugate = []
    for radacina, _, fisiere in os.walk(folder):
        for nume in sorted(fisiere):
            cale_reala = os.path.join(radacina, nume)
            # calea fata de folderul de pornire, ex: "docs/notite.txt"
            relativa = os.path.relpath(cale_reala, folder).replace(os.sep, "/")
            add_file(vault_dir, password, cale_reala, prefix + relativa)
            adaugate.append(prefix + relativa)
    return adaugate

def encrypt_folder(folder, vault_dir, password):
    """Cripteaza un folder intreg intr-un seif NOU.
    Returneaza lista cailor criptate."""
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"Folderul '{folder}' nu exista.")
    create_vault(vault_dir, password)
    return add_folder(vault_dir, password, folder)

def decrypt_vault(vault_dir, password, output_dir):
    """Decripteaza TOT seiful in output_dir, refacand folderele si numele originale.
    Returneaza lista cailor decriptate."""
    if os.path.exists(output_dir) and os.listdir(output_dir):
        raise FileExistsError(f"Folderul '{output_dir}' exista deja si nu este gol.")

    cai = list_files(vault_dir, password)  # verifica si parola
    for cale in cai:
        destinatie = os.path.join(output_dir, *cale.split("/"))
        os.makedirs(os.path.dirname(destinatie), exist_ok=True)
        with open(destinatie, "wb") as f:
            f.write(read_file(vault_dir, password, cale))
    return cai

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

    # ===== ETAPA 2 (extra): gestionarea seifului =====
    print()
    print("===== ETAPA 2: gestionarea seifului =====")
    print("12. Informatii despre seif (vault_info):")
    info = vault_info(SEIF, PAROLA)
    print("    Fisiere:", info["numar_fisiere"], "| Bytes criptati:", info["bytes_criptati"])

    print("13. Redenumesc salut.txt in arhiva/salut_vechi.txt (rename_file):")
    rename_file(SEIF, PAROLA, "salut.txt", "arhiva/salut_vechi.txt")
    print("    Lista acum:", list_files(SEIF, PAROLA))

    print("14. Sterg docs/notite.txt din seif (remove_file):")
    remove_file(SEIF, PAROLA, "docs/notite.txt")
    print("    Lista acum:", list_files(SEIF, PAROLA))
    print("    Fisiere in data/:", len(os.listdir(os.path.join(SEIF, FOLDER_DATE))))

    print("15. Schimb parola din 'parola123' in 'parolaNoua456' (change_password):")
    change_password(SEIF, PAROLA, "parolaNoua456")
    try:
        list_files(SEIF, PAROLA)
    except WrongPassword:
        print("    Parola veche nu mai merge.")
    continut = read_file(SEIF, "parolaNoua456", "arhiva/salut_vechi.txt")
    print("    Cu parola noua citesc:", continut.decode("utf-8"))

    print("16. Incerc o parola noua prea scurta:")
    try:
        change_password(SEIF, "parolaNoua456", "abc")
    except ValueError as eroare:
        print("    Eroare prinsa:", eroare)


    # ===== ETAPA 2 : foldere intregi =====
    print()
    print("===== ETAPA 2: foldere intregi =====")
    print("17. Criptez tot folderul 'originale' intr-un seif nou (encrypt_folder):")
    SEIF2 = os.path.join(DEMO, "seif2")
    for cale in encrypt_folder(os.path.join(DEMO, "originale"), SEIF2, PAROLA):
        print("    +", cale)

    print("18. Adaug un folder nou intr-un seif deja criptat (add_folder):")
    os.makedirs(os.path.join(DEMO, "noi"))
    with open(os.path.join(DEMO, "noi", "lista.txt"), "w", encoding="utf-8") as f:
        f.write("Lista de cumparaturi.")
    for cale in add_folder(SEIF2, PAROLA, os.path.join(DEMO, "noi"), "extra"):
        print("    +", cale)

    print("19. Decriptez tot seiful in demo_etapa1/decriptate2/ (decrypt_vault):")
    for cale in decrypt_vault(SEIF2, PAROLA, os.path.join(DEMO, "decriptate2")):
        print("    -", cale)