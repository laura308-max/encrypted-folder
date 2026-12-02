
class WrongPassword(Exception):
    """Aruncată când parola introdusă este greșită."""
    pass


def create_vault(vault_dir, password):
    """Creează un seif nou și gol în folderul vault_dir."""
    pass


def add_file(vault_dir, password, real_file, path_in_vault):
    """Criptează fișierul real_file și îl salvează în seif sub numele path_in_vault
    (ex: "docs/cv.pdf")."""
    pass


def list_files(vault_dir, password):
    """Returnează lista cu toate fișierele din seif, ex: ["docs/cv.pdf", "poze/a.jpg"]."""
    pass


def read_file(vault_dir, password, path_in_vault):
    """Returnează conținutul decriptat (bytes) al unui fișier din seif."""
    pass