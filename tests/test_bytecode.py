import pytest

from lox.analysis.Resolver import Resolver
from lox.compiling.Compiler import Compiler
from lox.compiling.OpCode import OpCode
from lox.Errors import LoxRuntimeError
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
            "0009| OP_RETURN",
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
        ],
    )
    def test_same_program_same_output(self, source, capsys):
        expected = tree_walk_output(source, capsys)

        run(source)

        assert output(capsys) == expected
