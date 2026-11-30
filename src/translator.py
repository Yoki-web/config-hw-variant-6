import json
import math
import operator
from typing import TextIO

from lark import Token, v_args
from lark.exceptions import VisitError
from lark.visitors import Transformer_NonRecursive

from .parser import ConfigError, parse


Value = float | str | list["Value"] | dict[str, "Value"]
SINGLE_ARGUMENT = 1
OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}


def error_at(token: Token, message: str) -> ConfigError:
    return ConfigError(token.line, token.column, message)


def finite_number(value: float, token: Token) -> float:
    if not math.isfinite(value):
        raise error_at(token, "число вне допустимого диапазона")
    return value


def sort_array(value: Value, name: Token) -> list[Value]:
    if not isinstance(value, list):
        raise error_at(name, "sort() ожидает массив")
    if all(isinstance(item, float) for item in value):
        return sorted(value)
    if all(isinstance(item, str) for item in value):
        return sorted(value)
    raise error_at(name, "sort() ожидает массив только чисел или только строк")


@v_args(inline=True)
class Evaluator(Transformer_NonRecursive):
    def __init__(self, messages: TextIO):
        super().__init__(visit_tokens=False)
        self.messages = messages
        self.constants: dict[str, Value] = {}

    def start(self, *items) -> Value:
        return items[-1]

    def number(self, token: Token) -> float:
        return finite_number(float(token), token)

    def signed_number(self, sign: Token, digits: Token) -> float:
        if sign.end_pos != digits.start_pos:
            raise error_at(sign, "знак должен примыкать к числу")
        return finite_number(float(sign + digits), sign)

    def string(self, token: Token) -> str:
        value = json.loads(token)
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise error_at(token, "некорректный символ Unicode") from None
        return value

    def array(self, *items: Value) -> list[Value]:
        return list(items)

    def entry(self, name: Token, value: Value) -> tuple[Token, Value]:
        return name, value

    def dictionary(self, *entries: tuple[Token, Value]) -> dict[str, Value]:
        result = {}
        for name, value in entries:
            if name in result:
                raise error_at(name, f"повторный ключ {str(name)!r}")
            result[str(name)] = value
        return result

    def declaration(self, name: Token, value: Value) -> None:
        if name in self.constants:
            raise error_at(name, f"константа {str(name)!r} уже объявлена")
        self.constants[str(name)] = value

    def reference(self, name: Token) -> Value:
        if name not in self.constants:
            raise error_at(name, f"неизвестная константа {str(name)!r}")
        return self.constants[name]

    def arithmetic(self, left: Value, sign: Token, right: Value) -> float:
        if not isinstance(left, float) or not isinstance(right, float):
            raise error_at(sign, "арифметические операции ожидают числа")
        try:
            result = OPERATIONS[sign](left, right)
        except ZeroDivisionError:
            raise error_at(sign, "деление на ноль") from None
        return finite_number(result, sign)

    def call(self, name: Token, *arguments: Value) -> Value:
        if name not in {"print", "sort"}:
            raise error_at(name, f"неизвестная функция {str(name)!r}")
        if len(arguments) != SINGLE_ARGUMENT:
            raise error_at(name, f"{name}() ожидает один аргумент")
        (value,) = arguments
        if name == "print":
            print(value, file=self.messages)
            return value
        return sort_array(value, name)


def translate(source: str, messages: TextIO) -> Value:
    tree = parse(source)
    try:
        return Evaluator(messages).transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from None
        raise
