# -*- coding: utf-8 -*-
"""Проверка правил преподавателя на данных курса (не тестирование пользователя).

Скрипт не вызывает LLM: он проверяет, что мастер-промпт содержит нужные
инструкции, а данные позволяют выполнить сценарии однозначно.
Запуск: python3 _build/check_rules.py
"""
import csv

from build import BASE_LEVEL, EDITION_21_TOTAL, ROOT, load_inputs

MASTER = (ROOT / "course" / "00-Мастер-промпт.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")

_, _, chapters, total = load_inputs()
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
rag = chapters[38]
example = rag["questions"][4]["number"]
located = locate(example)
results.append(check(f"старт с номера {example}: вопрос найден", located is not None and located[0] is rag,
                     located[0]["file"] if located else ""))
virtual = chapters[7]["questions"][0]["number"]
located = locate(virtual)
results.append(check(f"номер {virtual} относится к другой главе",
                     located is not None and located[0]["file"] == "08-Виртуализация.md",
                     located[0]["file"] if located else ""))

# 3. «Дальше» внутри главы.
nxt = next_question(example, {"БАЗА", "МЕХАНИЗМ", "УГЛУБЛЕНИЕ"})
results.append(check(f"«Дальше»: {example} → {example + 1}", nxt is not None and nxt["number"] == example + 1,
                     str(nxt["number"]) if nxt else "нет"))

# 4. Фильтр БАЗА.
base_next = next_question(example, {"БАЗА"})
results.append(check("фильтр БАЗА: следующий только БАЗА", base_next is not None and base_next["level"] == "БАЗА",
                     f"№{base_next['number']} [{base_next['level']}]" if base_next else "нет подходящих"))

# 5. Несколько уровней.
multi = next_question(example, {"МЕХАНИЗМ", "УГЛУБЛЕНИЕ"})
results.append(check("фильтр МЕХАНИЗМ+УГЛУБЛЕНИЕ", multi is not None and multi["level"] in {"МЕХАНИЗМ", "УГЛУБЛЕНИЕ"},
                     f"№{multi['number']} [{multi['level']}]" if multi else "нет"))

# 6. Конец главы.
end = next_question(chapters[38]["questions"][-1]["number"], {"БАЗА", "МЕХАНИЗМ", "УГЛУБЛЕНИЕ"})
results.append(check("конец главы 39: следующего в главе нет", end is None))

# 7. После последнего вопроса БАЗЫ следующая глава открывается вручную.
base_last = max(q["number"] for q in rag["questions"] if q["level"] == BASE_LEVEL)
results.append(check("после БАЗЫ глава предлагает следующий файл",
                     next_question(base_last, {BASE_LEVEL}) is None
                     and "назови следующий файл по порядку" in MASTER))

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

# 13. Объяснения остаются теоретическими.
results.append(check("примеры проектов служат объяснению, артефакты не требуются",
                     "для объяснения" in MASTER and "не требуй артефактов" in MASTER.lower()))

# 14. Код только по разрешению.
results.append(check("код только по разрешению", "только по разрешению" in MASTER and "С кодом" in MASTER))

# 15. Один чат = мастер-промпт + один файл.
results.append(check("один чат = мастер-промпт + один файл",
                     "один файл с блоком вопросов" in MASTER))

# 16. README и мастер-промпт согласованы по числу.
display_range = f"1–{total}"
results.append(check(f"README и мастер-промпт: {total} вопросов",
                     display_range in README and display_range in MASTER))

by_key = {q["key"]: q for _, q in by_number.values()}
available_in_base = set()
for _, q in by_number.values():
    if q["level"] == BASE_LEVEL and available_in_base.issuperset(q["requires"]):
        available_in_base.add(q["number"])
results.append(check("все главы начинаются с БАЗЫ; базовый маршрут обходится без старших уровней",
                     all(ch["questions"][0]["level"] == BASE_LEVEL for ch in chapters)
                     and available_in_base == {
                         n for n, (_, q) in by_number.items() if q["level"] == BASE_LEVEL
                     },
                     f"{len(available_in_base)} вопросов"))
parallelism = by_key["AI21-PARALLELISM"]
architecture_file = (ROOT / "course" / chapters[31]["file"]).read_text(encoding="utf-8")
results.append(check("опорный ответ об обучении и генерации попадает в файл главы",
                     f"**Опорный ответ:** {parallelism['answer_core']}" in architecture_file))
for current, following in zip(chapters, chapters[1:]):
    chapter_text = (ROOT / "course" / current["file"]).read_text(encoding="utf-8")
    expected_file = f"По порядку курса дальше: `{following['file']}`."
    if expected_file not in chapter_text:
        results.append(check("переход между главами", False, current["file"]))
        break
else:
    results.append(check("все 51 переход между главами ссылаются на следующий файл", True))

migration = (ROOT / "_build" / "MIGRATION.md").read_text(encoding="utf-8")
edition_21 = [q for q in by_key.values() if "edition_21_number" in q]
results.append(check("все прежние номера 2.1 сопоставлены с текущими ID",
                     len(edition_21) == EDITION_21_TOTAL and all(
                         f"| {q['edition_21_number']} | {q['number']} | `{q['key']}` |" in migration
                         for q in edition_21
                     )))
with (ROOT / "_build" / "registry.csv").open(encoding="utf-8", newline="") as entries:
    registry = list(csv.DictReader(entries))
results.append(check("реестр содержит текущий номер и постоянный ID каждого вопроса",
                     [(int(row["new_number"]), row["question_id"]) for row in registry]
                     == [(n, q["key"]) for n, (_, q) in by_number.items()]))

failures = results.count(False)
print(f"\nИТОГО: {len(results) - failures}/{len(results)} проверок пройдено")
raise SystemExit(1 if failures else 0)
