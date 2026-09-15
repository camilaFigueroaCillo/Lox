from typing import Any

from lox.runtime.Environment import Environment
from lox.Errors import LoxRuntimeError
from lox.parsing.Expression import (
    Assignment,
    Binary,
    Call,
    Expression,
    Grouping,
    Literal,
    Logic,
    Unary,
    Variable,
)
from lox.runtime.Function import Callable, Clock, Function, Return
from lox.parsing.Statement import (
    BlockStatement,
    ExpressionStatement,
    FunDeclarationStatement,
    IfStatement,
    PrintStatement,
    ReturnStatement,
    Statement,
    VarDeclarationStatement,
    WhileStatement,
)
from lox.scanning.TokenType import TokenType

class Interpreter():

    def __init__(self):
        self.globals = Environment()
        self.environment = self.globals
        self.locals: dict[Expression, int] = {}

        self.globals.define("clock", Clock())

    def interpret(self, statements: list[Statement]) -> None:
        for statement in statements:
            self.execute(statement)

    def resolve(self, expression: Expression, distance: int) -> None:
        self.locals[expression] = distance

    def execute(self, statement: Statement) -> None:
        match statement:
            case ExpressionStatement():
                self.evaluate(statement.expression)

            case PrintStatement():
                print(self.stringify(self.evaluate(statement.expression)))

            case VarDeclarationStatement():
                value = None
                if statement.initializer is not None:
                    value = self.evaluate(statement.initializer)
                self.environment.define(statement.name, value)

            case BlockStatement():
                self.execute_block(statement.statements, Environment(enclosing=self.environment))

            case IfStatement():
                if self.is_truthy(self.evaluate(statement.condition)):
                    self.execute(statement.then_branch)
                elif statement.else_branch is not None:
                    self.execute(statement.else_branch)

            case WhileStatement():
                while self.is_truthy(self.evaluate(statement.condition)):
                    self.execute(statement.body)

            case FunDeclarationStatement():
                self.environment.define(statement.name, Function(statement, self.environment))

            case ReturnStatement():
                value = None
                if statement.value is not None:
                    value = self.evaluate(statement.value)
                raise Return(value)

            case _:
                raise LoxRuntimeError(f"Unknown statement: {statement}")

    def execute_block(self, statements: list[Statement], environment: Environment) -> None:
        previous = self.environment
        try:
            self.environment = environment
            for statement in statements:
                self.execute(statement)
        finally:
            self.environment = previous

    def evaluate(self, expression: Expression) -> Any:
        match expression:
            case Literal():
                return expression.value

            case Grouping():
                return self.evaluate(expression.expression)

            case Variable():
                return self.look_up_variable(expression)

            case Assignment():
                value = self.evaluate(expression.value)

                distance = self.locals.get(expression)
                if distance is None:
                    self.globals.assign(expression.name, value, expression.line)
                else:
                    self.environment.assign_at(distance, expression.name, value)

                return value

            case Unary():
                return self.evaluate_unary(expression)

            case Binary():
                return self.evaluate_binary(expression)

            case Logic():
                return self.evaluate_logic(expression)

            case Call():
                return self.evaluate_call(expression)

            case _:
                raise LoxRuntimeError(f"Unknown expression: {expression}")

    def look_up_variable(self, expression: Variable) -> Any:
        distance = self.locals.get(expression)
        if distance is None:
            return self.globals.get(expression.name, expression.line)
        return self.environment.get_at(distance, expression.name)

    def evaluate_unary(self, expression: Unary) -> Any:
        right = self.evaluate(expression.right)

        match expression.operator:
            case TokenType.MINUS:
                self.check_number_operands(expression.line, right)
                return -right

            case TokenType.BANG:
                return not self.is_truthy(right)

        raise LoxRuntimeError(f"Unknown unary operator: {expression.operator}", expression.line)

    def evaluate_binary(self, expression: Binary) -> Any:
        left = self.evaluate(expression.left)
        right = self.evaluate(expression.right)

        operator = expression.operator

        if operator == TokenType.PLUS:
            if self.is_number(left, right) or self.is_string(left, right):
                return left + right
            raise LoxRuntimeError("Operands must be two numbers or two strings.", expression.line)

        if operator == TokenType.EQUAL_EQUAL:
            return self.is_equal(left, right)

        if operator == TokenType.BANG_EQUAL:
            return not self.is_equal(left, right)

        self.check_number_operands(expression.line, left, right)

        match operator:
            case TokenType.MINUS:
                return left - right
            case TokenType.STAR:
                return left * right
            case TokenType.SLASH:
                if right == 0:
                    raise LoxRuntimeError("Division by zero.", expression.line)
                return left / right
            case TokenType.PERCENT:
                if right == 0:
                    raise LoxRuntimeError("Division by zero.", expression.line)
                return left % right
            case TokenType.GREATER:
                return left > right
            case TokenType.GREATER_EQUAL:
                return left >= right
            case TokenType.LESS:
                return left < right
            case TokenType.LESS_EQUAL:
                return left <= right

        raise LoxRuntimeError(f"Unknown binary operator: {operator}", expression.line)

    def evaluate_logic(self, expression: Logic) -> Any:
        left = self.evaluate(expression.left)

        if expression.operator == TokenType.OR:
            if self.is_truthy(left):
                return left
        else:
            if not self.is_truthy(left):
                return left

        return self.evaluate(expression.right)

    def evaluate_call(self, expression: Call) -> Any:
        callee = self.evaluate(expression.callee)
        arguments = [self.evaluate(argument) for argument in expression.arguments]

        if not isinstance(callee, Callable):
            raise LoxRuntimeError("Can only call functions and classes.", expression.line)

        if len(arguments) != callee.arity():
            raise LoxRuntimeError(
                f"Expected {callee.arity()} arguments but got {len(arguments)}.", expression.line
            )

        return callee.call(self, arguments)


    def is_truthy(self, value: Any) -> bool:
        if value is None:
            return False
        if isinstance(value, bool):
            return value
        return True

    def is_equal(self, left: Any, right: Any) -> bool:
        if isinstance(left, bool) or isinstance(right, bool):
            return left is right
        return left == right

    def is_number(self, *values: Any) -> bool:
        return all(isinstance(value, float) and not isinstance(value, bool) for value in values)

    def is_string(self, *values: Any) -> bool:
        return all(isinstance(value, str) for value in values)

    def check_number_operands(self, line: int | None, *values: Any) -> None:
        if self.is_number(*values):
            return

        if len(values) == 1:
            raise LoxRuntimeError("Operand must be a number.", line)
        raise LoxRuntimeError("Operands must be numbers.", line)

    def stringify(self, value: Any) -> str:
        if value is None:
            return "nil"

        if isinstance(value, bool):
            return "true" if value else "false"

        return str(value)
