from typing import Any

from lox.runtime.Environment import Environment
from lox.Errors import LoxRuntimeError
from lox.Natives import NATIVES, Native
from lox.Values import is_equal, is_number, is_string, is_truthy, stringify
from lox.parsing.Expression import (
    Assignment,
    Binary,
    Call,
    CompoundSet,
    Expression,
    Get,
    Grouping,
    Literal,
    Logic,
    Set,
    Super,
    This,
    Unary,
    Variable,
)
from lox.runtime.Class import LoxClass, LoxInstance
from lox.runtime.Function import Callable, Function, Return
from lox.parsing.Statement import (
    BlockStatement,
    ClassDeclarationStatement,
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

        for native in NATIVES:
            self.globals.define(native.name, native)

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
                print(stringify(self.evaluate(statement.expression)))

            case VarDeclarationStatement():
                value = None
                if statement.initializer is not None:
                    value = self.evaluate(statement.initializer)
                self.environment.define(statement.name, value)

            case BlockStatement():
                self.execute_block(statement.statements, Environment(enclosing=self.environment))

            case IfStatement():
                if is_truthy(self.evaluate(statement.condition)):
                    self.execute(statement.then_branch)
                elif statement.else_branch is not None:
                    self.execute(statement.else_branch)

            case WhileStatement():
                while is_truthy(self.evaluate(statement.condition)):
                    self.execute(statement.body)

            case FunDeclarationStatement():
                self.environment.define(statement.name, Function(statement, self.environment))

            case ClassDeclarationStatement():
                self.execute_class(statement)

            case ReturnStatement():
                value = None
                if statement.value is not None:
                    value = self.evaluate(statement.value)
                raise Return(value)

            case _:
                raise LoxRuntimeError(f"Unknown statement: {statement}")

    def execute_class(self, statement: ClassDeclarationStatement) -> None:
        superclass = None

        if statement.superclass is not None:
            superclass = self.evaluate(statement.superclass)
            if not isinstance(superclass, LoxClass):
                raise LoxRuntimeError("Superclass must be a class.", statement.superclass.line)

        self.environment.define(statement.name, None)

        if superclass is not None:
            self.environment = Environment(enclosing=self.environment)
            self.environment.define("super", superclass)

        methods = {}
        for method in statement.methods:
            methods[method.name] = Function(method, self.environment, method.name == "init")

        klass = LoxClass(statement.name, superclass, methods)

        if superclass is not None:
            self.environment = self.environment.enclosing

        self.environment.assign(statement.name, klass, statement.line)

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

            case Get():
                target = self.evaluate(expression.target)
                if not isinstance(target, LoxInstance):
                    raise LoxRuntimeError("Only instances have properties.", expression.line)
                return target.get(expression.name, expression.line)

            case Set():
                target = self.evaluate(expression.target)
                if not isinstance(target, LoxInstance):
                    raise LoxRuntimeError("Only instances have fields.", expression.line)
                value = self.evaluate(expression.value)
                target.set(expression.name, value)
                return value

            case CompoundSet():
                return self.evaluate_compound_set(expression)

            case This():
                return self.look_up_name(expression, "this")

            case Super():
                return self.evaluate_super(expression)

            case _:
                raise LoxRuntimeError(f"Unknown expression: {expression}")

    def look_up_variable(self, expression: Variable) -> Any:
        return self.look_up_name(expression, expression.name)

    def look_up_name(self, expression: Expression, name: str) -> Any:
        distance = self.locals.get(expression)
        if distance is None:
            return self.globals.get(name, expression.line)
        return self.environment.get_at(distance, name)

    def evaluate_compound_set(self, expression: CompoundSet) -> Any:
        target = self.evaluate(expression.target)

        if not isinstance(target, LoxInstance):
            raise LoxRuntimeError("Only instances have properties.", expression.line)

        current = target.get(expression.name, expression.line)
        right = self.evaluate(expression.value)
        value = self.apply_binary(expression.operator, current, right, expression.line)

        target.set(expression.name, value)
        return value

    def evaluate_super(self, expression: Super) -> Any:
        distance = self.locals[expression]
        superclass = self.environment.get_at(distance, "super")
        instance = self.environment.get_at(distance - 1, "this")

        method = superclass.find_method(expression.method)
        if method is None:
            raise LoxRuntimeError(f"Undefined property '{expression.method}'.", expression.line)

        return method.bind(instance)

    def evaluate_unary(self, expression: Unary) -> Any:
        right = self.evaluate(expression.right)

        match expression.operator:
            case TokenType.MINUS:
                self.check_number_operands(expression.line, right)
                return -right

            case TokenType.BANG:
                return not is_truthy(right)

        raise LoxRuntimeError(f"Unknown unary operator: {expression.operator}", expression.line)

    def evaluate_binary(self, expression: Binary) -> Any:
        left = self.evaluate(expression.left)
        right = self.evaluate(expression.right)

        return self.apply_binary(expression.operator, left, right, expression.line)

    def apply_binary(self, operator: TokenType, left: Any, right: Any, line: int | None) -> Any:
        if operator == TokenType.PLUS:
            if is_number(left, right) or is_string(left, right):
                return left + right
            raise LoxRuntimeError("Operands must be two numbers or two strings.", line)

        if operator == TokenType.EQUAL_EQUAL:
            return is_equal(left, right)

        if operator == TokenType.BANG_EQUAL:
            return not is_equal(left, right)

        self.check_number_operands(line, left, right)

        match operator:
            case TokenType.MINUS:
                return left - right
            case TokenType.STAR:
                return left * right
            case TokenType.SLASH:
                if right == 0:
                    raise LoxRuntimeError("Division by zero.", line)
                return left / right
            case TokenType.PERCENT:
                if right == 0:
                    raise LoxRuntimeError("Division by zero.", line)
                return left % right
            case TokenType.GREATER:
                return left > right
            case TokenType.GREATER_EQUAL:
                return left >= right
            case TokenType.LESS:
                return left < right
            case TokenType.LESS_EQUAL:
                return left <= right

        raise LoxRuntimeError(f"Unknown binary operator: {operator}", line)

    def evaluate_logic(self, expression: Logic) -> Any:
        left = self.evaluate(expression.left)

        if expression.operator == TokenType.OR:
            if is_truthy(left):
                return left
        else:
            if not is_truthy(left):
                return left

        return self.evaluate(expression.right)

    def evaluate_call(self, expression: Call) -> Any:
        callee = self.evaluate(expression.callee)
        arguments = [self.evaluate(argument) for argument in expression.arguments]

        if isinstance(callee, Native):
            if len(arguments) != callee.arity:
                raise LoxRuntimeError(
                    f"Expected {callee.arity} arguments but got {len(arguments)}.", expression.line
                )
            return callee.call(arguments)

        if not isinstance(callee, Callable):
            raise LoxRuntimeError("Can only call functions and classes.", expression.line)

        if len(arguments) != callee.arity():
            raise LoxRuntimeError(
                f"Expected {callee.arity()} arguments but got {len(arguments)}.", expression.line
            )

        return callee.call(self, arguments)


    def check_number_operands(self, line: int | None, *values: Any) -> None:
        if is_number(*values):
            return

        if len(values) == 1:
            raise LoxRuntimeError("Operand must be a number.", line)
        raise LoxRuntimeError("Operands must be numbers.", line)
