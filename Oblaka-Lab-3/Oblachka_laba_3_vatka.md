# Лаба №3. CI/CD

~~Всем привет и сегодня я верну зрение тысяче слепых людей~~

Отмена, бюджета на мистербистовские видео не хватило поэтому вместо этого буду делать плохие и хорошие пайплайны для нашей прекрасной сладкой ватки и смотреть как они запускаются.
# Подготовка
Шаг нулевой – нагло украсть результаты из прошлых лаб. получается вот такое счастье:
```
├── Oblaka-Lab-3/
│   └── README.md
├── Prev Lab artifacts/
│   ├── app.js
│   ├── backend/
│   │   ├── app.py
│   │   └── requirements.txt
│   ├── docker-compose.yml
│   ├── Dockerfile.bad
│   ├── Dockerfile.frontend
│   ├── Dockerfile.good
│   ├── index.html
│   └── style.css
└── README.md
```

Создаём мощнейший тест `test_vatka.py`
```
import pytest
from app import app

@pytest.fixture
def client():
	app.config['TESTING'] =  True
	with app.test_client() as client:
	yield client

def test_response_code_200(client):
	response = client.get('/api/items')
	assert response.status_code ==  200
```
Его суть проста -- он работает прямо как я, то есть работает до первой же ошибки и тогда он падает и плачет
# Плохой пайплайн
Шаг следующий не сильно отличается от моего обычного процесса работы! Задача -- сделать всё плохо и это я умею просто замечательно!

Делаем базированный композер и носит он имя `super-bad-deploy-yml`.
```
services:
  postgres:
    image: postgres:latest
    environment:
      POSTGRES_USER: postgres
      POSTGRES_DB: vatka_db
      POSTGRES_PASSWORD: sladkayavatka
    ports:
      - "5432:5432"

  backend:
    image: ${APP_IMAGE}
    environment:
      DATABASE_URL: postgresql://postgres:sladkayavatka@postgres:5432/vatka_db
    ports:
      - "127.0.0.1:6767:5000"
    depends_on:
      - postgres
    platform: linux/amd64
```
И, конечно, звезда программы это сам пипелине под названием `super-bad-ci.yml`!
```
name: super bad CI

on:
  push:
    branches: [ main ]
    paths:
      - ".github/workflows/super-bad-ci.yml"
      - "Prev Lab artifacts/**"
      - "Oblaka-Lab-3/**"

permissions:
  contents: write
  packages: write

jobs:
  build:
    name: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@main 
      
      - name: image name
        run: echo "IMAGE=ghcr.io/${GITHUB_REPOSITORY,,}-bad:latest" >> "$GITHUB_ENV"
        
      - name: login
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
        
      - name: build image
        run: docker build -f "Prev Lab artifacts/Dockerfile.bad" -t "$IMAGE" "./Prev Lab artifacts"
        
      - name: push
        run: docker push "$IMAGE"

  deploy:
    name: deploy
    needs: build
    runs-on: [self-hosted, Windows, x64, todo-deploy]
    permissions:
      contents: write
      packages: read
    steps:
      - uses: actions/checkout@main
      
      - name: login
        shell: powershell
        run: |
          $token = "${{ secrets.GITHUB_TOKEN }}"
          $env:DOCKER_API_VERSION="1.41"
          docker login ghcr.io -u ${{ github.actor }} -p $token
          
      - name: deploy
        env:
          APP_IMAGE: ghcr.io/${{ github.repository }}-bad:latest
          DOCKER_API_VERSION: "1.41"
        run: |
          docker compose -p todo-lab3-bad -f "Oblaka-Lab-3/super-bad-deploy.yaml" pull
          docker compose -p todo-lab3-bad -f "Oblaka-Lab-3/super-bad-deploy.yaml" up -d
          docker compose -p todo-lab3-bad -f "Oblaka-Lab-3/super-bad-deploy.yaml" ps
```
Пушим!

![](images/крест.png)

Прэктисес были настолько ущербными что произошло примерно это:

![](images/не-хочу.gif)

Предоставление sudo реально оказалось НАСТОЛЬКО плохой практикой что оно всё сломало

После этого оказалось что я забыла запустить раннер.

Множество исправлений спустя (абсолютно позорное количество коммитов), оно свершилось! В процессе также пришлось переустанавливать докер, и чего мне там только не пришлось..

![](images/успех-бэд.png)

Итого мой код рабочий и даже несмотря на кошмарные практики наш замечательный пипелине получает галочку)

..из чего делаем вывод что ~~хорошо делать вовсе не обязательно~~! Ой за такие выводы меня отправят на допсу..

![](images/пароль.png)

Вот он даже ругается на одну из плохих практик)
# Хороший пайплайн
Добавила версии в requirements во имя Хороших Практик, ну и конечно же, написала хорошие версии кошмариков из первой части.

