"""Разбор текста и координаты ошибок."""

from lark import Lark, Tree, UnexpectedInput, UnexpectedToken


PARSER = Lark.open(
    "grammar.lark",
    rel_to=__file__,
    parser="lalr",
    maybe_placeholders=False,
)


class ConfigError(ValueError):
    """Ошибка с координатами во входном тексте."""

    def __init__(self, line: int, column: int, message: str):
        super().__init__(f"Строка {line}, столбец {column}: {message}")


def syntax_error(source: str, error: UnexpectedInput) -> ConfigError:
    """Преобразовать ошибку Lark в сообщение для пользователя."""
    if not isinstance(error, UnexpectedToken):
        message = f"неожиданный символ {error.char!r}"
    elif error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        return ConfigError(line, column, "неожиданный конец ввода")
    else:
        message = f"неожиданный элемент {str(error.token)!r}"
    return ConfigError(error.line, error.column, message)


def parse(source: str) -> Tree:
    """Построить дерево разбора."""
    try:
        return PARSER.parse(source)
    except UnexpectedInput as error:
        raise syntax_error(source, error) from None
