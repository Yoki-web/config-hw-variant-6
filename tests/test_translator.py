"""Проверки синтаксиса и вычислений варианта 6."""

from io import StringIO
import unittest

from src.parser import ConfigError
from src.translator import translate


class TranslatorTests(unittest.TestCase):
    """Входные конструкции и сообщения об ошибках."""

    def translate(self, source):
        """Вычислить значение для сравнения."""
        return translate(source, StringIO())

    def test_signed_decimal_numbers(self):
        result = self.translate("{+2.50, 0.0, -3.75}")
        self.assertEqual(result, [2.5, 0.0, -3.75])

    def test_strings(self):
        source = r'{"", "Тест: =begin =cut", "C:\\data", "a\"b", "\u044f"}'
        expected = ["", "Тест: =begin =cut", r"C:\data", 'a"b', "я"]
        self.assertEqual(self.translate(source), expected)

    def test_line_and_block_comments(self):
        source = (
            "\\ Начало\r\n$[a: 1.0, \\ После элемента\r\n"
            "=begin\r\n$[ недопустимый текст =cutter\r\n=cut\r\n"
            "b: =begin\n, \\\n=cut\n2.0]\r\n\\ Конец"
        )
        self.assertEqual(self.translate(source), {"a": 1.0, "b": 2.0})

    def test_empty_collections(self):
        self.assertEqual(self.translate("{}"), [])
        self.assertEqual(self.translate("$[]"), {})

    def test_nested_collections(self):
        source = '{$[_Name: $[List: {{-1.0, "$["}, $[Key: "v"]}]],}'
        expected = [{"_Name": {"List": [[-1.0, "$["], {"Key": "v"}]}}]
        self.assertEqual(self.translate(source), expected)

    def test_ordered_constant_declarations(self):
        source = """
            base := 10.0
            total := ?(base + 1)
            data := $[values: {?(base), ?(total)}, title: "набор"]
            $[config: ?(data), copies: {?(data), ?(total)},]
        """
        data = {"values": [10.0, 11.0], "title": "набор"}
        self.assertEqual(
            self.translate(source), {"config": data, "copies": [data, 11.0]}
        )

    def test_arithmetic_precedence(self):
        self.assertEqual(self.translate("?(2 + 3 * 4 - 6 / 2)"), 11.0)
        self.assertEqual(self.translate("?((2 + 3) * 4)"), 20.0)

    def test_arithmetic_associativity(self):
        self.assertEqual(self.translate("?(10-3-2)"), 5.0)
        self.assertEqual(self.translate("?(12/3/2)"), 2.0)

    def test_arithmetic_with_signed_literals(self):
        self.assertEqual(self.translate("?(4.0-1.0*-2.0+ +3)"), 9.0)

    def test_nested_expressions(self):
        self.assertEqual(self.translate("$[x: {?(?(2+1)*2)}]"), {"x": [6.0]})

    def test_print_returns_value(self):
        source = '$[out: ?(print($[x: {?(print("да")), 2.0}]))]'
        messages = StringIO()
        result = translate(source, messages)
        self.assertEqual(result, {"out": {"x": ["да", 2.0]}})
        self.assertEqual(messages.getvalue().splitlines(), [
            "да", "{'x': ['да', 2.0]}",
        ])

    def test_sort_numbers_without_mutation(self):
        source = "data := {3.0, -1.0, 3.0}\n{?(sort(data)), ?(data)}"
        self.assertEqual(self.translate(source), [
            [-1.0, 3.0, 3.0], [3.0, -1.0, 3.0],
        ])

    def test_sort_strings_and_empty_array(self):
        source = '{?(sort({"в", "а", "б"})), ?(sort({}))}'
        self.assertEqual(self.translate(source), [["а", "б", "в"], []])

    def test_sort_of_nested_calculations(self):
        source = "?(sort({?(2+1), ?(3-5), ?(6/3)}))"
        self.assertEqual(self.translate(source), [-2.0, 2.0, 3.0])

    def test_invalid_syntax(self):
        cases = (
            "", "base := 1.0", "1", "1.", ".5", "1.0e2", "{1}",
            "$[key2: 1.0]", "$[ключ: 1.0]", "$[a = 1.0]",
            "{1.0 2.0}", "{1.0,, 2.0}", "$[a: 1.0", '[1.0]',
            '"нет кавычки', r'"\q"', "=begin\nнет конца", "=cut",
            "?(2^3)", "{1.0} {2.0}", "$[a: b]", "?(1.0 + )",
            "- 1.0", "?(+ 2)",
        )
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "Строка .*столбец"):
                    self.translate(source)

    def test_syntax_error_location(self):
        source = "$[\n  name: {1.0 2.0}\n]"
        with self.assertRaisesRegex(ConfigError, "Строка 2, столбец 14"):
            self.translate(source)

    def test_evaluation_errors(self):
        cases = (
            ("?(unknown)", "неизвестная константа"),
            ("a := ?(b)\nb := 2.0\n?(a)", "неизвестная константа"),
            ("a := 1.0\na := 2.0\n?(a)", "уже объявлена"),
            ("$[k: 1.0, k: 2.0]", "повторный ключ"),
            ("?(7 / -0.0)", "деление на ноль"),
            ('?("1" + 2.0)', "ожидают числа"),
            ("?(other(1))", "неизвестная функция"),
            ("?(print())", "ожидает один аргумент"),
            ("?(sort({}, {}))", "ожидает один аргумент"),
            ("?(sort(1.0))", "ожидает массив"),
            ('?(sort({1.0, "a"}))', "только чисел или только строк"),
            ("?(sort({$[]}))", "только чисел или только строк"),
            (r'"\uD800"', "некорректный символ Unicode"),
            ("9" * 400 + ".0", "вне допустимого диапазона"),
            ("?(" + "9" * 300 + ".0 * 1" + "0" * 30 + ")",
             "вне допустимого диапазона"),
        )
        for source, message in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, message):
                    self.translate(source)

    def test_constants_scoped_to_translation(self):
        self.assertEqual(self.translate("base := 2.0\n?(base)"), 2.0)
        with self.assertRaisesRegex(ConfigError, "неизвестная константа"):
            self.translate("?(base)")