Финальные версии таковы:

`mega-good-deploy.yaml`:
```
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-postgres}
      POSTGRES_DB: ${POSTGRES_DB:-vatka_db}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?err}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d vatka_db"]
      interval: 5s
      timeout: 3s
      retries: 5

  backend:
    image: ${APP_IMAGE}
    environment:
      DATABASE_URL: postgresql://${POSTGRES_USER:-postgres}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB:-vatka_db}
    ports:
      - "127.0.0.1:6767:5000"
    depends_on:
      postgres:
        condition: service_healthy
    restart: unless-stopped

volumes:
  pgdata:
```

`mega-good-ci.yml`:
```
name: super good CI

on:
  push:
    branches: [ main ]
    paths:
      - ".github/workflows/mega-good-ci.yml"
      - "Prev Lab artifacts/**"
      - "Oblaka-Lab-3/**"

permissions:
  contents: read
  packages: write

jobs:
  lint-test:
    name: lint and test_vatka
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: ${{ secrets.POSTGRES_PASSWORD }}
          POSTGRES_DB: vatka_db
        ports:
          - 5432:5432
        options: >-
          --health-cmd "pg_isready -U postgres -d vatka_db"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4

      - name: install requirements
        run: |
          python3 -m pip install --upgrade pip
          pip3 install flake8 pytest
          if [ -f "Prev Lab artifacts/backend/requirements.txt" ]; then
            pip3 install -r "Prev Lab artifacts/backend/requirements.txt"
          fi
      - name: init db
        env:
          PGPASSWORD: ${{ secrets.POSTGRES_PASSWORD }}
        run: |
          psql -h localhost -U postgres -d vatka_db -c "
          CREATE TABLE IF NOT EXISTS entries (
            id SERIAL PRIMARY KEY,
            entry TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
          );"

      - name: lint
        run: flake8 "Prev Lab artifacts" --count --select=E9,F63,F7,F82 --show-source --statistics

      - name: tests
        env:
          PYTHONPATH: "Prev Lab artifacts/backend"
          DATABASE_URL: postgresql://postgres:${{ secrets.POSTGRES_PASSWORD }}@localhost:5432/vatka_db
        run: pytest "Prev Lab artifacts/tests/test_vatka.py" -v

  build:
    name: build trivy push
    needs: lint-test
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

      - name: setup trivy
        uses: aquasecurity/setup-trivy@v0.3.1
        with:
          version: v0.76.0
          cache: true

      - name: trivy scan
        run: trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "$IMAGE:$TAG"

      - name: push
        run: docker push "$IMAGE:$TAG"

  deploy:
    name: deploy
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
          docker compose -p todo-lab3-good -f "Oblaka-Lab-3/mega-good-deploy.yaml" pull
          docker compose -p todo-lab3-good -f "Oblaka-Lab-3/mega-good-deploy.yaml" up -d
          docker compose -p todo-lab3-good -f "Oblaka-Lab-3/mega-good-deploy.yaml" ps

      - name: curl
        shell: powershell
        run: |
          Start-Sleep -Seconds 5
          curl.exe -f http://127.0.0.1:6767/api/items
          if ($LASTEXITCODE -ne 0) { exit 1 }
```



Самое страшное -- пушим этот кошмар

Возникли проблемы с путями и с отсутствием упоминания бд, потом с паролем к ней (да как можно заметить мой стиль работы не включает в себя проверку сделанного перед отправкой)

Заодно добавляем секретики в гитхаб:

![](images/секретики.png)


~~А король-то голый!~~ А база-то пустая!

Справедливости ради, как бы позорно это не ощущалось, мой нескончаемый поток ошибок показывает что хороший безопасный деплой действительно важен. У меня есть ощущение что я должна извлечь из этого какой-то урок, но что-то ничего в голову не приходит.

Вот примерно так я это дебажила: 

![](images/одна-галка.png)

![](images/две-галки.png)

Также возникла загадочная проблема с тем, что нужно было поставить галочку на пакете. Вообще я довольно много узнала про гитхаб за эту работу, что точно не вредно. Жалко его скоро заблокируют)

![](images/галка-на-пакете.png)

Спустя ещё несколько исправлений, произошло невероятное:

![](images/успех.png)

ТАДАА

# Сравнение практик

