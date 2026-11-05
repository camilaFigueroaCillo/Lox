from typing import Any
from lox.scanning.TokenType import TokenType

class Expression():
    pass

class Literal(Expression):
    def __init__(self, value: Any):
        self.value = value

    def __str__(self):
        if isinstance(self.value, str):
            return f'Lit<"{self.value}">'
        return f"Lit<{self.value}>"
    

class Variable(Expression):
    def __init__(self, name: str, line: int | None = None):
        self.name = name
        self.line = line

    def __str__(self):
        return f"Var<{self.name}>"

class Grouping(Expression):
    def __init__(self, expression: Expression):
        self.expression = expression

    def __str__(self):
        return f"Group<{self.expression}>"

class Unary(Expression):
    def __init__(self, operator: TokenType, right: Expression, line: int | None = None):
        self.operator = operator
        self.right = right
        self.line = line

    def __str__(self):
        return f"{self.operator}<{self.right}>"

class Binary(Expression):
    def __init__(self, left: Expression, operator: TokenType, right: Expression, line: int | None = None):
        self.left = left
        self.operator = operator
        self.right = right
        self.line = line

    def __str__(self):
        return f"Bin<{self.left} {self.operator} {self.right}>"

class Logic(Expression):
    def __init__(self, left: Expression, operator: TokenType, right: Expression, line: int | None = None):
        self.left = left
        self.operator = operator
        self.right = right
        self.line = line

    def __repr__(self) -> str:
        return f"Logic<{self.left} {self.operator} {self.right}>"

class Assignment(Expression):
    def __init__(self, name: str, value: Expression, line: int | None = None):
        self.name = name
        self.value = value
        self.line = line

    def __str__(self):
        return f"Assign<{self.name} = {self.value}>"

class Call(Expression):
    def __init__(self, callee: Expression, arguments: list[Expression], line: int | None = None):
        self.callee = callee
        self.arguments = arguments
        self.line = line

    def __str__(self):
        args = ', '.join(str(arg) for arg in self.arguments)
        return f"Call<{self.callee}({args})>"
class Get(Expression):
    def __init__(self, target: Expression, name: str, line: int | None = None):
        self.target = target
        self.name = name
        self.line = line

    def __str__(self):
        return f"Get<{self.target}.{self.name}>"

class Set(Expression):
    def __init__(self, target: Expression, name: str, value: Expression, line: int | None = None):
        self.target = target
        self.name = name
        self.value = value
        self.line = line

    def __str__(self):
        return f"Set<{self.target}.{self.name} = {self.value}>"

class CompoundSet(Expression):
    def __init__(self, target: Expression, name: str, operator: TokenType, value: Expression, line: int | None = None):
        self.target = target
        self.name = name
        self.operator = operator
        self.value = value
        self.line = line

    def __str__(self):
        return f"CompoundSet<{self.target}.{self.name} {self.operator} {self.value}>"

class This(Expression):
    def __init__(self, line: int | None = None):
        self.line = line

    def __str__(self):
        return "This"

class Super(Expression):
    def __init__(self, method: str, line: int | None = None):
        self.method = method
        self.line = line

    def __str__(self):
        return f"Super<{self.method}>"
