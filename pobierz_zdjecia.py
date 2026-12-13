"""Pobiera kilka zdjec na kazde haslo z listy (Pexels / Pixabay / Unsplash)
i zapisuje je w strukturze pasujacej do generuj.py:

    zdjecia/<kategoria>/<odpowiedz>.jpg
    zdjecia/<kategoria>/<odpowiedz>__2.jpg      (kolejne zdjecia tego samego hasla)

Koncowka "__2", "__3" jest ignorowana przez generuj.py, wiec odpowiedzia
w grze bedzie sama nazwa (np. "slon").

INSTALACJA
    pip install requests

KLUCZE API (darmowe, trzeba sie zarejestrowac; ustaw jako zmienne srodowiskowe)
    Pexels   : https://www.pexels.com/api/            -> PEXELS_API_KEY
    Pixabay  : https://pixabay.com/api/docs/          -> PIXABAY_API_KEY
    Unsplash : https://unsplash.com/developers        -> UNSPLASH_API_KEY  (Access Key)

    Windows (PowerShell):   $env:PEXELS_API_KEY="twoj_klucz"
    Linux/Mac:              export PEXELS_API_KEY="twoj_klucz"

PLIK Z LISTA (lista.txt) - jedna pozycja w linii:
    haslo do wyszukania | odpowiedz w grze
    elephant | słoń
    giraffe | żyrafa
    penguin                (bez "|" odpowiedzia jest samo haslo)

Hasla najlepiej wpisywac po angielsku - serwisy maja wtedy duzo wiecej wynikow.
Linie zaczynajace sie od # sa pomijane.

UZYCIE
    python pobierz_zdjecia.py lista.txt --kategoria "Zwierzeta"
    python pobierz_zdjecia.py lista.txt --kategoria "Zwierzeta" --zrodlo pixabay --ile 5
    python pobierz_zdjecia.py lista.txt --kategoria "01_Zwierzeta" --folder zdjecia

Po pobraniu uruchom python generuj.py, zeby odswiezyc kategorie.json.
Autorzy i linki do zdjec zapisuja sie w pliku zrodla.csv w folderze kategorii.
"""
import argparse
import csv
import os
import re
import sys
import time

import requests

TIMEOUT = 30
PAUZA = 0.6  # sekundy miedzy zapytaniami (limity API)


def bezpieczna_nazwa(s):
    s = s.strip().replace(" ", "_")
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", s)
    return s.strip("._") or "bez_nazwy"


