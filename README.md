# Учебная виртуальная машина — вариант 19

Ассемблер и интерпретатор учебной виртуальной машины. На первом этапе
ассемблер читает YAML и формирует промежуточное представление команд.
Машинный код и интерпретатор будут реализованы на следующих этапах.

## Установка и запуск

Требуется Python 3 и библиотека PyYAML. Установка зависимости:

```sh
python -m pip install -r requirements.txt
```

Запуск из корня проекта:

```sh
python -B -m src.assembler tests/specification.yaml output/program.bin --test
```

В Linux/macOS можно использовать скрипт запуска:

```sh
sh run.sh tests/specification.yaml output/program.bin --test
```

Аргументы CLI:

- `source` — путь к исходному YAML-файлу.
- `output` — путь к будущему бинарному файлу (на этапе 1 не создаётся).
- `--test` — печать полей промежуточного представления.

Без `--test` программа проверяет исходный файл без вывода полей.

## Язык ассемблера

Программа — YAML-список словарей. Каждый словарь содержит мнемонику `op`
и два именованных целочисленных операнда. Все поля беззнаковые.

| Мнемоника | A | Поле B | Поле C |
| --- | --- | --- | --- |
| `load_const` | 114 | `constant` (31 бит) | `register` (7 бит) |
| `read_mem` | 106 | `register` (7 бит) | `address` (19 бит) |
| `write_mem` | 155 | `address_register` (7 бит) | `value_register` (7 бит) |
| `less_than` | 143 | `left_register` (7 бит) | `right_register` (7 бит) |

Обозначения: `R` — регистры, `M` — память данных.

- `load_const`: `R[C] = B`.
- `read_mem`: `R[B] = M[C]`.
- `write_mem`: `M[R[B]] = R[C]`.
- `less_than`: `R[B] = int(R[B] < R[C])`.

Размер каждой машинной команды — 6 байт. На этапе 1 команды
представляются списком словарей с полями `A`, `B`, `C`.

## Функции и настройки

Модуль `src.assembler`:

- `INSTRUCTION_SPECS` — коды операций, имена и ширина операндов.
- `MIN_OPERAND` — минимальное значение операнда.
- `FIELD_NAMES` — порядок полей операндов.
- `validate_operand(value, width, name)` — проверка типа и диапазона.
- `parse_instruction(command)` — разбор одной команды.
- `assemble(source_path)` — загрузка и разбор всей YAML-программы.
- `format_instruction(fields)` — текстовое отображение полей.
- `create_parser()` — настройка аргументов командной строки.
- `main()` — точка входа CLI.

## Пример программы

```yaml
- op: load_const
  constant: 321
  register: 22
- op: read_mem
  register: 63
  address: 882
- op: write_mem
  address_register: 1
  value_register: 33
- op: less_than
  left_register: 121
  right_register: 64
```

Вывод в режиме тестирования:

```text
A=114, B=321, C=22
A=106, B=63, C=882
A=155, B=1, C=33
A=143, B=121, C=64
```

## Тестирование

Отдельная сборка не требуется. Запуск автоматических тестов:

```sh
python -B -m unittest discover -s tests -v
```

`tests/specification.yaml` содержит все четыре контрольные команды.
`tests/test_assembler.py` проверяет поля, CLI и некорректный ввод.
