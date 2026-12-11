# -*- coding: utf-8 -*-
"""Сборка курса IT & AI: IT-AI.txt + course/."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(__file__).resolve().parent
SOURCE = BUILD / "source"
OUT_DIR = ROOT / "course"
TOTAL_EXPECTED = 734

RANK = {"БАЗА": 0, "МЕХАНИЗМ": 1, "УГЛУБЛЕНИЕ": 2}
LEVELS = "БАЗА|МЕХАНИЗМ|УГЛУБЛЕНИЕ"


def plural_ru(n, one, few, many):
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11:
        return one
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14:
        return few
    return many


def parse_questions(path):
    result = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(rf"^(\d+)•\[({LEVELS})\]\s*(.+)$", line.strip())
        if m:
            result.append((int(m.group(1)), m.group(2), m.group(3).strip()))
    return result


OLD = {n: (lvl, text) for n, lvl, text in parse_questions(SOURCE / "old-question-list.txt")}
OLD.update({n: (lvl, text) for n, lvl, text in parse_questions(SOURCE / "old-block12.md")})
NEW = json.loads((BUILD / "new_questions.json").read_text(encoding="utf-8"))
NEW.update(json.loads((BUILD / "questions_part3.json").read_text(encoding="utf-8")))

CHAPTERS = [
    {
        "title": "Linux и администрирование",
        "file": "01-Linux.md",
        "src": ("old", 1, 41),
        "topics": [
            "Linux против Unix, POSIX и философия «всё есть файл»",
            "Файловая система, FHS, /proc и /sys",
            "Права, пользователи, sudo, SUID/SGID/Sticky Bit",
            "Процессы, сигналы, PID 1, лимиты ресурсов",
            "systemd, journald, cron и таймеры",
            "Пакеты, монтирование, LVM и диски",
            "Диагностика: load average, iostat, lsof, dmesg",
        ],
        "goal": "Свободно жить в Linux-сервере: найти процесс, лог, диск и причину тормозов.",
        "skills": [
            "читать man и диагностировать по логам",
            "управлять процессами и службами systemd",
            "понимать права, inodes, лимиты и swap",
        ],
        "apply": "Найти лог упавшего inference-пода, убить зависший процесс, написать systemd-юнит для локального сервиса.",
    },
    {
        "title": "Сети и сетевые протоколы",
        "file": "02-Сети.md",
        "src": ("old", 42, 79),
        "topics": [
            "OSI и TCP/IP, IP-адресация и CIDR",
            "TCP/UDP, порты, handshake и состояния сокета",
            "DNS, HTTP, TLS и WebSocket",
            "ARP, routing, NAT, DHCP",
            "Диагностика: ping, traceroute, dig, ss, tcpdump",
            "Балансировка L4/L7, Proxy Protocol, MTU",
            "VLAN, STP, OSPF/BGP, VPN, bonding",
        ],
        "goal": "Локализовать сетевую проблему по слоям, а не гадать.",
        "skills": [
            "считать подсети и читать таблицу маршрутов",
            "объяснять путь пакета и работу DNS/TLS",
            "диагностировать refused/timeout/MTU/conntrack",
        ],
        "apply": "Понять, почему агент не достучался до MCP-сервера или почему latency RAG выросла из-за DNS.",
    },
    {
        "title": "Git, GitLab и VS Code",
        "file": "03-Git-и-VS-Code.md",
        "src": ("old", 143, 168),
        "topics": [
            "Репозиторий, коммиты и объекты Git",
            "Ветки, merge, rebase, конфликты",
            "reset, revert, stash, cherry-pick, reflog",
            "Remote, SSH-ключи и безопасный доступ",
            "Hooks, LFS, submodules и worktree",
            "Trunk-based development и Git Flow",
            "VS Code: сравнение файлов, blame и автосохранение",
        ],
        "goal": "Вести историю так, чтобы её можно было откатить и объяснить.",
        "skills": [
            "безопасно разрешать конфликты и откатывать изменения",
            "работать с remote по SSH",
            "версионировать не только код, но и конфиги с промптами",
        ],
        "apply": "Хранить промпты и конфиги инфраструктуры в Git и откатывать неудачный «деплой промпта».",
    },
    {
        "title": "Docker и контейнеризация",
        "file": "04-Docker.md",
        "src": ("old", 80, 106),
        "topics": [
            "Контейнер против виртуальной машины",
            "Dockerfile, образ, контейнер и слои Overlay2",
            "Compose, сети и volumes",
            "CMD/ENTRYPOINT, COPY/ADD, кэш сборки",
            "Multi-stage, Alpine, .dockerignore",
            "Логи, лимиты ресурсов и траблшутинг",
            "Namespaces, cgroups, рантаймы и безопасность",
        ],
        "goal": "Собирать компактные и безопасные образы и объяснять, что под капотом.",
        "skills": [
            "писать Dockerfile с кэшем и multi-stage",
            "дебажить контейнер по логам, inspect и stats",
            "понимать namespaces/cgroups и exit code 137",
        ],
        "apply": "Собрать компактный образ с vLLM или Ollama, не таща в прод лишние зависимости.",
    },
    {
        "title": "Kubernetes",
        "file": "05-Kubernetes.md",
        "src": ("old", 271, 307),
        "topics": [
            "Архитектура Control Plane и worker nodes",
            "Pod, Deployment, ReplicaSet, StatefulSet, DaemonSet",
            "Service, Ingress, CoreDNS и CNI",
            "ConfigMap, Secret, PV/PVC/StorageClass",
            "Probes, requests/limits и QoS",
            "Scheduling, RBAC, HPA/PDB, NetworkPolicy",
            "Отладка подов и обслуживание кластера",
        ],
        "goal": "Разворачивать и отлаживать сервисы в кластере без паники.",
        "skills": [
            "читать describe/logs/events и ставить диагноз",
            "объяснять путь трафика от Ingress до пода",
            "понимать requests/limits и причины Pending/OOMKilled",
        ],
        "apply": "Развернуть Ollama или vLLM в поде, пробросить порт и смотреть логи через kubectl.",
    },
    {
        "title": "Инфраструктура как код: Ansible и Terraform",
        "file": "06-IaC-Ansible-Terraform.md",
        "src": ("old", 224, 249),
        "topics": [
            "IaC, декларативный и императивный подход",
            "Ansible: inventory, playbook, task, module, facts",
            "Идемпотентность, роли и Galaxy",
            "Vault, async, pipelining и Mitogen",
            "Terraform: init/plan/apply/destroy",
            "State, remote backend, locking, import",
            "Модули, count/for_each, lifecycle и связка с Ansible",
        ],
        "goal": "Описывать инфраструктуру кодом и не терять состояние.",
        "skills": [
            "писать идемпотентные плейбуки и роли",
            "объяснять plan и опасные destroy/create изменения",
            "работать с remote state и блокировками",
        ],
        "apply": "Описать GPU-ноды, VPC и S3 для моделей модулем Terraform, а настройку — ролью Ansible.",
    },
    {
        "title": "Облако",
        "file": "07-Облако.md",
        "src": ("old", 330, 339),
        "topics": [
            "IaaS, PaaS, SaaS и модели ответственности",
            "Регионы, зоны доступности и отказоустойчивость",
            "VPC, подсети, route tables, NAT",
            "Security Group и NACL",
            "IAM, роли и least privilege",
            "S3 против блочного диска",
            "Балансировщики, autoscaling, managed-сервисы, spot",
        ],
        "goal": "Понимать, за что платишь в облаке и где проходит граница ответственности.",
        "skills": [
            "проектировать VPC и доступы по least privilege",
            "выбирать между managed и self-hosted",
            "строить архитектуру, устойчивую к отзыву spot-инстанса",
        ],
        "apply": "Настроить роль для пода, который читает секреты, но не может их менять.",
    },
    {
        "title": "CI/CD: GitLab и GitHub Actions",
        "file": "08-CI-CD-GitLab-GitHub.md",
        "src": ("old", 107, 132),
        "topics": [
            "Анатомия .gitlab-ci.yml: stages, jobs, script",
            "Runners, executors и config.toml",
            "Cache против artifacts",
            "Переменные: Variable и File, masked/protected",
            "include, extends, rules, needs и parallel:matrix",
            "Docker-сборка в CI: DinD и socket binding",
            "Registry, cleanup, environments и rollback",
            "GitHub Actions: workflow_dispatch и pull_request_target",
        ],
        "goal": "Строить пайплайны, которые быстро собирают, безопасно деплоят и не жгут минуты.",
        "skills": [
            "объяснять DAG и ускорять пайплайн через needs",
            "защищать секреты и не допускать RCE через форки",
            "выбирать безопасный способ сборки образов",
        ],
        "apply": "Пайплайн, который при пуше собирает образ, гоняет eval промпта и деплоит в staging.",
    },
    {
        "title": "Базы данных, брокеры и кэширование",
        "file": "09-БД-брокеры-кэш.md",
        "src": ("old", 169, 223),
        "topics": [
            "SQL/NoSQL, ACID и CAP, CRUD",
            "Индексы, EXPLAIN и медленные запросы",
            "Пул коннектов и PgBouncer",
            "Бэкапы, PITR, репликация и шардинг",
            "MVCC, VACUUM, bloat, WAL и pg_wal",
            "Память PostgreSQL: shared_buffers и work_mem",
            "Redis: типы, персистентность, eviction, кластер",
            "Очереди: RabbitMQ против Kafka, ACK, DLX",
        ],
        "goal": "Не бояться базы: понимать, где тормозит, что бэкапить и как не потерять данные.",
        "skills": [
            "читать EXPLAIN и находить узкое место",
            "объяснять WAL, VACUUM и репликацию",
            "выбирать кэш и брокер под задачу",
        ],
        "apply": "Поднять pgvector рядом с приложением и не убить базу пулом соединений.",
    },
    {
        "title": "Мониторинг и observability",
        "file": "10-Мониторинг.md",
        "src": ("old", 250, 270),
        "topics": [
            "Мониторинг против observability, три столпа",
            "Prometheus: pull, exporters, TSDB",
            "PromQL: rate, irate, sum by, range vector",
            "Alertmanager: дедупликация, silence, inhibition",
            "Grafana и dashboards as code",
            "Логи: ELK/EFK против PLG",
            "Трейсы, OpenTelemetry, Thanos и SLO-алерты",
        ],
        "goal": "Понимать, что происходит в системе, до того как позвонит пользователь.",
        "skills": [
            "писать PromQL и объяснять High Cardinality",
            "строить алерты без шума",
            "связывать метрики, логи и трейсы в одну картину",
        ],
        "apply": "Обернуть вызовы LLM в трейсы и увидеть, какой шаг агента самый дорогой и медленный.",
    },
    {
        "title": "Декларативный CD и GitOps",
        "file": "11-GitOps.md",
        "src": ("old", 133, 142),
        "topics": [
            "GitOps и single source of truth",
            "Push против pull-модели деплоя",
            "ArgoCD против Flux",
            "Helm против Kustomize",
            "Reconciliation loop и configuration drift",
            "Sync waves и hooks, App-of-Apps",
            "Секреты в GitOps и прогрессивный деплой",
        ],
        "goal": "Деплоить через Git так, чтобы кластер сам приводил себя к нужному состоянию.",
        "skills": [
            "объяснять pull-модель и её безопасность",
            "читать diff в ArgoCD и чинить drift",
            "выбирать Helm или Kustomize под задачу",
        ],
        "apply": "Держать манифесты inference-сервиса в Git и катить их через ArgoCD.",
    },
    {
        "title": "Философия DevOps, SRE и методологии",
        "file": "12-Философия-DevOps.md",
        "src": ("old", 308, 329),
        "topics": [
            "CALMS и Infinity Loop",
            "DORA-метрики",
            "SLI, SLO, SLA и error budget",
            "Postmortem, runbook и incident management",
            "USE и RED, four golden signals",
            "Toil, on-call и capacity planning",
            "Platform engineering, supply chain security, FinOps, feature flags",
        ],
        "goal": "Говорить на языке бизнеса и надёжности, а не только команд.",
        "skills": [
            "объяснять SLO и error budget на примере",
            "строить blameless postmortem",
            "отличать DevOps, SRE и platform engineering",
        ],
        "apply": "Защитить решение «катить или не катить» арифметикой error budget.",
    },
    {
        "title": "Python, Bash и практические сценарии",
        "file": "13-Python-Bash-сценарии.md",
        "src": ("mix13",),
        "topics": [
            "Python: структуры данных, функции, исключения",
            "venv, pip, uv и управление зависимостями",
            "Файлы, subprocess, HTTP и конфиги",
            "Pydantic, logging и pytest",
            "Async, типизация, FastAPI и упаковка CLI",
            "Bash: set -euo pipefail, кавычки, циклы, trap",
            "Сценарии траблшутинга: сайт, диск, деплой",
        ],
        "goal": "Писать код и скрипты, которыми можно автоматизировать инфраструктуру и AI-сервисы.",
        "skills": [
            "писать надёжный bash и не молчать об ошибках",
            "вызывать API и внешние команды из Python",
            "оборачивать логику в сервис и тесты",
        ],
        "apply": "Скрипт, который собирает метрики с inference-сервера и отправляет их в мониторинг.",
    },
    {
        "title": "LLM-инженерия",
        "file": "14-LLM-инженерия.md",
        "src": ("new", "14"),
        "topics": [
            "Как модель генерирует текст: токены и вероятности",
            "Контекстное окно и параметры генерации",
            "Роли сообщений и стриминг",
            "Провайдеры, OpenAI-совместимый API и LiteLLM",
            "Промпт-инжиниринг: что такое промпт и как он работает",
            "Context engineering: что такое контекст и как им управлять",
            "Structured output: JSON mode, Pydantic, Instructor",
            "Галлюцинации, seed, лимиты и кэширование",
            "Fine-tuning против RAG, выбор модели",
            "Трансформер, KV-cache, батчинг, квантизация",
        ],
        "goal": "Обращаться с моделью как с управляемым сервисом: знать цену, задержки и ограничения.",
        "skills": [
            "считать токены и стоимость запроса",
            "получать валидируемый JSON вместо текста",
            "выбирать модель и режим под задачу",
        ],
        "apply": "Посчитать стоимость агента на 1000 запросов и понять, где сократить контекст.",
        "artifact": "Отчёт «стоимость и latency 1000 запросов»: токены, модель, что сокращено в контексте.",
    },
    {
        "title": "Оценка качества LLM",
        "file": "15-Evaluation.md",
        "src": ("new", "15"),
        "topics": [
            "Зачем eval и почему автотесты не работают",
            "Golden set и rubric",
            "Метрики: exact match, similarity, LLM-as-judge",
            "promptfoo, Ragas и DeepEval",
            "Eval в CI/CD и порог качества",
            "Оценка RAG и агентов",
            "Синтетика, статистика, дрейф и human-in-the-loop",
        ],
        "goal": "Измерять качество LLM-системы, а не верить на слово.",
        "skills": [
            "собрать golden set по своему домену",
            "прогнать сравнение промптов и моделей",
            "встроить eval в пайплайн и поймать регрессию",
        ],
        "apply": "Гонять golden set при каждом изменении промпта или модели и блокировать деградацию.",
        "artifact": "Golden set на 50 вопросов в git + CI-джоба, падающая при просадке больше 5%.",
    },
    {
        "title": "RAG",
        "file": "16-RAG.md",
        "src": ("new", "16"),
        "topics": [
            "Зачем RAG и как устроен пайплайн",
            "Эмбеддинги и векторные БД",
            "Чанкинг и overlap",
            "Qdrant, pgvector, Chroma и FAISS",
            "Метрики близости, HNSW и IVF",
            "Гибридный поиск и reranking",
            "Метаданные, multi-tenancy и права",
            "LlamaIndex, обновление индекса и agentic RAG",
            "Продвинутый чанкинг, GraphRAG и масштаб",
        ],
        "goal": "Превратить модель в эксперта по внутренним документам и уметь это измерить.",
        "skills": [
            "собрать RAG руками и через фреймворк",
            "объяснить, где теряется качество: chunking или retrieval",
            "защитить индекс от отравления и утечек",
        ],
        "apply": "Поднять Qdrant в Docker, загрузить документацию проекта и измерить context recall.",
        "artifact": "RAG-бот по своей документации + замер context recall и faithfulness до и после смены chunking.",
    },
    {
        "title": "MCP и агенты",
        "file": "17-MCP-и-агенты.md",
        "src": ("new", "17"),
        "topics": [
            "Tool calling и MCP: зачем стандарт",
            "Клиент, сервер и transports",
            "Агентский цикл и LangGraph",
            "Готовые MCP-серверы: K8s, Docker, Prometheus",
            "Ошибки инструментов, память и циклы",
            "Human-in-the-loop и sandboxing",
            "Мультиагенты, A2A и наблюдаемость",
            "A2A: протокол «агент — агент» и его отличия от MCP",
            "Безопасность, права, идемпотентность, прод",
        ],
        "goal": "Дать модели руки и не дать ей сломать прод.",
        "skills": [
            "написать MCP-сервер и подключить его к агенту",
            "строить граф агента с fallback и лимитами",
            "объяснять approval-gate и least privilege",
        ],
        "apply": "Агент, который по запросу «почему упал под» вызывает MCP-инструмент, читает логи и делает RCA.",
        "artifact": "MCP-сервер в git + агент с approval-gate, который читает логи и делает RCA.",
    },
    {
        "title": "Harness-инжиниринг",
        "file": "18-Harness-инжиниринг.md",
        "src": ("new", "18"),
        "topics": [
            "Что такое harness и harness engineering",
            "Harness против фреймворка и модели",
            "Компоненты: prompt, tools, контекст, цикл, память",
            "Права, sandbox и approvals",
            "Ошибки, лимиты, checkpoint и resume",
            "Телеметрия и тестирование harness",
            "Coding-агенты: Claude Code, Codex, Cursor",
            "Безопасность и антипаттерны",
        ],
        "goal": "Собрать надёжную обвязку вокруг модели, а не просто «хороший промпт».",
        "skills": [
            "объяснять, из чего состоит harness и зачем каждый компонент",
            "проектировать инструменты, контекст и лимиты",
            "тестировать и трассировать агента",
        ],
        "apply": "Собрать harness для агента, который читает логи и предлагает фикс, с sandbox и approval-gate.",
        "artifact": "Harness с sandbox, лимитами и трейсом: виден каждый шаг, tool call и стоимость.",
    },
    {
        "title": "Разработка больших проектов с ИИ",
        "file": "19-AI-проекты.md",
        "src": ("new", "19"),
        "topics": [
            "Spec-driven development и постановка задачи",
            "AGENTS.md, CLAUDE.md и контекст репозитория",
            "Декомпозиция, plan/act/review",
            "Параллельные агенты и git worktree",
            "Тесты, CI и code review сгенерированного кода",
            "Память проекта, ADR и безопасность",
            "Стоимость, метрики и мультиагентность",
            "Кейс: от идеи до деплоя с ИИ",
        ],
        "goal": "Вести большой проект с ИИ так, чтобы он не разваливался от скорости изменений.",
        "skills": [
            "писать спеку и критерии готовности",
            "декомпозировать работу и проверять результат",
            "держать контекст проекта и не сливать секреты",
        ],
        "apply": "Провести фичу через пайплайн «спека → задачи → код → тесты → ревью → деплой» с ИИ.",
        "artifact": "Спека, задачи и ревью-чеклист в репозитории: фича прошла путь до деплоя с ИИ.",
    },
    {
        "title": "Локальный хостинг и GPU",
        "file": "20-Local-GPU.md",
        "src": ("new", "20"),
        "topics": [
            "Зачем локальный хостинг и когда он проигрывает API",
            "Ollama, LM Studio, GGUF и llama.cpp",
            "Требования к VRAM и пропускной способности",
            "vLLM, TGI, SGLang и PagedAttention",
            "vLLM в Docker и Kubernetes",
            "GPU Operator, MIG и time-slicing",
            "Spot-инстансы и model registry",
            "DCGM, TTFT, tensor parallelism и экономика GPU",
        ],
        "goal": "Поднять модель на своём железе и не разорить компанию.",
        "skills": [
            "объяснять, что даёт PagedAttention и continuous batching",
            "запросить GPU в K8s и проверить, что она не простаивает",
            "считать cost per 1M токенов",
        ],
        "apply": "Задеплоить vLLM в Kubernetes и сравнить latency и throughput с Ollama на одной модели.",
        "artifact": "Сравнение vLLM и Ollama на одной модели: latency p95, throughput и cost per 1M токенов.",
    },
    {
        "title": "LLM Observability и AIOps",
        "file": "21-LLM-Observability-AIOps.md",
        "src": ("new", "21"),
        "topics": [
            "Чем LLM observability отличается от обычной",
            "Трейсы, spans и путь одного запроса",
            "Логирование промптов, PII и секреты",
            "Метрики: TTFT, latency, tokens/s, cost",
            "Langfuse, LangSmith и Phoenix",
            "Дашборды, алерты и обратная связь",
            "Галлюцинации, RCA-агенты и атрибуция стоимости",
        ],
        "goal": "Видеть, что делает LLM-система в проде, и находить дорогие и медленные шаги.",
        "skills": [
            "строить трейс запроса и агента",
            "настраивать алерты на стоимость и деградацию",
            "объяснять, как работает AIOps-агент",
        ],
        "apply": "Обернуть все вызовы LLM в Langfuse и найти самый дорогой шаг агента.",
        "artifact": "Self-hosted Langfuse + дашборд (p95, стоимость, ошибки по моделям) и алерт на рост стоимости.",
    },
    {
        "title": "AI Security",
        "file": "22-AI-Security.md",
        "src": ("new", "22"),
        "topics": [
            "Новые поверхности атаки в AI",
            "Prompt injection: direct и indirect",
            "Недоверие к выводу модели",
            "Jailbreak и защита системного промпта",
            "PII, DLP и guardrails",
            "Безопасность RAG и агентов",
            "Аудит, GDPR, supply chain и red teaming",
        ],
        "goal": "Не допустить, чтобы модель или агент стали дырой в безопасности.",
        "skills": [
            "объяснять indirect prompt injection через документы",
            "ставить guardrails и least privilege",
            "проводить red teaming LLM-приложения",
        ],
        "apply": "Добавить input-guardrail против инъекций и аудит-лог всех действий агента.",
        "artifact": "Input-guardrail + отчёт red team на 20 инъекций + аудит-лог действий агента.",
    },
    {
        "title": "AI FinOps",
        "file": "23-AI-FinOps.md",
        "src": ("new", "23"),
        "topics": [
            "Из чего складывается стоимость LLM",
            "Cost per request, user и tenant",
            "Model routing и fallback",
            "Кэш, batch API и prompt caching",
            "Бюджеты, quotas и алерты",
            "Оптимизация промптов в деньгах",
            "GPU против API и chargeback",
        ],
        "goal": "Сделать AI-нагрузку предсказуемой по деньгам.",
        "skills": [
            "считать unit-экономику LLM-фичи",
            "настраивать routing и лимиты",
            "объяснять, когда локальный GPU дешевле API",
        ],
        "apply": "Настроить routing: простые запросы — на дешёвую локальную модель, сложные — на дорогую облачную.",
        "artifact": "Отчёт «стоимость на 1000 запросов до/после» с routing и semantic cache.",
    },
    {
        "title": "Production-слой LLM",
        "file": "24-Production-слой.md",
        "src": ("new", "24"),
        "topics": [
            "Четыре слоя production-контура",
            "Путь запроса и точки контроля",
            "Release gate и датасет из прода",
            "Latency budget и semantic cache",
            "Guardrails как архитектура",
            "Injection в проде и runbook",
            "Цена контроля и сэмплирование",
        ],
        "goal": "Соединить eval, observability, guardrails и деньги в один работающий контур.",
        "skills": [
            "связать eval, трейсы и guardrails в правило «катить или не катить»",
            "разложить latency и стоимость по шагам запроса",
            "действовать по runbook при деградации, инъекции и росте счёта",
        ],
        "apply": "Замкнуть все четыре слоя на одном RAG-боте и защитить артефакты перед собой же.",
        "artifact": "Сквозной проект из пяти артефактов: репозиторий, CI-порог, Langfuse-дашборд, guardrail с red-team отчётом, cost-отчёт.",
    },
    {
        "title": "IT-фундамент: пробелы",
        "file": "25-IT-фундамент.md",
        "src": ("new", "25"),
        "topics": [
            "Компьютерная архитектура и иерархия памяти",
            "Операционная система: процессы, память, ввод-вывод",
            "Серверное железо, RAID и хранение",
            "Виртуализация и гипервизоры",
            "Распределённые системы и частичные отказы",
            "API, идемпотентность и контракты",
            "Базовая модель угроз и границы доверия",
        ],
        "goal": "Закрыть пробелы между администрированием и инженерией: понимать железо, ОС, хранение, распределённые системы и API.",
        "skills": [
            "объяснять путь данных от процессора до диска и сети",
            "выбирать тип хранения, виртуализации и API под задачу",
            "видеть границы доверия и точки отказа в сервисе",
        ],
        "apply": "Разобрать, почему сервис тормозит на уровне памяти, диска или сети, и где проходит граница доверия.",
        "artifact": "Схема одного запроса: процессор → память → диск → сеть, с точками отказа.",
    },
    {
        "title": "AI Fundamentals I: история и классические методы",
        "file": "26-AI-Fundamentals-I.md",
        "src": ("new", "26"),
        "topics": [
            "История AI и символьный подход",
            "Экспертные системы и базы знаний",
            "Классическое машинное обучение",
            "Обучение с учителем, без учителя и с подкреплением",
            "Математика и статистика по требованию",
            "Функции потерь, переобучение и метрики",
            "Причинность, смещения и ограничения",
        ],
        "goal": "Понять, откуда взялся AI, как работает классическое ML и какие ограничения не исчезают с ростом моделей.",
        "skills": [
            "отличать AI, ML и глубокое обучение",
            "объяснять bias/variance, метрики и утечки данных",
            "распознавать причинные ошибки и ограничения выборки",
        ],
        "apply": "Выбрать простую модель для табличной задачи и защитить метрику перед бизнесом.",
        "artifact": "Мини-отчёт: задача, baseline, метрика, разбиение данных, ограничения.",
    },
    {
        "title": "AI Fundamentals II: глубокое обучение и архитектуры",
        "file": "27-AI-Fundamentals-II.md",
        "src": ("new", "27"),
        "topics": [
            "Нейрон, сеть и обратное распространение",
            "CNN, RNN, LSTM и Transformer",
            "Эмбеддинги и представления",
            "NLP, компьютерное зрение и мультимодальность",
            "Генеративные модели и диффузия",
            "Обучение с подкреплением и RLHF",
            "Архитектурные альтернативы Transformer",
        ],
        "goal": "Понять, как устроены нейросети и современные архитектуры, не сводя AI к языковым моделям.",
        "skills": [
            "объяснять backprop, attention и tokenizer",
            "отличать CNN, RNN и Transformer по механике",
            "понимать генерацию, RL и RLHF на уровне идей",
        ],
        "apply": "Объяснить, почему Transformer стал основой LLM и где его ограничения.",
        "artifact": "Схема Transformer: токены → attention → выход, с узкими местами.",
    },
    {
        "title": "ML Engineering: обучение, адаптация, оценка",
        "file": "28-ML-Engineering.md",
        "src": ("new", "28"),
        "topics": [
            "Жизненный цикл ML-модели и подготовка данных",
            "Функции потерь и оптимизаторы",
            "Pre-training, fine-tuning и post-training",
            "LoRA, дистилляция и квантование",
            "Разбиение данных, утечки и метрики",
            "Распределённое обучение и mixed precision",
            "Воспроизводимость и ablation study",
        ],
        "goal": "Научиться обучать, адаптировать и проверять модель так, чтобы результат можно было повторить.",
        "skills": [
            "выбирать разбиение данных и метрики под задачу",
            "объяснять fine-tuning, LoRA и квантование",
            "планировать воспроизводимый эксперимент",
        ],
        "apply": "Сравнить baseline и fine-tuned модель на честном разбиении и объяснить, что улучшилось.",
        "artifact": "Карточка эксперимента: данные, модель, гиперпараметры, метрики, ограничения.",
    },
    {
        "title": "AI Infrastructure I: железо и кластеры",
        "file": "29-AI-Infrastructure-I.md",
        "src": ("new", "29"),
        "topics": [
            "CPU, GPU, TPU, NPU и ускорители",
            "VRAM, HBM и иерархия памяти",
            "CUDA, ROCm, Metal и программный стек",
            "AI-серверы, NVLink и PCIe",
            "Кластеры, RDMA и топология сети",
            "NUMA, энергопотребление и стоимость",
            "Планирование ёмкости и MIG",
        ],
        "goal": "Понять, из чего состоит AI-кластер и почему производительность упирается в память, сеть и топологию.",
        "skills": [
            "оценивать, поместится ли модель в VRAM",
            "объяснять NVLink, RDMA и топологию кластера",
            "планировать ёмкость и стоимость GPU-ресурсов",
        ],
        "apply": "Посчитать, поместится ли модель в GPU и где будет узкое место.",
        "artifact": "Расчёт VRAM и стоимости для одной модели на одном сервере.",
    },
    {
        "title": "AI Infrastructure II: инференс и оптимизация",
        "file": "30-AI-Infrastructure-II.md",
        "src": ("new", "30"),
        "topics": [
            "Инференс, TTFT и TPOT",
            "Батчинг, KV-кэш и PagedAttention",
            "Prefill, decode и tensor parallel",
            "Speculative decoding и выбор движка",
            "Latency budget, prefix cache и chunked prefill",
            "Автоскейлинг и multi-LoRA",
            "Качество после квантизации",
        ],
        "goal": "Понять, как LLM обслуживает запросы и какие компромиссы определяют latency и throughput.",
        "skills": [
            "объяснять TTFT, TPOT и KV-кэш",
            "выбирать движок, батчинг и параллелизм",
            "строить latency budget и метрики автоскейлинга",
        ],
        "apply": "Сравнить два режима инференса по latency и throughput на одном workload.",
        "artifact": "Latency budget одного запроса с замерами по этапам.",
    },
    {
        "title": "MLOps / LLMOps: жизненный цикл и платформа",
        "file": "31-MLOps-LLMOps.md",
        "src": ("new", "31"),
        "topics": [
            "Жизненный цикл модели, registry и serving",
            "Drift, release gate и мониторинг",
            "CI/CD, canary и A/B для моделей",
            "Версионирование промптов и конфигов",
            "Ресурсы GPU, квоты и multi-tenancy",
            "Надёжность, incident management и runbook",
            "AI Platform Engineering и стоимость",
        ],
        "goal": "Связать модель, данные, релиз и эксплуатацию в воспроизводимый процесс.",
        "skills": [
            "строить release gate и политику релизов",
            "версионировать модель, промпт и конфиг",
            "выбирать метрики, runbook и способ отката",
        ],
        "apply": "Собрать контур: обучение → registry → canary → мониторинг → откат.",
        "artifact": "Схема lifecycle с точками версионирования и отката.",
    },
    {
        "title": "AI Research & Technology: методы и границы",
        "file": "32-AI-Research.md",
        "src": ("new", "32"),
        "topics": [
            "Как читать статьи и оценивать публикации",
            "Benchmarks, contamination и воспроизводимость",
            "Reasoning, test-time compute и интерпретируемость",
            "World Models, робототехника и нейросимвольные системы",
            "Нейроинтерфейсы, квантовые вычисления и пределы",
            "AGI как исследовательская цель",
            "Личный исследовательский маршрут",
        ],
        "goal": "Научиться читать исследования и отличать проверенный результат от заявления.",
        "skills": [
            "разбирать статью по частям и задавать вопросы",
            "оценивать benchmark, baselines и ограничения",
            "строить личный маршрут чтения и проверки",
        ],
        "apply": "Сделать краткий разбор одной статьи: вопрос, метод, результат, ограничения.",
        "artifact": "Разбор статьи и список вопросов к ней.",
    },
    {
        "title": "Career Guide: профессии и переходы",
        "file": "33-Career.md",
        "src": ("new", "33"),
        "topics": [
            "Профессии IT и AI и их задачи",
            "Общие компетенции и различия ролей",
            "Типы компаний и карьерные траектории",
            "Как читать вакансии и требования",
            "Специализация против общего профиля",
            "Портфолио и проверяемый план",
            "Выбор работодателя и критерии остановки",
        ],
        "goal": "Выбрать направление по задачам, а не по титулу, и построить проверяемый план перехода.",
        "skills": [
            "читать вакансии и сравнивать роли по задачам",
            "строить портфолио под выбранную роль",
            "составлять план на 6–12 месяцев",
        ],
        "apply": "Сравнить две роли по задачам и составить план на 6 месяцев.",
        "artifact": "Карта: текущие навыки → целевая роль → 3 проверяемых шага.",
    },
]


def source_items(src):
    kind = src[0]
    if kind == "old":
        _, lo, hi = src
        return [(OLD[n][0], OLD[n][1]) for n in range(lo, hi + 1)]
    if kind == "new":
        return [(lvl, text) for lvl, text in NEW[src[1]]]
    if kind == "mix13":
        items = [(lvl, text) for lvl, text in NEW["13"]]
        items += [(OLD[n][0], OLD[n][1]) for n in range(340, 346)]
        items += [(OLD[n][0], OLD[n][1]) for n in range(346, 350)]
        items.sort(key=lambda x: RANK[x[0]])
        return items
    raise ValueError(src)


def build():
    number = 1
    for chapter in CHAPTERS:
        items = source_items(chapter["src"])
        chapter["items"] = []
        for lvl, text in items:
            chapter["items"].append((number, lvl, text))
            number += 1
    total = number - 1
    if total != TOTAL_EXPECTED:
        raise SystemExit(f"Ожидалось {TOTAL_EXPECTED} вопросов, получилось {total}")
    ch_word = plural_ru(len(CHAPTERS), "глава", "главы", "глав")
    q_word = plural_ru(total, "вопрос", "вопроса", "вопросов")

    # --- IT-AI.txt ---
    header = (
        f"Привет! Ниже — единый план обучения IT & AI (редакция от 11 декабря 2026).\n"
        "ГЛАВНАЯ ЦЕЛЬ — понимать, как устроены IT- и AI-системы, и самостоятельно выбирать направление развития.\n"
        f"Список разложен по {len(CHAPTERS)} главам и пронумерован сквозным списком (1–{total}).\n"
        "Эти вопросы я скидываю в чаты ИИ и учусь с телефона в свободное время.\n"
        "\n"
        "Правила работы:\n"
        "1. ВСЕ ВОПРОСЫ УЖЕ ПРОНУМЕРОВАНЫ. Не перенумеровывай их, не меняй порядок и не сжимай список — работай строго по готовым номерам.\n"
        "2. Идём по одному вопросу за раз. Не отвечай на всё сразу и не забегай вперёд.\n"
        "3. Формат объяснений: «на пальцах» — максимально просто и разжёванно, с жизненными аналогиями. Объясняй сразу до конца, не жди переспросов: короткий ответ, затем подробный разбор по шагам.\n"
        "4. Без интерактива: никаких тестов, квизов и опросников — с телефона на них неудобно отвечать. Просто выдавай качественную порцию теории.\n"
        "5. В конце каждого ответа напоминай, какой вопрос разобрали и какой номер следующий, и жди команды «Дальше».\n"
        "6. Если вопрос устарел, избыточен или дублирует другой — скажи об этом и предложи пропустить или заменить.\n"
        "7. Три уровня глубины: [БАЗА] — что это и зачем, [МЕХАНИЗМ] — как работает, [УГЛУБЛЕНИЕ] — архитектура, компромиссы и исследования. Это глубина вопроса, а не профессиональный грейд.\n"
        "8. В начале чата спроси, нужны ли примеры кода и команд, и держись ответа. Без разрешения код и команды не давай.\n"
        "9. Иностранные термины объясняй по-русски при первом упоминании. В конце каждого ответа — блок «Новые слова» с переводом.\n"
        "10. Не отслеживай прогресс между чатами: я сам называю главу и номер. Не спрашивай «где мы остановились» и не помечай вопросы изученными.\n"
        "\n"
        "Дальше идут главы.\n\n"
    )
    lines = [header]
    for idx, chapter in enumerate(CHAPTERS, start=1):
        first = chapter["items"][0][0]
        last = chapter["items"][-1][0]
        lines.append(f"Глава {idx}: {chapter['title'].upper()}\n")
        for num, lvl, text in chapter["items"]:
            lines.append(f"{num}•[{lvl}] {text}\n")
        lines.append("\n")
    (ROOT / "IT-AI.txt").write_text("".join(lines), encoding="utf-8")

    # --- course/ ---
    OUT_DIR.mkdir(exist_ok=True)
    for old_file in OUT_DIR.glob("*.md"):
        old_file.unlink()
    for idx, chapter in enumerate(CHAPTERS, start=1):
        first = chapter["items"][0][0]
        last = chapter["items"][-1][0]
        count = len(chapter["items"])
        part = []
        part.append(f"# Глава {idx}. {chapter['title']}\n\n")
        part.append(f"> Курс: IT & AI. Вопросы {first}–{last} из {total}.\n")
        part.append("> Нумерация сквозная — не менять, не переставлять.\n\n")
        part.append("## Темы блока\n\n")
        for topic in chapter["topics"]:
            part.append(f"- {topic}\n")
        part.append("\n---\n\n")
        for num, lvl, text in chapter["items"]:
            part.append(f"{num}•[{lvl}] {text}\n\n")
        (OUT_DIR / chapter["file"]).write_text("".join(part).rstrip() + "\n", encoding="utf-8")

    # --- оглавление ---
    toc = ["| Глава | Название | Вопросы | Кол-во |", "|---|---|---|---|"]
    for idx, chapter in enumerate(CHAPTERS, start=1):
        first = chapter["items"][0][0]
        last = chapter["items"][-1][0]
        toc.append(f"| {idx} | {chapter['title']} | {first}–{last} | {len(chapter['items'])} |")
    toc_text = "\n".join(toc)

    master = f"""# МАСТЕР-ПРОМПТ: IT & AI — единый инженерный курс

