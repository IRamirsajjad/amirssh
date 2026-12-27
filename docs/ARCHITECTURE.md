# Mashhad Auto Intelligence — Technical Design

## 1. Technical feasibility assessment

The requested system is feasible on the stated Windows 11 laptop. The first release is deliberately a local, single-user desktop application: Python 3.11, SQLite, SQLAlchemy, Pandas, scikit-learn, Plotly and Streamlit. It does not require a server, GPU, large language model, or paid cloud service.

SQLite is appropriate for one user and a moderate listing dataset. It is not a multi-user production database; a later cloud release can replace the data-access implementation without changing the UI or analytics interfaces. The machine-learning module is intentionally conservative: it uses transparent tabular models, reports errors and comparable-listing counts, and refuses to estimate when the training data is too small or weak.

No unauthorized scraping, credential bypass, or unofficial platform integration is included. CSV, Excel, manual entry, and explicitly authorized API adapters are supported extension paths.

## 2. Final software architecture

```text
app.py / dashboard/
        |
        v
services/  (validation, listing use cases, backup, import orchestration)
        |
        v
analytics/  (market statistics and comparable listings)
        |
        v
machine_learning/  (model comparison, pipelines, conservative estimation)
        |
        v
database/  (SQLAlchemy models, session factory, versioned migrations)
        |
        v
SQLite database
```

The UI never executes raw SQL or trains models directly. Data import returns validated DTOs and a report. Services own transactions. Analytics and ML consume read-only repository queries. Configuration is read from environment variables with safe local defaults; secrets are never committed.

## 3. Database schema

- `sources`: source id, name, and kind (`manual`, `csv`, `excel`, `api`).
- `vehicles`: stable vehicle id plus brand and model; a vehicle has many specification variants and, indirectly, many listings.
- `vehicle_specifications`: many specification variants per vehicle model (trim, manufacturing year, fuel, transmission, and engine). A listing points to one variant, so different years and trims remain reusable without duplicating the model.
- `listings`: advertisement id, vehicle/specification relationship, mileage, asking price, optional actual transaction price, city, condition, accident history, source, URL, listing and update dates.
- `price_history`: immutable price observations tied to a listing; captures asking-price changes and, when supplied, transaction prices.
- `alembic_version`: the currently applied Alembic migration version.

Important constraints and indexes:

- Vehicle `(brand, model)` is unique after normalization.
- Listing URL is unique when a URL is present; source + external listing id provides another duplicate key.
- Listing vehicle, source, and specification foreign keys are enforced with SQLite foreign keys.
- Price history has a listing/date/price uniqueness rule and is indexed by listing and date.
- Listing filters are indexed by model/year, city, mileage and asking price.
- Monetary values are stored as integer Iranian tomans; mileage and numeric engine values use explicit units.
- Dates are stored as ISO Gregorian dates in SQL. Persian calendar conversion happens at the boundary.

Alembic supplies repeatable migrations. A fresh database starts at the initial schema; subsequent schema changes get new migration files rather than editing applied migrations.

## 4. Project folder structure

```text
MashhadAutoIntelligence/
  app.py
  config/
  database/
  models/
  services/
  analytics/
  machine_learning/
  data_import/
  dashboard/
  telegram_bot/       # future authorized integration boundary
  tests/
  data/               # local database and explicitly labelled imports
  exports/
  logs/
  docs/
```

## 5. Dependency list

Runtime: Python 3.11+, Streamlit, SQLAlchemy, Alembic, Pandas, NumPy, scikit-learn, Pydantic, Plotly, openpyxl, xlrd, jdatetime and joblib. Development: pytest. All dependencies are declared in `requirements.txt` / `requirements-dev.txt`; no GPU or model download is needed.

## 6. Development roadmap

1. Schema, migrations, configuration, and validation foundations.
2. Manual/CSV/Excel import, normalization, duplicate handling, and backups.
3. Repository queries, market analytics, and comparable-listing service.
4. Conservatively validated ML model comparison and price estimation.
5. Persian RTL Streamlit dashboard, listing assistant, and data-quality views.
6. Automated tests, documentation, Windows installation commands, and release hardening.
7. Later: authorized collectors, FastAPI/Telegram adapters, cloud database, forecasting, and user accounts.

## 7. Hardware performance assessment

The i5-1035G1, 12 GB RAM, and 256 GB SSD are sufficient for the initial workload. SQLite keeps storage local and small; Pandas and scikit-learn operate only on the filtered listing table. Random Forest uses a bounded number of trees and a fixed random seed. Imports have a 50,000-row safety limit per operation and are never loaded into a GPU. A production multi-user rollout would require a separate database and deployment assessment.

## Data honesty and limitations

Asking prices are not transaction prices. A model estimate is a statistical indication, not a guaranteed market value. Empty databases and synthetic test fixtures are clearly labelled; no demonstration prices are inserted into the real database. Persian dates and numbers are normalized at import, and validation failures are reported with their row numbers for auditability.
