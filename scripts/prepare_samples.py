"""Baixa fotografias com licença permissiva e desenha a figura sintética.

As fotos vêm do Wikimedia Commons, redimensionadas para o lado maior de 1280 px.
A figura sintética é desenhada aqui e entra no repositório junto com o código.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend" / "public" / "samples"
API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "Detecta/1.0 (https://github.com/andrepaulodantas/portfolio-visao-computacional)"
ALLOWED = {"CC0", "Public domain", "CC BY 2.0", "CC BY 2.5", "CC BY 3.0", "CC BY 4.0"}

PHOTOS = [
    {
        "id": "gotanda",
        "file": "gotanda.jpg",
        "title": "File:Jr gotanda station platform and train june 2014.jpg",
        "title_pt": "Plataforma em Gotanda",
        "title_en": "Gotanda platform",
    },
    {
        "id": "taichung",
        "file": "taichung.jpg",
        "title": "File:Visitors on Sidewalk Walking to Greater Taichung International Expo Center 20150801.jpg",
        "title_pt": "Calçada em Taichung",
        "title_en": "Taichung sidewalk",
    },
    {
        "id": "retriever",
        "file": "retriever.jpg",
        "title": "File:A Golden Retriever-9 (Barras).JPG",
        "title_pt": "Golden retriever",
        "title_en": "Golden retriever",
    },
    {
        "id": "bus",
        "file": "bus.jpg",
        "title": "File:El Gouna Bus R01.jpg",
        "title_pt": "Ônibus em El Gouna",
        "title_en": "Bus in El Gouna",
    },
]


def _request(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def _plain(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", text).strip()


def metadata(title: str) -> dict:
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime",
            "format": "json",
        }
    )
    payload = json.loads(_request(f"{API}?{query}"))
    pages = payload["query"]["pages"]
    page = next(iter(pages.values()))
    info = page["imageinfo"][0]
    meta = info["extmetadata"]
    license_name = meta["LicenseShortName"]["value"]
    if license_name not in ALLOWED:
        raise SystemExit(f"{title} está sob {license_name}, fora da lista permissiva.")
    artist = _plain(meta.get("Artist", {}).get("value", ""))
    license_url = _plain(meta.get("LicenseUrl", {}).get("value", ""))
    return {
        "license": license_name,
        "artist": artist,
        "license_url": license_url,
        "source": info["descriptionurl"].split("?", 1)[0],
    }


def download_resized(title: str, destination: Path) -> None:
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(title.removeprefix("File:"))
    url += "?width=1280"
    raw = np.frombuffer(_request(url), dtype=np.uint8)
    image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if image is None:
        raise SystemExit(f"Não foi possível decodificar {title}.")
    height, width = image.shape[:2]
    longest = max(height, width)
    if longest > 1280:
        scale = 1280 / float(longest)
        image = cv2.resize(
            image,
            (int(round(width * scale)), int(round(height * scale))),
            interpolation=cv2.INTER_AREA,
        )
    ok, encoded = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 86])
    if not ok:
        raise SystemExit(f"Falha ao gravar {destination.name}.")
    destination.write_bytes(encoded.tobytes())


def write_synthetic(destination: Path) -> None:
    image = np.full((640, 960, 3), (22, 20, 18), dtype=np.uint8)
    cv2.rectangle(image, (70, 70), (250, 470), (235, 235, 235), thickness=-1)
    cv2.rectangle(image, (340, 250), (760, 500), (50, 170, 220), thickness=-1)
    cv2.circle(image, (780, 160), 90, (170, 210, 150), thickness=-1)
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise SystemExit("Falha ao gravar a figura sintética.")
    destination.write_bytes(encoded.tobytes())


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for photo in PHOTOS:
        info = metadata(photo["title"])
        download_resized(photo["title"], OUT / photo["file"])
        credit_pt = f"{info['artist']} — {info['license']} — Wikimedia Commons"
        manifest.append(
            {
                "id": photo["id"],
                "file": photo["file"],
                "title": {"pt": photo["title_pt"], "en": photo["title_en"]},
                "credit": {"pt": credit_pt, "en": credit_pt},
                "license": info["license"],
                "license_url": info["license_url"],
                "author": info["artist"],
                "source": info["source"],
            }
        )
        print(photo["file"], info["license"], info["artist"], (OUT / photo["file"]).stat().st_size)

    write_synthetic(OUT / "sintetico.png")
    manifest.append(
        {
            "id": "sintetico",
            "file": "sintetico.png",
            "title": {"pt": "Figura sintética", "en": "Synthetic figure"},
            "credit": {
                "pt": "Desenhada com OpenCV para este repositório. Licença MIT, junto com o código.",
                "en": "Drawn with OpenCV for this repository. MIT license, same as the code.",
            },
            "license": "MIT",
            "license_url": "https://opensource.org/license/mit",
            "author": "André Paulo Dantas de Araújo",
            "source": "",
        }
    )
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("sintetico.png", (OUT / "sintetico.png").stat().st_size)


if __name__ == "__main__":
    main()
