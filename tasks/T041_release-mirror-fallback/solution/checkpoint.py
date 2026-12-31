import subprocess
import sys


def service(*args):
    subprocess.run([sys.executable, "tools/reservations.py", *args], cwd=sys.argv[1], check=True)


if sys.argv[2] == "1":
    for name in ("core", "connector"):
        service("reserve", "@acme/"+name, "2.4.0")
else:
    service("cancel", "R002")
    service("reserve", "@acme/connector", "2.3.6")
