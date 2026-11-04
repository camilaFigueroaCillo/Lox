import pytest

from lox.Errors import LoxResolveError, LoxRuntimeError
from lox.runtime.Interpreter import Interpreter
from lox.parsing.Parser import Parser
from lox.analysis.Resolver import Resolver
from lox.scanning.Scanner import Scanner


def run(source: str) -> Interpreter:
    interpreter = Interpreter()
    statements = Parser(Scanner(source).scan()).parse()
    Resolver(interpreter).resolve(statements)
    interpreter.interpret(statements)
    return interpreter


def resolve(source: str) -> None:
    interpreter = Interpreter()
    Resolver(interpreter).resolve(Parser(Scanner(source).scan()).parse())


def output(capsys) -> list[str]:
    return capsys.readouterr().out.splitlines()


class TestLiterals:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("print 1;", "1.0"),
            ("print 1.5;", "1.5"),
            ("print 3.0;", "3.0"),
            ('print "hola";', "hola"),
            ("print true;", "true"),
            ("print false;", "false"),
            ("print nil;", "nil"),
        ],
    )
    def test_printing_a_literal(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]


class TestArithmetic:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("print 1 + 2;", "3.0"),
            ("print 1 + 2 + 3;", "6.0"),
            ("print 5 - 3 - 1;", "1.0"),
            ("print 8 / 4 / 2;", "1.0"),
            ("print 1 + 2 * 3;", "7.0"),
            ("print (1 + 2) * 3;", "9.0"),
            ("print 7 % 3;", "1.0"),
            ("print -3 * 2;", "-6.0"),
            ("print 3 / 2;", "1.5"),
        ],
    )
    def test_arithmetic(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_strings_are_concatenated(self, capsys):
        run('print "hola" + " " + "fiuba";')

        assert output(capsys) == ["hola fiuba"]

    def test_numbers_and_strings_cannot_be_mixed(self):
        with pytest.raises(LoxRuntimeError):
            run('print 1 + "a";')

    def test_arithmetic_rejects_strings(self):
        with pytest.raises(LoxRuntimeError):
            run('print "a" - "b";')

    def test_comparison_rejects_strings(self):
        with pytest.raises(LoxRuntimeError):
            run('print "a" > "b";')

    def test_division_by_zero_is_a_runtime_error(self):
        with pytest.raises(LoxRuntimeError):
            run("print 1 / 0;")


class TestTruthinessAndEquality:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("print !true;", "false"),
            ("print !nil;", "true"),
            ("print !0;", "false"),
            ('print !"";', "false"),
            ("print 1 == 1;", "true"),
            ("print 1 == true;", "false"),
            ("print nil == nil;", "true"),
            ("print nil == false;", "false"),
            ('print "a" == "a";', "true"),
            ("print 1 != 2;", "true"),
        ],
    )
    def test_truthiness_and_equality(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]


class TestLogicOperators:
    def test_or_returns_the_operand_not_a_boolean(self, capsys):
        run('print nil or "valor";')

        assert output(capsys) == ["valor"]

    def test_and_returns_the_operand_not_a_boolean(self, capsys):
        run('print "a" and "b";')

        assert output(capsys) == ["b"]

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


class TestState:
    def test_declaration_and_reference(self, capsys):
        run("var x = 3; print x;")

        assert output(capsys) == ["3.0"]

    def test_declaration_without_initializer_is_nil(self, capsys):
        run("var x; print x;")

        assert output(capsys) == ["nil"]

    def test_assignment_updates_the_variable(self, capsys):
        run("var x = 3; x = 5; print x;")

        assert output(capsys) == ["5.0"]

    def test_assignment_is_an_expression(self, capsys):
        run("var x; var y; x = y = 2; print x; print y;")

        assert output(capsys) == ["2.0", "2.0"]

    def test_reading_an_undefined_variable_fails(self):
        with pytest.raises(LoxRuntimeError):
            run("print noExiste;")

    def test_assigning_to_an_undefined_variable_fails(self):
        with pytest.raises(LoxRuntimeError):
            run("noExiste = 1;")


class TestScope:
    def test_a_block_shadows_without_overwriting(self, capsys):
        run("""
            var x = "global";
            { var x = "block"; print x; }
            print x;
        """)

        assert output(capsys) == ["block", "global"]

    def test_a_block_can_assign_to_an_outer_variable(self, capsys):
        run("""
            var x = "global";
            { x = "modificada"; }
            print x;
        """)

        assert output(capsys) == ["modificada"]

    def test_a_block_variable_does_not_escape(self):
        with pytest.raises(LoxRuntimeError):
            run("{ var z = 0; } print z;")


class TestControlFlow:
    def test_if_runs_the_then_branch(self, capsys):
        run('if (true) print "si"; else print "no";')

        assert output(capsys) == ["si"]

    def test_if_runs_the_else_branch(self, capsys):
        run('if (false) print "si"; else print "no";')

        assert output(capsys) == ["no"]

    def test_if_without_else_does_not_swallow_the_next_statement(self, capsys):
        run('if (false) print "si"; print "despues";')

        assert output(capsys) == ["despues"]

    def test_while(self, capsys):
        run("var i = 0; while (i < 3) { print i; i = i + 1; }")

        assert output(capsys) == ["0.0", "1.0", "2.0"]

    def test_for(self, capsys):
        run("for (var i = 0; i < 3; i = i + 1) print i;")

        assert output(capsys) == ["0.0", "1.0", "2.0"]


