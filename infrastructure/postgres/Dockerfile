# https://github.com/supabase/pg_jsonschema


FROM postgres:16.3

RUN chmod 1777 /tmp

RUN apt-get update

ENV build_deps ca-certificates \
  git \
  build-essential \
  libpq-dev \
  postgresql-server-dev-16 \
  curl \
  libreadline6-dev \
  zlib1g-dev


RUN apt-get install -y --no-install-recommends $build_deps pkg-config cmake

WORKDIR /home/postgres

ENV HOME=/home/postgres \
  PATH=/home/postgres/.cargo/bin:$PATH
RUN chown postgres:postgres /home/postgres
USER postgres

RUN \
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --no-modify-path --profile minimal --default-toolchain stable && \
  rustup --version && \
  rustc --version && \
  cargo --version

# PGX
RUN cargo install cargo-pgrx --version 0.11.3 --locked

RUN cargo pgrx init --pg16 $(which pg_config)

USER root


RUN git clone https://github.com/supabase/pg_jsonschema.git
WORKDIR /home/postgres/pg_jsonschema

RUN cargo pgrx install

RUN chown -R postgres:postgres /home/postgres
RUN chown -R postgres:postgres /usr/share/postgresql/16/extension
RUN chown -R postgres:postgres /usr/lib/postgresql/16/lib

# Copy custom initialization scripts to the container
COPY ./multiple_postgresql_databases.sh /docker-entrypoint-initdb.d/

RUN chown -R postgres:postgres /docker-entrypoint-initdb.d/

RUN mkdir /backup
RUN chown -R postgres:postgres /backup

# Remove the build dependencies to reduce the image size
# RUN apt-get purge -y --auto-remove $build_deps

USER postgres

# RUN cargo pgrx run
# Expose the PostgreSQL port
EXPOSE 5432

# Start the PostgreSQL service
CMD ["postgres"]