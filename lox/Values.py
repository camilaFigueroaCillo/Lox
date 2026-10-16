from typing import Any

def is_truthy(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return True

def is_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    return left == right

def is_number(*values: Any) -> bool:
    return all(isinstance(value, float) and not isinstance(value, bool) for value in values)

def is_string(*values: Any) -> bool:
    return all(isinstance(value, str) for value in values)

def stringify(value: Any) -> str:
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
