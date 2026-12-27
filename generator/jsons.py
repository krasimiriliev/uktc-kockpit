# jsons.py — В9: четирите огледални JSON-а на TASKS.md (мастерът си остава базата)
# Референция между файловете — само по номера Tn.n / Tn. Самостоятелни задачи: T0.
# data/projects.json · data/tasks.json · data/resources.json · data/people.json
import datetime
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(HERE, "drive_id_cache.json")

T0_TITLE = "Разни (default-project за самостоятелни задачи)"


def norm_key(text):
    t = re.sub(r"\s+", " ", text.strip().lower())
    return t


def person_key(name):
    n = re.sub(r"\(.*?\)", "", name).strip()
    parts = re.split(r"[-\s]+", n)
    if len(parts) >= 2:
        return (parts[0] + " " + parts[-1]).lower()
    return n.lower()


def chunks(res_text):
    """Ресурсен низ -> парчета: линк / път / писмо / бележка."""
    out = re.split(r"\s*\+\s+", res_text)
    return [c.strip() for c in out if c.strip() and c.strip() != "-"]


URL_RE = re.compile(r"https?://\S+")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
PATH_RE = re.compile(r"^[A-Za-z]:[\\/]\S.*")


TRANS = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ж": "zh",
         "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n",
         "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
         "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sht", "ъ": "a",
         "ь": "y", "ю": "yu", "я": "ya"}


def translit(seg):
    return "".join(TRANS.get(ch, ch) for ch in seg.lower())


def classify(chunk):
    u = URL_RE.search(chunk)
    if u:
        url = u.group(0).rstrip(").,;")
        host = url.split("/")[2]
        kind = ("doc" if "docs.google.com" in host else
                "drive" if "drive.google.com" in host else
                "form" if "forms.gle" in host or "forms.google" in host else "link")
        return {"kind": kind, "url": url, "text": chunk}
    if PATH_RE.match(chunk.rstrip("\\")) or chunk.rstrip("\\").lower().startswith("h:"):
        return drive_chunk(chunk)
    if "имейл" in chunk.lower() or "писмо" in chunk.lower() or "email" in chunk.lower():
        em = EMAIL_RE.search(chunk)
        d = DATE_RE.search(chunk)
        q = ""
        if em:
            q = "from:" + em.group(0)
            if d:
                q += " after:%s/%s/%s" % (d.group(3), d.group(2).zfill(2), d.group(1).zfill(2))
        url = ("https://mail.google.com/mail/#search=" +
               urllib_quote(q)) if q else None
        return {"kind": "mail", "url": url, "text": chunk}
    return {"kind": "note", "url": None, "text": chunk}


def urllib_quote(s):
    import urllib.parse
    return urllib.parse.quote(s)


def drive_chunk(chunk):
    p = re.sub(r"\s*\(.*\)\s*$", "", chunk.rstrip(" \\"))  # без бележки в скоби
    rel = re.sub(r"^[A-Za-z]:", "", p.replace("\\", "/")).lstrip("/")
    return {"kind": "drive_path", "path": p, "rel": rel, "url": None,
            "text": chunk}


class DriveLinks:
    """Път в My Drive -> web линк, с кеш и без кеш=нищо не строшава build-а."""

    def __init__(self, api=None):
        self.api = api
        self.cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

    def _find(self, name, parent):
        tries = [name]
        if re.search(r"[\u0400-\u04FF]", name):
            tr = translit(name)
            # реалните папки са с долна черта и без самостоятелното „и"
            nospace = "_".join(w for w in tr.split() if w != "i")
            tries += [tr, tr.replace(" ", "_"), nospace]
        for nm in tries:
            q = urllib_quote("name = '%s' and '%s' in parents and trashed = false"
                             % (nm.replace("'", "\\'"), parent))
            r = self.api("/drive/v3/files?q=%s&fields=files(id,name,mimeType)"
                         "&pageSize=3" % q)
            if r.get("files"):
                return r["files"][0]
        return None

    def link(self, rel):
        if not self.api:
            return None
        rel = re.sub(r"/+", "/", rel)
        low = rel.lower()
        if low in self.cache:
            return self._url(self.cache[low])
        parent, ok = "root", True
        parts = [x for x in rel.split("/") if x and x.lower() != "my drive"]
        try:
            for i, seg in enumerate(parts):
                f = self._find(seg, parent)
                if not f:
                    ok = False
                    break
                last = i == len(parts) - 1
                if last and f["mimeType"] != "application/vnd.google-apps.folder":
                    ident = "file/" + f["id"]
                else:
                    ident = "folder/" + f["id"]
                    parent = f["id"]
            if ok:
                self.cache[low] = ident
                json.dump(self.cache, open(CACHE, "w"), indent=0)
                return self._url(ident)
        except Exception:
            return None
        return None

    @staticmethod
    def _url(ident):
        kind, fid = ident.split("/")
        return ("https://drive.google.com/drive/folders/" + fid if kind == "folder"
                else "https://drive.google.com/file/d/" + fid + "/view")


