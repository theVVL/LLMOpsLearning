# -*- coding: utf-8 -*-
"""Проверка правил преподавателя на данных курса (не тестирование пользователя).

Скрипт не вызывает LLM: он проверяет, что мастер-промпт содержит нужные
инструкции, а данные позволяют выполнить сценарии однозначно.
Запуск: python3 _build/check_rules.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(__file__).resolve().parent
CUR = json.loads((BUILD / "curriculum.json").read_text(encoding="utf-8"))
MASTER = (ROOT / "course" / "00-Мастер-промпт.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")

chapters = CUR["chapters"]
by_number = {}
for chapter in chapters:
    for q in chapter["questions"]:
        by_number[q["number"]] = (chapter, q)


def locate(number):
    return by_number.get(number)


def next_question(number, allowed_levels):
    chapter, q = by_number[number]
    for n in range(number + 1, chapter["questions"][-1]["number"] + 1):
        _, nq = by_number[n]
        if nq["level"] in allowed_levels:
            return nq
    return None


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"{status}  {name}" + (f" — {detail}" if detail else ""))
    return condition


results = []

# 1. Новый чат: мастер-промпт требует файл главы и не начинает отвечать.
results.append(check("новый чат: старт только после файла главы",
                     "Пришли файл главы" in MASTER and "не отвечай на вопросы" in MASTER.lower()))

# 2. Старт с конкретного номера.
q585 = locate(585)
results.append(check("старт с номера 585: вопрос найден", q585 is not None and q585[1]["number"] == 585,
                     q585[0]["file"] if q585 else ""))
q100 = locate(100)
results.append(check("номер 100 относится к другой главе", q100 is not None and q100[0]["file"] == "08-Виртуализация.md",
                     q100[0]["file"] if q100 else ""))

# 3. «Дальше» внутри главы.
nxt = next_question(585, {"БАЗА", "МЕХАНИЗМ", "УГЛУБЛЕНИЕ"})
results.append(check("«Дальше»: 585 → 586", nxt is not None and nxt["number"] == 586,
                     str(nxt["number"]) if nxt else "нет"))

# 4. Фильтр БАЗА.
base_next = next_question(585, {"БАЗА"})
results.append(check("фильтр БАЗА: следующий только БАЗА", base_next is not None and base_next["level"] == "БАЗА",
                     f"№{base_next['number']} [{base_next['level']}]" if base_next else "нет подходящих"))

# 5. Несколько уровней.
multi = next_question(585, {"МЕХАНИЗМ", "УГЛУБЛЕНИЕ"})
results.append(check("фильтр МЕХАНИЗМ+УГЛУБЛЕНИЕ", multi is not None and multi["level"] in {"МЕХАНИЗМ", "УГЛУБЛЕНИЕ"},
                     f"№{multi['number']} [{multi['level']}]" if multi else "нет"))

# 6. Конец главы.
end = next_question(chapters[38]["questions"][-1]["number"], {"БАЗА", "МЕХАНИЗМ", "УГЛУБЛЕНИЕ"})
results.append(check("конец главы 39: следующего в главе нет", end is None))

# 7. Фильтр не находит вопросы: глава 23 без БАЗЫ.
chapter23 = chapters[22]
results.append(check("глава 23: БАЗА отсутствует, правило должно сказать «нет подходящих»",
                     all(q["level"] != "БАЗА" for q in chapter23["questions"]) and "не подходит ни один" in MASTER))

# 8. «Пропустить» не означает «изучено».
results.append(check("«Пропустить» не помечает освоение",
                     "«Пропустить»" in MASTER and "не помечая" in MASTER and "изучен" in MASTER))

# 9. Уточняющий вопрос: правила «Повтори/Подробнее».
results.append(check("уточняющий вопрос: «Повтори» и «Подробнее» описаны",
                     "«Повтори»" in MASTER and "«Подробнее»" in MASTER))

# 10. Новый чат: нет файла прогресса.
progress_files = list(ROOT.rglob("*progress*")) + list(ROOT.rglob("*status*"))
results.append(check("нет файлов прогресса/статуса", not progress_files, str(progress_files[:3])))

# 11. Нет автоматического трекера в правилах.
results.append(check("правило: не отслеживать прогресс между чатами",
                     "Не отслеживай прогресс" in MASTER and "не помечай" in MASTER))

# 12. Нет веб-поиска: честная пометка.
results.append(check("без веб-поиска: современное утверждение помечается как непроверенное",
                     "не проверено" in MASTER or "непроверен" in MASTER))

# 13. Артефакты необязательны.
results.append(check("артефакты и проекты необязательны",
                     "необязательные рекомендации" in MASTER and "не требуй" in MASTER))

# 14. Код только по разрешению.
results.append(check("код только по разрешению", "только по разрешению" in MASTER and "С кодом" in MASTER))

# 15. Один чат = мастер-промпт + один файл.
results.append(check("один чат = мастер-промпт + один файл",
                     "один файл с блоком вопросов" in MASTER))

# 16. README и мастер-промпт согласованы по числу.
results.append(check("README и мастер-промпт: 798 вопросов", "798" in README and "798" in MASTER))

failures = results.count(False)
print(f"\nИТОГО: {len(results) - failures}/{len(results)} проверок пройдено")
raise SystemExit(1 if failures else 0)
