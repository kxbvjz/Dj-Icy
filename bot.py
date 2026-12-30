"""ICEDOUT hudební bot: nepravidelně posílá odkazy ze Spotify a YouTube na Discord."""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# ---- NASTAVENÍ ----
SANCE = 0.15          # šance na odeslání při každém spuštění (0.15 = 15 %)
MIN_ROZESTUP_H = 3    # nejmenší pauza mezi skladbami v hodinách
OD_HODINY = 11        # posílat od 11:00
DO_HODINY = 23        # do 23:00 (českého času)
TEXTY = ["🎧", "🧊 teď hraje", "🔊 pusť si to nahlas", "🖤"]
# -------------------

SLOZKA = Path(__file__).parent
STAV = SLOZKA / "stav.json"


def platforma(odkaz):
    if "spotify.com/" in odkaz:
        return "spotify"
    if "youtube.com/" in odkaz or "youtu.be/" in odkaz:
        return "youtube"
    return None


def nacti_odkazy():
    radky = (SLOZKA / "odkazy.txt").read_text(encoding="utf-8-sig").splitlines()
    odkazy = []
    for r in map(str.strip, radky):
        if not r or r.startswith("#"):
            continue
        if r.startswith("https://") and platforma(r):
            odkazy.append(r)
        else:
            print("Přeskakuju neplatný řádek:", r)
    return list(dict.fromkeys(odkazy))


def vyber(odkazy, poslane):
    zbyva = [o for o in odkazy if o not in poslane]
    if not zbyva:  # všechno už zaznělo, jede se znovu
        posledni = poslane[-1:]
        poslane.clear()
        zbyva = [o for o in odkazy if o not in posledni] or odkazy
    # nejdřív platforma, pak skladba, aby se Spotify a YouTube míchaly půl na půl
    p = random.choice(sorted({platforma(o) for o in zbyva}))
    return random.choice([o for o in zbyva if platforma(o) == p])


def posli(webhook, odkaz):
    data = json.dumps({
        "content": f"{random.choice(TEXTY)}\n{odkaz}",
        "allowed_mentions": {"parse": []},
    }).encode()
    req = urllib.request.Request(webhook, data=data, headers={
        "Content-Type": "application/json", "User-Agent": "icedout-hudba/1.0"})
    urllib.request.urlopen(req, timeout=20).close()


def main():
    hned = os.environ.get("HNED") == "true"
    stav = json.loads(STAV.read_text()) if STAV.exists() else {"naposledy": 0, "poslane": []}
    if not hned:
        hodina = datetime.now(ZoneInfo("Europe/Prague")).hour
        if not OD_HODINY <= hodina < DO_HODINY:
            return print("Mimo povolené hodiny.")
        if time.time() - stav["naposledy"] < MIN_ROZESTUP_H * 3600:
            return print("Ještě neuběhla minimální pauza.")
        if random.random() >= SANCE:
            return print("Tentokrát nic, náhoda rozhodla.")

    webhook = os.environ.get("DISCORD_WEBHOOK", "").strip()
    if not webhook:
        sys.exit("Chybí secret DISCORD_WEBHOOK.")
    odkazy = nacti_odkazy()
    if not odkazy:
        sys.exit("V odkazy.txt není žádný platný odkaz.")
    odkaz = vyber(odkazy, stav["poslane"])
    try:
        posli(webhook, odkaz)
    except urllib.error.HTTPError as e:
        sys.exit(f"Discord zprávu odmítl (chyba {e.code}). Zkontroluj webhook.")
    stav["poslane"].append(odkaz)
    stav["naposledy"] = int(time.time())
    STAV.write_text(json.dumps(stav, indent=1))
    print("Odesláno:", odkaz)


if __name__ == "__main__":
    main()
