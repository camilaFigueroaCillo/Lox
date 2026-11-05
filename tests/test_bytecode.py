import pathlib

import pytest

from lox.analysis.Resolver import Resolver
from lox.compiling.Compiler import Compiler
from lox.compiling.Function import Function
from lox.compiling.OpCode import OpCode
from lox.Errors import LoxRuntimeError
from lox.__main__ import run_bytecode, run_tree_walk
from lox.parsing.Parser import Parser
from lox.runtime.Interpreter import Interpreter
from lox.scanning.Scanner import Scanner
from lox.vm.VM import VM


def compile_source(source: str):
    return Compiler(Scanner(source).scan()).compile()


def run(source: str) -> VM:
    vm = VM()
    vm.run(compile_source(source))
    return vm


def output(capsys) -> list[str]:
    return capsys.readouterr().out.splitlines()


def tree_walk_result(source: str, capsys) -> tuple:
    code = run_tree_walk(source, Interpreter())
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def bytecode_result(source: str, capsys) -> tuple:
    code = run_bytecode(source, VM())
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def tree_walk_output(source: str, capsys) -> list[str]:
    interpreter = Interpreter()
    statements = Parser(Scanner(source).scan()).parse()
    Resolver(interpreter).resolve(statements)
    interpreter.interpret(statements)
    return output(capsys)


class TestCompiler:
    def test_emits_the_expected_instructions(self):
        chunk = compile_source("6 / 3 - 1;")

        assert chunk.disassemble() == [
            "0000| OP_CONSTANT<6.0>",
            "0002| OP_CONSTANT<3.0>",
            "0004| OP_DIVIDE",
            "0005| OP_CONSTANT<1.0>",
            "0007| OP_SUBTRACT",
            "0008| OP_POP",
            "0009| OP_NIL",
            "0010| OP_RETURN",
        ]

    def test_precedence_puts_the_multiplication_first(self):
        chunk = compile_source("1 + 2 * 3;")

        assert "0004| OP_CONSTANT<3.0>" in chunk.disassemble()
        assert chunk.disassemble()[3:5] == ["0006| OP_MULTIPLY", "0007| OP_ADD"]

    def test_a_statement_leaves_the_stack_as_it_was(self):
        vm = run("1 + 2; 3 + 4; 5 + 6;")

        assert vm.stack == []

    def test_derived_operators_reuse_the_base_instruction(self):
        assert OpCode.OP_NOT in compile_source("1 != 2;").bytes
        assert OpCode.OP_EQUAL in compile_source("1 != 2;").bytes
        assert OpCode.OP_LESS in compile_source("1 >= 2;").bytes
        assert OpCode.OP_GREATER in compile_source("1 <= 2;").bytes

    def test_missing_semicolon_is_a_compile_error(self):
        with pytest.raises(SyntaxError):
            compile_source("print 1 + 2")

    def test_missing_expression_is_a_compile_error(self):
        with pytest.raises(SyntaxError):
            compile_source("print ;")

    def test_compiles_a_function_declaration(self):
        chunk = compile_source("fun identity(x) { return x; }")

        assert OpCode.OP_CLOSURE in chunk.bytes
        assert OpCode.OP_DEFINE_GLOBAL in chunk.bytes

    def test_compiles_a_function_call(self):
        chunk = compile_source(
            "fun identity(x) { return x; } print identity(42);"
        )

        assert OpCode.OP_CALL in chunk.bytes

    def test_compiles_a_recursive_function(self):
        chunk = compile_source("""
            fun factorial(n) {
                if (n <= 1) {
                    return 1;
                }
                return n * factorial(n - 1);
            }
        """)

        assert OpCode.OP_CLOSURE in chunk.bytes

        function = next(
            constant
            for constant in chunk.constants
            if isinstance(constant, Function)
        )

        assert OpCode.OP_CALL in function.chunk.bytes

    def test_missing_function_body_brace_is_a_compile_error(self):
        with pytest.raises(SyntaxError):
            compile_source("fun identity(x) { return x;")


