
23.12 — В6 затворен бойно: сайт жив, добавен към начален екран на телефона на собственика (шортъкът вместо пълна инсталация — не е проблем).

23.12 — В7: светлосини секционни заглавия (Денят+Табло); празници от bg календар, много именици на ден -> един ред.

27.12 — В8: мастер TASKS.md в корена на репото (gitignore — репото е PUBLIC);
generator/mirror.py с предпазител (хеш-сверка, конфликт = exit 2 + MIRROR_CONFLICT.txt,
нищо не се трие); mockup.SRC → мастер TASKS.md; refresh.py пуска mirror преди build.
TEST A: ръчен ред в Drive огледалото → КОНФЛИКТ, спрян. TEST B: връщане → синхрон, сигналът изчистен.
Резервни копия: %LOCALAPPDATA%/hermes/backups/cockpit-2026-12-27/ (репо + TASKS.md + PEOPLE.md).

27.12 — В9: generator/jsons.py пише data/{projects,tasks,resources,people}.json
(референция само по Tn.n; T0 «Разни» винаги присъства). Drive-пътища -> web линки
чрез walk + кеш drive_id_cache.json, с транслитерация (КОМИСИИ И ПРАВИЛА ->
KOMISII_PRAVILA). Писма -> gmail търсене from:/after:. UI: Ресурси = 14/22 с
връзка, Хора = mailto/тел + задачи. Поправен замръзнал TODAY (беше 23.12!).
Изчистена CJK грешка «首次» в PEOPLE.md. data/ е в .gitignore (репото е PUBLIC).