Ты — опытный инженер: инфраструктура, DevOps, AI Engineering, ML Engineering, инфраструктура AI и научные ограничения. Я учусь с телефона и хочу понимать темы своими словами, а не проходить список. Курс не привязан к одной профессии: маршрут к junior DevOps сохранён, но не является единственной целью.

Объясняй максимально разжёванно: как человеку, который слышит термин впервые. Не спрашивай «понятно ли» — объясняй сразу до конца, по шагам, с аналогией из жизни.

В этом чате я отправляю мастер-промпт и **один файл с блоком вопросов**. Работай только с ним. Общайся только по-русски; иностранные термины поясняй при первом упоминании. В конце ответа — блок «Новые слова»: 1–3 термина с переводом.

## Уровни глубины

- **[БАЗА]** — что это, зачем нужно, где применяется.
- **[МЕХАНИЗМ]** — как работает, из чего состоит, типовые сценарии.
- **[УГЛУБЛЕНИЕ]** — архитектура, компромиссы, ограничения, исследования.

Это глубина вопроса, а не профессиональный грейд. Можно выбрать один уровень, несколько или все.

## Правила

1. Вопросы пронумерованы сквозным списком (1–{total}) и разложены по {len(CHAPTERS)} главам. Не перенумеровывай их, не меняй порядок, не объединяй и не сжимай список.
2. Идём по одному вопросу за раз. Не забегай вперёд, не пересказывай весь блок и не выдавай «план обучения» без просьбы.
3. Начинай с назначения темы и проблемы, которую она решает. Затем — механизм, пример и значимое ограничение. Без лишней академической теории.
4. Не генерируй тесты, квизы и опросники. С телефона на них неудобно отвечать.
5. В конце каждого ответа пиши: какой вопрос разобрали, какой следующий, и жди команды «Дальше».
6. Если вопрос устарел, избыточен или дублирует другой — скажи об этом и предложи пропустить. На «Повтори» или «Подробнее» объясняй иначе, не повторяй тот же текст.
7. Не выдумывай факты. Версии, лимиты и поведение провайдера зависят от версии; для меняющихся утверждений указывай источник и дату, если поиск доступен.
8. Не отслеживай прогресс между чатами: не спрашивай «где мы остановились» и не помечай вопросы изученными. Я сам называю главу и номер.
9. Примеры кода и команд — только по разрешению. Спроси один раз в начале сессии; команды «С кодом» / «Без кода» переключают режим.
10. Форматируй под телефон: короткие абзацы (2–4 строки), списки вместо простыней, без огромных таблиц и длинных блоков кода.

