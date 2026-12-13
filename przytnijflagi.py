"""Ujednolica zdjecia z wybranego folderu do jednego rozmiaru (4:3, 1000x750 px).
Domyslnie NIC nie przycina: dopasowuje cale zdjecie i dodaje pasy (male zdjecia sa powiekszane).

Oryginaly zostaja nietkniete. Wynik laduje w osobnym folderze z ta sama struktura podfolderow.

Uzycie:
    python przytnij.py                              # folder "zdjecia" -> "zdjecia_przyciete", czarne pasy
    python przytnij.py E:\\gracoto\\zdj\\zwierzeta       # wybrany folder -> E:\\gracoto\\zdj\\zwierzeta_przyciete
    python przytnij.py zdj\\zwierzeta --przytnij       # przycina od srodka (bez pasow)
    python przytnij.py zdj\\zwierzeta --wyjscie E:\\gracoto\\gotowe

Dla FLAG (zeby czarne paski flagi nie zlewaly sie z czarnymi pasami):
    python przytnij.py E:\\gracoto\\zdj\\15_Flagi --tlo szary --ramka
    python przytnij.py E:\\gracoto\\zdj\\15_Flagi --tlo szary --ramka 8 --kolor-ramki bialy

Opcje wygladu pasow:
    --tlo KOLOR          kolor pasow: czarny (domyslnie), bialy, szary, ciemnoszary, jasnoszary,
                         dowolna nazwa angielska (np. navy) albo kod #RRGGBB (np. #808080)
    --ramka [GRUBOSC]    rysuje ramke wokol samego zdjecia (domyslnie 6 px)
    --kolor-ramki KOLOR  kolor ramki (domyslnie bialy), te same nazwy co przy --tlo

Wymaga biblioteki Pillow:  pip install pillow
Skrypt czyta PNG/JPG/WEBP itd. Plikow SVG nie otworzy (najpierw skonwertuj flagi do PNG).
Po sprawdzeniu wyniku podmien zdjecia na przyciete i uruchom generuj.py.
"""
import argparse
import os
import sys

from PIL import Image, ImageColor, ImageDraw, ImageOps

ROZMIAR = (1000, 750)          # 4:3, tak jak kadr w grze
EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp", ".tif", ".tiff")

KOLORY = {
    "czarny": "#000000", "bialy": "#ffffff", "biały": "#ffffff",
    "szary": "#808080", "ciemnoszary": "#404040", "jasnoszary": "#c8c8c8",
}


def kolor(tekst):
    t = tekst.strip().lower()
    try:
        return ImageColor.getrgb(KOLORY.get(t, t))
    except ValueError:
        sys.exit(f"Nieznany kolor: {tekst}. Uzyj np. szary, bialy, navy albo #808080.")


ap = argparse.ArgumentParser(description="Ujednolica zdjecia do 4:3 (1000x750 px).")
ap.add_argument("folder", nargs="?", default="zdjecia",
                help="folder do przetworzenia (domyslnie: zdjecia)")
ap.add_argument("--wyjscie", help="folder wyjsciowy (domyslnie: <folder>_przyciete obok folderu wejsciowego)")
ap.add_argument("--przytnij", action="store_true", help="przycina od srodka zamiast dodawac pasy")
ap.add_argument("--tlo", default="czarny", help="kolor pasow (domyslnie czarny)")
ap.add_argument("--ramka", nargs="?", const=6, type=int, default=0, metavar="GRUBOSC",
                help="ramka wokol zdjecia w px (bez wartosci: 6)")
ap.add_argument("--kolor-ramki", default="bialy", help="kolor ramki (domyslnie bialy)")
args = ap.parse_args()

WEJSCIE = os.path.normpath(args.folder)
WYJSCIE = os.path.normpath(args.wyjscie) if args.wyjscie else WEJSCIE + "_przyciete"
przytnij = args.przytnij
TLO = kolor(args.tlo)
RAMKA = max(0, args.ramka)
KOLOR_RAMKI = kolor(args.kolor_ramki)

if not os.path.isdir(WEJSCIE):
    sys.exit(f"Nie znaleziono folderu {WEJSCIE}. Podaj poprawna sciezke, np. python przytnij.py zdj\\zwierzeta")
if os.path.abspath(WEJSCIE) == os.path.abspath(WYJSCIE):
    sys.exit("Folder wejsciowy i wyjsciowy nie moga byc tym samym folderem.")


def z_pasami(im):
    """Wpisuje cale zdjecie w ROZMIAR, wypelnia pasy kolorem TLO i (opcjonalnie) rysuje ramke."""
    W, H = ROZMIAR
    dostepne = (W - 2 * RAMKA, H - 2 * RAMKA)     # ramka zawsze miesci sie w kadrze
    skala = min(dostepne[0] / im.width, dostepne[1] / im.height)
    nowy = (max(1, round(im.width * skala)), max(1, round(im.height * skala)))
    im = im.resize(nowy, Image.LANCZOS)
    plotno = Image.new("RGB", ROZMIAR, TLO)
    x, y = (W - nowy[0]) // 2, (H - nowy[1]) // 2
    if RAMKA:
        ImageDraw.Draw(plotno).rectangle(
            [x - RAMKA, y - RAMKA, x + nowy[0] - 1 + RAMKA, y + nowy[1] - 1 + RAMKA],
            fill=KOLOR_RAMKI,
        )
    plotno.paste(im, (x, y))
    return plotno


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
                im = z_pasami(im)
            im.save(cel, "JPEG", quality=85, optimize=True)
            ile += 1
        except Exception as e:
            print(f"Pominieto {zrodlo}: {e}")

print(f"Gotowe: {ile} zdjec zapisano w {WYJSCIE} ({'przyciete od srodka' if przytnij else 'cale zdjecie z pasami'}).")
