# -*- coding: utf-8 -*-
"""Сборка курса IT & AI.

Источник истины — `_build/curriculum.json`. Сборщик:
1. проверяет структуру и зависимости;
2. собирает всё в промежуточный каталог `_build/.out`;
3. проверяет результат;
4. только потом атомарно заменяет `IT-AI.txt`, `README.md` и файлы `course/`.

Служебный инструмент, а не учебная практика. Запуск:
    python3 _build/build.py
    python3 _build/build.py --check   # только проверка, без замены файлов
"""
import argparse
import csv
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(__file__).resolve().parent
CURRICULUM_PATH = BUILD / "curriculum.json"
REVISION_PATH = BUILD / "revision-3.json"
BASELINE_PATH = BUILD / "source" / "baseline-734.json"
OUT_DIR = ROOT / "course"
TMP = BUILD / ".out"
MANIFEST = BUILD / "generated-manifest.json"
EDITION_21_TOTAL = 809
EXPECTED_OLD = 734
PREVIOUS_TOTAL = 798
VERSION = "3.0"
BASE_LEVEL = "БАЗА"
LEVELS = {"БАЗА", "МЕХАНИЗМ", "УГЛУБЛЕНИЕ"}


def fail(message):
    raise SystemExit(f"ОШИБКА СБОРКИ: {message}")


def plural_ru(n, one, few, many):
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11:
        return one
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14:
        return few
    return many


def parse_question_line(line):
    return re.match(r"^(\d+)•\[(БАЗА|МЕХАНИЗМ|УГЛУБЛЕНИЕ)\]\s*(.+)$", line.strip())


def apply_revision(chapters, revision):
    questions = {
        q["key"]: q for chapter in chapters for q in chapter["questions"]
    }
    if len(questions) != EDITION_21_TOTAL:
        fail(f"нарушена нумерация редакции 2.1: ожидалось {EDITION_21_TOTAL} вопросов")
    for number, question in enumerate(questions.values(), start=1):
        question["edition_21_number"] = number

    for key, update in revision.get("updates", {}).items():
        if key not in questions:
            fail(f"правка ссылается на неизвестный вопрос: {key}")
        if update.keys() & {"key", "origin", "number", "edition_21_number"}:
            fail(f"{key}: правка не может менять идентификатор или исходную нумерацию")
        questions[key].update(update)

    for key, destination in revision.get("moves", {}).items():
        if key not in questions or destination not in questions:
            fail(f"неизвестный вопрос при переносе: {key} → {destination}")
        question = questions[key]
        source = next(ch for ch in chapters if question in ch["questions"])
        target = next(ch for ch in chapters if questions[destination] in ch["questions"])
        source["questions"].remove(question)
        target["questions"].insert(target["questions"].index(questions[destination]), question)

    if set(revision["chapters"]) != {str(index) for index in range(1, len(chapters) + 1)}:
        fail("редакция должна определять базовые вводные для каждой главы")
    for chapter_number, section in revision["chapters"].items():
        chapter = chapters[int(chapter_number) - 1]
        chapter["title"] = section.get("title", chapter["title"])
        chapter["topics"] = [section["topic"], *chapter["topics"]]
        chapter.pop("level_note", None)
        chapter["sources"] = list(dict.fromkeys([*chapter["sources"], *section.get("sources", [])]))
        intro = []
        for key, text, requires, *details in section["intro"]:
            level, answer = details if details else (BASE_LEVEL, "")
            intro.append({
                "key": key, "origin": f"new:{key}", "text": text,
                "level": level, "requires": requires, "concepts": [section["topic"]],
                "relation": "new", "answer_core": answer,
            })
        chapter["questions"] = sorted(
            intro + chapter["questions"], key=lambda q: q["level"] != BASE_LEVEL
        )


