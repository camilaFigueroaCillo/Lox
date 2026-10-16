import argparse
import sys

from lox.analysis.Resolver import Resolver
from lox.compiling.Compiler import Compiler
from lox.Errors import LoxResolveError, LoxRuntimeError
from lox.parsing.Parser import Parser
from lox.runtime.Interpreter import Interpreter
from lox.scanning.Scanner import Scanner
from lox.vm.VM import VM

def scan(source: str) -> list | None:
    scanner = Scanner(source)
    tokens = scanner.scan()

    if scanner.errors:
        for line, message in scanner.errors:
            print(f"[line {line}] Error: {message}", file=sys.stderr)
        return None

    return tokens

def run_tree_walk(source: str, interpreter: Interpreter) -> int:
    tokens = scan(source)
    if tokens is None:
        return 65

    try:
        statements = Parser(tokens).parse()
    except SyntaxError as error:
        print(f"Syntax Error: {error}", file=sys.stderr)
        return 65

    try:
        Resolver(interpreter).resolve(statements)
    except LoxResolveError as error:
        print(f"Resolve Error: {error}", file=sys.stderr)
        return 65

    try:
        interpreter.interpret(statements)
    except LoxRuntimeError as error:
        print(f"Runtime Error: {error}", file=sys.stderr)
        return 70

    return 0

def run_bytecode(source: str, vm: VM, debug: bool = False) -> int:
    tokens = scan(source)
    if tokens is None:
        return 65

    try:
        chunk = Compiler(tokens).compile()
    except SyntaxError as error:
        print(f"Compile Error: {error}", file=sys.stderr)
        return 65

    if debug:
        print("== RAW BYTES ==")
        for line in chunk.raw_bytes():
            print(line)
        print("\n== COMPILETIME ==")
        for line in chunk.disassemble():
            print(line)
        print("\n== RUNTIME ==")

    try:
        vm.run(chunk)
    except LoxRuntimeError as error:
        print(f"Runtime Error: {error}", file=sys.stderr)
        return 70

    if debug:
        for line in vm.traced:
            print(line)

    return 0

def run(source: str, backend, debug: bool = False) -> int:
    if isinstance(backend, VM):
        return run_bytecode(source, backend, debug)
    return run_tree_walk(source, backend)

def make_backend(bytecode: bool, debug: bool):
    return VM(trace=debug) if bytecode else Interpreter()

def run_file(path: str, bytecode: bool, debug: bool) -> int:
    with open(path, encoding="utf-8") as script:
        return run(script.read(), make_backend(bytecode, debug), debug)

def run_prompt(bytecode: bool, debug: bool) -> int:
    backend = make_backend(bytecode, debug)

    while True:
        try:
            source = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not source.strip():
            continue

        run(source, backend, debug)

def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m lox",
        description="Interprete de Lox. Sin argumentos abre un REPL.",
    )
    parser.add_argument("script", nargs="?")
    parser.add_argument(
        "--bytecode",
        action="store_true",
        help="compila a bytecode y lo ejecuta en la VM, en vez de recorrer el arbol",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="con --bytecode, muestra el chunk generado y el stack en cada instruccion",
    )
    arguments = parser.parse_args()

    if arguments.script:
        return run_file(arguments.script, arguments.bytecode, arguments.debug)

    return run_prompt(arguments.bytecode, arguments.debug)

if __name__ == "__main__":
    sys.exit(main())
