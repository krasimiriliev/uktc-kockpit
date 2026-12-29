# build.py — В4: истинските данни за кокпита (TASKS.md + PEOPLE.md + Календар)
import datetime
import json
import os
import re
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import mockup  # парсърът на TASKS.md е вече написан и валидиран

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "..", "docs")
TOKEN = os.path.expandvars(r"C:/Users/Admin/AppData/Local/hermes/google_token.json")
PEOPLE = r"H:/My Drive/ADMINISTRATIVNI/CURRENT/PEOPLE.md"
TZ = datetime.timezone(datetime.timedelta(hours=2))


def token():
    t = json.load(open(TOKEN))
    if t.get("access_token", "") and t.get("expires_at", 0) > time_now() + 60:
        return t["access_token"]
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=urllib.parse.urlencode({
            "client_id": t["client_id"], "client_secret": t["client_secret"],
            "refresh_token": t["refresh_token"],
            "grant_type": "refresh_token"}).encode())
    t.update(json.loads(urllib.request.urlopen(req).read()))
    t["expires_at"] = time_now() + t.get("expires_in", 3000)
    json.dump(t, open(TOKEN, "w"))
    return t["access_token"]


def time_now():
    return datetime.datetime.now(datetime.timezone.utc).timestamp()


def api(url):
    r = urllib.request.Request("https://www.googleapis.com" + url,
                               headers={"Authorization": "Bearer " + token()})
    return json.loads(urllib.request.urlopen(r).read())


def bg_holiday_events(tmin, tmax):
    """Празниците на български директно от bg.bulgarian#holiday календара —
    той замества англоезичния без двусмислица по дати."""
    q = ("/calendar/v3/calendars/bg.bulgarian%%23holiday%%40group."
         "v.calendar.google.com/events?timeMin=%s&timeMax=%s"
         "&singleEvents=true&orderBy=startTime&maxResults=60" % (tmin, tmax))
    try:
        return [{"t": e["start"].get("date", e["start"].get("dateTime")),
                 "what": e.get("summary", "(празник)")[:80],
                 "cal": "Празници в България", "where": ""}
                for e in api(q)["items"]]
    except Exception:
        return []


def cal_events(days=7):
    now = datetime.datetime.now(TZ)
    tmin = now.strftime("%Y-%m-%dT%H:%M:%S%z")
    tmax = (now + datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S%z")
    bgmap = bg_holiday_events(urllib.parse.quote_plus(tmin),
                              urllib.parse.quote_plus(tmax))
    out = list(bgmap)
    for c in api("/calendar/v3/users/me/calendarList?maxResults=50")["items"]:
        if c["summary"] == "Holidays in Bulgaria":
            continue  # подменен от българския вариант по-горе
        if not c.get("summary", "").strip():
            continue
        q = ("/calendar/v3/calendars/%s/events?timeMin=%s&timeMax=%s"
             "&singleEvents=true&orderBy=startTime&maxResults=50"
             % (urllib.parse.quote(c["id"], safe=""),
                urllib.parse.quote_plus(tmin), urllib.parse.quote_plus(tmax)))
        try:
            evs = api(q)["items"]
        except Exception:
            continue
        for e in evs:
            st = e["start"].get("dateTime", e["start"].get("date"))
            out.append({"t": st, "what": e.get("summary", "(без заглавие)")[:80],
                        "cal": c["summary"][:40],
                        "where": e.get("location", "")[:40]})
    out.sort(key=lambda x: x["t"])
    seen = set()
    ded = []
    for e in out:  # празници на един ден се сливат в ред
        if e["cal"] == "Празници в България":
            k = ("bg", e["t"][:10])
            if k in seen:
                for d in ded:
                    if d["cal"] == "Празници в България" and d["t"][:10] == e["t"][:10]:
                        d["what"] += " · " + e["what"]
                continue
            seen.add(k)
        else:
            k = (e["t"][:10], e["what"])
            if k in seen:
                continue
            seen.add(k)
        ded.append(e)
    return ded[:60]


def people():
    if not os.path.exists(PEOPLE):
        return {}
    t = open(PEOPLE, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"(?m)^## (.+?)$(.*?)(?=^## |\Z)", t, re.S):
        name = m.group(1).strip()
        fields = dict(re.findall(r"- (\S+?)[:：]\s*([^\n]+)", m.group(2)))
        out[name] = {k: v.strip() for k, v in fields.items()}
    return out


if __name__ == "__main__":
    d = mockup.build_data()
    d["events"] = cal_events()
    d["people"] = people()
    who = {s["id"]: s["fields"].get("хора", "-")
           for x in d["tasks"] for s in x["subs"]}
    for w in d["waits"]:
        w["who"] = who.get(w["sid"], "-")
    for x in d["tasks"]:
        x["people"] = sorted({s["fields"].get("хора", "-").split(",")[0].strip()
                              for s in x["subs"]
                              if s["fields"].get("хора", "-") not in ("-", "")})
    import jsons  # В9: четирите JSON-а + кликащи ресурси/хора в DATA
    jsons.build(d, api)
    # В12: печат на изграждането САМО при истинска промяна в данните — иначе
    # старият gen_ts стои и файловете излизат байт-идентични: нула празни комити.
    def _body(x):
        return json.dumps({k: v for k, v in x.items() if k != "gen_ts"},
                          sort_keys=True, ensure_ascii=False)
    old = None
    try:
        old = json.load(open(os.path.join(WEB, "data.json"), encoding="utf-8"))
    except (OSError, ValueError):
        pass
    d["gen_ts"] = (old.get("gen_ts") if old is not None and _body(old) == _body(d)
                   else time_now())
    json.dump(d, open(os.path.join(WEB, "data.json"), "w",
                      encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(WEB, "data.js"), "w", encoding="utf-8").write(
        "window.DATA=" + json.dumps(d, ensure_ascii=False) + ";")
    print("tasks", len(d["tasks"]), "| events(7d)", len(d["events"]),
          "| people", len(d["people"]))
