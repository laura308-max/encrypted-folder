"""
navigation.py - ne ajută să "ne plimbăm" prin folderele din seif.

list_files() din vault ne dă TOATE căile deodată, ca o listă:
    ["cv.pdf", "docs/a.txt", "docs/b.txt", "poze/vara/1.jpg"]

Funcțiile de aici transformă lista asta în ce vrem să afișeze `ls`:
doar ce se află direct într-un folder, ca la un `ls` obișnuit.
"""


def normalize(path):
    """Curăță o cale: '/docs/' sau 'docs\\' devin 'docs'."""
    path = path.replace("\\", "/")
    return path.strip("/")


def folder_exists(paths, subfolder):
    """True dacă în seif există acest subfolder (sau dacă e rădăcina)."""
    subfolder = normalize(subfolder)
    if subfolder == "":
        return True
    prefix = subfolder + "/"
    for path in paths:
        if normalize(path).startswith(prefix):
            return True
    return False


def list_folder(paths, subfolder=""):
    """
    Returnează ce e direct în `subfolder`: întâi folderele (cu / la final),
    apoi fișierele.

    Exemplu, cu paths = ["cv.pdf", "docs/a.txt", "docs/b.txt", "poze/vara/1.jpg"]:
        list_folder(paths)         -> ["docs/", "poze/", "cv.pdf"]
        list_folder(paths, "docs") -> ["a.txt", "b.txt"]
        list_folder(paths, "poze") -> ["vara/"]
    """
    subfolder = normalize(subfolder)
    prefix = subfolder + "/" if subfolder else ""

    foldere = set()
    fisiere = set()

    for path in paths:
        path = normalize(path)
        if not path.startswith(prefix):
            continue  # nu e în folderul cerut

        ramas = path[len(prefix):]  # ce rămâne după folderul cerut
        if "/" in ramas:
            # încă mai are foldere în cale: ținem doar primul folder
            foldere.add(ramas.split("/")[0] + "/")
        else:
            fisiere.add(ramas)

    return sorted(foldere) + sorted(fisiere)


if __name__ == "__main__":
    # Mic test: rulează `python navigation.py`
    exemplu = ["cv.pdf", "docs/a.txt", "docs/b.txt", "poze/vara/1.jpg", "docs2/x.txt"]

    print(list_folder(exemplu))            # ['docs/', 'docs2/', 'poze/', 'cv.pdf']
    print(list_folder(exemplu, "docs"))    # ['a.txt', 'b.txt']
    print(list_folder(exemplu, "/poze/"))  # ['vara/']
    print(folder_exists(exemplu, "docs"))  # True
    print(folder_exists(exemplu, "nope"))  # False