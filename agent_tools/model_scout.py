"""Find Sketchfab models and check them before proposing them. Read-only: never downloads a model.

    python agent_tools/model_scout.py search "aim-9 sidewinder" "jet engine"     downloadable results, unusable ones left out
    python agent_tools/model_scout.py check NAME ID [ID ...]                     tags, licence and warnings, pictures in output/model_scout/NAME.png

Search words are combined with AND, so use short queries. The warnings read the full tag list and description, but read the page too:
an author can take a model from a game or use AI without saying so.
"""
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path(__file__).resolve().parent / "output/model_scout"
API = "https://api.sketchfab.com/v3/"
LICENCES = ("CC Attribution", "CC0 Public Domain")
WARNINGS = {
    "AI": r"\bno[ _-]?ai\b|\bai\b|with[ _-]?ai\b|ai[ _-]?generated|\b(tripo|meshy|rodin|hunyuan)",
    "GAME": r"war ?thunder|warno|half[- ]?life|black ?mesa|\bksp\b|kerbal|world of (tanks|warships)|ripped|extracted from",
    "TERMS": r"not mine|not my (own )?(model|work)|do not (modify|redistribute|edit)|don'?t (modify|redistribute)|non[- ]?commercial|personal use",
}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read()


def licence(model):
    return (model.get("license") or {}).get("label") or "?"


def warnings(model):
    text = " | ".join([model["name"], *(t["name"] for t in model.get("tags", [])), model.get("description") or ""]).lower()
    found = [name for name, pattern in WARNINGS.items() if re.search(pattern, text)]
    return found + ([] if licence(model) in LICENCES else ["LICENCE"])


def search(words):
    query = urllib.parse.urlencode(dict(type="models", q=words, downloadable="true", count=24, sort_by="-likeCount"))
    return json.loads(fetch(API + "search?" + query))["results"]


def look(uid):
    model = json.loads(fetch(API + "models/" + uid))
    picture = min(model["thumbnails"]["images"], key=lambda i: abs(i["width"] - 448))["url"]
    return model, Image.open(io.BytesIO(fetch(picture))).convert("RGB").resize((400, 225))


def check(name, uids):
    with ThreadPoolExecutor(6) as pool:
        found = list(pool.map(look, uids))
    sheet = Image.new("RGB", (1640, (len(found) + 3) // 4 * 255), "white")
    draw, font = ImageDraw.Draw(sheet), ImageFont.truetype("arial.ttf", 16)
    for n, (model, picture) in enumerate(found):
        x, y = n % 4 * 410, n // 4 * 255
        sheet.paste(picture, (x, y))
        draw.text((x + 3, y + 228), f"{n + 1} {model['name'][:42]}", fill="black", font=font)
        print(f"{n + 1} | {model['name']} | {model['user']['displayName']} | {licence(model)} | {model['faceCount']} faces"
              f" | {'' if model.get('isDownloadable') else 'NOT DOWNLOADABLE '}{' '.join(warnings(model)) or 'ok'} | {model['viewerUrl']}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUTPUT / f"{name}.png")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[1] == "search":
        with ThreadPoolExecutor(6) as pool:
            for words, models in zip(sys.argv[2:], pool.map(search, sys.argv[2:])):
                print("##", words)
                for m in models:
                    if not warnings(m):
                        print(f"  {m['uid']} | {m['name'][:60]} | {m['user']['displayName'][:24]} | {m['faceCount']} faces | {m['likeCount']} likes")
    elif len(sys.argv) > 3 and sys.argv[1] == "check":
        check(sys.argv[2], sys.argv[3:])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
