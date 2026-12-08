# crypto_utils.py - Persoana A
# Functiile de baza pentru criptare: parola -> cheie, criptare si decriptare de bytes.

import base64
import os
from functools import lru_cache

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# De cate ori se amesteca parola. Cu cat e mai mare, cu atat e mai greu
# pentru un atacator sa ghiceasca parola (dar si calculul dureaza mai mult).
ITERATII = 600_000

# Cati bytes aleatori are un salt.
LUNGIME_SALT = 16


def genereaza_salt():
    """Returneaza 16 bytes aleatori. Fiecare seif nou primeste salt-ul lui."""
    return os.urandom(LUNGIME_SALT)


@lru_cache(maxsize=8)
def derive_key(password, salt):
    """Transforma o parola (text) si un salt (bytes) intr-o cheie Fernet.

    Aceeasi parola + acelasi salt dau mereu aceeasi cheie.
    @lru_cache tine minte rezultatul, ca sa nu-l recalculam la fiecare fisier.
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=ITERATII,
    )
    cheie_bruta = kdf.derive(password.encode("utf-8"))
    return base64.urlsafe_b64encode(cheie_bruta)


def encrypt_bytes(key, data):
    """Cripteaza bytes cu cheia data. Returneaza bytes criptati."""
    return Fernet(key).encrypt(data)


def decrypt_bytes(key, data):
    """Decripteaza bytes. Daca cheia e gresita, arunca InvalidToken."""
    return Fernet(key).decrypt(data)


# Test: ruleaza doar cand scrii "python crypto_utils.py" in terminal.
if __name__ == "__main__":
    salt = genereaza_salt()
    cheie = derive_key("parola123", salt)

    mesaj = "Salut! Acesta este un mesaj secret.".encode("utf-8")
    criptat = encrypt_bytes(cheie, mesaj)
    decriptat = decrypt_bytes(cheie, criptat)

    print("Mesaj original: ", mesaj)
    print("Mesaj criptat:  ", criptat[:60], "...")
    print("Mesaj decriptat:", decriptat)
    print("Identice?", mesaj == decriptat)

    # Incercam si cu o parola gresita
    cheie_gresita = derive_key("alta_parola", salt)
    try:
        decrypt_bytes(cheie_gresita, criptat)
    except Exception as eroare:
        print("Cu parola gresita apare eroarea:", type(eroare).__name__)
