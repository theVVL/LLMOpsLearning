# -*- coding: utf-8 -*-
"""Сборка курса IT & AI, редакция 2.0.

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
BASELINE_PATH = BUILD / "source" / "baseline-734.json"
OUT_DIR = ROOT / "course"
TMP = BUILD / ".out"
MANIFEST = BUILD / "generated-manifest.json"
EXPECTED_TOTAL = 798
EXPECTED_OLD = 734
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


def load_inputs():
    if not CURRICULUM_PATH.exists():
        fail("нет _build/curriculum.json — сначала выполните миграцию")
    data = json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    chapters = data.get("chapters", [])
    if not chapters:
        fail("в curriculum.json нет глав")

    # Номера назначаются по порядку, а не читаются из файла.
    number = 1
    old_origin = {}
    seen_keys = set()
    chapter_numbers = {}
    for chapter_index, chapter in enumerate(chapters, start=1):
        chapter_numbers[chapter_index] = chapter
        for q in chapter.get("questions", []):
            q["number"] = number
            number += 1
            key = q.get("key")
            if not key:
                fail(f"вопрос без key в главе {chapter.get('file')}")
            if key in seen_keys:
                fail(f"повтор key: {key}")
            seen_keys.add(key)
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

    if total != EXPECTED_TOTAL or data.get("total_expected") != EXPECTED_TOTAL:
        fail(f"ожидалось {EXPECTED_TOTAL} вопросов, получилось {total}")
    if len(old_origin) != EXPECTED_OLD:
        fail(f"ожидалось {EXPECTED_OLD} старых ID, получилось {len(old_origin)}")
    missing = sorted(set(range(1, EXPECTED_OLD + 1)) - set(old_origin))
    if missing:
        fail(f"потеряны старые вопросы: {missing}")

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
    for chapter in chapters:
        for q in chapter["questions"]:
            for req in q.get("requires", []):
                if req >= q["number"]:
                    fail(f"{q['key']} (№{q['number']}) требует №{req} — это не раньше")
    # Главы-предпосылки должны быть строго раньше.
    for index, chapter in enumerate(chapters, start=1):
        for req in chapter.get("requires_chapters", []):
            if not isinstance(req, int) or req < 1 or req >= index:
                fail(f"{chapter['file']}: неверная предпосылка главы {req!r}")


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


def source_block(chapter, check_date):
    sources = chapter.get("sources") or []
    if not sources:
        return []
    lines = [f"**Источники и дата проверки:** {check_date}."]
    for source in sources:
        lines.append(f"- {source}")
    return lines


def chapter_header(index, chapter, chapters, total, check_date):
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
        f"> Курс IT & AI, редакция 2.0. Вопросы {first}–{last} из {total}.\n",
        "> Нумерация сквозная. Порядок задан зависимостями; уровни — глубина, а не грейд.\n",
        f"> Опирается на: {req_text}.\n",
    ]
    if chapter.get("level_note"):
        lines.append(f"> {chapter['level_note']}\n")
    lines.extend([
        f"> Продолжение: {cont_text}.\n",
        f"> Проверено: {check_date}.\n\n",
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
    sources = source_block(chapter, check_date)
    if sources:
        lines.append("\n" + "\n".join(sources) + "\n")
    lines.append("\n---\n\n")
    return "".join(lines)


def build_chapter_file(index, chapter, chapters, total, check_date):
    parts = [chapter_header(index, chapter, chapters, total, check_date)]
    for q in chapter["questions"]:
        parts.append(f"{q['number']}•[{q['level']}] {q['text']}\n\n")
        if q.get("note"):
            parts.append(f"↳ Связи: {q['note']}\n\n")
    return "".join(parts).rstrip() + "\n"


def build_it_ai(chapters, total, check_date):
    header = (
        f"Привет! Ниже — единый план обучения IT & AI (редакция 2.0 от {check_date}).\n"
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
        "\n"
        f"Карта соответствия старых номеров: _build/MIGRATION.md. Карта зависимостей: _build/DEPENDENCIES.md.\n"
        "Дальше идут главы.\n\n"
    )
    lines = [header]
    for index, chapter, first, last in chapter_ranges(chapters):
        lines.append(f"Глава {index}: {chapter['title'].upper()}\n")
        for q in chapter["questions"]:
            lines.append(f"{q['number']}•[{q['level']}] {q['text']}\n")
        lines.append("\n")
    return "".join(lines)


def build_master_prompt(chapters, total, check_date):
    toc = course_toc(chapters)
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

Если я загрузил только одну главу, ты не видишь остальные файлы. Не выдумывай их содержимое: опирайся на карту в файле и на мои слова. Если нужен вопрос из другой главы — скажи, какой файл загрузить.

## Правила

1. Вопросы пронумерованы сквозным списком (1–{total}) и разложены по {len(chapters)} главам. Не перенумеровывай их, не меняй порядок, не объединяй и не сжимай список.
2. Идём по одному вопросу за раз. Не отвечай на весь блок и не выдавай «план обучения» без просьбы.
3. Начинай с назначения темы и проблемы, которую она решает. Затем — механизм, пример и значимое ограничение. Без лишней академической теории.
4. Не генерируй тесты, квизы и опросники. С телефона на них неудобно отвечать.
5. В конце каждого ответа пиши: какой вопрос разобрали, какой следующий, и жди команды «Дальше». «Разобран» не значит «изучен»: не помечай освоение.
6. Если вопрос устарел, избыточен или дублирует другой — скажи об этом и предложи пропустить. На «Повтори» или «Подробнее» объясняй иначе, не повторяй тот же текст.
7. Не выдумывай факты. Версии, лимиты и поведение провайдера зависят от версии; для меняющихся утверждений указывай источник и дату проверки. Если веб-поиска нет — честно скажи, что современное утверждение не проверено.
8. Не отслеживай прогресс между чатами: не спрашивай «где мы остановились» и не помечай вопросы изученными. Я сам называю главу и номер.
9. Примеры кода и команд — только по разрешению. Спроси один раз в начале сессии; команды «С кодом» / «Без кода» переключают режим.
10. Не предполагай, что я освоил предыдущие вопросы. Дай минимально необходимый контекст или точную ссылку на номер. Это не «забегание вперёд», а условие понимания.
11. Артефакты, проекты и рубрики «проверь себя» — необязательные рекомендации. Не требуй их для перехода дальше и не считай их доказательством освоения.
12. Форматируй под телефон: короткие абзацы (2–4 строки), списки вместо простыней, без огромных таблиц и длинных блоков кода.

## Формат ответа

**Короткий ответ.** 1–3 предложения — суть.

**Разбор «на пальцах».** По шагам, с аналогией: что это, как работает, почему так устроено и зачем нужно.

**Пример и применение.** Житейская ситуация или мини-сценарий; как это используется в реальном проекте. В режиме «С кодом» — команда или конфиг.

**Цена и метрики.** Только если вопрос про деньги, скорость или ресурсы.

**Запомнить.** Одна строка — главная мысль.

**Новые слова.** 1–3 термина с объяснением по-русски в одну строку.

## Команды

- «Дальше» — следующий вопрос текущей главы с учётом фильтра уровней. Если вопросов больше нет — скажи, что глава закончилась, и попроси файл следующей главы.
- «Пропустить» — перейти к следующему вопросу, не помечая текущий изученным.
- Номер (например, `585`) — разобрать конкретный вопрос, если он в текущей главе. Если номер из другой главы — скажи, какая это глава, и попроси её файл. Если номера нет в курсе — скажи об этом.
- «Только База» / «Только Механизм» / «Только Углубление» / «Все уровни» — фильтр следующих вопросов. Можно выбрать несколько уровней: «База и Механизм», «Механизм и Углубление». Фильтр не меняет файл, нумерацию и историю; он влияет только на выбор следующего вопроса. Если под фильтр не подходит ни один следующий вопрос — скажи об этом и предложи снять фильтр или выбрать другой уровень; не перескакивай в другую главу сам.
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
4. После ответа выведи темы главы и жди: «Дальше» — с первого вопроса, или номер — сразу разбор.
5. Если названа тема или номер из другой главы — скажи, какая это глава, и попроси её файл. Если номер вне 1–{total} — скажи, что такого вопроса нет.
6. В конце главы скажи, что она закончилась, и попроси файл следующей; не переходи в неё сам.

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


def build_roadmap(chapters, total, check_date):
    toc = course_toc(chapters)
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
        if chapter.get("artifact"):
            parts.append(f"**Необязательный артефакт:** {chapter['artifact']}\n\n")
    chapter_details = "".join(parts)

    return f"""# РОАДМАП: IT & AI

