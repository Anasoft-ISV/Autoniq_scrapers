# Build stage
FROM postgres:16.3 AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    git \
    build-essential \
    libpq-dev \
    postgresql-server-dev-16 \
    curl \
    libreadline6-dev \
    zlib1g-dev \
    pkg-config \
    cmake \
    && rm -rf /var/lib/apt/lists/*

# Set up the postgres user
WORKDIR /home/postgres
ENV HOME=/home/postgres \
    PATH=/home/postgres/.cargo/bin:$PATH
RUN chown postgres:postgres /home/postgres

# Install vectors
RUN arch=$(dpkg --print-architecture) && \
    curl -L https://github.com/tensorchord/pgvecto.rs/releases/download/v0.3.0/vectors-pg16_0.3.0_${arch}.deb -o vectors.deb && \
    dpkg -i vectors.deb && \
    rm vectors.deb

# Install Rust
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --no-modify-path --profile minimal --default-toolchain stable \
    && chown -R postgres:postgres $HOME/.cargo $HOME/.rustup

# Switch to postgres user for the rest of the build
USER postgres

# Clone pg_jsonschema to get the correct pgrx version
RUN git clone https://github.com/supabase/pg_jsonschema.git
WORKDIR /home/postgres/pg_jsonschema

# Extract pgrx version from Cargo.toml and install cargo-pgrx
RUN PGRX_VERSION=$(grep 'pgrx = "' Cargo.toml | sed -E 's/.*"(.*)".*/\1/') && \
    cargo install cargo-pgrx --version $PGRX_VERSION --locked

# Initialize pgrx
RUN cargo pgrx init --pg16 $(which pg_config)

# Clone pg_bestmatch.rs
WORKDIR /home/postgres
RUN git clone https://github.com/tensorchord/pg_bestmatch.rs.git
WORKDIR /home/postgres/pg_bestmatch.rs


# Install pg_bestmatch.rs and pg_jsonschema
USER root
RUN cd /home/postgres/pg_jsonschema && \
    cargo pgrx install && \
    cd /home/postgres/pg_bestmatch.rs && \
    cargo pgrx install

# Final stage
FROM postgres:16.3

# Install python3
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-plpython3-16 \
    postgresql-16-cron \
    python3-requests \
    && rm -rf /var/lib/apt/lists/*

# Copy built files from the builder stage
COPY --from=builder /usr/share/postgresql/16/extension /usr/share/postgresql/16/extension
COPY --from=builder /usr/lib/postgresql/16/lib /usr/lib/postgresql/16/lib

# Set up necessary directories and permissions
RUN chmod 1777 /tmp && \
    mkdir /backup && \
    chown -R postgres:postgres /backup /usr/share/postgresql/16/extension /usr/lib/postgresql/16/lib

# Copy custom initialization scripts
COPY ./multiple_postgresql_databases.sh /docker-entrypoint-initdb.d/
RUN chown -R postgres:postgres /docker-entrypoint-initdb.d/

# Expose the PostgreSQL port
EXPOSE 5432

# Start PostgreSQL
CMD ["postgres"]