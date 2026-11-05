from lox.parsing.Expression import Expression, Variable

class Statement():
    pass

class ExpressionStatement(Statement):
    def __init__(self, expression: Expression):
        self.expression = expression

    def __repr__(self) -> str:
        return f"{self.expression}"

class PrintStatement(Statement):
    def __init__(self, expression: Expression):
        self.expression = expression

    def __repr__(self) -> str:
        return f"PRINT({self.expression})"

class BlockStatement(Statement):
    def __init__(self, statements: list[Statement]):
        self.statements = statements

    def __repr__(self) -> str:
        return "{" + "; ".join(repr(stmt) for stmt in self.statements) + "}"

class WhileStatement(Statement):
    def __init__(self, condition: Expression, body: Statement):
        self.condition = condition
        self.body = body

    def __repr__(self) -> str:
        return f"WHILE ({self.condition}) {self.body}"

class IfStatement(Statement):
    def __init__(self, condition: Expression, then_branch: Statement, else_branch: Statement | None = None):
        self.condition = condition
        self.then_branch = then_branch
        self.else_branch = else_branch

    def __repr__(self) -> str:
        if self.else_branch:
            return f"IF ({self.condition}) {self.then_branch} ELSE {self.else_branch}"
        return f"IF ({self.condition}) {self.then_branch}"

class VarDeclarationStatement(Statement):
    def __init__(self, name: str, initializer: Expression | None = None):
        self.name = name
        self.initializer = initializer

    def __repr__(self) -> str:
        return f"VAR {self.name} = {self.initializer}"

class ReturnStatement(Statement):
    def __init__(self, value: Expression | None = None, line: int | None = None):
        self.value = value
        self.line = line

    def __repr__(self) -> str:
        if self.value is None:
            return "RETURN"
        return f"RETURN ({self.value})"
    
class FunDeclarationStatement(Statement):
    def __init__(self, name: str, parameters: list[Expression], body: BlockStatement):
        self.name = name
        self.parameters = parameters
        self.body = body

    def __repr__(self) -> str:
        params = ", ".join(str(param) for param in self.parameters)
        return f"FUN fn<{self.name}({params})> {{ {('; '.join(str(stmt) for stmt in self.body.statements))} }}"

class ClassDeclarationStatement(Statement):
    def __init__(self, name: str, superclass: Variable | None, methods: list[FunDeclarationStatement], line: int | None = None):
        self.name = name
        self.superclass = superclass
        self.methods = methods
        self.line = line

    def __repr__(self) -> str:
        inherits = f" < {self.superclass.name}" if self.superclass else ""
        return f"CLASS {self.name}{inherits} {{ {'; '.join(repr(method) for method in self.methods)} }}"
