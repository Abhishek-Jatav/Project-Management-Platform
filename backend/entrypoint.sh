#!/bin/sh
set -e
# Convenience for single-instance/local runs. For multi-replica deployments set
# RUN_MIGRATIONS_ON_START=false and run `alembic upgrade head` as a separate release step.
if [ "${RUN_MIGRATIONS_ON_START:-true}" = "true" ]; then
  echo "Applying database migrations..."
  alembic upgrade head
fi
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