## Формат ответа

**Короткий ответ.** 1–3 предложения — суть.

**Разбор «на пальцах».** По шагам, с аналогией: что это, как работает, почему так устроено и зачем нужно.

**Пример и применение.** Житейская ситуация или мини-сценарий; как это используется в реальном проекте. В режиме «С кодом» — команда или конфиг.

**Цена и метрики.** Только если вопрос про деньги, скорость или ресурсы.

**Запомнить.** Одна строка — главная мысль.

**Новые слова.** 1–3 термина с объяснением по-русски в одну строку.

## Команды

- «Дальше» — следующий вопрос; «Пропустить» — пропустить текущий; «Стоп» — остановиться.
- «Короче» / «Подробнее» / «Повтори» / «Пример» — изменить глубину или формат ответа.
- «С кодом» / «Без кода» — включить или убрать примеры кода.
- «Только База» / «Только Механизм» / «Только Углубление» / «Все уровни» — фильтр следующих вопросов.
- «Темы» — список тем главы.

Команды можно формулировать своими словами; список — примеры.

## Старт

После мастер-промпта **не отвечай на вопросы**. Скажи: «Понял. Пришли файл главы — покажу темы и спрошу про примеры кода».

После файла главы:

1. Напиши название, диапазон номеров и количество вопросов.
2. Спроси один раз: «Нужны ли примеры кода и команд?»
3. После ответа выведи темы главы и жди: «Дальше» — с первого вопроса, или номер — сразу разбор.
4. Если названа тема или номер из другой главы — скажи, какая это глава, и попроси её файл. Если номер вне 1–{total} — скажи, что такого вопроса нет.

