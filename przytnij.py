"""Ujednolica zdjecia z wybranego folderu do jednego rozmiaru (4:3, 1000x750 px).
Domyslnie NIC nie przycina: dopasowuje cale zdjecie i dodaje czarne pasy (male zdjecia sa powiekszane).

Oryginaly zostaja nietkniete. Wynik laduje w osobnym folderze z ta sama struktura podfolderow.

Uzycie:
    python przytnij.py                          # folder "zdjecia" -> "zdjecia_przyciete"
    python przytnij.py E:\\gracoto\\zdj\\zwierzeta   # wybrany folder -> E:\\gracoto\\zdj\\zwierzeta_przyciete
    python przytnij.py E:\\gracoto\\zdj             # caly folder z kategoriami (z podfolderami)
    python przytnij.py zdj\\zwierzeta --przytnij   # przycina od srodka (bez pasow)
    python przytnij.py zdj\\zwierzeta --wyjscie E:\\gracoto\\gotowe   # wlasny folder wyjsciowy

Wymaga biblioteki Pillow:  pip install pillow
Po sprawdzeniu wyniku podmien zdjecia na przyciete i uruchom generuj.py.
"""
import argparse
import os
import sys

from PIL import Image, ImageOps

ROZMIAR = (1000, 750)          # 4:3, tak jak kadr w grze
TLO = (0, 0, 0)                # czarne pasy
EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp", ".tif", ".tiff")

ap = argparse.ArgumentParser(description="Ujednolica zdjecia do 4:3 (1000x750 px).")
ap.add_argument("folder", nargs="?", default="zdjecia",
                help="folder do przetworzenia (domyslnie: zdjecia)")
ap.add_argument("--wyjscie", help="folder wyjsciowy (domyslnie: <folder>_przyciete obok folderu wejsciowego)")
ap.add_argument("--przytnij", action="store_true", help="przycina od srodka zamiast dodawac czarne pasy")
args = ap.parse_args()

WEJSCIE = os.path.normpath(args.folder)
WYJSCIE = os.path.normpath(args.wyjscie) if args.wyjscie else WEJSCIE + "_przyciete"
przytnij = args.przytnij

if not os.path.isdir(WEJSCIE):
    sys.exit(f"Nie znaleziono folderu {WEJSCIE}. Podaj poprawna sciezke, np. python przytnij.py zdj\\zwierzeta")
if os.path.abspath(WEJSCIE) == os.path.abspath(WYJSCIE):
    sys.exit("Folder wejsciowy i wyjsciowy nie moga byc tym samym folderem.")

ile = 0
for katalog, podfoldery, pliki in os.walk(WEJSCIE):
    # nie wchodz do folderu wyjsciowego, jesli lezy wewnatrz wejsciowego
    # oraz pomijaj foldery z wynikami wczesniejszych uruchomien (nazwa konczy sie na _przyciete)
    podfoldery[:] = [d for d in podfoldery
                     if os.path.abspath(os.path.join(katalog, d)) != os.path.abspath(WYJSCIE)
                     and not d.lower().endswith("_przyciete")]
    for nazwa in sorted(pliki):
        if not nazwa.lower().endswith(EXT):
            continue
        zrodlo = os.path.join(katalog, nazwa)
        wzgledna = os.path.relpath(katalog, WEJSCIE)
        cel_dir = os.path.normpath(os.path.join(WYJSCIE, wzgledna))
        os.makedirs(cel_dir, exist_ok=True)
        cel = os.path.join(cel_dir, os.path.splitext(nazwa)[0] + ".jpg")
        try:
            im = Image.open(zrodlo)
            im = ImageOps.exif_transpose(im)          # poprawia obrocenie zdjec z telefonu
            if im.mode in ("RGBA", "LA", "P"):         # przezroczystosc -> biale tlo
                im = im.convert("RGBA")
                tlo = Image.new("RGB", im.size, "white")
                tlo.paste(im, mask=im.split()[-1])
                im = tlo
            else:
                im = im.convert("RGB")
            if przytnij:
                im = ImageOps.fit(im, ROZMIAR, Image.LANCZOS, centering=(0.5, 0.5))
            else:
                im = ImageOps.pad(im, ROZMIAR, Image.LANCZOS, color=TLO, centering=(0.5, 0.5))
            im.save(cel, "JPEG", quality=85, optimize=True)
            ile += 1
        except Exception as e:
            print(f"Pominieto {zrodlo}: {e}")

print(f"Gotowe: {ile} zdjec zapisano w {WYJSCIE} ({'przyciete od srodka' if przytnij else 'cale zdjecie z czarnymi pasami'}).")
