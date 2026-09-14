import sys

from Errors import LoxResolveError, LoxRuntimeError
from Interpreter import Interpreter
from Parser import Parser
from Resolver import Resolver
from Scanner import Scanner

def run(source: str, interpreter: Interpreter) -> int:
    scanner = Scanner(source)
    tokens = scanner.scan()

    if scanner.errors:
        for line, message in scanner.errors:
            print(f"[line {line}] Error: {message}", file=sys.stderr)
        return 65

    try:
        statements = Parser(tokens).parse()
    except SyntaxError as error:
        print(f"Syntax Error: {error}", file=sys.stderr)
        return 65

    try:
        Resolver(interpreter).resolve(statements)
    except LoxResolveError as error:
        print(f"Resolve Error: {error.message}", file=sys.stderr)
        return 65

    try:
        interpreter.interpret(statements)
    except LoxRuntimeError as error:
        print(f"Runtime Error: {error.message}", file=sys.stderr)
        return 70

    return 0

def run_file(path: str) -> int:
    with open(path, encoding="utf-8") as script:
        return run(script.read(), Interpreter())

def run_prompt() -> int:
    interpreter = Interpreter()

    while True:
        try:
            source = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not source.strip():
            continue

        run(source, interpreter)

def main() -> int:
    if len(sys.argv) > 2:
        print("Usage: python main.py [script.lox]", file=sys.stderr)
        return 64

    if len(sys.argv) == 2:
        return run_file(sys.argv[1])

    return run_prompt()

if __name__ == "__main__":
    sys.exit(main())