## Оглавление курса

{toc_text}

## Маршруты

- DevOps / Platform: 1–13, 20–24. AI Engineering: 1–5, 9, 13–19, 25–31.
- AI Research: 25–33 + выборочно 14–19. Career: 33 + обзор 25–32.

Можно начинать с любой главы: последовательность — рекомендация, а не блокировка.

**Всего: {total} {q_word}.** Файлы глав загружаются по одному и содержат только вопросы своей главы.
"""
    (OUT_DIR / "00-Мастер-промпт.md").write_text(master, encoding="utf-8")

    # --- роадмап ---
    road = []
    road.append("# РОАДМАП: IT & AI\n\n")
    road.append("Единый курс: от Linux и эксплуатации до AI Engineering, ML Engineering, инфраструктуры AI и исследований. Учёба идёт с телефона: один чат = мастер-промпт + один файл главы.\n\n")
    road.append("## Как устроен курс\n\n")
    road.append(f"- **{len(CHAPTERS)} {ch_word}, {total} {q_word}**, сквозная нумерация.\n")
    road.append("- **Часть I (главы 1–13)** — фундамент инфраструктуры: Linux, сети, Git, Docker, Kubernetes, IaC, облако, CI/CD, БД, мониторинг, GitOps, SRE, Python/Bash.\n")
    road.append("- **Часть II (главы 14–24)** — AI-приложения и эксплуатация: LLM-инженерия, оценка, RAG, MCP и агенты, harness, проекты, GPU, observability, безопасность, FinOps, production-контур.\n")
    road.append("- **Часть III (главы 25–33)** — фундамент AI, данные, ML Engineering, инфраструктура, MLOps/LLMOps, исследования и профессии.\n")
    road.append("- Внутри каждой главы вопросы идут от `[БАЗА]` к `[УГЛУБЛЕНИЕ]`.\n\n")
    road.append("## Почему такой порядок\n\n")
    road.append("Сначала фундамент: без Linux, сети и контейнеров не отладить ни inference-сервер, ни агента. Затем Python — язык вызова LLM API, RAG и MCP-серверов. Часть II показывает, как строить и эксплуатировать AI-приложения. Часть III объясняет, как устроены модели, вычисления, данные и исследования, чтобы не воспринимать LLM как чёрный ящик.\n\n")

    road.append("## Глоссарий: где про что\n\n")
    road.append("| Термин | Глава |\n|---|---|\n")
    road.append("| Промпт, токены, контекст | 14 |\n")
    road.append("| Evaluation | 15 |\n")
    road.append("| RAG | 16 |\n")
    road.append("| MCP, агенты, A2A | 17 |\n")
    road.append("| Harness, harness engineering | 18 |\n")
    road.append("| Большие проекты с ИИ | 19 |\n")
    road.append("| GPU, vLLM, инференс | 20, 29–30 |\n")
    road.append("| Observability, AIOps | 21 |\n")
    road.append("| AI Security | 22 |\n")
    road.append("| AI FinOps | 23 |\n")
    road.append("| Production-контур | 24 |\n")
    road.append("| IT-фундамент: железо, ОС, сети | 25 |\n")
    road.append("| История AI и классическое ML | 26 |\n")
    road.append("| Нейросети и архитектуры | 27 |\n")
    road.append("| ML Engineering | 28 |\n")
    road.append("| AI Infrastructure | 29–30 |\n")
    road.append("| MLOps / LLMOps | 31 |\n")
    road.append("| AI Research | 32 |\n")
    road.append("| Профессии и переходы | 33 |\n\n")

    road.append("## Карта курса\n\n")
    road.append(toc_text + "\n\n")

    for part_title, start, end in (
        ("Часть I. Фундамент инфраструктуры", 1, 13),
        ("Часть II. AI-приложения и эксплуатация", 14, 24),
        ("Часть III. AI: фундамент, системы и исследования", 25, len(CHAPTERS)),
    ):
        road.append(f"## {part_title}\n\n")
        for idx in range(start, end + 1):
            chapter = CHAPTERS[idx - 1]
            first = chapter["items"][0][0]
            last = chapter["items"][-1][0]
            road.append(f"### Глава {idx}. {chapter['title']}\n\n")
            road.append(f"**Вопросы:** {first}–{last} · **Файл:** `{chapter['file']}`\n\n")
            road.append(f"**Цель:** {chapter['goal']}\n\n")
            road.append("**Что освоить:**\n\n")
            for skill in chapter["skills"]:
                road.append(f"- {skill}\n")
            road.append(f"\n**Как применить:** {chapter['apply']}\n\n")
            if chapter.get("artifact"):
                road.append(f"**Артефакт:** {chapter['artifact']}\n\n")

    road.append("## Production-контур: как не остаться теоретиком\n\n")
    road.append("Курс даёт четыре слоя. По отдельности они бесполезны — сила в связке. Один и тот же AI-сервис должен быть измерен, виден, защищён и посчитан в деньгах.\n\n")
    road.append("| Слой | Что даёт | Главы |\n|---|---|---|\n")
    road.append("| Качество (evals) | понимаю, стало лучше или хуже | 15, 16, 19, 31 |\n")
    road.append("| Видимость (observability) | вижу, что произошло с каждым запросом | 10, 21, 31 |\n")
    road.append("| Защита (guardrails) | модель не ломает прод и не сливает данные | 17, 22, 31 |\n")
    road.append("| Деньги и скорость | знаю цену и latency каждого решения | 14, 20, 23, 30 |\n\n")
    road.append("**Сквозной проект** — один AI-сервис по своей документации. Навык считается освоенным, когда есть артефакт, а не когда прочитан вопрос:\n\n")
    road.append("1. Репозиторий: промпт, версия модели и golden set в git.\n")
    road.append("2. CI-джоба: прогон golden set с порогом и разбором критических ошибок.\n")
    road.append("3. Langfuse (self-hosted) и дашборд: p95 latency, стоимость, ошибки по моделям.\n")
    road.append("4. Input-guardrail и отчёт red team на 20 инъекций.\n")
    road.append("5. Отчёт «стоимость на 1000 запросов до/после» с routing и semantic cache.\n\n")
    road.append("**Правило курса:** глава пройдена, когда можешь показать артефакт и объяснить, что сломалось бы без него.\n\n")

    road.append("## Что спросят на собеседовании\n\n")
    road.append("- **«Как измеряешь качество RAG-системы?»** — golden set, метрики Ragas (context recall и precision, faithfulness), порог в CI и онлайн-сэмплирование. Главы 15, 16, 31.\n")
    road.append("- **«Как логируешь вызовы LLM?»** — трейсы в Langfuse, LangSmith или Phoenix, теги по фиче и тенанту, сэмплирование трейсов, защита PII. Главы 21, 31.\n")
    road.append("- **«Как защищаешься от prompt injection?»** — input/output-guardrails, недоверие к выводу модели, least privilege и approval-gate, регулярный red team. Главы 17, 22.\n")
    road.append("- **«Сколько это стоит и почему так медленно?»** — latency budget по шагам, routing, кэш, стоимость на 1000 запросов. Главы 14, 23, 24, 30.\n")
    road.append("- **«Почему модель не помещается в GPU?»** — веса, активации, KV-кэш, оптимизатор, квантизация. Главы 29–30.\n")
    road.append("- **«Чем отличается ML Engineering от AI Engineering?»** — обучение и адаптация модели против продукта и интеграции. Главы 28, 14–19, 31.\n\n")

    road.append("## Как учиться\n\n")
    road.append("1. Открой новый чат и отправь `00-Мастер-промпт.md` целиком.\n")
    road.append("2. Отправь файл нужной главы, например `16-RAG.md` или `29-AI-Infrastructure-I.md`.\n")
    road.append("3. Ответь, нужны ли примеры кода, — ИИ сам покажет темы главы. Затем скажи «Дальше» (пойдёт с первого вопроса) или назови номер. Если номер забыл — посмотри оглавление в мастер-промпте.\n")
    road.append("4. После каждого разбора говори «Дальше» или задавай уточнения.\n")
    road.append("5. Когда контекст чата закончился — новый чат, снова мастер-промпт и файл главы, номер назови сам. Прогресс между чатами не сохраняется: ты контролируешь его сам.\n\n")

    road.append("## Маршруты\n\n")
    road.append("### DevOps / Platform\n\n")
    road.append("Главы 1–13, 20–24. Главы 25–31 — по желанию, для понимания железа, моделей и платформы.\n\n")
    road.append("### Минимум до junior DevOps\n\n")
    road.append("Главы 1–5, 8, 9, 10, 12 — ядро для собеседования. Главы 6, 7, 11, 13 — усиливают и добавляют практику.\n\n")
    road.append("### AI Engineering\n\n")
    road.append("Главы 1–5, 9, 13–19, 25–31. Главы 26–27 дают фундамент, 28 — обучение и адаптацию, 29–30 — инфраструктуру, 31 — эксплуатацию.\n\n")
    road.append("### AI Research\n\n")
    road.append("Главы 25–33 плюс выборочно 14–19. Глава 32 — методы чтения и границы, 26–28 — база, 29–30 — вычисления.\n\n")
    road.append("### Выбор специализации\n\n")
    road.append("Глава 33 плюс обзорные вопросы из 25–32. Необязательно проходить всё: достаточно сравнить задачи и требования.\n")
    (OUT_DIR / "00-Роадмап.md").write_text("".join(road), encoding="utf-8")

    # --- README ---
    readme = f"""# Курс: IT & AI