def build(d, api=None):
    """d = mockup.build_data(); добавя d['RESOURCES'] d['PEOPLE_C'] и пише 4 файла."""
    os.makedirs(DATA, exist_ok=True)
    links = DriveLinks(api)

    projects, tasks, resources = {}, {}, {}
    for x in d["tasks"]:
        pid = x["id"]
        projects[pid] = {
            "title": x["title"], "секция": x["section"],
            "статус": x["fields"].get("статус", "-"),
            "начало": x["fields"].get("начало", "-"),
            "край": x["fields"].get("край", "-"),
            "събитие": x["fields"].get("събитие", "-"),
            "приоритет": x["fields"].get("приоритет", "-"),
            "отговорник": x["fields"].get("отговорник", "-"),
            "задачи": [s["id"] for s in x["subs"]],
            "готово": x["ready"], "общо": x["total"],
            "напредък": round(100 * x["ready"] / x["total"]) if x["total"] else 0,
        }
        for field in ("ресурс", "работна папка"):
            val = x["fields"].get(field, "-")
            if val and val != "-":
                for c in chunks(val):
                    add_resource(resources, classify(c), pid, links)
        for s in x["subs"]:
            tasks[s["id"]] = {
                "проект": pid, "текст": s["desc"],
                "статус": s["fields"].get("статус", "-"),
                "готово": "готово" in s["fields"].get("статус", ""),
                "дата_готово": s.get("done_at"),
                "край": s["fields"].get("край", "-"),
                "хора": s["fields"].get("хора", "-"),
                "чакаме": s["fields"].get("чакаме", "-"),
                "unlock": s["fields"].get("unlock", "-"),
            }
            val = s["fields"].get("ресурс", "-")
            if val and val != "-":
                for c in chunks(val):
                    add_resource(resources, classify(c), s["id"], links)
    projects.setdefault("T0", {"title": T0_TITLE, "задачи": [], "готово": 0,
                               "общо": 0, "напредък": 0})
    for tid in list(tasks):
        if tid.startswith("T0."):
            projects["T0"]["задачи"].append(tid)
            if tasks[tid]["готово"]:
                projects["T0"]["готово"] += 1
    projects["T0"]["общо"] = len(projects["T0"]["задачи"])
    projects["T0"]["напредък"] = (round(100 * projects["T0"]["готово"] /
                                        projects["T0"]["общо"])
                                 if projects["T0"]["общо"] else 0)

    people = {}
    for name, fields in (d.get("people") or {}).items():
        people[person_key(name)] = {"name": name, "контакти": fields, "задачи": []}
    for x in d["tasks"]:
        otv = x["fields"].get("отговорник", "-")
        if otv.startswith("@") and otv != "@аз":
            add_person(people, otv[1:], x["id"])
        if otv == "@аз":
            add_person(people, "Красимир Илиев", x["id"])
        for s in x["subs"]:
            whos = s["fields"].get("хора", "-")
            if whos and whos != "-":
                for w in whos.split(","):
                    add_person(people, w.strip(), s["id"])

    dump("projects.json", projects)
    dump("tasks.json", tasks)
    dump("resources.json", resources)
    dump("people.json", people)
    d["RESOURCES"] = resources
    d["PEOPLE_C"] = people
    return d


def add_person(people, name, tid):
    k = person_key(name)
    if k not in people:
        people[k] = {"name": name, "контакти": {}, "задачи": []}
    if tid not in people[k]["задачи"]:
        people[k]["задачи"].append(tid)


def add_resource(resources, c, tid, links):
    if c["kind"] == "drive_path":
        key = norm_key(c["path"])
        c["url"] = c["url"] or links.link(c["rel"])
    else:
        key = norm_key(c["url"] or c["text"])
    if key in resources:
        if tid not in resources[key]["tasks"]:
            resources[key]["tasks"].append(tid)
    else:
        resources[key] = {"kind": c["kind"], "text": c["text"],
                         "url": c.get("url"), "tasks": [tid]}


def dump(name, obj):
    json.dump(obj, open(os.path.join(DATA, name), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, sort_keys=True)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    import mockup
    print("тест:", list(build(mockup.build_data())["RESOURCES"].values())[:2])
