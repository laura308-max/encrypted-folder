# encrypted-folder
# Encrypted folder

Program în Python, în linia de comandă, care criptează un folder întreg cu o parolă.
Conținutul seifului poate fi listat (ls), se pot adăuga fișiere noi (add),
iar seiful poate fi decriptat înapoi (decrypt).

## Echipa
- **Persoana A** (laura308-max): criptarea și seiful — `crypto_utils.py`, `vault.py`
- **Persoana B** (Denis0Rsu): interfața în linia de comandă — `main.py`, `navigation.py`, `fake_vault.py`

## Instalare
pip install -r requirements.txt

## Utilizare
python main.py encrypt <folder> <seif>
python main.py ls <seif> [subfolder]
python main.py add <seif> <fisier> [destinatie_in_seif]
python main.py decrypt <seif> <folder_iesire>

## Reguli de versionare și utilizarea AI
Fiecare commit începe cu un marcaj:
- `[AI]` – cod generat de AI
- `[MANUAL]` – cod scris de noi
- `[AI+MANUAL]` – cod generat de AI și modificat de noi