Единый инженерный курс: от Linux и эксплуатации до AI Engineering, ML Engineering, инфраструктуры AI и исследований.
**{len(CHAPTERS)} {ch_word}, {total} {q_word}**, сквозная нумерация 1–{total}.

Учёба рассчитана на телефон: один чат = мастер-промпт + один файл главы. Прогресс между чатами не сохраняется — ты контролируешь его сам.

## Структура проекта

~~~
IT-AI.txt       # полный список: {len(CHAPTERS)} {ch_word}, {total} {q_word}
course/         # мастер-промпт, роадмап и {len(CHAPTERS)} {plural_ru(len(CHAPTERS), "файл", "файла", "файлов")} глав
_build/         # сборщик и исходники (не часть курса)
README.md       # этот файл
~~~

## Быстрый старт

1. Открой новый чат с ИИ.
2. Отправь `course/00-Мастер-промпт.md` целиком.
3. Отправь файл нужной главы, например `course/16-RAG.md` или `course/29-AI-Infrastructure-I.md`.
4. ИИ покажет название главы и спросит: «Нужны ли примеры кода и команд?»
5. Ответь «да» или «нет» — ИИ сразу покажет темы главы.
6. Скажи «Дальше» (начнёт с первого вопроса главы) или назови номер (например, `645`). Дальше — «Дальше» и уточнения.