Единый курс: от компьютера и Linux до AI Engineering, ML Engineering, инфраструктуры AI, исследований и выбора профессии. Учёба идёт с телефона: один чат = мастер-промпт + один файл главы.

Редакция 2.0 от {check_date}. Исходная редакция 1 (734 вопроса) сохранена в `_build/source/baseline-734.json`; соответствие номеров — в `_build/MIGRATION.md`.

## Как устроен курс

- **{len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}, {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}**, сквозная нумерация.
- **Часть 0 (глава 1)** — ориентация: зачем учиться, кто чем занимается, как пользоваться курсом.
- **Часть I (главы 2–13)** — компьютер, ОС, Linux, сети, виртуализация, API, Git, Python и Bash.
- **Часть II (главы 14–27)** — DevOps и инфраструктура: контейнеры, Docker, Kubernetes, IaC, облако, CI/CD, базы, кэш, мониторинг, GitOps, SRE.
- **Часть III (главы 28–34)** — AI-фундамент: история, математика, классическое ML, нейросети, архитектуры, железо, ML Engineering.
- **Часть IV (главы 35–45)** — LLM-инженерия: инференс, API, evaluation, RAG, MCP, агенты, harness, проекты, локальный GPU.
- **Часть V (главы 46–52)** — эксплуатация и выбор пути: observability, безопасность, FinOps, MLOps/LLMOps, production-контур, исследования, карьера.
- Внутри главы порядок задан зависимостями, а уровень — глубина. Уровни не обязаны идти строго по возрастанию: сначала может стоять базовое понятие, затем механизм, затем снова база для следующей подтемы.

