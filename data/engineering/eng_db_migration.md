# Zero-Downtime Database Migration Guide

## Expand and Contract Pattern

Never drop or rename a column in a single deployment. First add the new column, dual-write in application code, backfill historical rows, and drop the old column in a subsequent release.

## Lock Timeout Guard

Every Alembic migration must set 'SET lock_timeout = 2000ms' to prevent blocking production queries.
