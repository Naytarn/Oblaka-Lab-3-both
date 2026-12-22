# Лаба №3 ЗВЕЗДА. Откат.

Помните какой замечательный пипелине был создан в прошлом задании? Забудьте! Народ требует откатов!

Мне, кстати, как можно было заметить по количеству мелких багов, это бы не помешало) Может у меня не было бы столько красных workflow.

# Новый пайплайн

`rollback-ci.yml`:

```
name: rollback CI

on:
  push:
    branches: [ main ]
    paths:
      - ".github/workflows/rollback-ci.yml"
      - "Prev Lab artifacts/**"
      - "Oblaka-Lab-3-star/**"
  workflow_dispatch:
    inputs:
      tag:
        description: "tag to roll back to"
        required: true

permissions:
  contents: read
  packages: write

jobs:
  build:
    name: build push
    if: github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: image name
        run: |
          echo "TAG=${GITHUB_SHA::7}" >> "$GITHUB_ENV"
          echo "IMAGE=ghcr.io/${GITHUB_REPOSITORY,,}-good" >> "$GITHUB_ENV"

      - name: login
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: build image
        run: docker build -f "Prev Lab artifacts/Dockerfile.good" -t "$IMAGE:$TAG" "./Prev Lab artifacts"

      - name: push
        run: docker push "$IMAGE:$TAG"

  deploy:
    name: deploy
    if: github.event_name == 'push'
    needs: build
    runs-on: [self-hosted, Windows, x64, todo-deploy]
    steps:
      - uses: actions/checkout@v4

      - name: login
        shell: powershell
        run: |
          docker login ghcr.io -u ${{ github.actor }} -p "${{ secrets.GITHUB_TOKEN }}"

      - name: deploy
        shell: powershell
        env:
          POSTGRES_PASSWORD: ${{ secrets.POSTGRES_PASSWORD }}
        run: |
          $sha = "${{ github.sha }}".Substring(0,7)
          $repo = "${{ github.repository }}".ToLower()
          $env:APP_IMAGE = "ghcr.io/$repo-good:$sha"
          docker compose -p todo-lab3-star -f "Oblaka-Lab-3-star/rollback-deploy.yaml" pull
          docker compose -p todo-lab3-star -f "Oblaka-Lab-3-star/rollback-deploy.yaml" up -d
          docker compose -p todo-lab3-star -f "Oblaka-Lab-3-star/rollback-deploy.yaml" ps

      - name: curl
        shell: powershell
        run: |
          Start-Sleep -Seconds 5
          curl.exe -f http://127.0.0.1:6768/api/items
          if ($LASTEXITCODE -ne 0) { exit 1 }

      - name: add last-good tag
        shell: powershell
        run: |
          $repo = "${{ github.repository }}".ToLower()
          $sha = "${{ github.sha }}".Substring(0,7)
          docker pull "ghcr.io/$repo-good:$sha"
          docker tag "ghcr.io/$repo-good:$sha" "ghcr.io/$repo-good:last-good"
          docker push "ghcr.io/$repo-good:last-good"

  rollback:
    name: rollback
    if: github.event_name == 'workflow_dispatch'
    runs-on: [self-hosted, Windows, x64, todo-deploy]
    steps:
      - uses: actions/checkout@v4
      - name: login
        shell: powershell
        run: |
          docker login ghcr.io -u ${{ github.actor }} -p "${{ secrets.GITHUB_TOKEN }}"

      - name: rollback
        shell: powershell
        env:
          POSTGRES_PASSWORD: ${{ secrets.POSTGRES_PASSWORD }}
        run: |
          $sha = "${{ github.event.inputs.tag }}"
          $repo = "${{ github.repository }}".ToLower()
          $env:APP_IMAGE = "ghcr.io/$repo-good:$sha"
          docker compose -p todo-lab3-star -f "Oblaka-Lab-3-star/rollback-deploy.yaml" pull
          docker compose -p todo-lab3-star -f "Oblaka-Lab-3-star/rollback-deploy.yaml" up -d
          docker compose -p todo-lab3-star -f "Oblaka-Lab-3-star/rollback-deploy.yaml" ps

      - name: curl
        shell: powershell
        run: |
          Start-Sleep -Seconds 5
          curl.exe -f http://127.0.0.1:6768/api/items
          if ($LASTEXITCODE -ne 0) { exit 1 }
```

В лучших традициях, тестов здесь нет) Иначе в будущем наш сломанный сервис до прода не доедет и попробовать rollback в деле не получится.

`rollback-ci.yml` по большей части заимствует у `mega-good-ci.yml`, однако имеет важные дополнения для осуществления отката.

Изменения:

- Добавлен новый триггер `workflow_dispatch`, чтобы можно было вручную запустить отдельно rollback, jobs и deploy проверяют, какой триггер сейчас активен.

- Добавлен новый job - rollback

- Добавлен новый шаг в деплое - добавление тега last-good для обозначения последнего рабочего образа

При обычном пуше rollback не триггерится - только build + deploy. Так как шаг добавления тега last-good находится после curl, он присваивается только при успешном деплое. При ручном вызове rollback он просит желаемый тег (можно ввести и реальный тег, и last-good). Имея тег, CI пересобирает конкретный хороший образ и получает галочку.

Пушим это счастье.

![](images/1.png)

![](images/2.png)

Реально с первого раза запустилось, даже не верится. Как видно, rollback был пропущен, как и планировалось, галочки есть, ура. Дальше...

# ХАОС. ломаем прод.

В `app.py` добавляем т.н. пранк:

![](images/3.png)

Да, мне показалось смешным сходство слов битую и битум. Всем битума всем нефтепродуктов

Пушим:

![](images/4.png)

![](images/5.png)

Деплой упал с ошибкой 500, всё верно.

# АНТИХАОС. чиним прод.

Момент истины!

![](images/6.png)

![](images/7.png)

![](images/8.png)
![](images/9.png)

![](images/10.png)

Теперь уже пропускаются build + deploy, всё в строю.

![](images/11.png)

rollback случился, curl показывает рабочий сервис.

# Экспериментики

В проверенном только что rollback откат прошёл за 47 секунд.

В этот раз продемонстрирую некоторое превосходство моей системы версий. Я запушила два сломанных образа подряд:

![](images/12.png)

Как видно, rollback зелёный - он вернул именно рабочую версию, а не предпоследнюю. Ура)

![](images/13.png)

В этом случае откат произошёл за 59 секунд.

Дальше я снова закинула одну сломанную версию и сделала откат. В этот раз вышло 40 секунд:

![](images/14.png)

# Заключение

В этой работе я обновила ранее созданный пайплайн, добавив возможность ручного отката до последнего успешного образа.

Итого, временной разброс присутствует, откат происходит примерно за 40-60 секунд. Разброс небольшой и обусловлен в первую очередь self-hosted раннером.
