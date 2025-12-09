# Autoniq Scrapers

This repository contains data scraping services for automotive marketplaces used by the Autoniq platform. The scrapers continuously monitor various automotive listing websites and collect vehicle data, storing it in a PostgreSQL database for further processing and analysis.

## Available Scrapers

The repository currently includes the following scraper services:

### Active Scrapers

- **scraper_autobazar_eu** - Scrapes vehicle listings from [autobazar.eu](https://www.autobazar.eu), a popular automotive marketplace in Slovakia
- **scraper_autoscout24_com** - Scrapes vehicle listings from [autoscout24.com](https://www.autoscout24.com), a major European automotive marketplace

### Inactive Scrapers

- **scraper_mobile_de** - Scrapes vehicle listings from [mobile.de](https://www.mobile.de), Germany's largest automotive marketplace (currently commented out in docker-compose.yml)

## Architecture

The scraping infrastructure is built using:

- **Python scrapers** - Asynchronous web scrapers that collect vehicle data at regular intervals (every 5 minutes)
- **PostgreSQL database** - Central storage for scraped data
- **Flyway** - Database migration tool for schema management
- **Prometheus** - Metrics collection and monitoring for scraper health and performance
- **Docker** - Containerized deployment of all services

Each scraper exposes Prometheus metrics including:
- Scraping state (idle/scraping)
- Processing time
- Number of vehicles scraped per cycle
- Error counts

## Repository Structure

```
autoniq-scrapers/
├── services/python/          # Python scraper services
│   ├── scraper_autobazar_eu/
│   ├── scraper_autoscout24_com/
│   └── scraper_mobile_de/
├── infrastructure/           # Infrastructure configuration
│   ├── flyway/              # Database migration scripts
│   ├── postgres/            # PostgreSQL configuration
│   └── prometheus/          # Prometheus monitoring configuration
└── docker-compose.yml       # Docker orchestration configuration
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Environment variables configured (see `.env` file)

### Running the Scrapers

1. Configure your environment variables in the `.env` file:
   - Database connection strings
   - Log levels
   - Prometheus metrics ports

2. Start all services using Docker Compose:
   ```bash
   docker-compose up -d
   ```

3. The scrapers will automatically start collecting data at 5-minute intervals

### Individual Scraper Services

Each scraper is located in `services/python/scraper_<name>/` and includes:
- `app/main.py` - Main scraper logic
- `app/database.py` - Database connectivity
- `app/storage.py` - Data storage interface
- `Dockerfile` - Container configuration
- `requirements.txt` - Python dependencies

## Monitoring

Prometheus metrics are exposed by each scraper and can be accessed through the Prometheus instance configured in the infrastructure. The scrapers_api service provides additional REST API endpoints for scraper management.

## Development

Each scraper follows a consistent architecture:
- Uses the `Crowler` class (crawler) pattern
- Implements authorization/session management for target websites
- Supports incremental scraping (only fetches new listings)
- Includes retry logic for handling failures
- Logs structured JSON output for monitoring
