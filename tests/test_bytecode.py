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
