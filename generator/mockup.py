# mockup.py — генератор на uktc-cockpit мокъп (dark) от реалния TASKS.md
import datetime
import json
import os
import re

# В8: мастерът е TASKS.md в корена на репото; Drive копието е само огледало
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "TASKS.md")
TODAY = datetime.date.today()  # В9: жива дата — поправен замръзнал калъп от 23.12


def parse():
    t = open(SRC, encoding="utf-8").read()
    tasks = []
    for s in re.split(r"(?m)^(?=#{1,2} T\d+ )", t)[1:]:
        head = re.match(r"#{1,2} (T\d+) — (.+)", s)
        if not head:
            continue
        tid, title = head.group(1), head.group(2).strip()
        body = s.split("\n- ")[0]
        fm = dict(re.findall(
            r"(статус|приоритет|начало|край|събитие|отговорник|контакт|ресурс|"
            r"работна папка)[:：]\s*([^|\n\r]+)", body))
        subs = []
        parts = re.split(r"(?m)^- (?=T\d+\.\d+ )", s)
        for p in parts[1:]:
            m = re.match(r"(T\d+\.\d+) (.+)", p, re.S)
            if not m:
                continue
            txt = m.group(2)
            desc = txt.split("\n")[0].strip()
            fields = dict(re.findall(
                r"(статус|хора|чакаме|unlock|край|стандарт|ресурс)[:：]\s*([^|\n]+)",
                txt))
            subs.append({"id": m.group(1), "desc": desc,
                         "fields": {k: v.strip() for k, v in fields.items()}})
        tasks.append({"id": tid, "title": title, "section":
                      "Предстоящи" if "## Предстоящи" in s.split(f"## {tid}")[0]
                      else "Текущи",
                      "fields": {k: v.strip() for k, v in fm.items()},
                      "subs": subs})
    # section by position: find where each T lives
    pos = {tid: m.start() for tid in [x["id"] for x in tasks]
           for m in [re.search(r"(?m)^#{1,2} %s " % tid, t)] if m}
    p_end = t.find("## Архив")
    for x in tasks:
        i = pos.get(x["id"], 0)
        sec = re.findall(r"(?m)^## (\w+)", t[:i])
        x["section"] = sec[-1] if sec else "Текущи"
    return tasks


def days(s, base=TODAY):
    try:
        y, m, d = map(int, s.strip()[:10].split("-"))
        return (datetime.date(y, m, d) - base).days
    except Exception:
        return None


def build_data():
    tasks = parse()
    for x in tasks:
        x["age"] = -days(x["fields"].get("начало", ""))
        x["due"] = days(x["fields"].get("край", "") or "-")
        x["ev"] = x["fields"].get("събитие", "-")
        for s in x["subs"]:
            s["wait"] = days(s["fields"].get("край", "")) if \
                s["fields"].get("статус", "").startswith("чака") else None
            m = re.search(r"\((\d{4}-\d\d-\d\d)\)", s["fields"].get("статус", ""))
            s["done_at"] = m.group(1) if m else None
            s["open_age"] = None
        x["ready"] = sum(1 for s in x["subs"] if "готово" in s["fields"].get("статус", ""))
        x["total"] = len(x["subs"])
    waits = []
    for x in tasks:
        for s in x["subs"]:
            if s["fields"].get("статус", "").startswith(("чака", "блокирала")):
                m = re.search(r"agree:\s*(\d{4}-\d\d-\d\d)", s["desc"])
                waits.append({"tid": x["id"], "sid": s["id"],
                              "desc": s["desc"][:80],
                              "st": s["fields"]["статус"].split()[0],
                              "age": -days(m.group(1)) if m else x["age"],
                              "why": s["fields"].get("чакаме") or
                              s["fields"].get("unlock") or "-"})
    return {"generated": str(TODAY), "tasks": tasks, "waits": waits}


if __name__ == "__main__":
    d = build_data()
    json.dump(d, open("docs/data.json", "w", encoding="utf-8"), ensure_ascii=False,
              indent=1)
    open("docs/data.js", "w", encoding="utf-8").write(
        "window.DATA=" + json.dumps(d, ensure_ascii=False) + ";")
    print("tasks", len(d["tasks"]), "| waits", len(d["waits"]))
