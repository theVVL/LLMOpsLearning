# Глава 16. Kubernetes: архитектура и объекты

> Курс IT & AI, редакция 2.0. Вопросы 195–212 из 798.
> Нумерация сквозная. Порядок задан зависимостями; уровни — глубина, а не грейд.
> Опирается на: глава 15 «Docker: сборка, запуск и эксплуатация» (№177–194); глава 7 «Сети: маршрутизация, балансировка и диагностика» (№80–98).
> Продолжение: глава 17 «Kubernetes: хранение, сеть и эксплуатация» (№213–231); глава 21 «CI/CD: GitLab и GitHub Actions» (№267–292); глава 25 «Мониторинг и observability» (№348–368); глава 26 «GitOps: декларативный CD» (№369–378); глава 45 «Локальный хостинг и GPU» (№673–696).
> Проверено: 11.12.2026.

## Ключевые понятия

- Kubernetes
- Pod
- Deployment
- etcd
- Service

## Темы блока

- Control Plane и worker
- Pod и pause
- etcd
- scheduler
- Deployment/ReplicaSet
- Service/Ingress
- probes, requests/limits
- Secret/PV

**Источники и дата проверки:** 11.12.2026.
- Kubernetes docs: https://kubernetes.io/docs/
- etcd docs: https://etcd.io/docs/

---

195•[БАЗА] Зачем нужен Kubernetes, если есть Docker Compose? Какие проблемы крупной инфраструктуры (самолечение, автоклининг, масштабирование на сотни серверов) он решает?

196•[БАЗА] Что такое Kubernetes простыми словами? Подробная архитектура Control Plane (api-server, etcd, scheduler, controller-manager) и устройство Worker Nodes (kubelet, kube-proxy). Как они взаимодействуют при создании нового пода?

197•[БАЗА] Что такое Pod (под)? Зачем внутри пода нужны общий сетевой namespace и localhost между контейнерами, как они делят диски (volumes) и почему под — минимальная единица размещения, а не контейнер?

198•[БАЗА] Что такое база данных etcd в Kubernetes? Почему она является основным источником правды, как работает механизм Watch и почему с ней напрямую общается только API-Server?

199•[БАЗА] Вы ввели команду kubectl get pods и увидели статус Pending, ImagePullBackOff или ErrImagePull. Что означает каждый статус, каковы их системные причины (шедулер не нашёл ноду, неверный тег образа, приватный registry без Secret) и какими командами искать причину?

200•[БАЗА] pause-контейнер и Network Namespace пода. Почему под получает один IP на всех, и как pause держит сеть, даже если приложение упало?

201•[МЕХАНИЗМ] kube-scheduler: Filtering → Scoring. Почему под «застревает» в Pending (например, 0/5 nodes are available: 3 Insufficient cpu), и как Scoring выбирает «наименее загруженную» ноду?

202•[МЕХАНИЗМ] kube-proxy и режимы iptables/IPVS: почему kube-proxy не «гоняет трафик через себя», а настраивает правила ядра? Чем режимы отличаются на больших кластерах и почему выбор режима зависит от версии Kubernetes и состояния поддержки IPVS/nftables?

203•[МЕХАНИЗМ] Вы ввели команду kubectl get pods и увидели статус CrashLoopBackOff или OOMKilled. Как по kubectl describe pod и kubectl logs отличить «приложение падает сразу» (код, конфиг, exit code 1) от «съел память» (exit code 137, limits.memory), и что смотреть в блоке Events?

204•[МЕХАНИЗМ] ConfigMap vs Secret: почему Base64 — это не шифрование. Почему echo YWRtaW4= | base64 -d = admin, и почему в проде нужен HashiCorp Vault/External Secrets Operator?

205•[МЕХАНИЗМ] PV / PVC / Volume: «цистерна → талон → шланг». Почему PVC — это «запрос», PV — «реальный диск», и что произойдёт с данными при удалении StatefulSet-пода, если PVC остался?

206•[МЕХАНИЗМ] В чем разница между ReplicaSet и Deployment? Как именно Deployment управляет обновлением приложения через «ревизии» (ReplicaSet'ы), как посмотреть историю и откатиться (kubectl rollout history/undo)?

207•[МЕХАНИЗМ] Как обновить приложение в Kubernetes без простоя (Zero Downtime)? Подробный разбор стратегий RollingUpdate (плавная замена с параметрами maxSurge / maxUnavailable) и Recreate (полная перезагрузка).

208•[МЕХАНИЗМ] Что такое Зонды Доступности? В чем разница в зонах ответственности между Liveness Probe (жив ли контейнер), Readiness Probe (готов ли принимать трафик) и Startup Probe (загрузился ли контейнер)?

209•[МЕХАНИЗМ] Сетевой доступ внутри кластера: зачем нужна сущность Service? В чем разница между типами ClusterIP (внутрикластерный), NodePort (открытие портов на нодах) и LoadBalancer (интеграция с облачным балансировщиком)?

210•[МЕХАНИЗМ] Что такое Ingress и Ingress-контроллер (на примере Nginx Ingress)? Как они маршрутизируют внешний L7-трафик (домены, пути) к внутренним сервисам кластера?

211•[МЕХАНИЗМ] requests/limits и QoS-классы: чем request отличается от limit, как на основе них под получает Guaranteed/Burstable/BestEffort и почему при OOMKilled виноват limit, а при Pending — request?

212•[МЕХАНИЗМ] RBAC и ServiceAccount: как устроены Role/ClusterRole и RoleBinding/ClusterRoleBinding, зачем поду ServiceAccount-токен и как проверить права через kubectl auth can-i?
