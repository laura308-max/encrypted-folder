"""
main.py - interfața în linia de comandă a seifului.

Utilizare (ca în README):
    python main.py encrypt <folder> <seif>
    python main.py ls <seif> [subfolder]
    python main.py add <seif> <fisier> [destinatie_in_seif]
    python main.py decrypt <seif> <folder_iesire>

Deocamdată fiecare comandă doar AFIȘEAZĂ ce a primit.
Apelurile reale către vault vor fi adăugate mai târziu.
"""

import argparse
import getpass
import os

import fake_vault as vault  # când e gata vault.py real: import vault


# ---------------------------------------------------------------------------
# Funcțiile comenzilor: fiecare primește "args" (ce a scris utilizatorul)
# ---------------------------------------------------------------------------

def cmd_encrypt(args):
    password = getpass.getpass("Parola: ")
    print("[encrypt]")
    print(f"  folder de criptat : {args.folder}")
    print(f"  seif              : {args.seif}")
    print(f"  parola primită    : {len(password)} caractere")


def cmd_ls(args):
    password = getpass.getpass("Parola: ")
    print("[ls]")
    print(f"  seif              : {args.seif}")
    print(f"  subfolder         : {args.subfolder or '(rădăcina seifului)'}")
    print(f"  parola primită    : {len(password)} caractere")


def cmd_add(args):
    password = getpass.getpass("Parola: ")
    # Dacă nu s-a dat destinația, folosim numele fișierului (ex. cv.pdf)
    destinatie = args.destinatie_in_seif or os.path.basename(args.fisier)
    print("[add]")
    print(f"  seif              : {args.seif}")
    print(f"  fișier real       : {args.fisier}")
    print(f"  destinație în seif: {destinatie}")
    print(f"  parola primită    : {len(password)} caractere")


def cmd_decrypt(args):
    password = getpass.getpass("Parola: ")
    print("[decrypt]")
    print(f"  seif              : {args.seif}")
    print(f"  folder de ieșire  : {args.folder_iesire}")
    print(f"  parola primită    : {len(password)} caractere")


# ---------------------------------------------------------------------------
# Definirea comenzilor și a argumentelor
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        description="Criptează un folder întreg cu o parolă."
    )
    # Fiecare comandă (encrypt, ls, ...) este o "subcomandă"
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
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)  # apelează funcția comenzii alese


if __name__ == "__main__":
    main()