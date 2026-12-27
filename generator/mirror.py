# mirror.py — В8: мастер TASKS.md (репото) -> огледало в Drive, с предпазител
# ПРЕДИ всеки запис сверява хеша на копието в Drive с последния записан от нас.
# Разминаване = някой е променял там с ръка -> скриптът спира и оставя сигнал, не трие.
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
MASTER = os.path.join(ROOT, "TASKS.md")
MIRROR = r"H:/My Drive/ADMINISTRATIVNI/CURRENT/TASKS.md"
STATE = os.path.join(HERE, "mirror_state.json")
ALARM = os.path.join(ROOT, "MIRROR_CONFLICT.txt")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    if not os.path.exists(MASTER):
        print("ГРЕШКА: майстор TASKS.md липсва в репото:", MASTER)
        return 1
    m_sha = sha(MASTER)
    d_sha = sha(MIRROR) if os.path.exists(MIRROR) else None
    state = {}
    if os.path.exists(STATE):
        state = json.load(open(STATE))
    last = state.get("mirror_sha")

    if d_sha and last and d_sha != last and d_sha != m_sha:
        with open(ALARM, "w", encoding="utf-8") as f:
            f.write("огледалото в Drive е променяно извън веригата\n"
                    "огледало: %s\nпоследен наш запис: %s\nмастер: %s\n"
                    % (d_sha, last, m_sha))
        print("КОНФЛИКТ: копието в Drive е променяно с ръка — не трия нищо.")
        print("  огледало", d_sha[:12], "|our last", last[:12], "|master", m_sha[:12])
        return 2

    if os.path.exists(ALARM):
        os.remove(ALARM)  # конфликтът вече е разчистен от страна на собственика

    if d_sha != m_sha:
        shutil.copyfile(MASTER, MIRROR)
        print("огледалото в Drive обновено от мастера.")
    else:
        print("огледалото вече е синхронно.")
    json.dump({"mirror_sha": sha(MIRROR)}, open(STATE, "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
