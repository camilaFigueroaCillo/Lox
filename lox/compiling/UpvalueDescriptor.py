from dataclasses import dataclass

@dataclass
class UpvalueDescriptor:
    index: int
    is_local: bool