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

Con `--bytecode` el mismo programa se compila a bytecode y se ejecuta en una VM, en vez de recorrer el árbol:

```bash
python3 -m lox --bytecode examples/demo.lox
```

Agregando `--debug` se ve el chunk generado y el stack instrucción por instrucción:

```
$ python3 -m lox --bytecode --debug suma.lox
== COMPILETIME ==
0000| OP_CONSTANT<1.0>
0002| OP_CONSTANT<2.0>
0004| OP_ADD
...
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

## Implementación

### Scanning

En este módulo se realiza el escaneo en tokens de las sentencias. A nivel conceptual, se consideraron 4 tipos de tokens:

- De un carácter (por ejemplo, `(`)
- De uno o dos caracteres (es decir, un carácter que puede ser seguido por un igual para formar un token distinto, como `<` y `<=`)
- Literales (números, strings e identificadores)
- Keywords (and, if, or, var, entre otros)

El `Scanner` realiza el tokenizado siguiendo esta organización. 

Primero analiza si corresponde a un token de un carácter. De no ser así, revisa si es un token de uno o dos caracteres, y en ese caso, revisa el próximo carácter para determinar el token completo.

Si no corresponde a uno de estos casos, se analiza si se trata de un comentario, salto de línea o demás. Luego, se analizan los strings, procesándolos por completo, y los números.

Por último, si no es ninguna de las opciones anteriores, debe tratarse de un carácter alfabético y representar una keyword conocida, o será un identificador.

Esta organización de los tokens permitió un código claro y modularizado que evita revisar caracteres con comportamiento similar a la hora de tokenizar uno por uno, y permite mantener el código del Scanner si, por ejemplo, se decidiera añadir un nuevo token de un carácter.

### Parsing

Se presenta un `Parser` de `expressions` y `statements` top-down, es decir, parte de los conceptos más complejos, adentrándose a los más simples. Sin embargo, a la hora de implementarlo, se fue construyendo y probando de forma incrementativa, bottom-up. 

En primer lugar, se analizaron las expresiones primarias, similares a un caso base. Luego, se consideraron expresiones unarias, factores, términos, comparaciones, igualdades, condiciones lógicas y asignaciones. En estos casos, se plasmó en el código de forma similar a cómo se realizaría en papel, avanzando en la posición actual y tratando de introducirse en la recursividad, y retrocediendo si no era el camino correcto.

Teniendo en cuenta el análisis de expresiones, los `statements` (return, print, if, for, while, declaraciones y bloques), se implementaron de forma similar, considerando cada statement en su forma más sencilla, antes de agregar la complejidad incrementalmente (por ejemplo, primero se implementó el `If Statement` sin cláusula else, y luego se agregó esta posibilidad).

El último paso del `Parser` fue añadir las funciones y llamadas a las mismas, dada la mayor complejidad conceptual de las mismas. Además, agregar funcionalidad sobre el parser completo permitió evaluar la legibilidad del código de cara a las nuevas funcionalidades a agregar para la segunda entrega y realizar los ajustes necesarios.

### Análisis

Para mantener en el intérprete contexto sobre la distancia de las variables a su scope de definición, se implementó el `Resolver`. Se pensó el estado global como una pila lógica de scopes, sobre la cual se apila al entrar a un bloque (conteniendo ifs, whiles y fors) o cuando se definen los parámetros de una función.

Nuevamente, el planteo fue incremental y se separaron conceptualmente las expresiones de los statements, para mayor claridad, con un matcheo manual en lugar de un mecanismo de dispatch más abstracto.

### Runtime

Por último, se implementó un `Intérprete` que ejecuta el árbol armado. Se posee un `Environment`, que almacena el estado de los distintos scopes, separando acceso al scope actual de acceso a scopes anteriores, información que el Intérprete recibe del Resolver. Análogamente a pasos anteriores, se separó a la hora de implementar la ejecución de `expressions` de la de `statements`, y las funciones fueron el último paso. 

En este caso, también se optó por realizar la evaluación de `expressions`/`statements` con un matcheo manual por legibilidad del código y consistencia con el `Parser` y el `Resolver`.

Además, se implementó la clase `Function` que permite abstraer esta lógica más completa y permite agregar de forma sencilla funciones nativas del lenguaje, como `Clock`, que retorna la hora.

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

### Gráficas

![Mejores tiempos por benchmark](graphs/mejores_tiempos.png)

![Mejores tiempos por benchmark](graphs/mejores_mayores_tiempos.png)

![Mejores tiempos por benchmark](graphs/mejores_tiempos_catedra.png)

![Tiempos promedio por benchmark](graphs/tiempos_promedio.png)

![Tiempos promedio por benchmark](graphs/promedios_mayores_tiempos.png)

![Tiempos promedio por benchmark](graphs/promedios_tiempos_catedra.png)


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