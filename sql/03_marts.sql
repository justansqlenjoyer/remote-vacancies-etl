CREATE OR REPLACE VIEW mart.company_stats_v AS
SELECT
    COALESCE(company, 'Unknown') AS company,
    COUNT(*) AS vacancies_count,
    ROUND(AVG(salary_avg_byn), 2) AS company_avg_salary
FROM core.fct_vacancies
GROUP BY COALESCE(company, 'Unknown')
ORDER BY vacancies_count DESC;

CREATE OR REPLACE VIEW mart.stack_demand_v AS
SELECT
    t.tag_name AS tech_stack,
    COUNT(DISTINCT f.vacancy_sk) AS vacancies_count,
    ROUND(AVG(f.salary_avg_byn), 2) AS stack_avg_salary
FROM core.bridge_vacancy_tags AS b
JOIN core.fct_vacancies AS f
  ON f.vacancy_sk = b.vacancy_sk
JOIN core.dim_tags AS t
  ON t.tag_sk = b.tag_sk
GROUP BY t.tag_name
ORDER BY vacancies_count DESC;
