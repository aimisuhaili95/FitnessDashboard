"""Pulls Garmin Connect activities into activities.json (summary fields only, no GPS)."""
import base64, getpass, io, json, os, sys, tarfile, tempfile
import datetime as dt
from pathlib import Path
from garminconnect import Garmin

OUT = Path("activities.json")


def login_local():
    """Run once on your own computer: python sync_garmin.py --login"""
    email = input("Garmin email: ")
    pw = getpass.getpass("Garmin password: ")
    api = Garmin(email, pw, prompt_mfa=lambda: input("Garmin verification code: "))
    api.login()
    folder = tempfile.mkdtemp()
    client = getattr(api, "garth", None) or getattr(api, "client", None)
    client.dump(folder)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        t.add(folder, arcname=".")
    print("\nCopy the whole next line into a GitHub secret named GARMIN_TOKENS_B64:\n")
    print(base64.b64encode(buf.getvalue()).decode())


def login_ci():
    b64 = os.environ.get("GARMIN_TOKENS_B64")
    if b64:
        folder = tempfile.mkdtemp()
        with tarfile.open(fileobj=io.BytesIO(base64.b64decode(b64)), mode="r:gz") as t:
            t.extractall(folder)
        api = Garmin()
        api.login(folder)
        return api
    api = Garmin(os.environ["GARMIN_EMAIL"], os.environ["GARMIN_PASSWORD"])
    api.login()
    return api


def pretty(key):
    return (key or "other").replace("_", " ").title()


def main():
    if "--login" in sys.argv:
        return login_local()
    old, energy = {}, {}
    if OUT.exists():
        prev = json.loads(OUT.read_text())
        energy = prev.get("energy", {})
        old = {a["id"]: a for a in prev.get("activities", [])}
    days = 30 if old and all("hx" in v for v in old.values()) else int(os.environ.get("DAYS", "730"))
    api = login_ci()
    end = dt.date.today()
    start = end - dt.timedelta(days=days)
    for a in api.get_activities_by_date(start.isoformat(), end.isoformat()):
        mins = round((a.get("duration") or 0) / 60, 1)
        if mins <= 0:
            continue
        z = [round((a.get(f"hrTimeInZone_{i}") or 0) / 60, 1) for i in range(1, 6)]
        old[a["activityId"]] = {
            "id": a["activityId"],
            "date": a["startTimeLocal"][:10],
            "type": pretty((a.get("activityType") or {}).get("typeKey")),
            "mins": mins,
            "km": round((a.get("distance") or 0) / 1000, 2),
            "kcal": round(a.get("calories") or 0),
            "hr": round(a.get("averageHR") or 0),
            "hx": round(a.get("maxHR") or 0),
            "hn": round(a.get("minHR") or 0),
            "z": z if any(z) else None,
            "cad": round(a.get("averageRunningCadenceInStepsPerMinute") or a.get("averageBikingCadenceInRevPerMinute") or 0),
            "sw": round(a.get("averageSwolf") or 0),
        }
    for i in range(15):
        d = (end - dt.timedelta(days=i)).isoformat()
        try:
            vals = [v for v in (api.get_body_battery(d, d)[0].get("bodyBatteryValuesArray") or []) if v and v[1] is not None]
            if vals:
                energy[d] = {"bb": vals[-1][1], "hi": max(v[1] for v in vals), "t": vals[-1][0]}
        except Exception as e:
            print("body battery skipped for", d, e)
    acts = sorted(old.values(), key=lambda x: x["date"])
    OUT.write_text(json.dumps({"updated": dt.datetime.utcnow().isoformat() + "Z", "activities": acts, "energy": energy}, separators=(",", ":")))
    print(f"{len(acts)} activities saved")


main()