def pexels(haslo, ile, klucz):
    r = requests.get(
        "https://api.pexels.com/v1/search",
        headers={"Authorization": klucz},
        params={"query": haslo, "per_page": ile, "orientation": "landscape"},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return [
        {"url": p["src"]["large"], "autor": p.get("photographer", ""), "strona": p.get("url", "")}
        for p in r.json().get("photos", [])
    ]


def pixabay(haslo, ile, klucz):
    r = requests.get(
        "https://pixabay.com/api/",
        params={
            "key": klucz, "q": haslo, "image_type": "photo",
            "orientation": "horizontal", "per_page": max(3, ile), "safesearch": "true",
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return [
        {"url": h["largeImageURL"], "autor": h.get("user", ""), "strona": h.get("pageURL", "")}
        for h in r.json().get("hits", [])[:ile]
    ]


def unsplash(haslo, ile, klucz):
    naglowki = {"Authorization": f"Client-ID {klucz}"}
    r = requests.get(
        "https://api.unsplash.com/search/photos",
        headers=naglowki,
        params={"query": haslo, "per_page": ile, "orientation": "landscape"},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    wyniki = []
    for p in r.json().get("results", []):
        # wymog regulaminu Unsplash: zglaszanie pobrania
        try:
            requests.get(p["links"]["download_location"], headers=naglowki, timeout=TIMEOUT)
        except Exception:
            pass
        wyniki.append({
            "url": p["urls"]["regular"],
            "autor": p.get("user", {}).get("name", ""),
            "strona": p.get("links", {}).get("html", ""),
        })
    return wyniki


ZRODLA = {
    "pexels": (pexels, "PEXELS_API_KEY"),
    "pixabay": (pixabay, "PIXABAY_API_KEY"),
    "unsplash": (unsplash, "UNSPLASH_API_KEY"),
}


def wczytaj_liste(sciezka):
    pozycje = []
    with open(sciezka, encoding="utf-8") as f:
        for linia in f:
            linia = linia.strip()
            if not linia or linia.startswith("#"):
                continue
            if "|" in linia:
                haslo, odp = [x.strip() for x in linia.split("|", 1)]
            else:
                haslo = odp = linia
            if haslo:
                pozycje.append((haslo, odp or haslo))
    return pozycje


def pobierz_plik(url, cel):
    r = requests.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    with open(cel, "wb") as f:
        f.write(r.content)


def main():
    ap = argparse.ArgumentParser(description="Pobiera zdjecia z listy hasel do folderu kategorii.")
    ap.add_argument("lista", help="plik .txt z haslami")
    ap.add_argument("--kategoria", required=True, help="nazwa podfolderu kategorii (np. Zwierzeta albo 01_Zwierzeta)")
    ap.add_argument("--zrodlo", choices=ZRODLA, default="pexels")
    ap.add_argument("--ile", type=int, default=3, help="ile zdjec na haslo (domyslnie 3)")
    ap.add_argument("--folder", default="zdjecia", help="folder glowny ze zdjeciami (domyslnie zdjecia)")
    args = ap.parse_args()

    szukaj, zmienna = ZRODLA[args.zrodlo]
    klucz = os.environ.get(zmienna)
    if not klucz:
        sys.exit(f"Brak klucza API. Ustaw zmienna srodowiskowa {zmienna} (instrukcja na gorze pliku).")

    pozycje = wczytaj_liste(args.lista)
    if not pozycje:
        sys.exit("Lista jest pusta.")

    cel_folder = os.path.join(args.folder, args.kategoria)
    os.makedirs(cel_folder, exist_ok=True)
    csv_sciezka = os.path.join(cel_folder, "zrodla.csv")
    nowy_csv = not os.path.exists(csv_sciezka)

    pobrane = 0
    with open(csv_sciezka, "a", newline="", encoding="utf-8-sig") as cf:
        zapis = csv.writer(cf, delimiter=";")
        if nowy_csv:
            zapis.writerow(["plik", "zrodlo", "autor", "strona"])

        for haslo, odp in pozycje:
            baza = bezpieczna_nazwa(odp)
            try:
                wyniki = szukaj(haslo, args.ile, klucz)
            except requests.HTTPError as e:
                kod = e.response.status_code if e.response is not None else "?"
                print(f"[BLAD {kod}] {haslo}: {e}")
                if kod == 429:
                    print("Przekroczono limit zapytan. Odczekaj i uruchom ponownie (istniejace pliki sa pomijane).")
                    break
                continue
            except Exception as e:
                print(f"[BLAD] {haslo}: {e}")
                continue

            if not wyniki:
                print(f"[BRAK WYNIKOW] {haslo}")
                continue

            for i, w in enumerate(wyniki, start=1):
                nazwa = f"{baza}.jpg" if i == 1 else f"{baza}__{i}.jpg"
                cel = os.path.join(cel_folder, nazwa)
                if os.path.exists(cel):
                    print(f"pominieto (juz jest): {nazwa}")
                    continue
                try:
                    pobierz_plik(w["url"], cel)
                except Exception as e:
                    print(f"[BLAD pobierania] {nazwa}: {e}")
                    continue
                zapis.writerow([nazwa, args.zrodlo, w["autor"], w["strona"]])
                pobrane += 1
                print(f"OK  {haslo} -> {nazwa}")
            time.sleep(PAUZA)

    print(f"\nGotowe. Pobrano {pobrane} zdjec do {cel_folder}")
    print("Teraz uruchom: python generuj.py")


if __name__ == "__main__":
    main()