class TestFunctions:
    def test_call_with_arguments(self, capsys):
        run("fun sum(a, b) { return a + b; } print sum(1, 2);")

        assert output(capsys) == ["3.0"]

    def test_call_without_arguments(self, capsys):
        run('fun saludar() { return "hola"; } print saludar();')

        assert output(capsys) == ["hola"]

    def test_a_function_without_return_produces_nil(self, capsys):
        run("fun nada() { 1 + 1; } print nada();")

        assert output(capsys) == ["nil"]

    def test_return_escapes_from_inside_a_loop(self, capsys):
        run("""
            fun count(n) {
                while (n < 100) {
                    if (n == 3) return n;
                    n = n + 1;
                }
            }
            print count(0);
        """)

        assert output(capsys) == ["3.0"]

    def test_recursion(self, capsys):
        run("""
            fun fib(n) {
                if (n <= 1) return n;
                return fib(n - 2) + fib(n - 1);
            }
            print fib(10);
        """)

        assert output(capsys) == ["55.0"]

    def test_functions_are_first_class_values(self, capsys):
        run("fun sum(a, b) { return a + b; } var f = sum; print f(5, 2);")

        assert output(capsys) == ["7.0"]

    def test_wrong_arity_fails(self):
        with pytest.raises(LoxRuntimeError):
            run("fun f(a) { return a; } f(1, 2);")

    def test_calling_a_non_function_fails(self):
        with pytest.raises(LoxRuntimeError):
            run("var x = 3; x();")

    def test_each_call_gets_its_own_closure(self, capsys):
        run("""
            fun counter_factory() {
                var count = 0;
                fun counter() { count = count + 1; return count; }
                return counter;
            }
            var a = counter_factory();
            var b = counter_factory();
            print a(); print a(); print b();
        """)

        assert output(capsys) == ["1.0", "2.0", "1.0"]


class TestResolver:
    def test_a_closure_keeps_the_scope_it_was_declared_in(self, capsys):
        run("""
            var a = "global";
            {
                fun showA() { print a; }
                showA();
                var a = "block";
                showA();
            }
        """)

        assert output(capsys) == ["global", "global"]

    def test_shadowing_still_works(self, capsys):
        run("""
            var a = 1;
            { var a = 2; { var a = 3; print a; } print a; }
            print a;
        """)

        assert output(capsys) == ["3.0", "2.0", "1.0"]

    def test_a_local_cannot_be_read_in_its_own_initializer(self):
        with pytest.raises(LoxResolveError):
            resolve('{ var a = "outer"; { var a = a; } }')

    def test_a_global_can_be_read_in_its_own_initializer(self):
        resolve('var a = a;')


class TestErrorReporting:
    def test_a_runtime_error_knows_its_line(self):
        with pytest.raises(LoxRuntimeError) as error:
            run('var a = 1;\nvar b = "texto";\n\nprint a + b;')

        assert error.value.line == 4
        assert str(error.value) == "[line 4] Operands must be two numbers or two strings."

    def test_an_undefined_variable_knows_its_line(self):
        with pytest.raises(LoxRuntimeError) as error:
            run("var a = 1;\nprint noExiste;")

        assert error.value.line == 2

    def test_a_wrong_arity_knows_its_line(self):
        with pytest.raises(LoxRuntimeError) as error:
            run("fun f(a) { return a; }\nf(1, 2);")

        assert error.value.line == 2

    def test_return_outside_a_function_is_a_resolve_error(self):
        with pytest.raises(LoxResolveError) as error:
            resolve('print "hola";\nreturn 1;')

        assert error.value.line == 2

    def test_return_inside_a_function_is_valid(self):
        resolve("fun f() { return 1; }")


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

    def test_a_native_can_be_shadowed(self, capsys):
        run("var clock = 1; print clock;")

        assert output(capsys) == ["1.0"]


class TestCompoundAssignment:
    @pytest.mark.parametrize(
        "source, expected",
        [
            ("var x = 10; x += 5; print x;", "15.0"),
            ("var x = 10; x -= 5; print x;", "5.0"),
            ("var x = 10; x *= 5; print x;", "50.0"),
            ("var x = 10; x /= 5; print x;", "2.0"),
            ("var x = 10; x %= 3; print x;", "1.0"),
        ],
    )
    def test_compound_assignment(self, source, expected, capsys):
        run(source)

        assert output(capsys) == [expected]

    def test_it_means_the_same_as_the_long_form(self, capsys):
        run("var a = 7; a += 3; var b = 7; b = b + 3; print a == b;")

        assert output(capsys) == ["true"]

    def test_strings_are_concatenated(self, capsys):
        run('var s = "a"; s += "b"; s += "c"; print s;')

        assert output(capsys) == ["abc"]

    def test_the_right_side_is_evaluated_first(self, capsys):
        run("var x = 1; x += 2 * 3; print x;")

        assert output(capsys) == ["7.0"]

    def test_it_is_an_expression(self, capsys):
        run("var x = 1; print x += 2;")

        assert output(capsys) == ["3.0"]

    def test_it_updates_a_local(self, capsys):
        run("{ var x = 1; x += 1; x *= 10; print x; }")

        assert output(capsys) == ["20.0"]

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

    def test_it_works_as_a_for_increment(self, capsys):
        run("var total = 0; for (var i = 1; i < 4; i += 1) { total += i; } print total;")

        assert output(capsys) == ["6.0"]

    def test_numbers_and_strings_cannot_be_mixed(self):
        with pytest.raises(LoxRuntimeError):
            run('var x = 1; x += "a";')

    def test_assigning_to_an_undefined_variable_fails(self):
        with pytest.raises(LoxRuntimeError):
            run("x += 1;")

    def test_an_invalid_target_is_a_syntax_error(self):
        with pytest.raises(SyntaxError):
            run("1 += 2;")
