COMPOSE ?= docker compose

.PHONY: up down logs ps airflow-shell dbt-build dbt-test ge-validate

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f --tail=200

ps:
	$(COMPOSE) ps

airflow-shell:
	$(COMPOSE) exec airflow-webserver bash

dbt-build:
	$(COMPOSE) run --rm dbt dbt build --project-dir /usr/app/dbt --profiles-dir /usr/app/dbt --target-path /tmp/dbt-target --log-path /tmp/dbt-logs

dbt-test:
	$(COMPOSE) run --rm dbt dbt test --project-dir /usr/app/dbt --profiles-dir /usr/app/dbt --target-path /tmp/dbt-target --log-path /tmp/dbt-logs

ge-validate:
	$(COMPOSE) run --rm great-expectations python /usr/app/great_expectations/validate.py
