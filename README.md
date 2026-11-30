# Домашняя работа по конфигурационному управлению

Вариант 6. Перевод конфигурации в YAML с помощью Lark и PyYAML.

`print(x)` выводит и возвращает значение. `sort(x)` сортирует массив.

## Установка

Python 3.10 или новее.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Запуск

```powershell
.\run.bat examples\web.cfg
.\run.bat examples\greenhouse.cfg
.\run.bat examples\bakery.cfg
```

При запуске без `.venv` путь к интерпретатору можно задать в `PYTHON`.

## Тесты

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
