# Lox

Implementación en Python del lenguaje **Lox** (del libro [_Crafting Interpreters_](https://craftinginterpreters.com/)).

La implementación presenta un tree-walk interpreter: escanea el código, lo parsea a un AST de forma top-down, resuelve el scope estático y lo ejecuta. Cada fase vive en su propia carpeta: `lox/scanning`, `lox/parsing`, `lox/analysis` y `lox/runtime`.

## Setup

Requiere Python 3.10+ (usa `match`).

```bash
python3 -m venv venv
source venv/bin/activate
pip install pytest
```

## Uso

Todos los comandos se corren parada en la raíz del repositorio.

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

Además, están las pruebas de la cátedra, que se bajan de [plox](https://github.com/FdelMazo/plox/tree/main/real-tests) en el momento de correrlas (precisa Internet):

```bash
python3 tests/test_plox.py
```

## Benchmarks

```bash
python3 benchmarks/script.py
```

Sin argumentos, el script mide cada programa de `benchmarks/` contra la implementación propuesta. También es posible comparar distintas implementaciones mediante argumentos con el formato `nombre=comando`:

```bash
python3 benchmarks/script.py "plox=plox" "jlox=java -jar jlox.jar"
```

Se comparó la implementación presentada contra la de la cátedra, `plox`, una implementación en Java, `jlox` y una en Rust, `rlox`.

Se evaluaron programas con llamadas a múltiples funciones, bucles anidados, distintos tipos de datos y recursividad. 

### Mejores tiempos

| Benchmark          | lox     | plox    | jlox    | rlox  |
|--------------------|---------|---------|---------|---------|
| closures.lox       | 1.016s  | 3.757s  | 0.437s  | 0.501s  |
| fib.lox            | 1.563s  | 5.014s  | 0.401s  | 0.582s  |
| fib_loop.lox       | 1.781s  | 9.962s  | 0.443s  | 0.905s  |
| loops.lox          | 1.022s  | 5.663s  | 0.298s  | 0.311s  |
| multiple_fun.lox   | 23.381s | 68.961s | 4.389s  | 5.684s  |
| multiple_loops.lox | 8.100s  | 27.503s | 0.891s  | 0.060s  |
| quad-loops.lox     | 0.375s  | 1.276s  | 0.201s  | 0.126s  |
| strings.lox        | 1.350s  | 4.703s  | 0.388s  | 0.408s  |
| 0-simple.lox        | 0.019s  | 0.026s  | 0.130s  | 0.033s  |
| 1-flow.lox        | 0.018s  | 0.029s  | 0.099s  | 0.032s  |
| 2-functions.lox        | 0.185s  | 0.462s  | 0.215s  | 0.055s  |
| 3-minsky.lox        | 0.019s  | 0.029s  | 0.125s  | 0.035s  |
| 4-fizzbuzz.lox        | 0.020s  | 0.027s  | 0130s.  | 0.033s  |

### Tiempos promedio

| Benchmark          | lox (prom.) | plox (prom.) | jlox (prom.) | rlox (prom.) |
|--------------------|-------------|--------------|--------------|----------------|
| closures.lox       | 1.144s      | 3.968s       | 0.522s       | 0.791s         |
| fib.lox            | 1.678s      | 5.069s       | 0.511s       | 0.720s         |
| fib_loop.lox       | 1.902s      | 10.023s      | 0.520s       | 1.069s         |
| loops.lox          | 1.138s      | 5.751s       | 0.357s       | 0.374s         |
| multiple_fun.lox   | 23.681s     | 70.783s      | 4.652s       | 6.490s         |
| multiple_loops.lox | 8.149s      | 28.050s      | 0.957s       | 0.075s         |
| quad-loops.lox     | 0.395s      | 1.450s       | 0.220s       | 0.150s         |
| strings.lox        | 1.360s      | 4.941s       | 0.429s       | 0.475s         |
| 0-simple.lox        | 0.022s  | 0.032s  | 0.161s  | 0.079s  |
| 1-flow.lox        | 0.020s  | 0.031s  | 0.122s  | 0.043s  |
| 2-functions.lox        | 0.023s  | 0.478s  | 0.249s  | 0.068s  |
| 3-minsky.lox        | 0.019s  | 0.033s  | 0.151s  | 0.041s  |
| 4-fizzbuzz.lox        | 0.22s  | 0.028s  | 0.158s  | 0.040s  |


### Análisis
Los resultados muestran un comportamiento estable entre ejecuciones. En los benchmarks de mayor carga, `jlox` y `rlox`presentan tiempos de ejecución inferiores a la solución propuesta, mientras que esta implementación obtiene tiempos inferiores a `plox` en la mayoría de los casos.

En el caso de `rlox`, **Rust** es un lenguaje diseñado para ofrecer un alto rendimiento con bajo overhead. Por otro lado, la ejecución sobre la JVM en `jlox` también permite aprovechar ciertas optimizaciones durante el tiempo de ejecución. Estos factores pueden contribuir al mejor rendimiento de estas implementaciones en determinados benchmarks. 

Una posible fuente de overhead en la implementación de Python es el mecanismo utilizado para despachar los distintos tipos de nodos del AST. En particular, se utiliza `isinstance` para determinar el tipo de cada nodo, en lugar de `@singledispatchmethod`. 

## Funcionalidad agregada

No se presentan funcionalidades adicionales en esta entrega.

## Demostración de funcionamiento general

Se incluyen en `examples/` dos programas de ejemplo para combinar las distintas funcionalidades. 

### `examples/demo.lox`

En `examples/demo.lox` se pueden observar ejemplos de sintaxis de estado, flujos de control, scope, recursividad y closures.

### `examples/demo_2.lox`

Simula el procesamiento de ventas de una cafetería durante un mes. Utiliza funciones, variables, estructuras de control, operaciones aritméticas, descuentos e impuestos (IVA), manteniéndose dentro de las funcionalidades implementadas en esta primera entrega.