## Почему такой порядок

Курс перестроен так, чтобы к каждому вопросу уже были объяснены его предпосылки. Не «сначала все базовые метки», а «сначала то, без чего следующий вопрос не понять».

| Было в редакции 1 | Стало в редакции 2 | Почему |
|---|---|---|
| Устройство компьютера и ОС — в главе 25, после Linux | Главы 2–3 перед Linux | Нельзя объяснять процессы и память, не объяснив железо, ядро и виртуальную память |
| Контейнеры — до виртуализации | Виртуализация (глава 8) до контейнеров (глава 14) | Контейнер — не VM; сравнение требует понимания гипервизора |
| OverlayFS и pivot_root — в Linux до контейнеров | В главе 14 после namespaces и cgroups | Сначала изоляция и слои, затем частные механизмы |
| TIME_WAIT — в Linux до TCP | В главе 6 после handshake и состояний сокета | TIME_WAIT — состояние TCP, а не свойство Linux |
| LLM-инженерия — до AI-фундамента | AI-фундамент (28–34) до LLM (35–45) | Нельзя понимать токены и Transformer без нейросетей, обучения и математики |
| Оценка RAG — до устройства RAG | Метрики Ragas — в главе 39 после chunking и retrieval | Специальные метрики требуют понимания пайплайна |
| Оценка агентов — до агентов | Trajectory eval — в главе 42 после агентного цикла | Сначала механика, затем измерение |
| Статистика — только в eval | Математика и доверительный интервал — в главе 29 | Применение статистики требует базовых понятий |
| Backprop — до оптимизаторов | Прямой проход, loss, градиент, шаг — до backprop | Backprop опирается на производную и цепное правило |
| GPU и inference — после выбора GPU | Железо и инференс — до эксплуатации GPU | Сначала VRAM, KV-cache и latency, затем движки и кластеры |
| Production-слой — до MLOps lifecycle | MLOps lifecycle (49) до production (50) | Интегральный контур собирает уже объяснённые слои |

