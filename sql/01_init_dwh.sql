CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS mart;

CREATE TABLE IF NOT EXISTS raw.vacancies (
    id BIGINT NOT NULL,
    position TEXT NOT NULL,
    company TEXT,
    tags TEXT,
    salary_avg_byn NUMERIC(12, 2),
    published_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS core.fct_vacancies (
    vacancy_sk BIGSERIAL PRIMARY KEY,
    vacancy_bk BIGINT NOT NULL UNIQUE,
    position TEXT,
    company TEXT,
    salary_avg_byn NUMERIC(12, 2),
    published_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS core.dim_tags(
    tag_sk BIGSERIAL PRIMARY KEY,
    tag_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS core.bridge_vacancy_tags (
    tag_sk BIGINT NOT NULL REFERENCES core.dim_tags(tag_sk),
    vacancy_sk BIGINT NOT NULL REFERENCES core.fct_vacancies(vacancy_sk),
    PRIMARY KEY (vacancy_sk, tag_sk)
);
