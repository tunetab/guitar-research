# Guitar Lab — временный стенд

Отдельный Compose-проект `guitar-lab`. Frontend обслуживает Nginx на HTTP 8085. Backend доступен только в сети проекта. Внешний Nginx Share, его контейнеры, сети и volumes не используются.

## Размещение

На Share используется каталог `/home/sharedeploy/guitar-lab` с подкаталогами `app` и `workspace`. В `app` лежит код и Compose-файл, в `workspace` — приватные данные. Для запуска из `app` задайте `GUITAR_LAB_WORKSPACE=/home/sharedeploy/guitar-lab/workspace`. В контейнер backend каталог монтируется только для чтения.

В workspace нужны `track.json`, `sources/original.mp3`, `sources/drum-backing.mp3`, `sources/guitar.gp3`, `analysis/fragment-catalog.json`, `analysis/drum-backing.json`, `analysis/musical-context.json` и подготовленные материалы `lessons/`. Исходники не копируются в образы. Nginx разрешает учебный каталог, предоставленный MP3 и healthcheck. Полная исследовательская API, загрузки и LLM недоступны. GP3 доступен только backend. Аудио поддерживает Range.

## Команды на сервере

```sh
cd /home/sharedeploy/guitar-lab/app
export GUITAR_LAB_WORKSPACE=/home/sharedeploy/guitar-lab/workspace
docker compose -p guitar-lab -f compose.guitar-lab.yaml config
docker compose -p guitar-lab -f compose.guitar-lab.yaml up -d --build
docker compose -p guitar-lab -f compose.guitar-lab.yaml ps
curl -fsS http://127.0.0.1:8085/healthz
```

Обновление после доставки нового кода выполняется той же командой `up -d --build`. Остановка и удаление относятся только к этому проекту.

```sh
docker compose -p guitar-lab -f compose.guitar-lab.yaml stop
docker compose -p guitar-lab -f compose.guitar-lab.yaml down
```

`down` удаляет контейнеры и сеть проекта, сохраняя workspace и образы. Для удаления образов при необходимости используйте `docker compose -p guitar-lab -f compose.guitar-lab.yaml down --rmi local`. Удаление workspace выполняется отдельно после проверки пути и сохранения нужных данных.

## Проверка потока

```sh
curl -I http://92.63.107.41:8085/api/learning/track-audio
curl -sS -D - -o /dev/null -H 'Range: bytes=0-1023' http://92.63.107.41:8085/api/learning/track-audio
```

Ожидается HTTP 206 и Content-Range во втором ответе. Правила firewall и DNS стенд не изменяет. Доступ по HTTP открыт всем, кто может подключиться к порту. Публикация подложки должна соответствовать правам на её использование.

## Доставка обновления с рабочей машины

Пакет кода не содержит исходной музыки. Второй архив содержит приватный workspace и передаётся только при необходимости обновить данные.

```sh
./deploy/guitar-lab/package.sh /tmp/guitar-lab-package
scp -i ~/.ssh/share_dev_deploy /tmp/guitar-lab-package/guitar-lab-release.tar.gz sharedeploy@92.63.107.41:/home/sharedeploy/guitar-lab/
ssh -i ~/.ssh/share_dev_deploy sharedeploy@92.63.107.41
```

В SSH-сеансе распакуйте код и выполните команды обновления из раздела выше.

```sh
cd /home/sharedeploy/guitar-lab
tar -xzf guitar-lab-release.tar.gz
cd app
export GUITAR_LAB_WORKSPACE=/home/sharedeploy/guitar-lab/workspace
COMPOSE_PARALLEL_LIMIT=1 docker compose -p guitar-lab -f compose.guitar-lab.yaml up -d --build --wait
```

При изменении данных сначала сохраните предыдущий workspace, затем отдельно доставьте и распакуйте архив данных. Пересборка образов для изменения файлов подложки не нужна. Удаление workspace не входит в команды `stop` и `down`.
