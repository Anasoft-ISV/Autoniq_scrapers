FROM flyway/flyway:10.17.2

# Install packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    jq

COPY ./migrate.sh /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]