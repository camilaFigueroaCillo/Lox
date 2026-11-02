class Local:
    def __init__(self, name: str, depth: int):
        self.name = name
        self.depth = depth
        self.initialized = False
        self.is_captured = False

    def __repr__(self):
        return self.name

class CompilerContext:
    def __init__(self):
        self.scope_depth = 0
        self.locals: list[Local] = []

    def begin_scope(self):
        self.scope_depth += 1

    def end_scope(self) -> list[Local]:
        self.scope_depth -= 1
        removed = []

        while (
            self.locals
            and self.locals[-1].depth > self.scope_depth
        ):
            removed.append(self.locals.pop())

        return removed

    def declare(self, name: str) -> None:
        if self.scope_depth == 0:
            raise SyntaxError("Declaring a global variable in the local scope")

        if len(self.locals) >= 256:
            raise SyntaxError("Too many local variables in scope.")

        self.locals.append(Local(name, self.scope_depth))

    def mark_initialized(self):
        self.locals[-1].initialized = True

    def resolve_local(self, name: str) -> tuple[int, Local] | None:
        for index in range(len(self.locals) - 1, -1, -1):
            local = self.locals[index]

            if local.name == name:
                return index, local

        return None
