"""
main.py - interfața în linia de comandă a seifului.

Utilizare:
    python main.py encrypt <folder> <seif>
    python main.py ls <seif> [subfolder]
    python main.py add <seif> <fisier> [destinatie_in_seif]
    python main.py decrypt <seif> <folder_iesire>
"""

import argparse
import getpass
import os
import sys

import fake_vault as vault  # când e gata vault.py real: import vault

import navigation


# ---------------------------------------------------------------------------
# Funcții ajutătoare
# ---------------------------------------------------------------------------

def eroare(mesaj):
    """Afișează o eroare și oprește programul."""
    print(f"Eroare: {mesaj}", file=sys.stderr)
    sys.exit(1)


def seif_exista(seif):
    """Un seif are mereu un fișier vault.json."""
    return os.path.isfile(os.path.join(seif, "vault.json"))


def cere_parola_noua():
    """Pentru seif nou: parola se scrie de două ori, să nu o greșim."""
    parola = getpass.getpass("Parola: ")
    if parola == "":
        eroare("parola nu poate fi goală.")
    if parola != getpass.getpass("Repetă parola: "):
        eroare("parolele nu coincid.")
    return parola


def verifica_seif(seif):
    if not seif_exista(seif):
        eroare(f"'{seif}' nu este un seif (lipsește vault.json).")


# ---------------------------------------------------------------------------
# Comenzile
# ---------------------------------------------------------------------------

def cmd_encrypt(args):
    if not os.path.isdir(args.folder):
        eroare(f"'{args.folder}' nu este un folder.")
    if seif_exista(args.seif):
        eroare(f"există deja un seif în '{args.seif}'.")

    # Seiful nu are voie să fie în interiorul folderului criptat
    folder_abs = os.path.abspath(args.folder)
    seif_abs = os.path.abspath(args.seif)
    if seif_abs == folder_abs or seif_abs.startswith(folder_abs + os.sep):
        eroare("seiful trebuie să fie în afara folderului criptat.")

    parola = cere_parola_noua()
    vault.create_vault(args.seif, parola)

    numar = 0
    for radacina, _, fisiere in os.walk(args.folder):
        for nume in sorted(fisiere):
            cale_reala = os.path.join(radacina, nume)
            # calea în seif: relativă la folder, cu / între foldere
            cale_in_seif = os.path.relpath(cale_reala, args.folder).replace(os.sep, "/")
            vault.add_file(args.seif, parola, cale_reala, cale_in_seif)
            print(f"  + {cale_in_seif}")
            numar += 1

    print(f"Gata: {numar} fișiere criptate în '{args.seif}'.")


def cmd_ls(args):
    verifica_seif(args.seif)
    parola = getpass.getpass("Parola: ")

    cai = vault.list_files(args.seif, parola)
    if not navigation.folder_exists(cai, args.subfolder):
        eroare(f"nu există folderul '{args.subfolder}' în seif.")

    continut = navigation.list_folder(cai, args.subfolder)
    if not continut:
        print("(gol)")
    for element in continut:
        print(element)


def cmd_add(args):
    verifica_seif(args.seif)
    if not os.path.isfile(args.fisier):
        eroare(f"'{args.fisier}' nu este un fișier.")

    nume = os.path.basename(args.fisier)
    destinatie = args.destinatie_in_seif
    if not destinatie:
        destinatie = nume                    # implicit: numele fișierului
    elif destinatie.endswith("/"):
        destinatie = destinatie + nume       # 'docs/' -> 'docs/cv.pdf'
    destinatie = navigation.normalize(destinatie)

    parola = getpass.getpass("Parola: ")
    vault.add_file(args.seif, parola, args.fisier, destinatie)
    print(f"Adăugat: {destinatie}")


def cmd_decrypt(args):
    verifica_seif(args.seif)
    # Nu scriem peste fișiere existente: folderul de ieșire trebuie să fie gol
    if os.path.isdir(args.folder_iesire) and os.listdir(args.folder_iesire):
        eroare(f"folderul '{args.folder_iesire}' nu este gol.")

    parola = getpass.getpass("Parola: ")
    cai = vault.list_files(args.seif, parola)

    radacina = os.path.abspath(args.folder_iesire)
    numar = 0
    for cale in cai:
        tinta = os.path.abspath(os.path.join(radacina, *cale.split("/")))
        # protecție: o cale de tip '../x' nu are voie să iasă din folderul de ieșire
        if not tinta.startswith(radacina + os.sep):
            eroare(f"cale suspectă în seif: '{cale}'.")

        continut = vault.read_file(args.seif, parola, cale)
        os.makedirs(os.path.dirname(tinta), exist_ok=True)
        with open(tinta, "wb") as f:
            f.write(continut)
        print(f"  - {cale}")
        numar += 1

    print(f"Gata: {numar} fișiere decriptate în '{args.folder_iesire}'.")


# ---------------------------------------------------------------------------
# Definirea comenzilor și a argumentelor
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        description="Criptează un folder întreg cu o parolă."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # encrypt <folder> <seif>
    p = subparsers.add_parser("encrypt", help="criptează un folder într-un seif nou")
    p.add_argument("folder", help="folderul care se criptează")
    p.add_argument("seif", help="unde se creează seiful")
    p.set_defaults(func=cmd_encrypt)

    # ls <seif> [subfolder]
    p = subparsers.add_parser("ls", help="listează fișierele din seif")
    p.add_argument("seif", help="seiful de listat")
    p.add_argument("subfolder", nargs="?", default="",
                   help="afișează doar conținutul acestui subfolder")
    p.set_defaults(func=cmd_ls)

    # add <seif> <fisier> [destinatie_in_seif]
    p = subparsers.add_parser("add", help="adaugă un fișier în seif")
    p.add_argument("seif", help="seiful existent")
    p.add_argument("fisier", help="fișierul real de adăugat")
    p.add_argument("destinatie_in_seif", nargs="?", default=None,
                   help="calea din seif, ex. docs/cv.pdf (implicit: numele fișierului)")
    p.set_defaults(func=cmd_add)

    # decrypt <seif> <folder_iesire>
    p = subparsers.add_parser("decrypt", help="decriptează seiful într-un folder")
    p.add_argument("seif", help="seiful de decriptat")
    p.add_argument("folder_iesire", help="folderul unde se scriu fișierele decriptate")
    p.set_defaults(func=cmd_decrypt)

    return parser


def main():
    args = build_parser().parse_args()
    try:
        args.func(args)
    except vault.WrongPassword:
        eroare("parolă greșită.")
    except FileNotFoundError as e:
        eroare(str(e))


if __name__ == "__main__":
    main()