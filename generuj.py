"""Skanuje folder zdjecia/ i tworzy plik kategorie.json dla gry.

Struktura:  zdjecia/<kategoria>/<zdjecie>.jpg
- nazwa folderu = nazwa kategorii (prefiks z numerem, np. "01_Zwierzeta", ustala kolejnosc i jest ukrywany)
- nazwa pliku   = domyslna odpowiedz (np. "slon_afrykanski.jpg" -> "slon afrykanski"; koncowka "__2" jest ignorowana)
Zdjecie "nazwa_pelne.jpg" laczy sie ze zdjeciem "nazwa.jpg": po odpowiedzi gra pokaze pelne ujecie.
Odpowiedzi i punkty kadru ("fokus") poprawione recznie w kategorie.json sa zachowane przy kolejnym uruchomieniu.

Uzycie:  python generuj.py
"""
import json, os, re

ROOT, OUT = "zdjecia", "kategorie.json"
EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif")

stare = {}
if os.path.exists(OUT):
    try:
        with open(OUT, encoding="utf-8") as f:
            for k in json.load(f).get("kategorie", []):
                for z in k.get("zdjecia", []):
                    stare[z["plik"]] = z
    except Exception:
        pass

kategorie = []
for d in sorted(os.listdir(ROOT)):
    sciezka = os.path.join(ROOT, d)
    if not os.path.isdir(sciezka):
        continue
    zdjecia = []
    wszystkie = [f for f in sorted(os.listdir(sciezka)) if f.lower().endswith(EXT)]
    pelne = {}
    glowne = []
    for f in wszystkie:
        r = os.path.splitext(f)[0]
        if r.lower().endswith("_pelne"):
            pelne[r[:-6].lower()] = f
        else:
            glowne.append(f)
    for plik in glowne:
        if True:
            p = f"{ROOT}/{d}/{plik}"
            st = stare.get(p, {})
            odp = st.get("odp") or re.sub(r"[_-]+", " ", re.sub(r"__\d+$", "", os.path.splitext(plik)[0])).strip()
            wpis = {"plik": p, "odp": odp}
            if st.get("fokus"):
                wpis["fokus"] = st["fokus"]
            klucz = os.path.splitext(plik)[0].lower()
            if klucz in pelne:
                wpis["pelne"] = f"{ROOT}/{d}/{pelne[klucz]}"
            zdjecia.append(wpis)
    if zdjecia:
        nazwa = re.sub(r"^\d+[_\-. ]*", "", d).replace("_", " ").strip() or d
        kategorie.append({"nazwa": nazwa, "zdjecia": zdjecia})

if len(kategorie) > 25:
    print(f"Uwaga: znaleziono {len(kategorie)} kategorii, gra pokaze pierwsze 25.")

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"kategorie": kategorie}, f, ensure_ascii=False, indent=2)

print(f"Zapisano {OUT}: {len(kategorie)} kategorii, {sum(len(k['zdjecia']) for k in kategorie)} zdjec.")
