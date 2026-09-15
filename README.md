# Lox

Implementación en Python del lenguaje Lox (del libro [_Crafting Interpreters_](https://craftinginterpreters.com/)).

Es un tree-walk interpreter: escanea el código, lo parsea a un AST, resuelve el scope estático y lo ejecuta. Cada fase vive en su propia carpeta: `lox/scanning`, `lox/parsing`, `lox/analysis` y `lox/runtime`.

## Setup

Requiere Python 3.10+ (usa `match`).

```bash
python3 -m venv venv
source venv/bin/activate
pip install pytest
```

## Uso

Todos los comandos se corren parada en la raíz del repo.

Para ejecutar un archivo:

```bash
python3 -m lox examples/demo.lox
```

Sin argumentos abre un REPL, donde el estado se mantiene entre líneas:

```
$ python3 -m lox
> var x = 10;
> print x * 2;
20.0
```

## Tests

```bash
pytest
```

Aparte están las pruebas de la cátedra, que se bajan de [plox](https://github.com/FdelMazo/plox/tree/main/real-tests) en el momento de correrlas (necesita internet):

```bash
python3 tests/test_plox.py
```

## Benchmarks

```bash
python3 benchmarks/script.py
```

Sin argumentos mide cada programa de `benchmarks/` contra esta implementación. Se le pueden pasar otras, con el formato `nombre=comando`:

```bash
python3 benchmarks/script.py "plox=plox" "jlox=java -jar jlox.jar"
```

Para comparar contra otra implementación hay que tenerla bajada y corriendo en la máquina, porque para medirla hay que ejecutarla.
