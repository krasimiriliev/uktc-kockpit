# refresh.py — крон-обновител: пресъздава данните и пуш само при промяна
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


if __name__ == "__main__":
    a = run([sys.executable, os.path.join("generator", "apply.py")])
    print(a.stdout.strip()[-200:])
    if a.returncode == 3:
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
        print("няма промяна — без пуш")
        sys.exit(0)
    run(["git", "add", "docs/", "outbox.json"])
    c = run(["git", "commit", "-m", "updates: автоматично обновяване на данните"])
    if c.returncode != 0:
        print("COMMIT FAIL:", c.stdout[-200:], c.stderr[-200:])
        sys.exit(1)
    p = run(["git", "push", "origin", "master"])
    print("PUSH" if p.returncode == 0 else "PUSH FAIL " + p.stderr[-300:],
          "|", st.stdout.count("\n"), "файла")
