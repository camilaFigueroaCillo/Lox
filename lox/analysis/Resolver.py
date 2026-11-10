from enum import Enum, auto

from lox.Errors import LoxResolveError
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

class FunctionKind(Enum):
    NONE = auto()
    FUNCTION = auto()
    METHOD = auto()
    INITIALIZER = auto()

class ClassKind(Enum):
    NONE = auto()
    CLASS = auto()
    SUBCLASS = auto()

class Resolver():

    def __init__(self, interpreter):
        self.interpreter = interpreter
        self.scopes: list[dict[str, bool]] = []
        self.current_function = FunctionKind.NONE
        self.current_class = ClassKind.NONE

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
                self.resolve_function(statement, FunctionKind.FUNCTION)

            case ClassDeclarationStatement():
                self.resolve_class(statement)

            case ReturnStatement():
                if self.current_function is FunctionKind.NONE:
                    raise LoxResolveError("Can't return from top-level code.", statement.line)
                if statement.value is not None:
                    if self.current_function is FunctionKind.INITIALIZER:
                        raise LoxResolveError(
                            "Can't return a value from an initializer.", statement.line
                        )
                    self.resolve_expression(statement.value)

            case _:
                raise LoxResolveError(f"Unknown statement: {statement}")

    def resolve_function(self, declaration: FunDeclarationStatement, kind: FunctionKind) -> None:
        enclosing_function = self.current_function
        self.current_function = kind
        self.begin_scope()
        for parameter in declaration.parameters:
            self.declare(parameter.name)
            self.define(parameter.name)
        self.resolve(declaration.body.statements)
        self.end_scope()
        self.current_function = enclosing_function

    def resolve_class(self, statement: ClassDeclarationStatement) -> None:
        enclosing_class = self.current_class
        self.current_class = ClassKind.CLASS

        self.declare(statement.name)
        self.define(statement.name)

        if statement.superclass is not None:
            if statement.superclass.name == statement.name:
                raise LoxResolveError("A class can't inherit from itself.", statement.line)

            self.current_class = ClassKind.SUBCLASS
            self.resolve_expression(statement.superclass)

            self.begin_scope()
            self.scopes[-1]["super"] = True

        self.begin_scope()
        self.scopes[-1]["this"] = True

        for method in statement.methods:
            kind = FunctionKind.INITIALIZER if method.name == "init" else FunctionKind.METHOD
            self.resolve_function(method, kind)

        self.end_scope()

        if statement.superclass is not None:
            self.end_scope()

        self.current_class = enclosing_class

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

            case Get():
                self.resolve_expression(expression.target)

            case Set() | CompoundSet():
                self.resolve_expression(expression.value)
                self.resolve_expression(expression.target)

            case This():
                if self.current_class is ClassKind.NONE:
                    raise LoxResolveError("Can't use 'this' outside of a class.", expression.line)
                self.resolve_local(expression, "this")

            case Super():
                if self.current_class is ClassKind.NONE:
                    raise LoxResolveError("Can't use 'super' outside of a class.", expression.line)
                if self.current_class is not ClassKind.SUBCLASS:
                    raise LoxResolveError(
                        "Can't use 'super' in a class with no superclass.", expression.line
                    )
                self.resolve_local(expression, "super")

            case _:
                raise LoxResolveError(f"Unknown expression: {expression}")
