"""Porzadkuje nazwy plikow ze zdjeciami w folderze kategorii:

  - podkreslniki zamienia na spacje        niedzwiedz_polarny.jpg -> Niedzwiedz polarny.jpg
  - pierwsza litera nazwy robi wielka       slon.jpg -> Slon.jpg
  - usuwa koncowke __2, __3 ...            ALE tylko wtedy, gdy nie powstanie kolizja
                                            (dwa pliki nie moga miec tej samej nazwy w jednym folderze)
  - koncowka _pelne (pelne ujecie dla generuj.py) zostaje nietknieta

Domyslnie tylko POKAZUJE, co zostanie zmienione. Dodaj --go, zeby naprawde zmienic nazwy.

UZYCIE
    py popraw_nazwy.py E:\\gracoto\\zdj\\zwierzeta            (podglad)
    py popraw_nazwy.py E:\\gracoto\\zdj\\zwierzeta --go       (zmiana)
    py popraw_nazwy.py E:\\gracoto\\zdj --go -r               (-r: tez wszystkie podfoldery)
    py popraw_nazwy.py E:\\gracoto\\zdj\\zwierzeta --go --kazde-slowo
        (--kazde-slowo: kazde slowo wielka litera, np. "Niedzwiedz Polarny")

Jesli w folderze jest zrodla.csv (z pobierz_zdjecia.py), nazwy plikow w nim tez zostana zaktualizowane.
"""
import argparse
import csv
import os
import re
import sys
from pathlib import Path

EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".svg"}
SUFIKS = re.compile(r"__(\d+)$")


def popraw_baze(baza, kazde_slowo):
    baza = re.sub(r"\s+", " ", baza.replace("_", " ")).strip()
    if kazde_slowo:
        return " ".join(w[:1].upper() + w[1:] for w in baza.split(" "))
    return baza[:1].upper() + baza[1:]


def rozbij(plik):
    """Zwraca (baza, jest_pelne, numer_lub_None, rozszerzenie)."""
    stem, ext = plik.stem, plik.suffix.lower()
    m = SUFIKS.search(stem)
    num = int(m.group(1)) if m else None
    if m:
        stem = stem[: m.start()]
    pelne = stem.lower().endswith("_pelne")
    if pelne:
        stem = stem[:-6]
    return stem, pelne, num, ext


def zbuduj(baza, pelne, num, ext, kazde_slowo):
    return popraw_baze(baza, kazde_slowo) + ("_pelne" if pelne else "") + (f"__{num}" if num else "") + ext


def aktualizuj_csv(folder, mapa):
    p = folder / "zrodla.csv"
    if not p.exists() or not mapa:
        return
    with open(p, encoding="utf-8-sig", newline="") as f:
        wiersze = list(csv.reader(f, delimiter=";"))
    for r in wiersze[1:]:
        if r and r[0] in mapa:
            r[0] = mapa[r[0]]
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows(wiersze)


def przetworz(folder, go, kazde_slowo):
    pliki = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in EXT]
    if not pliki:
        return 0

    # pliki bez numeru maja pierwszenstwo, potem __2, __3...
    pliki.sort(key=lambda f: ((rozbij(f)[2] or 0), f.name.lower()))

    zajete = {}  # nowa_nazwa_male -> oryginalny plik
    plan = []    # (plik, nowa_nazwa)
    for f in pliki:
        baza, pelne, num, ext = rozbij(f)
        cel = zbuduj(baza, pelne, None, ext, kazde_slowo)
        if cel.lower() in zajete and zajete[cel.lower()] != f:
            if num:
                cel = zbuduj(baza, pelne, num, ext, kazde_slowo)  # zostaje __N
            if cel.lower() in zajete and zajete[cel.lower()] != f:
                print(f"POMINIETO (kolizja): {f.name}")
                continue
        zajete[cel.lower()] = f
        plan.append((f, cel))

    zmiany = [(f, n) for f, n in plan if f.name != n]
    for f, n in zmiany:
        print(f"{f.name}  ->  {n}")

    if go and zmiany:
        # dwa etapy (przez nazwy tymczasowe), zeby uniknac kolizji i problemow z wielkoscia liter w Windows
        tymczasowe = []
        for i, (f, n) in enumerate(zmiany):
            tmp = f.with_name(f"__tmp_{os.getpid()}_{i}{f.suffix}")
            f.rename(tmp)
            tymczasowe.append((tmp, f.with_name(n)))
        for tmp, cel in tymczasowe:
            tmp.rename(cel)
        aktualizuj_csv(folder, {f.name: n for f, n in zmiany})
    return len(zmiany)


def main():
    ap = argparse.ArgumentParser(description="Porzadkuje nazwy plikow ze zdjeciami.")
    ap.add_argument("folder")
    ap.add_argument("--go", action="store_true", help="naprawde zmien nazwy (bez tego tylko podglad)")
    ap.add_argument("-r", "--podfoldery", action="store_true", help="przetwarzaj tez podfoldery")
    ap.add_argument("--kazde-slowo", action="store_true", help="kazde slowo wielka litera")
    args = ap.parse_args()

    korzen = Path(args.folder)
    if not korzen.is_dir():
        sys.exit(f"Nie ma takiego folderu: {korzen}")

    foldery = [korzen]
    if args.podfoldery:
        foldery = [Path(d) for d, _, _ in os.walk(korzen)]

    razem = 0
    for fol in foldery:
        razem += przetworz(fol, args.go, args.kazde_slowo)

    if args.go:
        print(f"\nGotowe. Zmieniono {razem} nazw.")
    else:
        print(f"\nTo byl tylko podglad ({razem} zmian). Dodaj --go, zeby zmienic nazwy.")


if __name__ == "__main__":
    main()
