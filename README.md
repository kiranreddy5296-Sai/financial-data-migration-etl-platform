# Enterprise Financial Data Migration & ETL Platform

An enterprise-style data migration and ETL platform designed to simulate the modernization of legacy financial-services data into a modern data platform.

The project demonstrates practical data engineering and migration concepts including source extraction, ETL processing, data quality validation, error handling, reconciliation, auditability, incremental loading, and cloud modernization.

> This project uses entirely synthetic financial data and does not contain proprietary employer or client information.

## Project Goals

The platform is being built to demonstrate:

- Legacy-to-modern database migration
- Python-based ETL pipelines
- Financial data modeling
- Data quality validation
- Migration error and reject handling
- Source-to-target reconciliation
- Audit logging
- Incremental and restartable processing
- Metadata-driven orchestration
- PySpark-based transformations
- Azure cloud migration patterns
- CI/CD for data engineering workloads

## Current Architecture

```text
Synthetic Financial Data
          |
          v
Legacy PostgreSQL
          |
          v
Python ETL / Data Quality
          |
          v
Transformation & Validation
          |
          v
Modern PostgreSQL
          |
          v
Reconciliation & Audit