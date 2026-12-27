# apply.py — В10: прилага опашката outbox.json към мастера TASKS.md
# Едно приложение = една резервна копия в backups/ при всеки запис в TASKS.md.
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
MASTER = os.path.join(ROOT, "TASKS.md")
OUTBOX = os.path.join(ROOT, "outbox.json")
BACKUPS = os.path.join(ROOT, "backups")
ERRLOG = os.path.join(HERE, "outbox_errors.log")


def git(*a):
    return subprocess.run(["git"] + list(a), cwd=ROOT, capture_output=True, text=True)


def field_line(t, tid):
    """Връща (start, end) на реда с полетата на подточка Tn.n."""
    m = re.search(r"(?m)^- %s .*\n((?:^[ \t].*\n?)*)" % re.escape(tid), t)
    if not m:
        return None
    span = m.span(1)
    block = m.group(1)
    # реда с полетата = последния непразен индентиран ред с двоеточие
    lines = [(m.start(1) + mm.start(), m.start(1) + mm.end())
             for mm in re.finditer(r"(?m)^[ \t].+\S.*$", block)]
    for s, e in reversed(lines):
        seg = t[s:e]
        if ":" in seg and not seg.strip().startswith("-"):
            return s, e
    return None


def set_status(t, tid, new):
    if "." not in tid:  # родителска задача: header-полетата след заглавието
        m = re.search(r"(?m)^(#{1,2} %s .*\n)(статус:[^\n]*)" % re.escape(tid), t)
        if not m:
            return None
        return t[:m.start(2)] + "статус: " + new + t[m.end(2):]
    ln = field_line(t, tid)
    if not ln:
        return None
    seg = t[ln[0]:ln[1]]
    if re.search(r"статус:[^|\n]*", seg):
        seg2 = re.sub(r"статус:[^|\n]*", "статус: " + new + " ", seg, count=1)
    else:
        seg2 = "статус: " + new + " | " + seg
    return t[:ln[0]] + seg2 + t[ln[1]:]


def add_resource(t, tid, text):
    if "." not in tid:
        m = re.search(r"(?m)^ресурс:\s*([^\n]*)", t[t.find("# " + tid + " "):]) \
            if ("# " + tid + " ") in t else None
        if not m:
            return None
        s = t.find("# " + tid + " ")
        old = m.group(1).strip()
        val = old + " + " + text if old and old != "-" else text
        ls = s + m.start(1)
        return t[:ls] + val + t[s + m.end(1):]
    ln = field_line(t, tid)
    if not ln:
        return None
    seg = t[ln[0]:ln[1]]
    if re.search(r"ресурс:[^|\n]*", seg):
        seg2 = re.sub(r"ресурс:([^|\n]*)",
                      lambda mm: "ресурс: " + (mm.group(1).strip() + " + " + text
                                               if mm.group(1).strip() not in ("", "-")
                                               else text), seg, count=1)
    else:
        seg2 = seg.rstrip() + " | ресурс: " + text
    return t[:ln[0]] + seg2 + t[ln[1]:]


def ids_ok(t):
    sys.path.insert(0, HERE)
    import mockup
    n_sub = len(re.findall(r"(?m)^- T\d+\.\d+ ", t))
    parsed = sum(len(x["subs"]) for x in mockup.parse())
    return n_sub == parsed


def autosweep(t):
    """В11: проект = приключена, само когато ВСИЧКИТЕ му подточки са готово;
    махне ли се чек и проектът е бил приключен — връща се в ход."""
    changed, spans = [], []
    for m in re.finditer(r"(?m)^(#{1,2} (T\d+) — .*\n(?:.*\n)*?)(?=^#{1,2} T\d+ |\Z)", t):
        blk, tid = m.group(1), m.group(2)
        segs = re.findall(r"(?m)^- T\d+\.\d+ .*(?:\n[ \t]+.*)*", blk)
        if not segs:
            continue
        all_ready = all(re.search(r"статус:\s*готово", s) for s in segs)
        pm = re.search(r"(?m)^статус:\s*([^\n|]+)", blk)
        if not pm:
            continue
        cur = pm.group(1).strip().split()[0] if pm.group(1).strip() else ""
        new = "приключена" if (all_ready and cur != "приключена") else \
              ("в_ход" if (not all_ready and cur == "приключена") else None)
        if new:
            s = m.start(1) + pm.start(1)
            raw = pm.group(1)
            new += " " if raw != raw.rstrip() else ""  # запазва интервала пред |
            spans.append((s, s + len(raw), new))
            changed.append("%s→%s" % (tid, new.strip()))
    for s, e, new in sorted(spans, reverse=True):  # отзад напред — позициите не се местят
        t = t[:s] + new + t[e:]
    return t, changed


def main():
    git("pull", "--rebase", "--autostash", "origin", "master")
    ops = []
    if os.path.exists(OUTBOX):
        try:
            ops = json.load(open(OUTBOX, encoding="utf-8"))
            assert isinstance(ops, list)
        except Exception as e:
            with open(ERRLOG, "a", encoding="utf-8") as f:
                f.write("%s outbox.json е невалиден JSON: %s — оставен необработен\n"
                        % (datetime.datetime.now().isoformat(), e))
            print("outbox.json е невалиден — оставен на мира, веригата продължава")
            return 0
    t = open(MASTER, encoding="utf-8").read()
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    done, failed = [], []
    today = datetime.date.today().isoformat()
    for op in ops:
        try:
            kind, tid = op.get("op"), op.get("id", "")
            if kind == "done":
                nt = set_status(t, tid, "готово (%s)" % today)
            elif kind == "undone":
                nt = set_status(t, tid, "в_ход")
            elif kind == "res_add":
                nt = add_resource(t, tid, str(op.get("text", "")).strip())
            else:
                nt = None
            if nt is None:
                raise ValueError("не намерих %s за %s" % (kind, tid))
            t = nt
            done.append(op)
        except Exception as e:
            failed.append((op, str(e)))
    t, swept = autosweep(t)  # В11: авто-приключване, независимо дали е имало op-и
    if done or swept:
        os.makedirs(BACKUPS, exist_ok=True)
        bak = os.path.join(BACKUPS, "TASKS-before-%s.md" % stamp)
        shutil.copyfile(MASTER, bak)
        open(MASTER, "w", encoding="utf-8").write(t)
        if not ids_ok(t):
            shutil.copyfile(bak, MASTER)
            with open(ERRLOG, "a", encoding="utf-8") as f:
                f.write("%s ПРОВЕРКА СЕ ВЪЗРАЗИ — всичко върнато от %s\n" % (stamp, bak))
            print("ПРОВЕРКА СЕ ВЪЗРАЗИ — master върнат, op-ите чакат")
            return 3
    else:
        print("опашката е празна, авто-метенето без промяна")
        return 0
    json.dump(failed, open(OUTBOX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if failed:
        with open(ERRLOG, "a", encoding="utf-8") as f:
            for op, e in failed:
                f.write("%s %s %s: %s\n" % (stamp, op.get("op"), op.get("id"), e))
    print("приложени %d, с грешка %d, авто %s (копие: %s)"
          % (len(done), len(failed), ",".join(swept) or "-",
             os.path.join(BACKUPS, "TASKS-before-%s.md" % stamp)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