### Деплой
| Плохая практика | В чём проблема | Хорошая практика |
|---|---|---|
| `image: postgres:latest` | Плавающая версия -- postgres может обновиться и наша прекрасная сладкая ватка поедет | `postgres:16-alpine` |
| `POSTGRES_PASSWORD: sladkayavatka` | НЕЕЕТ мы слили наш пароль прямо в коде теперь его все узнают... | `${POSTGRES_PASSWORD:?err}` |
| `DATABASE_URL: postgresql://postgres:sladkayavatka@postgres:5432/vatka_db` | Нет они просто не могут перестать сливать пароль методом хардкода | `DATABASE_URL: postgresql://postgres:${POSTGRES_PASSWORD}@postgres:5432/vatka_db` |
| `ports: "5432:5432"` | Великодушно отдаём порт подключения к БД наружу чтобы любой мог получить доступ к базе | Убираем этот позор) |
| `depends_on: - postgres` | Сервис может запуститься с тыквой вместо БД, потому что никто её не проверил | `depends_on: postgres: condition: service_healthy`
| Нет `healthcheck` у postgres | См. предыдущий пункт | `healthcheck: test: ["CMD-SHELL", "pg_isready -U postgres -d vatka_db"]` |
| `platform: linux/amd64` | Если так хардкодить платформу то бедные девочки с золотыми макбуками не смогут запустить сладкую ватку | Архитектура фиксируется на этапе сборки |
| Отсутствует`restart` | Всё упало и лежит, им конечно же никто не поможет | `restart: unless-stopped` |
| Нет тома для БД | Записи в БД превращаются в тыкву при пересоздании контейнера | `volumes: - pgdata:/var/lib/postgresql/data` + `volumes: pgdata:` |

### CI/CD

| Плохая практика | В чём проблема | Хорошая практика |
|---|---|---|
| `uses: actions/checkout@main` | Снова плавающая версия, main может измениться и всё сломать или даже занести вирусняк | `uses: actions/checkout@v4` |
| `IMAGE=ghcr.io/${GITHUB_REPOSITORY,,}-bad:latest` | См. предыдущий пункт | Тег по SHA: `TAG=${GITHUB_SHA::7}` → `$IMAGE:$TAG` |
| `permissions: contents: write` | Да да давайте разрешим штуке написаной мной менять КОД | `permissions: contents: read` |
| Нет стадии lint/test | Созданные мной кошмарны радостно уезжают в прод | `lint-test`: `flake8` + `pytest`, `needs: lint-test` |
| Нет сканирования образа | Уязвимости тоже уезжают в прод | `trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed` |
| Нет проверки собственно сервиса | Радостная галочка горит даже если всё упало | `curl.exe -f http://127.0.0.1:6767/api/items` |
| Нет кеширования | Каждый раз как в первый) | `cache: true` |
| `sudo docker push` | Вот сборщику такую ответственность доверять точно не стоит, такое богохульство просто не пропустило | `docker push` |
| - | БД хорошо бы создать прежде чем ей пользоваться | `services: postgres:` + `init db` |
| Имя образа с заглавными буквами | Не то чтобы плохая практика, но docker падает с `repository name must be lowercase` | `$repo = "${{ github.repository }}".ToLower()` |
| Нет healthcheck у postgres | См. в предыдущей таблице | `--health-cmd "pg_isready -U postgres -d vatka_db"` |

![](images/кофта.png)

# Проверка систем безопасности
Я не очень поняла, зачем нужно следующее задание, сломать деплой у меня прекрасно получилось и без сломанных тестов))

```
def test_response_code_200(client):
    response = client.get('/api/items')
    assert 2*2 == 5
    #assert response.status_code == 200
```

Пушим и тест закономерно падает!

![](images/неуспех-1.png)

![](images/неуспех-2.png)
![](images/неуспех-3.png)

На плохом пипелине он не падает) стоит задуматься

![](images/сасаети.png)

Дальше будем ломать trivy.

Открываем замечательный `dockerfile.good` и начинаем его портить:

`FROM python:3.12-slim AS builder`

Фуу это что легковесный образ?? Нет нам такое не надо!

`FROM python:3.10 AS builder`

Другое дело!

Кто бы мог подумать, trivy это не очень понравилось..

![](images/триви-1.png)
![](images/триви-2.png)
![](images/триви-3.png)

Теперь вернём ту версию, которая была и проверим снова:
![](images/триви-ок-1.png)
![](images/триви-ок-2.png)

Осталось лишь проверить общую работоспособность:

![](images/курл-1.png)
![](images/курл-2.png)
![](images/курл-3.png)

# Заключение
Вот такие пирожки) В ходе работы помимо девопса и гитхаба я и про себя узнала немало нового, например что у меня в принципе примерно одинаково плохо получается писать хорошие и плохие пайплайны, хотя казалось бы.

В этой работе я исполнила два пайплайна - плохой проходил деплой, однако был наполнен плохими практиками и не имел никаких проверок и защит от поломок. Хороший же исправлял те самый плохие практики, а также применял lint-тесты, Trivy, и curl для обеспечения качества и работоспособности программы.

Всем пис!

![](images/врачики.png)