class TestVM:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("print 1;", "1.0"),
            ("print 1.5;", "1.5"),
            ('print "hola";', "hola"),
            ("print true;", "true"),
            ("print false;", "false"),
            ("print nil;", "nil"),
            ("print 1 + 2;", "3.0"),
            ("print 1 + 2 + 3;", "6.0"),
            ("print 5 - 3 - 1;", "1.0"),
            ("print 8 / 4 / 2;", "1.0"),
            ("print 1 + 2 * 3;", "7.0"),
            ("print (1 + 2) * 3;", "9.0"),
            ("print 7 % 3;", "1.0"),
            ("print -3 * 2;", "-6.0"),
            ('print "hola" + " fiuba";', "hola fiuba"),
            ("print !true;", "false"),
            ("print !nil;", "true"),
            ("print !0;", "false"),
            ("print 1 == 1;", "true"),
            ("print 1 == true;", "false"),
            ("print nil == nil;", "true"),
            ("print 1 != 2;", "true"),
            ("print 3 >= 1;", "true"),
            ("print 3 <= 1;", "false"),
            ("print 1 < 2;", "true"),
        ],
    )
    def test_execution(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_numbers_and_strings_cannot_be_mixed(self):
        with pytest.raises(LoxRuntimeError):
            run('print 1 + "a";')

    def test_comparison_rejects_strings(self):
        with pytest.raises(LoxRuntimeError):
            run('print "a" > "b";')

    def test_division_by_zero_is_a_runtime_error(self):
        with pytest.raises(LoxRuntimeError):
            run("print 1 / 0;")

    def test_a_runtime_error_knows_its_line(self):
        with pytest.raises(LoxRuntimeError) as error:
            run('print 1;\nprint 2;\nprint 1 + "a";')

        assert error.value.line == 3

    @pytest.mark.parametrize(
        "source, expected",
        [
            ("var x = 10; print x;", "10.0"),
            ("var x = 10; x = 20; print x;", "20.0"),

            ("{ var x = 10; print x; }", "10.0"),
            ("var x = 1; { var x = 2; print x; }", "2.0"),
            ("var x = 1; { var x = 2; } print x;", "1.0"),

            ("fun identity(x) { return x; } print identity(42);", "42.0"),
            ("fun add(a, b) { return a + b; } print add(2, 3);", "5.0"),
            ("fun answer() { return 42; } print answer();", "42.0"),
            ("fun empty() {} print empty();", "nil"),

            (
                "fun choose(x) { if (x > 0) return 1; return 2; } "
                "print choose(5);",
                "1.0",
            ),
            (
                "fun choose(x) { if (x > 0) return 1; return 2; } "
                "print choose(-5);",
                "2.0",
            ),

            (
                "fun factorial(n) { "
                "if (n <= 1) return 1; "
                "return n * factorial(n - 1); "
                "} print factorial(1);",
                "1.0",
            ),
            (
                "fun factorial(n) { "
                "if (n <= 1) return 1; "
                "return n * factorial(n - 1); "
                "} print factorial(5);",
                "120.0",
            ),

            ("print 3 <= 3;", "true"),
            ("print 3 >= 3;", "true"),
            ("print 3 != 3;", "false"),
            ("print 3 > 2;", "true"),
            ("print 2 < 3;", "true"),
        ],
    )
    def test_variables_and_functions(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_function_parameters_are_independent_between_calls(self, capsys):
        run("""
            fun double(x) {
                return x * 2;
            }

            print double(3);
            print double(7);
        """)

        assert output(capsys) == ["6.0", "14.0"]

    def test_recursive_calls_preserve_each_call_frame(self, capsys):
        run("""
            fun sum(n) {
                if (n <= 0) return 0;
                return n + sum(n - 1);
            }

            print sum(4);
        """)

        assert output(capsys) == ["10.0"]

    def test_closure_captures_a_local_variable(self, capsys):
        run("""
            fun makeFunction() {
                var x = 42;

                fun inner() {
                    return x;
                }

                return inner;
            }

            var function = makeFunction();
            print function();
        """)

        assert output(capsys) == ["42.0"]

    def test_closure_can_modify_a_captured_variable(self, capsys):
        run("""
            fun makeCounter() {
                var count = 0;

                fun increment() {
                    count = count + 1;
                    return count;
                }

                return increment;
            }

            var counter = makeCounter();
            print counter();
            print counter();
            print counter();
        """)

        assert output(capsys) == ["1.0", "2.0", "3.0"]

    def test_multiple_closures_capture_independent_variables(self, capsys):
        run("""
            fun makeCounter() {
                var count = 0;

                fun increment() {
                    count = count + 1;
                    return count;
                }

                return increment;
            }

            var first = makeCounter();
            var second = makeCounter();

            print first();
            print first();
            print second();
            print first();
        """)

        assert output(capsys) == ["1.0", "2.0", "1.0", "3.0"]

    def test_nested_closures_capture_an_enclosing_upvalue(self, capsys):
        run("""
            fun outer() {
                var x = 42;

                fun middle() {
                    fun inner() {
                        return x;
                    }

                    return inner;
                }

                return middle();
            }

            var function = outer();
            print function();
        """)

        assert output(capsys) == ["42.0"]

    def test_calling_a_non_function_is_a_runtime_error(self):
        with pytest.raises(LoxRuntimeError):
            run("var x = 42; x();")

    def test_wrong_number_of_arguments_is_a_runtime_error(self):
        with pytest.raises(LoxRuntimeError):
            run("fun add(a, b) { return a + b; } add(1);")

    def test_undefined_global_is_a_runtime_error(self):
        with pytest.raises(LoxRuntimeError):
            run("print missing;")


class TestLogicOperators:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("print true and false;", "false"),
            ("print true and true;", "true"),
            ("print false and true;", "false"),
            ("print true or false;", "true"),
            ("print false or false;", "false"),
            ('print nil or "valor";', "valor"),
            ('print "a" and "b";', "b"),
            ("print true and nil;", "nil"),
            ("print false or true and false;", "false"),
        ],
    )
    def test_execution(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_and_short_circuits(self, capsys):
        run("""
            var called = false;
            fun side() { called = true; return true; }
            print false and side();
            print called;
        """)

        assert output(capsys) == ["false", "false"]

    def test_or_short_circuits(self, capsys):
        run("""
            var called = false;
            fun side() { called = true; return true; }
            print true or side();
            print called;
        """)

        assert output(capsys) == ["true", "false"]

    def test_an_if_without_else_leaves_the_stack_balanced(self):
        vm = run("var h = false; if (true) { h = true; } if (false) { h = false; }")

        assert vm.stack == []


class TestBothBackendsAgree:
    @pytest.mark.parametrize(
        "source",
        [
            "print 1 + 2 + 3;",
            "print 5 - 3 - 1;",
            "print 8 / 4 / 2;",
            "print 1 + 2 * 3 - 4;",
            "print (2 + 3) * 4;",
            "print 7 % 3;",
            "print -10;",
            'print "hola" + "chau";',
            "print !true;",
            "print nil;",
            "print 1 - (2 * 3) < 4 == true;",
            "print 5 + 0.5;",
            'print "a" == "a";',
            "print 1 == true;",
            "print true and false;",
            "print false or true;",
            "print nil or 42;",
            'print "a" and "b";',
            "print false or true and false;",
            "var h = false; if (true) { h = true; } print h;",
            "var h = false; if (false) { h = true; } print h;",
            "var n = 0; if (n == 0) { n = 1; } if (n == 1) { n = 2; } print n;",
            "fun f() { var a = 0; if (true) { a = 1; } return a; } print f();",
            """
            var halt = false;
            var n = 0;
            while (true and !halt) {
                n = n + 1;
                if (n > 2) { halt = true; }
            }
            print n;
            """,
            "var x = 10; print x;",
            "var x = 10; x = 20; print x;",
            "fun identity(x) { return x; } print identity(42);",
            "fun add(a, b) { return a + b; } print add(2, 3);",
            """
            fun factorial(n) {
                if (n <= 1) return 1;
                return n * factorial(n - 1);
            }
            print factorial(5);
            """,
            """
            fun makeCounter() {
                var count = 0;

                fun increment() {
                    count = count + 1;
                    return count;
                }

                return increment;
            }

            var counter = makeCounter();
            print counter();
            print counter();
            """,
            """
            fun outer() {
                var x = 42;

                fun middle() {
                    fun inner() {
                        return x;
                    }

                    return inner;
                }

                return middle();
            }

            var function = outer();
            print function();
            """,
            "var g = 1; g += 2; print g;",
            "var g = 10; g -= 3; g *= 2; g /= 7; print g;",
            "var g = 10; g %= 4; print g;",
            'var s = "a"; s += "b"; print s;',
            "var x = 1; x += 2 * 3; print x;",
            "var x = 1; print x += 2;",
            "{ var a = 1; a += 1; a *= 10; print a; }",
            "var total = 0; for (var i = 1; i < 4; i += 1) { total += i; } print total;",
            """
            fun counter() {
                var n = 0;

                fun increment() {
                    n += 2;
                    return n;
                }

                return increment;
            }

            var next = counter();
            print next();
            print next();
            """,
            "class A {} print A;",
            "class A {} print A();",
            "class A { m() { return 1; } } print A().m();",
            "class A { m() { return 1; } } print A().m;",
            "class A { init(x) { this.x = x; } } print A(5).x;",
            "class A {} var a = A(); a.n = 7; print a.n;",
            "class A { m() { return this.n; } } var a = A(); a.n = 7; print a.m();",
            "class A { m() { return this; } } var a = A(); print a.m() == a;",
            "class A {} print A() == A();",
            "class A { m() { return 1; } } var a = A(); a.m = 5; print a.m;",
            "{ class Local { m() { return 9; } } print Local().m(); }",
            "fun maker() { class A { m() { return 42; } } return A; } print maker()().m();",
            """
            class A { m() { return "A"; } }
            class B < A { m() { return super.m() + "B"; } }
            class C < B { m() { return super.m() + "C"; } }
            print C().m();
            """,
            """
            class A { init() { this.n = 1; } }
            class B < A { init() { super.init(); this.n = this.n + 10; } }
            print B().n;
            """,
            """
            class A { m() { return "A"; } }
            class B < A {
                m() {
                    fun inner() { return super.m(); }
                    return inner();
                }
            }
            print B().m();
            """,
            """
            class Queue {
                init() { this.items = ""; }
                push(item) { this.items = this.items + item + ","; return this; }
                dump() { return this.items; }
            }
            print Queue().push("a").push("b").dump();
            """,
            "class C { init() { this.n = 10; } } var c = C(); c.n += 2; print c.n;",
            "class C { init() { this.n = 10; } } var c = C(); c.n -= 2; c.n *= 3; c.n /= 4; c.n %= 4; print c.n;",
            'class C { init() { this.s = "a"; } } var c = C(); c.s += "b"; print c.s;',
            "class C { init() { this.n = 1; } } var c = C(); print c.n += 4;",
            """
            class Counter {
                init() { this.n = 0; }
                bump() { this.n += 1; return this.n; }
            }
            var counter = Counter();
            print counter.bump();
            print counter.bump();
            """,
            """
            class A { init() { this.n = 1; } }
            class B < A { bump() { this.n += 7; return this.n; } }
            print B().bump();
            """,
            """
            class C { init() { this.n = 1; } }
            var c = C();
            var calls = 0;
            fun target() { calls = calls + 1; return c; }
            target().n += 10;
            print calls;
            print c.n;
            """,
            """
            class Inner { init() { this.n = 1; } }
            class Outer { init() { this.inner = Inner(); } }
            var outer = Outer();
            outer.inner.n += 5;
            print outer.inner.n;
            """,
        ],
    )

    def test_same_program_same_output(self, source, capsys):
        expected = tree_walk_output(source, capsys)

        run(source)

        assert output(capsys) == expected


class TestCompoundAssignment:
    @pytest.mark.parametrize(
        "short, long",
        [
            ("var a = 1; a += 2;", "var a = 1; a = a + 2;"),
            ("var a = 1; a -= 2;", "var a = 1; a = a - 2;"),
            ("var a = 1; a *= 2;", "var a = 1; a = a * 2;"),
            ("var a = 1; a /= 2;", "var a = 1; a = a / 2;"),
            ("var a = 1; a %= 2;", "var a = 1; a = a % 2;"),
            ("{ var a = 1; a += 2; }", "{ var a = 1; a = a + 2; }"),
            (
                "fun f() { var a = 1; fun g() { a += 2; } }",
                "fun f() { var a = 1; fun g() { a = a + 2; } }",
            ),
        ],
    )
    def test_it_compiles_to_the_same_bytecode_as_the_long_form(self, short, long):
        assert compile_source(short).bytes == compile_source(long).bytes

    def test_it_emits_a_get_then_the_operation_then_a_set(self):
        chunk = compile_source("var a = 1; a += 2;")

        assert chunk.disassemble() == [
            "0000| OP_CONSTANT<1.0>",
            "0002| OP_DEFINE_GLOBAL<a>",
            "0004| OP_GET_GLOBAL<a>",
            "0006| OP_CONSTANT<2.0>",
            "0008| OP_ADD",
            "0009| OP_SET_GLOBAL<a>",
            "0011| OP_POP",
            "0012| OP_NIL",
            "0013| OP_RETURN",
        ]

    @pytest.mark.parametrize(
        "source, expected",
        [
            ("var x = 10; x += 5; print x;", "15.0"),
            ("var x = 10; x -= 5; print x;", "5.0"),
            ("var x = 10; x *= 5; print x;", "50.0"),
            ("var x = 10; x /= 5; print x;", "2.0"),
            ("var x = 10; x %= 3; print x;", "1.0"),
            ('var s = "a"; s += "b"; print s;', "ab"),
            ("{ var x = 1; x += 1; x *= 10; print x; }", "20.0"),
            ("var x = 1; print x += 2;", "3.0"),
        ],
    )
    def test_execution(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_a_statement_leaves_the_stack_as_it_was(self):
        vm = run("var x = 1; x += 1; { var y = 1; y += 1; }")

        assert vm.stack == []

    def test_it_updates_a_captured_variable(self, capsys):
        run(
            """
            fun counter() {
                var n = 0;

                fun increment() {
                    n += 2;
                    return n;
                }

                return increment;
            }

            var next = counter();
            print next();
            print next();
            """
        )

        assert output(capsys) == ["2.0", "4.0"]

    def test_numbers_and_strings_cannot_be_mixed(self):
        with pytest.raises(LoxRuntimeError):
            run('var x = 1; x += "a";')

    def test_an_undefined_global_is_a_runtime_error(self):
        with pytest.raises(LoxRuntimeError):
            run("x += 1;")

    def test_an_invalid_target_is_a_compile_error(self):
        with pytest.raises(SyntaxError):
            compile_source("1 += 2;")


class TestNativeFunctions:
    def test_clock_is_available(self, capsys):
        run("print clock() > 0;")

        assert output(capsys) == ["true"]

    def test_a_native_prints_as_a_native(self, capsys):
        run("print clock;")

        assert output(capsys) == ["<native fn>"]

    def test_a_native_checks_its_arity(self):
        with pytest.raises(LoxRuntimeError):
            run("clock(1);")

    def test_a_native_leaves_the_stack_as_it_was(self):
        vm = run("clock(); clock();")

        assert vm.stack == []

    def test_a_native_can_be_shadowed(self, capsys):
        run("var clock = 1; print clock;")

        assert output(capsys) == ["1.0"]


class TestTopLevelReturn:
    @pytest.mark.parametrize(
        "source",
        [
            "return 1;",
            "return;",
            "{ return 1; }",
            "if (true) return 1;",
            "while (true) return 1;",
        ],
    )
    def test_returning_from_top_level_is_a_compile_error(self, source):
        with pytest.raises(SyntaxError, match="Can't return from top-level code."):
            compile_source(source)

    @pytest.mark.parametrize(
        "source",
        [
            "fun f() { return 1; }",
            "fun f() { { return 1; } }",
            "fun f() { if (true) return 1; }",
            "fun f() { fun g() { return 1; } return g; }",
        ],
    )
    def test_returning_from_a_function_is_valid(self, source):
        compile_source(source)


class TestBothBackendsAgreeOnErrors:
    @pytest.mark.parametrize(
        "source",
        [
            "return 1;",
            "{ return 1; }",
            "clock(1);",
            "var x = 1; x();",
            'print "a"();',
            "print undefined_name;",
            "undefined_name = 1;",
            'print 1 + "a";',
            "print 1 / 0;",
            "print 1 > nil;",
            'print -"a";',
            "fun f(a) { return a; } print f(1, 2);",
            "print 1",
            "var;",
            "print (1;",
            "{ var a = 1;",
            "print 1; print undefined_name; print 2;",
            "print this;",
            "fun f() { return this; }",
            "print super.x;",
            "class A { m() { return super.m(); } }",
            "class A < A {}",
            "class A { init() { return 1; } }",
            "var a = 1; print a.x;",
            "var a = 1; a.x = 2;",
            "class A {} print A().x;",
            "class A {} A(1);",
            "class A { init(x) { this.x = x; } } A();",
            "class A { m() { return 1; } } A().m(1);",
            "var n = 1; class A < n {}",
            "class A {} class B < A { m() { return super.missing(); } } B().m();",
            "class A { m() { return 1; }",
            "{ { }",
            "class A {",
            "class {}",
            "class C {} var c = C(); c.n += 1;",
            "var a = 1; a.n += 1;",
            'class C { init() { this.n = 1; } } var c = C(); c.n += "a";',
            "class C { init() { this.n = 1; } } var c = C(); c.n /= 0;",
            "1 += 2;",
            "var a = 1; (a) += 2;",
        ],
    )
    def test_same_program_same_exit_code_and_output(self, source, capsys):
        tree_walk_code, tree_walk_out, tree_walk_err = tree_walk_result(source, capsys)
        bytecode_code, bytecode_out, bytecode_err = bytecode_result(source, capsys)

        assert tree_walk_code == bytecode_code
        assert tree_walk_code != 0
        assert tree_walk_out == bytecode_out
        assert tree_walk_err != ""
        assert bytecode_err != ""

    @pytest.mark.parametrize(
        "source",
        [
            "print 1 + 2;",
            "var x = 1; x += 2; print x;",
            "print clock() > 0;",
            "fun f() { return 1; } print f();",
            "for (var i = 0; i < 3; i += 1) print i;",
        ],
    )
    def test_a_valid_program_succeeds_on_both(self, source, capsys):
        tree_walk_code, tree_walk_out, _ = tree_walk_result(source, capsys)
        bytecode_code, bytecode_out, _ = bytecode_result(source, capsys)

        assert tree_walk_code == 0
        assert bytecode_code == 0
        assert tree_walk_out == bytecode_out


class TestClasses:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("class A {} print A;", "A"),
            ("class A {} print A();", "A instance"),
            ("class A { m() { return 1; } } print A().m();", "1.0"),
            ("class A { init(x) { this.x = x; } } print A(5).x;", "5.0"),
            ("class A {} var a = A(); a.n = 7; print a.n;", "7.0"),
            ("class A { m() { return this.n; } } var a = A(); a.n = 7; print a.m();", "7.0"),
            ("class A { a() { return 1; } b() { return this.a() + 1; } } print A().b();", "2.0"),
            ("class A { m() { return 1; } } print A().m;", "<fn m>"),
            ("class A { m() { return this; } } var a = A(); print a.m() == a;", "true"),
            ("class A {} print A() == A();", "false"),
            ("class A { init() { this.n = 1; } } print A().init().n;", "1.0"),
            ("class A { init() { return; this.n = 1; } } print A();", "A instance"),
        ],
    )
    def test_classes(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_a_field_shadows_a_method(self, capsys):
        run("class A { m() { return 1; } } var a = A(); a.m = 5; print a.m;")

        assert output(capsys) == ["5.0"]

    def test_a_bound_method_keeps_its_receiver(self, capsys):
        run("class A { m() { return this.n; } } var a = A(); a.n = 3; var f = a.m; print f();")

        assert output(capsys) == ["3.0"]

    def test_a_method_can_capture_this_in_a_closure(self, capsys):
        run(
            """
            class A {
                m() {
                    fun inner() { return this.n; }
                    return inner();
                }
            }
            var a = A();
            a.n = 4;
            print a.m();
            """
        )

        assert output(capsys) == ["4.0"]

    def test_a_class_can_be_local(self, capsys):
        run("{ class Local { m() { return 9; } } print Local().m(); }")

        assert output(capsys) == ["9.0"]

    def test_a_class_can_be_returned_from_a_function(self, capsys):
        run("fun maker() { class A { m() { return 42; } } return A; } print maker()().m();")

        assert output(capsys) == ["42.0"]

    def test_instances_keep_separate_fields(self, capsys):
        run(
            """
            class Box { init(v) { this.v = v; } }
            var a = Box(1);
            var b = Box(2);
            print a.v;
            print b.v;
            """
        )

        assert output(capsys) == ["1.0", "2.0"]


class TestInheritance:
    def test_a_subclass_inherits_methods(self, capsys):
        run("class A { m() { return 1; } } class B < A {} print B().m();")

        assert output(capsys) == ["1.0"]

    def test_a_subclass_overrides_methods(self, capsys):
        run("class A { m() { return 1; } } class B < A { m() { return 2; } } print B().m();")

        assert output(capsys) == ["2.0"]

    def test_super_calls_the_overridden_method(self, capsys):
        run(
            """
            class A { m() { return "A"; } }
            class B < A { m() { return super.m() + "B"; } }
            print B().m();
            """
        )

        assert output(capsys) == ["AB"]

    def test_super_walks_a_chain(self, capsys):
        run(
            """
            class A { m() { return 1; } }
            class B < A { m() { return super.m() + 1; } }
            class C < B { m() { return super.m() + 1; } }
            print C().m();
            """
        )

        assert output(capsys) == ["3.0"]

    def test_super_can_be_captured_in_a_closure(self, capsys):
        run(
            """
            class A { m() { return "A"; } }
            class B < A {
                m() {
                    fun inner() { return super.m(); }
                    return inner();
                }
            }
            print B().m();
            """
        )

        assert output(capsys) == ["A"]

    def test_an_initializer_can_call_super(self, capsys):
        run(
            """
            class A { init() { this.n = 1; } }
            class B < A { init() { super.init(); this.n = this.n + 10; } }
            print B().n;
            """
        )

        assert output(capsys) == ["11.0"]

    def test_an_inherited_initializer_is_used(self, capsys):
        run("class A { init(x) { this.x = x; } } class B < A {} print B(3).x;")

        assert output(capsys) == ["3.0"]


class TestClassStaticErrors:
    @pytest.mark.parametrize(
        "source",
        [
            "print this;",
            "fun f() { return this; }",
            "print super.x;",
            "fun f() { return super.x; }",
            "class A { m() { return super.m(); } }",
            "class A < A {}",
            "class A { init() { return 1; } }",
        ],
    )
    def test_compile_error(self, source):
        with pytest.raises(SyntaxError):
            compile_source(source)

    def test_this_inside_a_method_is_valid(self):
        compile_source("class A { m() { return this; } }")

    def test_super_inside_a_subclass_is_valid(self):
        compile_source("class A { m() { return 1; } } class B < A { m() { return super.m(); } }")

    def test_a_bare_return_inside_an_initializer_is_valid(self):
        compile_source("class A { init() { return; } }")

    def test_a_class_statement_leaves_the_stack_as_it_was(self):
        vm = run("class A { m() { return 1; } } class B < A { m() { return super.m(); } }")

        assert vm.stack == []

    def test_an_initializer_implicitly_returns_this(self):
        chunk = compile_source("class A { init() { 1; } }")
        method = [c for c in chunk.constants if hasattr(c, "chunk")][0]

        assert method.chunk.disassemble()[-2:] == [
            "0003| OP_GET_LOCAL<0>",
            "0005| OP_RETURN",
        ]

    def test_a_plain_method_implicitly_returns_nil(self):
        chunk = compile_source("class A { m() { 1; } }")
        method = [c for c in chunk.constants if hasattr(c, "chunk")][0]

        assert method.chunk.disassemble()[-2:] == [
            "0003| OP_NIL",
            "0004| OP_RETURN",
        ]


class TestClassRuntimeErrors:
    @pytest.mark.parametrize(
        "source",
        [
            "var a = 1; print a.x;",
            'print "a".x;',
            "var a = 1; a.x = 2;",
            "class A {} print A().x;",
            "class A {} print A().x.y;",
            "class A {} class B < A { m() { return super.missing(); } } B().m();",
            "var n = 1; class A < n {}",
            "class A {} A(1);",
            "class A { init(x) { this.x = x; } } A();",
            "class A { m() { return 1; } } A().m(1);",
        ],
    )
    def test_runtime_error(self, source):
        with pytest.raises(LoxRuntimeError):
            run(source)


class TestDisassembler:
    @pytest.mark.parametrize(
        "source",
        [
            "fun outer() { var x = 1; fun inner() { return x; } return inner; }",
            "class A { m() { return 1; } } class B < A { m() { return super.m(); } }",
            """
            fun outer() {
                var a = 1;
                var b = 2;
                fun middle() { fun inner() { return a + b; } return inner; }
                return middle;
            }
            """,
        ],
    )
    def test_a_closure_with_upvalues_disassembles(self, source):
        listing = compile_source(source).disassemble()

        assert any("OP_CLOSURE" in line for line in listing)
        assert all("OP_" in line for line in listing)

    def test_upvalue_bytes_are_not_read_as_instructions(self):
        chunk = compile_source(
            "class A { m() { return 1; } } class B < A { m() { return super.m(); } }"
        )
        listing = chunk.disassemble()

        assert "0022| OP_CLOSURE<<fn m>>" in listing
        assert "0026| OP_METHOD<m>" in listing


class TestCompoundPropertyAssignment:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("c.n += 2; print c.n;", "12.0"),
            ("c.n -= 2; print c.n;", "8.0"),
            ("c.n *= 2; print c.n;", "20.0"),
            ("c.n /= 2; print c.n;", "5.0"),
            ("c.n %= 3; print c.n;", "1.0"),
            ("print c.n += 2;", "12.0"),
            ("c.n += 2 * 3; print c.n;", "16.0"),
        ],
    )
    def test_compound_assignment_on_a_field(self, source, expected, capsys):
        run("class C { init() { this.n = 10; } } var c = C();" + source)

        assert output(capsys) == [expected]

    def test_strings_are_concatenated(self, capsys):
        run('class C { init() { this.s = "a"; } } var c = C(); c.s += "b"; print c.s;')

        assert output(capsys) == ["ab"]

    def test_it_works_on_this_inside_a_method(self, capsys):
        run(
            """
            class Counter {
                init() { this.n = 0; }
                bump() { this.n += 1; return this.n; }
            }
            var counter = Counter();
            print counter.bump();
            print counter.bump();
            """
        )

        assert output(capsys) == ["1.0", "2.0"]

    def test_it_works_on_an_inherited_field(self, capsys):
        run(
            """
            class A { init() { this.n = 1; } }
            class B < A { bump() { this.n += 7; return this.n; } }
            print B().bump();
            """
        )

        assert output(capsys) == ["8.0"]

    def test_it_works_on_a_nested_property(self, capsys):
        run(
            """
            class Inner { init() { this.n = 1; } }
            class Outer { init() { this.inner = Inner(); } }
            var outer = Outer();
            outer.inner.n += 5;
            print outer.inner.n;
            """
        )

        assert output(capsys) == ["6.0"]

    def test_the_target_is_evaluated_exactly_once(self, capsys):
        run(
            """
            class C { init() { this.n = 1; } }
            var c = C();
            var calls = 0;
            fun target() { calls = calls + 1; return c; }
            target().n += 10;
            print calls;
            print c.n;
            """
        )

        assert output(capsys) == ["1.0", "11.0"]

    def test_it_means_the_same_as_the_long_form(self, capsys):
        run(
            """
            class C { init() { this.n = 7; } }
            var a = C();
            var b = C();
            a.n += 3;
            b.n = b.n + 3;
            print a.n == b.n;
            """
        )

        assert output(capsys) == ["true"]

    @pytest.mark.parametrize(
        "source",
        [
            "class C {} var c = C(); c.n += 1;",
            "var a = 1; a.n += 1;",
            'class C { init() { this.n = 1; } } var c = C(); c.n += "a";',
            "class C { init() { this.n = 1; } } var c = C(); c.n /= 0;",
        ],
    )
    def test_runtime_error(self, source):
        with pytest.raises(LoxRuntimeError):
            run(source)


