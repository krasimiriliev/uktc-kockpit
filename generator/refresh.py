# refresh.py — крон-обновител: пресъздава данните и пуш само при промяна
# В12 (Красимир 29.12.2026): точните конзолни текстове; празни комити — забранени.
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


if __name__ == "__main__":
    print("Проверка за актуализации на задачите.")
    a = run([sys.executable, os.path.join("generator", "apply.py")])
    if a.returncode == 3:
        print(a.stdout.strip()[-200:])
        sys.exit(3)  # проверката се възрази — нищо не се публикува
    m = run([sys.executable, os.path.join("generator", "mirror.py")])
    if m.returncode != 0:
        print("MIRROR:", m.stdout.strip()[-300:])
        sys.exit(m.returncode)  # В8: при конфликт на огледалото — нищо не се публикува
    r = run([sys.executable, os.path.join("generator", "build.py")])
    if r.returncode != 0:
        print("BUILD FAIL:", r.stdout[-300:], r.stderr[-300:])
        sys.exit(1)
    st = run(["git", "status", "--short", "docs/", "outbox.json"])
    if not st.stdout.strip():
        print("Няма нови задачи.")
        sys.exit(0)
    print("Има актуализирана(и) задача(и).")
    run(["git", "add", "docs/", "outbox.json"])
    c = run(["git", "commit", "-m", "updates: актуализирани данни"])
    if c.returncode != 0:
        print("COMMIT FAIL:", c.stdout[-200:], c.stderr[-200:])
        sys.exit(1)
    p = run(["git", "push", "origin", "master"])
    if p.returncode != 0:
        print("PUSH FAIL " + p.stderr[-300:])
        sys.exit(1)