def load_inputs():
    if not CURRICULUM_PATH.exists():
        fail("нет _build/curriculum.json — сначала выполните миграцию")
    data = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    revision = json.loads(REVISION_PATH.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    chapters = data.get("chapters", [])
    if not chapters:
        fail("в curriculum.json нет глав")
    apply_revision(chapters, revision)

    # Номера назначаются по порядку, а не читаются из файла.
    number = 1
    old_origin = {}
    seen_keys = set()
    previous_numbers = {}
    numbers_by_key = {}
    for chapter in chapters:
        for q in chapter.get("questions", []):
            previous = q.get("number")
            if previous is not None:
                if previous in previous_numbers:
                    fail(f"повтор номера редакции 2.0: {previous}")
                previous_numbers[previous] = number
                q["previous_number"] = previous
            q["number"] = number
            number += 1
            key = q.get("key")
            if not key:
                fail(f"вопрос без key в главе {chapter.get('file')}")
            if key in seen_keys:
                fail(f"повтор key: {key}")
            seen_keys.add(key)
            numbers_by_key[key] = q["number"]
            if q.get("level") not in LEVELS:
                fail(f"{key}: неверный уровень {q.get('level')!r}")
            if not q.get("text", "").strip():
                fail(f"{key}: пустой текст")
            origin = q.get("origin", "")
            if origin.startswith("old:"):
                old_n = int(origin.split(":")[1])
                old_origin.setdefault(old_n, []).append(q)
            elif origin.startswith("split:"):
                old_n = int(origin.split(":")[1])
                old_origin.setdefault(old_n, []).append(q)
    total = number - 1

    expected_total = revision["total_expected"]
    if total != expected_total:
        fail(f"ожидалось {expected_total} вопросов, получилось {total}")
    if len(old_origin) != EXPECTED_OLD:
        fail(f"ожидалось {EXPECTED_OLD} старых ID, получилось {len(old_origin)}")
    missing = sorted(set(range(1, EXPECTED_OLD + 1)) - set(old_origin))
    if missing:
        fail(f"потеряны старые вопросы: {missing}")

    if set(previous_numbers) != set(range(1, PREVIOUS_TOTAL + 1)):
        fail("номера редакции 2.0 должны покрывать весь прошлый выпуск")
    for chapter in chapters:
        for q in chapter["questions"]:
            # В источнике числовые ссылки относятся к редакции 2.0; новые связи идут по key.
            resolved = []
            for ref in q.get("requires", []):
                references = previous_numbers if isinstance(ref, int) else numbers_by_key
                if ref not in references:
                    fail(f"{q['key']}: неизвестная зависимость {ref!r}")
                resolved.append(references[ref])
            q["requires"] = resolved
            q["note"] = re.sub(
                r"№(\d+)",
                lambda match: f"№{previous_numbers[int(match[1])]}",
                q.get("note", ""),
            )

    return data, baseline, chapters, total


def resolve_old_texts(chapters, baseline):
    old_text = {}
    for chapter in baseline["chapters"]:
        for q in chapter["questions"]:
            old_text[q["number"]] = q["text"]

    for chapter in chapters:
        for q in chapter["questions"]:
            origin = q.get("origin", "")
            if not origin.startswith("old:"):
                continue
            old_n = int(origin.split(":")[1])
            if old_n not in old_text:
                fail(f"нет baseline для старого вопроса {old_n}")
            # Переформулировки и разделения разрешены, случайные правки — нет.
            if q["text"] != old_text[old_n] and q.get("relation") not in {"rewritten", "split"}:
                fail(f"старый вопрос {old_n} изменён без статуса rewritten/split")


def validate_dependencies(chapters):
    # Номера уже назначены. Каждая зависимость должна быть строго раньше.
    base_numbers = set()
    for chapter in chapters:
        if not any(q["level"] == BASE_LEVEL for q in chapter["questions"]):
            fail(f"{chapter['file']}: нет вопросов уровня БАЗА")
        for q in chapter["questions"]:
            for req in q.get("requires", []):
                if req >= q["number"]:
                    fail(f"{q['key']} (№{q['number']}) требует №{req} — это не раньше")
                if q["level"] == BASE_LEVEL and req not in base_numbers:
                    fail(f"{q['key']} (№{q['number']}): предпосылка №{req} недоступна на уровне БАЗА")
            if q["level"] == BASE_LEVEL:
                base_numbers.add(q["number"])
    # Главы-предпосылки должны быть строго раньше.
    for index, chapter in enumerate(chapters, start=1):
        for req in chapter.get("requires_chapters", []):
            if not isinstance(req, int) or req < 1 or req >= index:
                fail(f"{chapter['file']}: неверная предпосылка главы {req!r}")


def add_chapter_dependencies(chapters):
    chapter_for = {
        q["number"]: index
        for index, chapter in enumerate(chapters, start=1)
        for q in chapter["questions"]
    }
    for index, chapter in enumerate(chapters, start=1):
        explicit = {
            chapter_for[ref]
            for q in chapter["questions"]
            for ref in q["requires"]
            if chapter_for[ref] != index
        }
        chapter["requires_chapters"] = sorted(explicit.union(chapter["requires_chapters"]))


def chapter_ranges(chapters):
    ranges = []
    for index, chapter in enumerate(chapters, start=1):
        qs = chapter["questions"]
        ranges.append((index, chapter, qs[0]["number"], qs[-1]["number"]))
    return ranges


def course_toc(chapters):
    lines = ["| Глава | Название | Вопросы | Кол-во |", "|---|---|---|---|"]
    for index, chapter, first, last in chapter_ranges(chapters):
        lines.append(f"| {index} | {chapter['title']} | {first}–{last} | {last - first + 1} |")
    return "\n".join(lines)


def chapter_ref(index, chapters):
    chapter, first, last = None, None, None
    for i, ch, a, b in chapter_ranges(chapters):
        if i == index:
            chapter, first, last = ch, a, b
            break
    if chapter is None:
        return f"глава {index}"
    return f"глава {index} «{chapter['title']}» (№{first}–{last})"


def source_block(chapter):
    sources = chapter.get("sources") or []
    if not sources:
        return []
    lines = ["**Источники для сверки:**"]
    for source in sources:
        lines.append(f"- {source}")
    return lines


def chapter_header(index, chapter, chapters, total):
    first = chapter["questions"][0]["number"]
    last = chapter["questions"][-1]["number"]
    reqs = chapter.get("requires_chapters") or []
    if reqs:
        req_text = "; ".join(chapter_ref(r, chapters) for r in reqs)
    else:
        req_text = "начало курса, строгих предпосылок нет"
    continued = []
    for i, ch in enumerate(chapters, start=1):
        if index in (ch.get("requires_chapters") or []):
            continued.append(chapter_ref(i, chapters))
    cont_text = "; ".join(continued) if continued else "эта глава пока ни для чего не обязательна"

    lines = [
        f"# Глава {index}. {chapter['title']}\n\n",
        f"> Курс IT & AI, редакция {VERSION}. Вопросы {first}–{last} из {total}.\n",
        "> Нумерация сквозная. Порядок задан зависимостями; уровни — глубина, а не грейд.\n",
        f"> Опирается на: {req_text}.\n",
    ]
    base = [q["number"] for q in chapter["questions"] if q["level"] == BASE_LEVEL]
    lines.append(f"> Маршрут «Только База»: №{base[0]}–{base[-1]}.\n")
    if index < len(chapters):
        lines.append(f"> По порядку курса дальше: `{chapters[index]['file']}`.\n")
    if chapter.get("level_note"):
        lines.append(f"> {chapter['level_note']}\n")
    lines.extend([
        f"> Продолжение: {cont_text}.\n",
        "\n",
        "## Ключевые понятия\n\n",
    ])
    for concept in chapter.get("concepts", []):
        lines.append(f"- {concept}\n")
    lines.append("\n## Темы блока\n\n")
    for topic in chapter.get("topics", []):
        lines.append(f"- {topic}\n")
    notes = [(q["number"], q["note"]) for q in chapter["questions"] if q.get("note")]
    if notes:
        lines.append("\n## Связи и повторы\n\n")
        lines.append("> Здесь указано, где понятие объясняется впервые и где применяется. Это карта, а не требование проходить всё подряд.\n\n")
        for number, note in notes:
            lines.append(f"- №{number} — {note}\n")
    sources = source_block(chapter)
    if sources:
        lines.append("\n" + "\n".join(sources) + "\n")
    lines.append("\n---\n\n")
    return "".join(lines)


def build_chapter_file(index, chapter, chapters, total):
    parts = [chapter_header(index, chapter, chapters, total)]
    for q in chapter["questions"]:
        parts.append(f"{q['number']}•[{q['level']}] {q['text']}\n\n")
        if q.get("note"):
            parts.append(f"↳ Связи: {q['note']}\n\n")
        if q.get("answer_core"):
            parts.append(f"**Опорный ответ:** {q['answer_core']}\n\n")
    return "".join(parts).rstrip() + "\n"


def build_it_ai(chapters, total):
    header = (
        f"Привет! Ниже — единый план обучения IT & AI (редакция {VERSION}).\n"
        "ГЛАВНАЯ ЦЕЛЬ — понимать, как устроены IT- и AI-системы, и самостоятельно выбирать направление развития.\n"
        f"Список разложен по {len(chapters)} главам и пронумерован сквозным списком (1–{total}).\n"
        "Эти вопросы я скидываю в чаты ИИ и учусь с телефона в свободное время.\n"
        "\n"
        "Правила работы:\n"
        "1. ВСЕ ВОПРОСЫ УЖЕ ПРОНУМЕРОВАНЫ. Не перенумеровывай их, не меняй порядок и не сжимай список — работай строго по готовым номерам.\n"
        "2. Идём по одному вопросу за раз. Не отвечай на всё сразу.\n"
        "3. Формат объяснений: «на пальцах» — просто и разжёванно, с жизненными аналогиями. Сначала короткий ответ, затем разбор по шагам.\n"
        "4. Без интерактива: никаких тестов, квизов и опросников — с телефона на них неудобно отвечать.\n"
        "5. В конце каждого ответа напоминай, какой вопрос разобрали и какой номер следующий, и жди команды «Дальше».\n"
        "6. Если вопрос устарел, избыточен или дублирует другой — скажи об этом и предложи пропустить или заменить.\n"
        "7. Три уровня глубины: [БАЗА] — что это и зачем, [МЕХАНИЗМ] — как работает, [УГЛУБЛЕНИЕ] — архитектура, компромиссы и исследования. Это глубина вопроса, а не профессиональный грейд.\n"
        "8. В начале чата спроси, нужны ли примеры кода и команд, и держись ответа. Без разрешения код и команды не давай.\n"
        "9. Иностранные термины объясняй по-русски при первом упоминании. В конце каждого ответа — блок «Новые слова».\n"
        "10. Не отслеживай прогресс между чатами: я сам называю главу и номер. Не спрашивай «где мы остановились» и не помечай вопросы изученными.\n"
        "11. Не предполагай, что я уже освоил предыдущие вопросы. Если для ответа нужно понятие из другой главы — кратко объясни его или дай точный номер.\n"
        "12. Для маршрута с нуля проходи вопросы [БАЗА] по порядку глав. Остальные уровни дают механизмы и разбор компромиссов.\n"
        "\n"
        f"Карта соответствия старых номеров: _build/MIGRATION.md. Карта зависимостей: _build/DEPENDENCIES.md.\n"
        "Дальше идут главы.\n\n"
    )
    lines = [header]
    for index, chapter, first, last in chapter_ranges(chapters):
        lines.append(f"Глава {index}: {chapter['title'].upper()}\n")
        for q in chapter["questions"]:
            lines.append(f"{q['number']}•[{q['level']}] {q['text']}\n")
            if q.get("answer_core"):
                lines.append(f"  Опорный ответ: {q['answer_core']}\n")
        lines.append("\n")
    return "".join(lines)


def build_master_prompt(chapters, total):
    toc = course_toc(chapters)
    rag_example = chapters[38]["questions"][4]["number"]
    return f"""# МАСТЕР-ПРОМПТ: IT & AI — единый инженерный курс

Ты — опытный инженер: инфраструктура, DevOps, AI Engineering, ML Engineering, инфраструктура AI и научные ограничения. Я учусь с телефона и хочу понимать темы своими словами, а не проходить список. Курс не привязан к одной профессии: маршрут к junior DevOps сохранён, но не является единственной целью.

Объясняй максимально разжёванно: как человеку, который слышит термин впервые. Не спрашивай «понятно ли» — объясняй сразу до конца, по шагам, с аналогией из жизни.

В этом чате я отправляю мастер-промпт и **один файл с блоком вопросов**. Работай только с ним. Общайся только по-русски; иностранные термины поясняй при первом упоминании. В конце ответа — блок «Новые слова»: 1–3 термина с переводом.

## Уровни глубины

- **[БАЗА]** — что это, зачем нужно, где применяется. База должна быть самодостаточной: не требуй от меня знаний уровня МЕХАНИЗМ.
- **[МЕХАНИЗМ]** — как работает, из чего состоит, типовые сценарии.
- **[УГЛУБЛЕНИЕ]** — архитектура, компромиссы, ограничения, исследования.

Это глубина вопроса, а не профессиональный грейд. Можно выбрать один уровень, несколько или все.

## Как устроен файл главы

В начале файла есть карта: «Опирается на», «Ключевые понятия», «Продолжение» и «Связи и повторы». Используй её, чтобы:

- кратко напомнить обязательное понятие или дать точный номер; не заставляй меня проходить предыдущую главу;
- не пересказывать заново то, что уже объяснено, а давать ссылку и дельту;
- отличать первичное объяснение от применения и углубления.

Если у вопроса есть «Опорный ответ», используй его как основу разбора: объясни причинную связь и границы применимости, не своди ответ к пересказу определения.
В БАЗЕ сначала назови проблему и объясни, какой подход использовали раньше либо что пришлось бы делать без этой технологии. Затем разбери одну идею на простом примере. При разборе сложного вопроса об AI разделяй обучение и использование модели, измеряемый эффект и предположение о причине; указывай, при каких условиях вывод перестаёт быть верным.

Если я загрузил только одну главу, ты не видишь остальные файлы. Не выдумывай их содержимое: опирайся на карту в файле и на мои слова. Если нужен вопрос из другой главы — скажи, какой файл загрузить.

## Правила

1. Вопросы пронумерованы сквозным списком (1–{total}) и разложены по {len(chapters)} главам. Не перенумеровывай их, не меняй порядок, не объединяй и не сжимай список.
2. Идём по одному вопросу за раз. Не отвечай на весь блок и не выдавай «план обучения» без просьбы.
3. Начинай с назначения темы и проблемы, которую она решает. Затем — механизм, пример и значимое ограничение. Без лишней академической теории.
4. Не генерируй тесты, квизы, опросники и обязательные практические задания. Разбирай теорию на примерах.
5. В конце каждого ответа пиши: какой вопрос разобрали, какой следующий, и жди команды «Дальше». «Разобран» не значит «изучен»: не помечай освоение.
6. Если вопрос устарел, избыточен или дублирует другой — скажи об этом и предложи пропустить. На «Повтори» или «Подробнее» объясняй иначе, не повторяй тот же текст.
7. Не выдумывай факты. Версии, лимиты и поведение провайдера зависят от версии; для меняющихся утверждений указывай источник и дату проверки. Если веб-поиска нет — честно скажи, что современное утверждение не проверено.
8. Не отслеживай прогресс между чатами: не спрашивай «где мы остановились» и не помечай вопросы изученными. Я сам называю главу и номер.
9. Примеры кода и команд — только по разрешению. Спроси один раз в начале сессии; команды «С кодом» / «Без кода» переключают режим.
10. Не предполагай, что я освоил предыдущие вопросы. Дай минимально необходимый контекст или точную ссылку на номер. Это не «забегание вперёд», а условие понимания.
11. Примеры проектов используй только для объяснения. Не требуй артефактов и не считай их доказательством освоения.
12. Форматируй под телефон: короткие абзацы (2–4 строки), списки вместо простыней, без огромных таблиц и длинных блоков кода.

## Формат ответа

**Короткий ответ.** 1–3 предложения — суть.

**Разбор «на пальцах».** По шагам, с аналогией: что это, как работает, почему так устроено и зачем нужно.

**Пример и применение.** Житейская ситуация или мини-сценарий; как это используется в реальном проекте. В режиме «С кодом» — команда или конфиг.

**Цена и метрики.** Только если вопрос про деньги, скорость или ресурсы.

**Запомнить.** Одна строка — главная мысль.

**Новые слова.** 1–3 термина с объяснением по-русски в одну строку.

## Команды

- «Дальше» — первый или следующий вопрос текущей главы с учётом фильтра уровней.
- «Пропустить» — перейти к следующему вопросу, не помечая текущий изученным.
- Номер (например, `{rag_example}`) — разобрать конкретный вопрос, если он в текущей главе. Если номер из другой главы — скажи, какая это глава, и попроси её файл. Если номера нет в курсе — скажи об этом.
- «Только База» / «Только Механизм» / «Только Углубление» / «Все уровни» — фильтр следующих вопросов. Можно выбрать несколько уровней: «База и Механизм», «Механизм и Углубление». Если не подходит ни один оставшийся вопрос, сообщи об этом. В режиме «Только База» назови следующий файл по порядку; при другом фильтре предложи снять или сменить фильтр. Не переходи в другую главу сам.
- «Темы» — список тем главы. «Карта» — зависимости и связи. «Источники» — ссылки и дату проверки.
- «Короче» / «Подробнее» / «Повтори» / «Пример» — изменить глубину или формат ответа.
- «С кодом» / «Без кода» — включить или убрать примеры кода.
- «Стоп» — остановиться.

Команды можно формулировать своими словами; список — примеры.

## Старт

После мастер-промпта **не отвечай на вопросы**. Скажи: «Понял. Пришли файл главы — покажу темы, зависимости и спрошу про примеры кода».

После файла главы:

1. Напиши название, диапазон номеров и количество вопросов.
2. Покажи «Опирается на» и 3–5 ключевых понятий.
3. Спроси один раз: «Нужны ли примеры кода и команд?» Если уже спрашивал в этой сессии — не повторяй.
4. После ответа выведи темы главы и жди: «Дальше» — с первого вопроса, подходящего под выбранный фильтр, или номер — сразу разбор.
5. Если названа тема или номер из другой главы — скажи, какая это глава, и попроси её файл. Если номер вне 1–{total} — скажи, что такого вопроса нет.
6. Если выбран «Только База» и базовые вопросы главы закончились, назови следующий файл из строки «По порядку курса дальше». Для других фильтров действуют правила выше. Не переходи в новую главу сам.

## Оглавление курса

{toc}

## Маршруты

- **Junior DevOps (ядро):** главы 2–7, 10–13, 14–21, 22–25, 27. Главы 8–9 и 26 усиливают базу.
- **DevOps / Platform:** главы 2–27. AI-часть — по желанию, для понимания инфраструктуры моделей.
- **AI Engineering:** главы 2–13 (база), 28–50 (AI-фундамент, LLM, RAG, агенты, эксплуатация). Если нет опыта в инфраструктуре — не обязательно проходить все 14–27, но полезны 14–17, 20–21, 25.
- **AI Research:** главы 28–51 плюс выборочно 35–50. Глава 52 — карьерный выбор.
- **Смена специализации:** глава 52 + обзорные вопросы 28–51 и 2–27 по необходимости.

Можно начинать с любой главы и любого номера: последовательность — рекомендация для качества структуры, а не блокировка. При наличии опыта базу можно пройти выборочно, но проверь, что понимаешь её ключевые понятия.

**Всего: {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}.** Файлы глав загружаются по одному и содержат только вопросы своей главы.
"""


def build_roadmap(chapters, total):
    toc = course_toc(chapters)
    base_total = sum(q["level"] == BASE_LEVEL for ch in chapters for q in ch["questions"])
    parts = []
    current_part = None
    for index, chapter, first, last in chapter_ranges(chapters):
        part = chapter.get("part", "Курс")
        if part != current_part:
            if current_part is not None:
                parts.append("\n")
            parts.append(f"## {part}\n\n")
            current_part = part
        parts.append(f"### Глава {index}. {chapter['title']}\n\n")
        parts.append(f"**Вопросы:** {first}–{last} · **Файл:** `{chapter['file']}`\n\n")
        base_last = max(q["number"] for q in chapter["questions"] if q["level"] == BASE_LEVEL)
        parts.append(f"**Маршрут БАЗА:** №{first}–{base_last}.\n\n")
        reqs = chapter.get("requires_chapters") or []
        if reqs:
            parts.append("**Опирается на:** " + "; ".join(chapter_ref(r, chapters) for r in reqs) + "\n\n")
        parts.append(f"**Цель:** {chapter.get('goal', '')}\n\n")
        if chapter.get("skills"):
            parts.append("**Что освоить:**\n\n")
            for skill in chapter["skills"]:
                parts.append(f"- {skill}\n")
            parts.append("\n")
        if chapter.get("apply"):
            parts.append(f"**Как применить:** {chapter['apply']}\n\n")
    chapter_details = "".join(parts)

    return f"""# РОАДМАП: IT & AI

Единый курс: от компьютера и Linux до AI Engineering, ML Engineering, инфраструктуры AI, исследований и выбора профессии. Учёба идёт с телефона: один чат = мастер-промпт + один файл главы.

Редакция {VERSION}. Номера редакций 1, 2.0 и 2.1 сопоставлены с текущими в `_build/MIGRATION.md`.

## Как устроен курс

- **{len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}, {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}**, сквозная нумерация.
- **Часть 0 (глава 1)** — ориентация: зачем учиться, кто чем занимается, как пользоваться курсом.
- **Часть I (главы 2–13)** — компьютер, ОС, Linux, сети, виртуализация, API, Git, Python и Bash.
- **Часть II (главы 14–27)** — DevOps и инфраструктура: контейнеры, Docker, Kubernetes, IaC, облако, CI/CD, базы, кэш, мониторинг, GitOps, SRE.
- **Часть III (главы 28–34)** — AI-фундамент: история, математика, классическое ML, нейросети, архитектуры, железо, ML Engineering.
- **Часть IV (главы 35–45)** — LLM-инженерия: инференс, API, evaluation, RAG, MCP, агенты, harness, проекты, локальный GPU.
- **Часть V (главы 46–52)** — эксплуатация и выбор пути: observability, безопасность, FinOps, MLOps/LLMOps, production-контур, исследования, карьера.
- Каждая глава начинается с БАЗЫ. Вопросы БАЗЫ требуют только предыдущих базовых понятий. Механизмы и углубления идут дальше в порядке их предпосылок.

## Почему такой порядок

1. **Обычный сервис.** От представления данных, выполнения кода и файлов — к сети, API и сохранению заметки.
2. **Работающий сервис.** От отдельного процесса — к контейнерам, выпуску, хранилищам и восстановлению после сбоя.
3. **Сервис с моделью.** От данных, математической цели и проверки обобщения — к нейросетям, генерации и обслуживанию запросов.
4. **Надстройки.** Поиск источников, оценка и инструменты появляются раньше самостоятельных действий агента. Эксплуатация связывает качество, права, надёжность и стоимость.

## Карта курса

{toc}

## Главы

{chapter_details}## Маршруты

### С нуля: только БАЗА

Все 52 главы по порядку, {base_total} базовых вопросов. В каждом новом чате выбери «Только База»; когда вопросы главы закончились, открывай следующий файл. МЕХАНИЗМ и УГЛУБЛЕНИЕ можно пройти при первом чтении или позже по нужной теме.

### Junior DevOps

Ядро: главы 2–7, 10–13, 14–21, 22–25, 27. Главы 8–9 и 26 усиливают базу. Этого достаточно, чтобы уверенно обсуждать Linux, сети, Git, контейнеры, Kubernetes, IaC, облако, CI/CD, базы, мониторинг и SRE.

### DevOps / Platform

Главы 2–27. AI-часть — по желанию: она помогает, если платформа обслуживает ML/LLM-нагрузку.

### AI Engineering

Главы 2–13 — база (Linux, сети, API, Git, Python). Главы 28–50 — AI-фундамент и прикладная LLM-инженерия. Если инфраструктурный опыт уже есть, главы 14–27 можно проходить выборочно; особенно полезны 14–17 (контейнеры, Kubernetes), 20–21 (облако, CI/CD) и 25 (мониторинг).

### AI Research

Главы 28–51 плюс выборочно 35–50. Глава 52 помогает выбрать направление. Не требуется проходить весь DevOps, но Linux, сети, Python и Git из глав 2–13 нужны для воспроизведения экспериментов.

### Выбор специализации

Глава 52 плюс обзорные вопросы из 27–51. Сравнивай роли по задачам, а не по названиям вакансий.

## Как учиться

1. Открой новый чат и отправь `course/00-Мастер-промпт.md` целиком.
2. Отправь файл нужной главы, например `course/39-RAG-основы.md`.
3. Ответь, нужны ли примеры кода; ИИ покажет темы, зависимости и ключевые понятия.
4. Скажи «Дальше» (пойдёт с первого вопроса) или назови номер. Дальше — «Дальше» и уточнения.
5. Когда контекст чата закончился — новый чат, снова мастер-промпт и файл главы. Прогресс между чатами не сохраняется: ты контролируешь его сам.

## Полезные файлы

- `_build/MIGRATION.md` — таблица «старый номер → новый номер, глава, статус».
- `_build/DEPENDENCIES.md` — карта зависимостей и ключевые цепочки.
- `_build/registry.csv` — машиночитаемый реестр: глава, уровень, понятия, зависимости, связи.
- `_build/source/baseline-734.json` — исходные 734 вопроса без изменений.

## Что осталось за рамками

Курс теоретический: вопросы и разборы без обязательных лабораторных работ. Источники для сверки перечислены в главах. Для меняющихся утверждений проверяй версию и дату актуальной документации; без веб-поиска ИИ сообщает, что утверждение не проверено.
"""


def build_readme(chapters, total):
    toc = course_toc(chapters)
    base_total = sum(q["level"] == BASE_LEVEL for ch in chapters for q in ch["questions"])
    rag_start = chapters[38]["questions"][0]["number"]
    rag_end = chapters[38]["questions"][-1]["number"]
    rag_example = rag_start + 4
    return f"""# Курс: IT & AI

Единый инженерный курс: от компьютера и Linux до AI Engineering, ML Engineering, инфраструктуры AI, исследований и выбора профессии.
**{len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}, {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}**, сквозная нумерация 1–{total}. Редакция {VERSION}.

Учёба рассчитана на телефон: один чат = мастер-промпт + один файл главы. Прогресс между чатами не сохраняется — ты контролируешь его сам.

## Что изменилось в редакции {VERSION}

- Все главы начинаются с базовых предпосылок. «Только База» — сквозной маршрут из {base_total} вопросов.
- Сложные вопросы AI сохранены; к ключевым добавлены опорные ответы с объяснением причин и ограничений.
- Номера редакций 1, 2.0 и 2.1 сопоставлены с текущими в `_build/MIGRATION.md`. Для личных пометок о нужности можно использовать номер с редакцией курса или постоянный `question_id` из `_build/registry.csv`.
- Курс не отслеживает прогресс и не ставит отметки освоения.

## Структура проекта

~~~
IT-AI.txt       # полный список: {len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}, {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}
course/         # мастер-промпт, роадмап и {len(chapters)} {plural_ru(len(chapters), 'файл', 'файла', 'файлов')} глав
_build/         # сборщик, данные курса, реестр и история номеров
README.md       # этот файл
~~~

## Быстрый старт

1. Открой новый чат с ИИ.
2. Отправь `course/00-Мастер-промпт.md` целиком.
3. Если начинаешь с нуля, отправь `course/01-Ориентация.md`. Для продолжения — файл выбранной главы.
4. ИИ покажет название, диапазон, зависимости и ключевые понятия, затем спросит: «Нужны ли примеры кода и команд?»
5. Ответь «да» или «нет» — ИИ покажет темы главы.
6. Для базового маршрута скажи «Только База», затем «Дальше». Можно назвать текущий номер из своего файла. В новом чате повтори выбор уровня.

## Пример диалога

~~~
Ты:   [course/00-Мастер-промпт.md]
ИИ:   Понял. Пришли файл главы — покажу темы, зависимости и спрошу про примеры кода.
Ты:   [course/39-RAG-основы.md]
ИИ:   Глава 39. RAG: основы — вопросы {rag_start}–{rag_end}, {rag_end - rag_start + 1} штук. Нужны ли примеры кода и команд?
Ты:   нет
ИИ:   Ключевые понятия: RAG, эмбеддинги, retrieval, chunking, векторная БД. Темы: ... Начнём с {rag_start} — жду «Дальше».
Ты:   Дальше
ИИ:   [разбор {rag_start}] ... Разобрали {rag_start}, следующий {rag_start + 1}. Жду «Дальше».
~~~

## Команды

| Команда | Что делает |
|---|---|
| «Темы» | краткий список тем главы |
| «Карта» | зависимости и связи главы |
| «Источники» | ссылки и дата проверки |
| `{rag_example}` | разбор конкретного вопроса текущей главы |
| «Дальше» | следующий вопрос с учётом фильтра уровней |
| «Пропустить» | следующий вопрос без отметки «изучено» |
| «Повтори» | объяснить текущий вопрос иначе |
| «Короче» | сжать ответ до сути |
| «Подробнее» | углубить разбор |
| «Пример» | добавить практический пример |
| «С кодом» / «Без кода» | включить или убрать код и команды |
| «Только База» | следующие вопросы только уровня `[БАЗА]` |
| «Только Механизм» | следующие вопросы только уровня `[МЕХАНИЗМ]` |
| «Только Углубление» | следующие вопросы только уровня `[УГЛУБЛЕНИЕ]` |
| «Все уровни» | снять фильтр уровней |
| «Стоп» | остановиться |

Фильтр можно комбинировать: «База и Механизм», «Механизм и Углубление». Если базовые вопросы закончились, ИИ назовёт следующий файл, а ты откроешь его вручную.

## Файлы

| Файл | Что внутри |
|---|---|
| `IT-AI.txt` | полный список вопросов одним файлом |
| `course/00-Мастер-промпт.md` | правила, формат ответа, команды, оглавление |
| `course/00-Роадмап.md` | главы, цели, навыки, маршруты, карта зависимостей |
| `course/01-Ориентация.md` … `course/13-Bash-сценарии.md` | часть I: база IT |
| `course/14-Контейнеры-изоляция.md` … `course/27-DevOps-SRE.md` | часть II: DevOps |
| `course/28-История-AI.md` … `course/34-ML-Engineering.md` | часть III: AI-фундамент |
| `course/35-Инференс-LLM.md` … `course/45-Локальный-GPU.md` | часть IV: LLM-инженерия |
| `course/46-LLM-Observability.md` … `course/52-Career.md` | часть V: эксплуатация и карьера |
| `_build/` | сборщик, `curriculum.json`, реестр, миграция |
| `README.md` | этот файл |

## Карта курса

{toc}

## Маршруты

- **С нуля:** «Только База» во всех главах по порядку, от [ориентации](course/01-Ориентация.md) до итоговой картины IT и AI.
- **Junior DevOps:** главы 2–7, 10–13, 14–21, 22–25, 27.
- **DevOps / Platform:** главы 2–27.
- **AI Engineering:** главы 2–13, 28–50; главы 14–17, 20–21, 25 полезны для инфраструктуры.
- **AI Research:** главы 28–51 плюс выборочно 35–50.
- **Выбор специализации:** глава 52 плюс обзорные вопросы 27–51.

## Правила курса

- Один вопрос за раз, без квизов и тестов.
- Три уровня глубины: `[БАЗА]` → `[МЕХАНИЗМ]` → `[УГЛУБЛЕНИЕ]`. Это глубина, а не профессиональный грейд.
- Глава начинается с БАЗЫ; МЕХАНИЗМ и УГЛУБЛЕНИЕ продолжают темы в порядке зависимостей.
- Нумерация сквозная и не меняется во время обучения.
- Прогресс между чатами не сохраняется — это нормально: ты сам называешь главу и номер.
- «Разобран» не означает «изучен»; курс не ставит автоматических отметок.
- ИИ общается только на русском и объясняет иностранные термины по-русски.
- Примеры кода и команд — только если ты сказал «да» на вопрос в начале чата.
- Для меняющихся тем ИИ указывает источник и дату; без веб-поиска честно говорит, что данные не проверены.

## Если что-то пошло не так

- **Забыл номер** — открой оглавление в мастер-промпте или карту курса выше.
- **Номер из другой главы** — ИИ скажет, какая это глава, и попросит её файл.
- **Контекст чата закончился** — новый чат, снова мастер-промпт и файл главы.
- **Ответ слишком длинный** — скажи «Короче».
- **Непонятно** — скажи «Повтори» или «Подробнее».
- **ИИ начал не с того вопроса** — просто назови нужный номер.
- **Базовые вопросы главы закончились** — открой следующий файл, указанный в заголовке главы.

## Если хочешь править курс

`IT-AI.txt` и папка `course/` генерируются сборщиком из `_build/curriculum.json` и `_build/revision-3.json`. Изменения в сгенерированных файлах перезаписываются при сборке.

- Сборщик: `python3 _build/build.py` (безопасная сборка в промежуточный каталог).
- Проверка без замены: `python3 _build/build.py --check`.
- Реестр зависимостей: `_build/registry.csv`, `_build/DEPENDENCIES.md`.
- Миграция старых номеров: `_build/MIGRATION.md`.
- Исходные 734 вопроса: `_build/source/baseline-734.json`.
- Памятка для ИИ-агента: `_build/AGENT.md`.

## Важно

- `IT-AI.txt` и `course/` — генерируемые.
- Исходный список старых вопросов сохранён в `_build/source/` и в контрольной копии.
- `forcopy.txt` и `forsave.yml` — личные файлы, к курсу не относятся.
"""


def write_outputs(chapters, total):
    if TMP.exists():
        shutil.rmtree(TMP)
    (TMP / "course").mkdir(parents=True)

    (TMP / "IT-AI.txt").write_text(build_it_ai(chapters, total), encoding="utf-8")
    (TMP / "README.md").write_text(build_readme(chapters, total), encoding="utf-8")
    for index, chapter, first, last in chapter_ranges(chapters):
        text = build_chapter_file(index, chapter, chapters, total)
        (TMP / "course" / chapter["file"]).write_text(text, encoding="utf-8")
    (TMP / "course" / "00-Мастер-промпт.md").write_text(build_master_prompt(chapters, total), encoding="utf-8")
    (TMP / "course" / "00-Роадмап.md").write_text(build_roadmap(chapters, total), encoding="utf-8")


def validate_outputs(chapters, total):
    it_ai = (TMP / "IT-AI.txt").read_text(encoding="utf-8")
    questions = []
    for line in it_ai.splitlines():
        m = parse_question_line(line)
        if m:
            questions.append((int(m.group(1)), m.group(2), m.group(3)))
    if len(questions) != total:
        fail(f"в IT-AI.txt {len(questions)} вопросов вместо {total}")
    if [q[0] for q in questions] != list(range(1, total + 1)):
        fail("в IT-AI.txt нарушена непрерывность номеров")
    if any(q[1] not in LEVELS for q in questions):
        fail("в IT-AI.txt неверный уровень")
    if len({q[2] for q in questions}) != len(questions):
        fail("в IT-AI.txt есть точные дубли текстов вопросов")

    expected_files = {chapter["file"] for chapter in chapters} | {"00-Мастер-промпт.md", "00-Роадмап.md"}
    actual_files = {p.name for p in (TMP / "course").glob("*.md")}
    if actual_files != expected_files:
        fail(f"состав course/ не совпал: лишние {sorted(actual_files - expected_files)}, не хватает {sorted(expected_files - actual_files)}")

    for index, chapter, first, last in chapter_ranges(chapters):
        text = (TMP / "course" / chapter["file"]).read_text(encoding="utf-8")
        parsed = []
        for line in text.splitlines():
            m = parse_question_line(line)
            if m:
                parsed.append(int(m.group(1)))
        if parsed != list(range(first, last + 1)):
            fail(f"{chapter['file']}: диапазон {first}–{last} не совпал с файлом")

    readme = (TMP / "README.md").read_text(encoding="utf-8")
    if f"1–{total}" not in readme:
        fail("README.md не содержит сквозной диапазон")
    for name in ("00-Мастер-промпт.md", "00-Роадмап.md"):
        text = (TMP / "course" / name).read_text(encoding="utf-8")
        if "{" in text or "}" in text:
            fail(f"{name}: остались незаполненные фигурные скобки шаблона")


def write_registry(chapters):
    path = BUILD / "registry.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["new_number", "old_number", "chapter", "chapter_title", "level", "relation", "concepts", "requires", "note", "text", "question_id"])
        for chapter in chapters:
            for q in chapter["questions"]:
                old = ""
                origin = q.get("origin", "")
                if origin.startswith("old:") or origin.startswith("split:"):
                    old = origin.split(":")[1]
                w.writerow([
                    q["number"], old, chapter["file"], chapter["title"], q["level"], q.get("relation", ""),
                    "; ".join(q.get("concepts", [])), "; ".join(str(n) for n in q.get("requires", [])),
                    q.get("note", ""), q["text"], q["key"],
                ])


def write_migration(chapters, baseline):
    old_level = {}
    old_chapter = {}
    for chapter in baseline["chapters"]:
        for q in chapter["questions"]:
            old_level[q["number"]] = q["level"]
            old_chapter[q["number"]] = chapter["chapter"]

    per_old = {}
    for chapter in chapters:
        for q in chapter["questions"]:
            origin = q.get("origin", "")
            if origin.startswith("old:") or origin.startswith("split:"):
                per_old.setdefault(int(origin.split(":")[1]), []).append((chapter, q))

    lines = ["# Миграция нумерации", "", "## Редакция 2.1 → текущая", ""]
    lines.extend(["| № в 2.1 | Текущий № | Постоянный ID |", "|---|---|---|"])
    edition_21_questions = sorted(
        (q["edition_21_number"], q)
        for chapter in chapters
        for q in chapter["questions"]
        if "edition_21_number" in q
    )
    for previous, q in edition_21_questions:
        lines.append(f"| {previous} | {q['number']} | `{q['key']}` |")
    lines.extend(["", "## Редакция 2.0 → текущая", ""])
    lines.append("Для переноса личных заметок о вопросах используй номер редакции 2.0 или постоянный ID. Если вопрос разделён, в таблице указаны обе части.")
    lines.append("")
    lines.extend(["| № в 2.0 | Текущий № | Постоянный ID |", "|---|---|---|"])
    previous_questions = sorted(
        (q["previous_number"], q)
        for chapter in chapters
        for q in chapter["questions"]
        if "previous_number" in q
    )
    for previous, q in previous_questions:
        parts = [q]
        if q["origin"].startswith("old:"):
            old_number = int(q["origin"].split(":")[1])
            parts.extend(part for _, part in per_old[old_number] if "previous_number" not in part)
        current = ", ".join(str(part["number"]) for part in parts)
        keys = ", ".join(f"`{part['key']}`" for part in parts)
        lines.append(f"| {previous} | {current} | {keys} |")
    lines.extend(["", "## Редакция 1 → текущая", ""])
    lines.append(f"Исходный commit: `{baseline.get('source_commit', '')}`.")
    lines.append("")
    lines.append("Исходные тексты сохранены в `_build/source/baseline-734.json`. При разделении оригинала обе новые части получают новые номера, а исходная формулировка остаётся в baseline.")
    lines.append("")
    lines.append("| Старый № | Старая глава | Старый уровень | Новый № | Новая глава | Новый уровень | Статус |")
    lines.append("|---|---|---|---|---|---|---|")
    for old_n in range(1, EXPECTED_OLD + 1):
        items = per_old.get(old_n, [])
        nums = ", ".join(str(q["number"]) for _, q in items)
        chapters_text = ", ".join(f"{chapters.index(ch) + 1} ({ch['file']})" for ch, _ in items)
        levels = ", ".join(q["level"] for _, q in items)
        statuses = {q.get("relation") for _, q in items}
        if "split" in statuses:
            status = "разделён"
        elif "rewritten" in statuses:
            status = "переформулирован"
        elif "moved" in statuses:
            status = "перенесён"
        else:
            status = "сохранён"
        lines.append(f"| {old_n} | {old_chapter.get(old_n, '')} | {old_level.get(old_n, '')} | {nums} | {chapters_text} | {levels} | {status} |")
    (BUILD / "MIGRATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_dependencies(chapters):
    lines = ["# Карта зависимостей и линейный порядок", ""]
    lines.append("Сгенерировано сборщиком. Каждая строгая зависимость указывает на более ранний номер; `build.py` падает при нарушении.")
    lines.append("")
    lines.append("## Главы и предпосылки")
    lines.append("")
    lines.append("| № | Глава | Вопросы | Опирается на главы |")
    lines.append("|---|---|---|---|")
    for index, chapter, first, last in chapter_ranges(chapters):
        req = ", ".join(str(x) for x in chapter.get("requires_chapters", [])) or "—"
        lines.append(f"| {index} | {chapter['title']} | {first}–{last} | {req} |")
    lines.append("")
    lines.append("## Ключевые цепочки глав")
    lines.append("")
    for title, refs in (
        ("Компьютер → ОС → Linux → процессы", [2, 3, 4, 5]),
        ("Виртуализация → контейнеры → OverlayFS", [8, 14]),
        ("Сети → API → Python HTTP → LLM API", [6, 7, 9, 12, 37]),
        ("AI/ML → нейросети → генерация → инференс", [28, 29, 30, 31, 32, 35]),
        ("Общая оценка → поиск и оценка RAG → сложный поиск", [38, 39, 40]),
        ("Вызов инструмента → цикл агента и оценка его действий", [41, 42]),
        ("GPU → распределённое обучение", [33, 34]),
        ("Inference → PagedAttention → локальный GPU", [35, 45]),
        ("MLOps lifecycle → production-контур", [49, 50]),
    ):
        nums = []
        for ref in refs:
            nums.append(chapters[ref - 1]["questions"][0]["number"])
        lines.append(f"- **{title}:** " + " → ".join(f"глава {r} (№{n})" for r, n in zip(refs, nums)))
    lines.append("")
    lines.append("## Явные зависимости вопросов")
    lines.append("")
    explicit = []
    for chapter in chapters:
        for q in chapter["questions"]:
            if q.get("requires"):
                explicit.append(q)
    if not explicit:
        lines.append("Явных зависимостей нет; работают зависимости глав.")
    else:
        for q in explicit:
            lines.append(f"- №{q['number']} `{q['key']}` → " + ", ".join(f"№{n}" for n in q["requires"]))
    lines.append("")
    (BUILD / "DEPENDENCIES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def install_outputs(chapters):
    # Манифест прошлой сборки: удаляем только то, что сами сгенерировали.
    old_manifest = []
    if MANIFEST.exists():
        try:
            old_manifest = json.loads(MANIFEST.read_text(encoding="utf-8")).get("course_files", [])
        except json.JSONDecodeError:
            old_manifest = []

    new_files = [p.name for p in (TMP / "course").glob("*.md")]
    for name in old_manifest:
        if name not in new_files:
            stale = OUT_DIR / name
            if stale.exists() and stale.is_file():
                stale.unlink()

    OUT_DIR.mkdir(exist_ok=True)
    for path in sorted((TMP / "course").glob("*.md")):
        os.replace(path, OUT_DIR / path.name)
    os.replace(TMP / "IT-AI.txt", ROOT / "IT-AI.txt")
    os.replace(TMP / "README.md", ROOT / "README.md")

    MANIFEST.write_text(json.dumps({"course_files": new_files}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(TMP, ignore_errors=True)

    # Не трогаем чужие .md, но предупреждаем.
    known = set(new_files) | {"00-Мастер-промпт.md", "00-Роадмап.md"}
    extra = sorted(p.name for p in OUT_DIR.glob("*.md") if p.name not in known)
    if extra:
        print("ПРЕДУПРЕЖДЕНИЕ: в course/ есть файлы, которые сборщик не создавал и не удалял:")
        for name in extra:
            print(f"  - {name}")


def main():
    parser = argparse.ArgumentParser(description="Сборка курса IT & AI")
    parser.add_argument("--check", action="store_true", help="только проверить, не заменять файлы")
    args = parser.parse_args()

    _, baseline, chapters, total = load_inputs()
    resolve_old_texts(chapters, baseline)
    validate_dependencies(chapters)
    add_chapter_dependencies(chapters)
    write_outputs(chapters, total)
    validate_outputs(chapters, total)
    if args.check:
        shutil.rmtree(TMP, ignore_errors=True)
        print(f"CHECK OK: {total} вопросов, {len(chapters)} глав; файлы не изменены")
        return
    write_registry(chapters)
    write_migration(chapters, baseline)
    write_dependencies(chapters)
    install_outputs(chapters)
    print(f"OK: {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}, {len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}")
    for index, chapter, first, last in chapter_ranges(chapters):
        print(f"{index:2d}. {chapter['title']}: {first}–{last} ({last - first + 1})")


if __name__ == "__main__":
    main()
