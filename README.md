# Lox

Implementación en Python del lenguaje Lox (del libro [*Crafting Interpreters*](https://craftinginterpreters.com/)).

Por ahora incluye el **scanner/lexer**: toma el código fuente y lo convierte en una lista de tokens (`Token.py`, `TokenType.py`, `Scanner.py`).

## Setup

Requiere Python 3.10+ (usa `match`).

```bash
python3 -m venv venv
source venv/bin/activate
pip install pytest
```

## Uso

```bash
python main.py
```

Corre un ejemplo hardcodeado en `main.py` e imprime los tokens generados (y los errores, si hubo alguno).

## Tests

```bash
source venv/bin/activate
pytest
```

Los tests del scanner están en `tests/test_scanner.py`.
