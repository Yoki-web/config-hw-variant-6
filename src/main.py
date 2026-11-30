"""Чтение конфигурации и вывод YAML."""

import sys

import yaml

from .parser import ConfigError
from .translator import translate


def main() -> int:
    """Выполнить трансляцию через стандартные потоки."""
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        data = translate(source, sys.stderr)
        output = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
    except UnicodeDecodeError:
        print("Ошибка: входной текст должен быть в UTF-8", file=sys.stderr)
        return 1
    except ConfigError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    except RecursionError:
        print("Ошибка: слишком большая вложенность", file=sys.stderr)
        return 1

    sys.stdout.buffer.write(output.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