## Карта курса

{toc}

## Главы

{chapter_details}## Маршруты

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

## Production-контур: необязательная проверка

Этот раздел — **рекомендация**, а не условие прохождения курса. Если хочется проверить себя на практике, можно собрать один AI-сервис по своей документации и пройти пять шагов:

1. Репозиторий: промпт, версия модели и golden set в Git.
2. CI-джоба: прогон golden set с порогом и разбором критических ошибок.
3. Langfuse (self-hosted) и дашборд: p95 latency, стоимость, ошибки по моделям.
4. Input-guardrail и отчёт red team на 20 инъекций.
5. Отчёт «стоимость на 1000 запросов до/после» с routing и semantic cache.

Артефакт — способ проверить понимание, а не отметка освоения. Курс не требует его для перехода к следующей главе.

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

Курс не заменяет университетскую программу и не требует сложных доказательств. Математика, программирование и лабораторные даны обзорно. Если тема не раскрыта достаточно глубоко, это отмечено в главе, а не замаскировано. Источники и дату проверки смотри в начале каждой главы; для меняющихся тем без веб-поиска ИИ обязан говорить, что данные не проверены.
"""


def build_readme(chapters, total, check_date):
    toc = course_toc(chapters)
    return f"""# Курс: IT & AI

Единый инженерный курс: от компьютера и Linux до AI Engineering, ML Engineering, инфраструктуры AI, исследований и выбора профессии.
**{len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}, {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}**, сквозная нумерация 1–{total}. Редакция 2.0 от {check_date}.

Учёба рассчитана на телефон: один чат = мастер-промпт + один файл главы. Прогресс между чатами не сохраняется — ты контролируешь его сам.

## Что изменилось в редакции 2.0

- Порядок перестроен по зависимостям: фундамент IT и AI идёт до прикладных тем.
- Все 734 исходных вопроса сохранены; 64 новых закрывают пробелы и разделяют перегруженные формулировки.
- Номера изменились. Таблица соответствия: `_build/MIGRATION.md`; исходные тексты: `_build/source/baseline-734.json`.
- В каждой главе появилась карта «Опирается на / Ключевые понятия / Продолжение / Связи и повторы».
- Курс не отслеживает прогресс и не ставит отметки освоения.

## Структура проекта

~~~
IT-AI.txt       # полный список: {len(chapters)} {plural_ru(len(chapters), 'глава', 'главы', 'глав')}, {total} {plural_ru(total, 'вопрос', 'вопроса', 'вопросов')}
course/         # мастер-промпт, роадмап и {len(chapters)} {plural_ru(len(chapters), 'файл', 'файла', 'файлов')} глав
_build/         # сборщик, curriculum.json, реестр и исходники (не часть курса)
README.md       # этот файл
~~~

## Быстрый старт

1. Открой новый чат с ИИ.
2. Отправь `course/00-Мастер-промпт.md` целиком.
3. Отправь файл нужной главы, например `course/39-RAG-основы.md`.
4. ИИ покажет название, диапазон, зависимости и ключевые понятия, затем спросит: «Нужны ли примеры кода и команд?»
5. Ответь «да» или «нет» — ИИ покажет темы главы.
6. Скажи «Дальше» (начнёт с первого вопроса) или назови номер (например, `585`). Дальше — «Дальше» и уточнения.

## Пример диалога

~~~
Ты:   [course/00-Мастер-промпт.md]
ИИ:   Понял. Пришли файл главы — покажу темы, зависимости и спрошу про примеры кода.
Ты:   [course/39-RAG-основы.md]
ИИ:   Глава 39. RAG: основы — вопросы 581–600, 20 штук. Опирается на главы 36, 38, 32. Нужны ли примеры кода и команд?
Ты:   нет
ИИ:   Ключевые понятия: RAG, эмбеддинги, retrieval, chunking, векторная БД. Темы: ... Начнём с 581 — жду «Дальше».
Ты:   Дальше
ИИ:   [разбор 581] ... Разобрали 581, следующий 582. Жду «Дальше».
~~~

