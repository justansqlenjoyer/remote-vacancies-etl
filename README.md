Remote IT Vacancies ETL

Пет-проект: контейнеризированный ETL-пайплайн на Python с многослойным хранилищем данных (raw -> core -> mart) в PostgreSQL и оркестрацией в Apache Airflow. Собирает актуальные IT-вакансии с Remote OK, пересчитывает зарплатные вилки в BYN по курсу Нацбанка РБ и строит аналитические витрины.

Архитектура и логика работы

Пайплайн запускается по расписанию @daily через Apache Airflow (dags/dag.py) и разделён на три этапа:
1. Extract (Извлечение)
	• Забирает актуальный срез вакансий из публичного API Remote OK с обходом TLS-защиты через curl_cffi (impersonate="chrome").
	• Получает официальные курсы валют на текущую дату из API Национального банка Республики Беларусь (НБ РБ).
	• Логирует ход выполнения и сетевые ошибки в консоль и файл etl.log.
2. Transform (Трансформация)
	• Фильтрует профильные IT-позиции по ключевым словам (data, python, sql, engineer, analyst).
	• Приводит id к числовому типу, очищает зарплатные данные (заменяет нулевые значения на NaN), рассчитывает среднюю вилку в USD и переводит её в BYN по актуальному курсу.
	• Нормализует published_at в UTC (TIMESTAMPTZ), склеивает список тегов в строку через запятую и удаляет дубликаты по id.
3. Load (Загрузка в DWH и витрины)
	• Выполняет проверку качества данных (Data Quality check): если профильных вакансий меньше порога min_vacancies = 15, загрузка прерывается с ошибкой, не затирая существующий срез.
	• Последовательно выполняет SQL-файлы из папки sql/ через run_sql_file() в транзакциях (engine.begin()):
		• raw (sql/01_init_dwh.sql): инициализирует схемы raw, core, mart и таблицы; перед заливкой свежего DataFrame таблица raw.vacancies очищается (TRUNCATE).
		• core (sql/02_load_core.sql): пополняет справочник уникальных тегов core.dim_tags (tag_sk, tag_name) с ON CONFLICT (tag_name) DO NOTHING, пересобирает дедуплицированную таблицу фактов core.fct_vacancies (vacancy_sk, vacancy_bk, position, company, salary_avg_byn, published_at) через ROW_NUMBER() OVER (PARTITION BY id ORDER BY published_at DESC NULLS LAST) и заполняет таблицу-мост core.bridge_vacancy_tags с составным PRIMARY KEY (vacancy_sk, tag_sk).
		• mart (sql/03_marts.sql): обновляет аналитические представления (VIEW):
			• mart.company_stats_v — количество открытых вакансий и средняя зарплата в BYN по компаниям.
			• mart.stack_demand_v — количество вакансий и средняя зарплата в BYN по каждому тегу из core.dim_tags через core.bridge_vacancy_tags.

Стек технологий

• Язык и библиотеки: Python 3.12, pandas, curl_cffi, SQLAlchemy, psycopg2-binary, python-dotenv
• Оркестрация: Apache Airflow 3.4 (apache/airflow:slim-3.4.1-python3.12)
• База данных: PostgreSQL 16 (postgres:16-alpine)
• Инфраструктура: Docker, Docker Compose

Структура проекта

Показать код
Скачать диаграмму в формате SVG

Как запустить


Через Docker Compose и Airflow (рекомендуемый)

1. Клонируйте репозиторий или скачайте файлы проекта.
2. Создайте файл .env на основе .env.example и укажите свой пароль для базы данных:bash
cp .env.example .env
Используйте код с осторожностью.
3. Поднимите PostgreSQL и Airflow одной командой:bash
docker compose up --build
Используйте код с осторожностью.
Docker Compose дождётся готовности PostgreSQL (healthcheck), после чего запустит контейнер vacancies_airflow в режиме standalone.
4. Откройте веб-интерфейс Airflow по адресу http://localhost:8080 и запустите DAG vacancies_etl (сгенерированный пароль администратора можно посмотреть командой docker logs vacancies_airflow | grep -i "password").
5. Ручной запуск скрипта внутри контейнера (при необходимости):bash
docker exec -it vacancies_airflow python /opt/airflow/main.py
Используйте код с осторожностью.
6. Проверка витрин в PostgreSQL (снаружи контейнер проброшен на порт 5434):bash
docker exec -it vacancies_postgres psql -U postgres -d vacancies_etl -c "SELECT * FROM mart.stack_demand_v LIMIT 15;"
Используйте код с осторожностью.

Локальный запуск (без Docker)

1. Установите зависимости:bash
pip install -r requirements.txt
Используйте код с осторожностью.
2. Создайте в локальном PostgreSQL базу данных vacancies_etl.
3. Создайте файл config.env на основе config.env.example и укажите строку подключения:env
DB_URL=postgresql+psycopg2://postgres:your_password@localhost:5432/vacancies_etl
Используйте код с осторожностью.
4. Запустите скрипт:bash
python main.py
Используйте код с осторожностью.

Источники данных

• Вакансии предоставлены Remote OK.
• Курсы валют получены через открытое API Национального банка Республики Беларусь.
