# Metabase Dashboard Setup

Automated Metabase provisioning is intentionally optional for the MVP. Use
`dashboards/metabase_cards.sql` to create the required native SQL questions.

## Connect Metabase to PostgreSQL

1. Open Metabase at `http://localhost:3000`.
2. Complete the first-run account setup.
3. Add a PostgreSQL database connection:
   - Host: `postgres`
   - Port: `5432`
   - Database: `lakehouse`
   - Username: `lakehouse`
   - Password: `lakehouse`
4. Save the connection and let Metabase sync metadata.

## Required Cards

Create these native SQL questions from `metabase_cards.sql`:

| Card | Suggested visualization |
| --- | --- |
| Total trips by day | Line chart |
| Total fare revenue by day | Line chart |
| Average fare and average trip distance | Line chart with two series |
| Trips by payment type | Bar chart |
| Data quality pass/fail status by pipeline run | Table |
| Latest successful pipeline run timestamp | Scalar |

Put the cards on one dashboard named `NYC Taxi Lakehouse Quality`.

## Screenshot Checklist

After a successful pipeline run, capture:

- the dashboard overview,
- the pipeline run status card,
- one analytics trend card,
- the Great Expectations validation summary artifact.
