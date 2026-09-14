import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

CONTENTS_URL = "https://api.github.com/repos/FdelMazo/plox/contents/real-tests?ref=main"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()


def download_tests(directory: str) -> list[str]:
    listing = json.loads(fetch(CONTENTS_URL))

    paths = []
    for entry in sorted(listing, key=lambda entry: entry["name"]):
        if entry["type"] != "file" or not entry["name"].endswith(".lox"):
            continue

        path = os.path.join(directory, entry["name"])
        with open(path, "wb") as lox_file:
            lox_file.write(fetch(entry["download_url"]))
        paths.append(path)

    return paths


def run(command: list[str], path: str) -> tuple[bool, str]:
    result = subprocess.run(
        [*command, path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
    )

    output = result.stdout.decode().strip()
    failed = result.returncode != 0 or "error" in output.lower()

    if result.returncode != 0:
        output = f"{output}\n{result.stderr.decode().strip()}".strip()

    return not failed, output


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="tests/catedra.py",
        description="Downloads the cátedra's real-tests from GitHub and runs them",
    )
    parser.add_argument(
        "command",
        nargs="?",
        default=f"{sys.executable} {os.path.join(PROJECT_ROOT, 'main.py')}",
    )
    parser.add_argument("--verbose", action="store_true")
    arguments = parser.parse_args()

    with tempfile.TemporaryDirectory() as directory:
        try:
            paths = download_tests(directory)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            print(f"No se pudieron bajar las pruebas: {error}", file=sys.stderr)
            return 2

        if not paths:
            print("No se encontro ningun .lox en real-tests", file=sys.stderr)
            return 2

        failures = 0
        for path in paths:
            passed, output = run(arguments.command.split(), path)

            print(f"{'OK  ' if passed else 'FAIL'}  {os.path.basename(path)}")

            if arguments.verbose or not passed:
                for line in output.splitlines():
                    print(f"      {line}")

            if not passed:
                failures += 1

    print()
    if failures:
        print(f"{failures} de {len(paths)} pruebas de la catedra fallaron")
        return 1

    print(f"Las {len(paths)} pruebas de la catedra pasan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
