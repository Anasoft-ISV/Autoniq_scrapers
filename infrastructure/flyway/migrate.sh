#!/bin/sh

ORDER=$(jq -r '.order[]' /flyway/order.json)

# Exit on error
set -e

for SCHEMA in $ORDER; do
    echo "Migrating schema: $SCHEMA"

    flyway -schemas=$SCHEMA -locations=filesystem:/flyway/sql/$SCHEMA migrate
done

