import argparse
import os
import statistics
import subprocess
import sys
import time

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)

DEFAULT_IMPLEMENTATIONS = [
    ("lox bytecode", f"{sys.executable} -m lox --bytecode"),
]


def measure(command: list[str], lox_file: str, runs: int) -> tuple[list[float], str]:
    times = []
    output = ""

    for _ in range(runs):
        start = time.perf_counter()
        result = subprocess.run(
            [*command, lox_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            cwd=PROJECT_ROOT,
        )
        times.append(time.perf_counter() - start)

        if result.returncode != 0:
            raise RuntimeError(result.stderr.decode().strip() or "non zero exit")

        output = result.stdout.decode().strip()

    return times, output


def parse_implementations(arguments: list[str]) -> list[tuple[str, str]]:
    if not arguments:
        return DEFAULT_IMPLEMENTATIONS

    implementations = []
    for argument in arguments:
        name, _, command = argument.partition("=")
        if not command:
            raise SystemExit(f"Expected 'name=command', got '{argument}'")
        implementations.append((name, command))
    return implementations


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/script.py",
        description="Times every .lox file in this folder against one or more Lox implementations",
        epilog='Ejemplos: benchmarks/script.py            benchmarks/script.py "plox=plox" "jlox=java -jar jlox.jar"',
    )
    parser.add_argument("implementations", nargs="*", metavar="name=command")
    parser.add_argument("--runs", type=int, default=5)
    arguments = parser.parse_args()

    implementations = parse_implementations(arguments.implementations)
    lox_files = sorted(f for f in os.listdir(CURRENT_DIR) if f.endswith(".lox"))

    print(f"{arguments.runs} corridas por benchmark, se reporta el mejor tiempo\n")

    for lox_file in lox_files:
        path = os.path.join(CURRENT_DIR, lox_file)
        print(f"--- {lox_file} ---")

        results = {}
        outputs = {}

        for name, command in implementations:
            try:
                print("command:", command)
                times, output = measure(command.split(), path, arguments.runs)
            except (RuntimeError, FileNotFoundError) as error:
                print(f"  {name:<12} no se pudo correr: {error}")
                continue

            results[name] = times
            outputs[name] = output

        if not results:
            print()
            continue

        baseline = min(min(times) for times in results.values())

        for name, times in results.items():
            best = min(times)
            mean = statistics.mean(times)

            marker = ""
            if len(results) > 1:
                marker = "  (mas rapido)" if best == baseline else f"  ({best / baseline:.2f}x)"

            print(f"  {name:<12} mejor {best:6.3f}s   promedio {mean:6.3f}s{marker}")

        distinct = set(outputs.values())
        if len(distinct) > 1:
            print("  salidas distintas entre implementaciones:")
            for name, output in outputs.items():
                print(f"    {name:<12} {output!r}")

        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