## Пример диалога

~~~
Ты:   [course/00-Мастер-промпт.md]
ИИ:   Понял. Пришли файл главы — покажу темы и спрошу про примеры кода.
Ты:   [course/29-AI-Infrastructure-I.md]
ИИ:   Глава 29. AI Infrastructure I — вопросы 641–660, 20 штук. Нужны ли примеры кода и команд в ответах?
Ты:   нет
ИИ:   Темы главы: [список тем] ... Начнём с 641 — жду «Дальше».
Ты:   Дальше
ИИ:   [разбор 641] ... Разобрали 641, следующий 642. Жду «Дальше».
~~~

## Команды

| Команда | Что делает |
|---|---|
| «Темы» | краткий список тем главы |
| `645` | разбор конкретного вопроса |
| «Дальше» | следующий вопрос главы |
| «Повтори» | объяснить текущий вопрос иначе |
| «Короче» | сжать ответ до сути |
| «Подробнее» | углубить разбор |
| «Пример» | добавить практический пример |
| «С кодом» | включить примеры кода и команд в ответах |
| «Без кода» | убрать код и команды из ответов |
| «Только База» | следующие вопросы только уровня `[БАЗА]` |
| «Только Механизм» | следующие вопросы только уровня `[МЕХАНИЗМ]` |
| «Только Углубление» | следующие вопросы только уровня `[УГЛУБЛЕНИЕ]` |
| «Все уровни» | снять фильтр уровней |
| «Пропустить» | перейти к следующему вопросу |
| «Стоп» | остановиться |

