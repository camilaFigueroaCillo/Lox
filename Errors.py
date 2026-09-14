class LoxRuntimeError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

class LoxResolveError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
