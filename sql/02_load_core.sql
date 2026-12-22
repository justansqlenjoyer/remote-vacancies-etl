TRUNCATE TABLE core.bridge_vacancy_tags, core.fct_vacancies;

INSERT INTO core.dim_tags (tag_name)
SELECT DISTINCT LOWER(TRIM(tag))
FROM raw.vacancies,
    unnest(string_to_array(tags, ',')) AS tag
WHERE tags IS NOT NULL
AND TRIM(tag) <> ''
ON CONFLICT (tag_name) DO NOTHING;

WITH clean AS (
    SELECT
        id,
        position,
        company,
        salary_avg_byn,
        published_at,
        ROW_NUMBER() OVER (
            PARTITION BY id ORDER BY published_at DESC NULLS LAST
        ) AS rn
    FROM raw.vacancies
)
INSERT INTO core.fct_vacancies (vacancy_bk, position, company, salary_avg_byn, published_at)
SELECT
    id,
    position,
    company,
    salary_avg_byn,
    published_at
FROM clean
WHERE rn=1;

INSERT INTO core.bridge_vacancy_tags (vacancy_sk, tag_sk)
SELECT DISTINCT
    f.vacancy_sk,
    t.tag_sk
FROM raw.vacancies AS r
JOIN core.fct_vacancies AS f
ON f.vacancy_bk=r.id
CROSS JOIN unnest(string_to_array(r.tags, ',')) AS raw_tag
JOIN core.dim_tags AS t
ON t.tag_name=LOWER(TRIM(raw_tag))
WHERE r.tags IS NOT NULL
AND TRIM(raw_tag) <> '';