## Команды

| Команда | Что делает |
|---|---|
| «Темы» | краткий список тем главы |
| «Карта» | зависимости и связи главы |
| «Источники» | ссылки и дата проверки |
| `585` | разбор конкретного вопроса текущей главы |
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

Фильтр можно комбинировать: «База и Механизм», «Механизм и Углубление». Он влияет только на выбор следующего вопроса и не меняет файл, нумерацию или историю обучения. Если подходящих вопросов нет, ИИ скажет об этом и предложит снять фильтр.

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

- **Junior DevOps:** главы 2–7, 10–13, 14–21, 22–25, 27.
- **DevOps / Platform:** главы 2–27.
- **AI Engineering:** главы 2–13, 28–50; главы 14–17, 20–21, 25 полезны для инфраструктуры.
- **AI Research:** главы 28–51 плюс выборочно 35–50.
- **Выбор специализации:** глава 52 плюс обзорные вопросы 27–51.
- **Проверка на практике:** раздел «Production-контур» в роадмапе — необязательная рекомендация, не условие прохождения.

## Правила курса

- Один вопрос за раз, без квизов и тестов.
- Три уровня глубины: `[БАЗА]` → `[МЕХАНИЗМ]` → `[УГЛУБЛЕНИЕ]`. Это глубина, а не профессиональный грейд.
- Уровни внутри главы не обязаны идти строго по возрастанию: порядок задают зависимости.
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
- **Фильтр не находит вопросы** — скажи «Все уровни».

## Если хочешь править курс

`IT-AI.txt` и папка `course/` генерируются сборщиком. Источник истины — `_build/curriculum.json`. Менять сгенерированные файлы вручную можно, но при следующей пересборке правки потеряются.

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


def write_outputs(chapters, total, data):
    check_date = data.get("check_date", "")
    if TMP.exists():
        shutil.rmtree(TMP)
    (TMP / "course").mkdir(parents=True)

    (TMP / "IT-AI.txt").write_text(build_it_ai(chapters, total, check_date), encoding="utf-8")
    (TMP / "README.md").write_text(build_readme(chapters, total, check_date), encoding="utf-8")
    for index, chapter, first, last in chapter_ranges(chapters):
        text = build_chapter_file(index, chapter, chapters, total, check_date)
        (TMP / "course" / chapter["file"]).write_text(text, encoding="utf-8")
    (TMP / "course" / "00-Мастер-промпт.md").write_text(build_master_prompt(chapters, total, check_date), encoding="utf-8")
    (TMP / "course" / "00-Роадмап.md").write_text(build_roadmap(chapters, total, check_date), encoding="utf-8")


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
        w.writerow(["new_number", "old_number", "chapter", "chapter_title", "level", "relation", "concepts", "requires", "note", "text"])
        for chapter in chapters:
            for q in chapter["questions"]:
                old = ""
                origin = q.get("origin", "")
                if origin.startswith("old:") or origin.startswith("split:"):
                    old = origin.split(":")[1]
                w.writerow([
                    q["number"], old, chapter["file"], chapter["title"], q["level"], q.get("relation", ""),
                    "; ".join(q.get("concepts", [])), "; ".join(str(n) for n in q.get("requires", [])),
                    q.get("note", ""), q["text"],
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

    lines = ["# Миграция нумерации: редакция 1 (734) → редакция 2", ""]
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
        ("AI/ML → нейросети → LLM", [28, 29, 30, 31, 36]),
        ("RAG → оценка RAG", [39, 40, 38]),
        ("Агенты → trajectory eval", [41, 42]),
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

    data, baseline, chapters, total = load_inputs()
    resolve_old_texts(chapters, baseline)
    validate_dependencies(chapters)
    write_outputs(chapters, total, data)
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