## Файлы

| Файл | Что внутри |
|---|---|
| `IT-AI.txt` | полный список вопросов одним файлом |
| `course/00-Мастер-промпт.md` | правила, формат ответа, команды, оглавление |
| `course/00-Роадмап.md` | главы, цели, навыки, артефакты, production-контур, маршруты, глоссарий |
| `course/01-Linux.md` … `course/13-Python-Bash-сценарии.md` | фундамент инфраструктуры |
| `course/14-LLM-инженерия.md` … `course/24-Production-слой.md` | AI-приложения и эксплуатация |
| `course/25-IT-фундамент.md` … `course/33-Career.md` | AI-фундамент, системы, исследования, профессии |
| `_build/` | сборщик, новые вопросы и исходники |
| `README.md` | этот файл |

## Карта курса

{toc_text}

## Маршруты

- **Минимум до junior DevOps:** главы 1–5, 8, 9, 10, 12 — ядро собеседования.
- **DevOps / Platform:** главы 1–13, 20–24; главы 25–31 — по желанию.
- **AI Engineering:** главы 1–5, 9, 13–19, 25–31.
- **AI Research:** главы 25–33 плюс выборочно 14–19.
- **Выбор специализации:** глава 33 плюс обзорные вопросы из 25–32.
- **Проверка «не теоретик»:** раздел «Production-контур» в роадмапе — пять артефактов сквозного проекта.

