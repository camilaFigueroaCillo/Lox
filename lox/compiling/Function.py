from lox.compiling.Chunk import Chunk

class Function:
    def __init__(self, name):
        self.chunk = Chunk()
        self.name = name
        self.arity = 0
        self.upvalues = []

    def __str__(self) -> str:
        return f"<fn {self.name}>"