class TestCompoundPropertyBytecode:
    def test_it_duplicates_the_receiver_instead_of_evaluating_it_twice(self):
        chunk = compile_source("class C { bump() { this.n += 5; } }")
        method = [c for c in chunk.constants if hasattr(c, "chunk")][0]

        assert method.chunk.disassemble()[:6] == [
            "0000| OP_GET_LOCAL<0>",
            "0002| OP_DUP",
            "0003| OP_GET_PROPERTY<n>",
            "0005| OP_CONSTANT<5.0>",
            "0007| OP_ADD",
            "0008| OP_SET_PROPERTY<n>",
        ]

    def test_a_statement_leaves_the_stack_as_it_was(self):
        vm = run("class C { init() { this.n = 1; } } var c = C(); c.n += 1; c.n *= 2;")

        assert vm.stack == []


EXAMPLES = sorted((pathlib.Path(__file__).parent.parent / "examples").glob("*.lox"))


class TestExamplesAgree:
    def test_the_examples_are_found(self):
        assert EXAMPLES != []

    @pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.name)
    def test_an_example_runs_the_same_on_both_backends(self, path, capsys):
        source = path.read_text()

        tree_walk_code, tree_walk_out, _ = tree_walk_result(source, capsys)
        bytecode_code, bytecode_out, _ = bytecode_result(source, capsys)

        assert tree_walk_code == 0
        assert bytecode_code == 0
        assert tree_walk_out == bytecode_out
