FROM apache/airflow:2.9.3-python3.11

ARG AIRFLOW_VERSION=2.9.3
ARG PYTHON_VERSION=3.11
ARG CONSTRAINT_URL=https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt

COPY docker/airflow/requirements.txt /requirements.txt
COPY docker/dbt/requirements.txt /dbt-requirements.txt

RUN pip install --no-cache-dir --constraint "${CONSTRAINT_URL}" -r /requirements.txt

USER root

RUN python -m venv /opt/dbt-venv \
    && /opt/dbt-venv/bin/pip install --no-cache-dir -r /dbt-requirements.txt \
    && ln -s /opt/dbt-venv/bin/dbt /usr/local/bin/dbt \
    && chown -R airflow:0 /opt/dbt-venv

USER airflow