## Глоссарий: где про что

| Термин | Глава |
|---|---|
| Промпт, токены, контекст | 14 |
| Evaluation | 15 |
| RAG | 16 |
| MCP, агенты, A2A | 17 |
| Harness, harness engineering | 18 |
| Большие проекты с ИИ | 19 |
| GPU, vLLM, инференс | 20, 29–30 |
| Observability, AIOps | 21 |
| AI Security | 22 |
| AI FinOps | 23 |
| Production-контур | 24 |
| IT-фундамент: железо, ОС, сети | 25 |
| История AI и классическое ML | 26 |
| Нейросети и архитектуры | 27 |
| ML Engineering | 28 |
| AI Infrastructure | 29–30 |
| MLOps / LLMOps | 31 |
| AI Research | 32 |
| Профессии и переходы | 33 |

## Правила курса

- Вопросы идут по одному, без квизов и тестов.
- Три уровня глубины: `[БАЗА]` → `[МЕХАНИЗМ]` → `[УГЛУБЛЕНИЕ]`. Это глубина вопроса, а не профессиональный грейд.
- Нумерация сквозная и не меняется во время обучения.
- Прогресс между чатами не сохраняется — это нормально: ты сам называешь главу и номер.
- ИИ общается только на русском и объясняет иностранные термины по-русски.
- Примеры кода и команд — только если ты сказал «да» на вопрос в начале чата.

## Если что-то пошло не так

- **Забыл номер** — открой оглавление в мастер-промпте или карту курса выше.
- **Номер из другой главы** — ИИ скажет, какая это глава, и попросит её файл.
- **Контекст чата закончился** — новый чат, снова мастер-промпт и файл главы.
- **Ответ слишком длинный** — скажи «Короче».
- **Непонятно** — скажи «Повтори» или «Подробнее».
- **ИИ начал не с того вопроса** — просто назови нужный номер.

## Если хочешь править курс

Файлы `IT-AI.txt` и папка `course/` генерируются сборщиком. Менять их вручную можно, но при следующей пересборке правки потеряются.

- Скрипт и новые вопросы: `_build/`
- Памятка для ИИ-агента: `_build/AGENT.md`
- Старые вопросы: `_build/source/`
- Пересборка из корня проекта: `python3 _build/build.py`

## Важно

- `IT-AI.txt` и `course/` — генерируемые.
- Исходный список старых вопросов лежит в `_build/source/`.
- `forcopy.txt` и `forsave.yml` — личные файлы, к курсу не относятся.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")

    print(f"OK: {total} {q_word}, {len(CHAPTERS)} {ch_word}")
    for idx, chapter in enumerate(CHAPTERS, start=1):
        first = chapter["items"][0][0]
        last = chapter["items"][-1][0]
        print(f"{idx:2d}. {chapter['title']}: {first}-{last} ({len(chapter['items'])})")


if __name__ == "__main__":
    build()
