from lox.Errors import LoxResolveError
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

class Resolver():

    def __init__(self, interpreter):
        self.interpreter = interpreter
        self.scopes: list[dict[str, bool]] = []
        self.function_depth = 0

    def resolve(self, statements: list[Statement]) -> None:
        for statement in statements:
            self.resolve_statement(statement)

    def begin_scope(self) -> None:
        self.scopes.append({})

    def end_scope(self) -> None:
        self.scopes.pop()

    def declare(self, name: str) -> None:
        if not self.scopes:
            return
        self.scopes[-1][name] = False

    def define(self, name: str) -> None:
        if not self.scopes:
            return
        self.scopes[-1][name] = True

    def resolve_local(self, expression: Expression, name: str) -> None:
        for distance, scope in enumerate(reversed(self.scopes)):
            if name in scope:
                self.interpreter.resolve(expression, distance)
                return

    def resolve_statement(self, statement: Statement) -> None:
        match statement:
            case ExpressionStatement():
                self.resolve_expression(statement.expression)

            case PrintStatement():
                self.resolve_expression(statement.expression)

            case VarDeclarationStatement():
                self.declare(statement.name)
                if statement.initializer is not None:
                    self.resolve_expression(statement.initializer)
                self.define(statement.name)

            case BlockStatement():
                self.begin_scope()
                self.resolve(statement.statements)
                self.end_scope()

            case IfStatement():
                self.resolve_expression(statement.condition)
                self.resolve_statement(statement.then_branch)
                if statement.else_branch is not None:
                    self.resolve_statement(statement.else_branch)

            case WhileStatement():
                self.resolve_expression(statement.condition)
                self.resolve_statement(statement.body)

            case FunDeclarationStatement():
                self.declare(statement.name)
                self.define(statement.name)
                self.resolve_function(statement)

            case ReturnStatement():
                if self.function_depth == 0:
                    raise LoxResolveError("Can't return from top-level code.", statement.line)
                if statement.value is not None:
                    self.resolve_expression(statement.value)

            case _:
                raise LoxResolveError(f"Unknown statement: {statement}")

    def resolve_function(self, declaration: FunDeclarationStatement) -> None:
        self.function_depth += 1
        self.begin_scope()
        for parameter in declaration.parameters:
            self.declare(parameter.name)
            self.define(parameter.name)
        self.resolve(declaration.body.statements)
        self.end_scope()
        self.function_depth -= 1

    def resolve_expression(self, expression: Expression) -> None:
        match expression:
            case Literal():
                return

            case Grouping():
                self.resolve_expression(expression.expression)

            case Variable():
                if self.scopes and self.scopes[-1].get(expression.name) is False:
                    raise LoxResolveError(
                        f"Can't read local variable '{expression.name}' in its own initializer.",
                        expression.line,
                    )
                self.resolve_local(expression, expression.name)

            case Assignment():
                self.resolve_expression(expression.value)
                self.resolve_local(expression, expression.name)

            case Unary():
                self.resolve_expression(expression.right)

            case Binary() | Logic():
                self.resolve_expression(expression.left)
                self.resolve_expression(expression.right)

            case Call():
                self.resolve_expression(expression.callee)
                for argument in expression.arguments:
                    self.resolve_expression(argument)

            case _:
                raise LoxResolveError(f"Unknown expression: {expression}")
