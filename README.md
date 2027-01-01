# YouTube Downloader

Jednostavna lokalna web aplikacija za preuzimanje YouTube videa u MP4 ili WebM formatu. Koristi `yt-dlp` i ne zahteva dodatne web zavisnosti.

## Pokretanje

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Otvorite `http://127.0.0.1:8000`. Server se pokreće samo na loopback adresi.

## Testovi

```bash
python -m unittest discover -s tests -v
```

## API

`POST /api/download` prihvata JSON:

```json
{
  "url": "https://www.youtube.com/watch?v=...",
  "format": "mp4"
}
```

Uspešan odgovor je video fajl. Greške vraćaju JSON sa poljem `error`.

Preuzimajte samo sadržaj koji imate pravo da preuzmete i poštujte YouTube uslove korišćenja i autorska prava.
