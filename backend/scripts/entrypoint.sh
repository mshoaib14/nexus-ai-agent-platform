#!/bin/sh
set -e

# Apply database migrations before the API starts. Set RUN_MIGRATIONS=false
# when migrations run as a separate release step.
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  alembic upgrade head
fi

exec "$@"
