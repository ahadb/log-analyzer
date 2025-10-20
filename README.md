# FastAPI Log Analyzer

A lightweight, production-ready **REST API** built with **FastAPI** that parses and analyzes **web server log files** in the **Apache Common Log Format (CLF)**. This service lets you upload a `.log` file, apply filters (date range, IP, status code), 
and instantly get structured insights — all with **caching via Redis** for fast repeat analyses.

## 🚀 Features

- **FastAPI-based REST API** — clean, async, and modern  
- **Parses Apache Common Log Format (CLF)**  
- **Generates useful statistics**, including:
  - Total requests  
  - Unique IP addresses  
  - Top 5 visited URLs  
  - Status code distribution  
  - Bytes transferred  
  - Requests by HTTP method  
- **Caching with Redis** (auto-fallback if Redis is unavailable)  
- **Supports filters** via query params:
  - `start_date` / `end_date`
  - `status_code`
  - `ip_address`
- **Health check endpoint** for uptime monitoring  
- **Unit + Integration tests** with `pytest` and `httpx`

## 🏗️ Project Structure

```bash
app/
├── api/
│   └── routes.py                 # FastAPI routes (analyze, health, root)
├── core/
│   └── cache.py                  # Redis cache + fallback logic
├── services/
│   └── log_analyzer.py           # Log parsing & analysis logic
├── models/
│   ├── cache.py                  # Response models (Pydantic)
│   └── config.py 
├── main.py                       # FastAPI app entry point
├── tests/
│   ├── test_api.py               # Tests
│   └── test_log_analyzer.py      # Tests
│   └── data/
│       └── access_log_sm.log         # Dummy log file
│       └── access_log_mixed_sm.log   # Dummy log file
│   └── utils/
│       └── log_generator.py      # Generates Apache CLF log files
```

## ⚙️ Setup & Installation

### 1. Clone the repo (Optional)

Clone the repo first.

```bash
git clone https://github.com/yourusername/fastapi-log-analyzer.git
cd fastapi-log-analyzer
```

### 2. Create a virtual environment

In the root dir do the following: 
> Note: ensure you have Python 3.12 on your local machine (I use brew)

```bash
python3.12 -m venv venv   
source venv/bin/activate  # macOS/Linux
python --version          # 3.12
venv\Scripts\activate     # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start Redis (optional)

```bash
redis-server # or use brew
```

> If Redis isn’t available, the app automatically logs a warning and runs in no-cache mode.

### 5. Generate Logs

From root folder run this command, or use your Apache Common Log Format logs

```bash
python app/tests/utils/log_generator.py
```

### 6. Run the app

```bash
uvicorn app.main:app --reload
```

Visit the interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 7. Run tests

```bash
pytest -v
```

### 8. Code Quality Tools

Format code with Black:
```bash
black .
```

Lint with Ruff:
```bash
ruff check .
```

Auto-fix linting issues:
```bash
ruff check . --fix
```

## 🧪 Example Usage

### Via cURL

```bash
curl -X POST "http://127.0.0.1:8000/api/analyze"   -F "file=@tests/data/access_log_small.log"   -F "start_date=2024-10-10"   -F "status_code=200"
```

**Example Response:**

```json
{
  "total_requests": 5,
  "unique_ips": 4,
  "top_urls": ["/index.html", "/login", "/dashboard", "/logout"],
  "status_distribution": {"200": 3, "302": 1, "404": 1},
  "total_bytes": 11649,
  "methods": {"GET": 4, "POST": 1},
}
```

## 💡 Filtering Examples

| Parameter | Type | Description | Example |
|------------|------|--------------|----------|
| `start_date` | string | Include logs after this date | `2024-10-10` |
| `end_date` | string | Include logs before this date | `2024-10-12` |
| `status_code` | int | Filter by HTTP status | `404` |
| `ip_address` | string | Filter by client IP | `192.168.1.10` |

Example request:

```
POST /analyze?start_date=2025-01-01&end_date=2025-12-31
POST /api/analyze?start_date=2024-10-10&status_code=404
```

## 🩺 Health Check

Check if the service and Redis are healthy:

```bash
GET /health
```

**Response when healthy:**

```json
{
  "status": "ok",
  "redis": "connected"
}
```

**Response when Redis is down:**

```json
{
  "status": "degraded",
  "redis": "unavailable"
}
```

## 🧰 Developer Notes

- Uses Python **3.12+**  
- Logging is configured to print warnings (e.g., Redis down) directly to the console.  
- Errors are handled gracefully — invalid dates, empty files, and bad inputs return clean `400` responses.  
- Unit tests cover both parsing and route-level behavior.  

## Generate Fake Logs (for testing)

A helper function to create random Apache-style logs:

```python
from scripts.generate_logs import generate_fake_logs
generate_fake_logs(200, "tests/data/fake_access.log")
```

Produces valid Apache Common Log Format lines for testing your API.

## 🐳 Docker (Optional)

Skip please, Docker is not implemented. We would do this in a larger more complex app.

```bash
docker compose up --build
```

This runs:  
- FastAPI API → `localhost:8000`  
- Redis → port `6379`

## 💡 About This Project

This project demonstrates my ability to build production-ready Python APIs with a focus on:

- **Clean architecture** – Proper separation of concerns (api/services/models/core)
- **Robust error handling** – Explicit exception handling with descriptive user feedback
- **Performance optimization** – Redis caching with graceful degradation
- **Test-driven development** – Comprehensive test coverage (19 tests)
- **Production-ready code** – Type hints, logging, health checks, documentation

I believe in writing code that's maintainable, well-tested, and built to scale. This project showcases those principles in a focused, real-world scenario without over-engineering.

## 👏 Acknowledgements

- [FastAPI](https://fastapi.tiangolo.com/)
- [Pydantic](https://docs.pydantic.dev/)
- [Uvicorn](https://www.uvicorn.org/)
- [Redis](https://redis.io/)
- [python-dotenv](https://github.com/theskumar/python-dotenv)
- [pytest](https://docs.pytest.org/)
- [Ruff](https://docs.astral.sh/ruff/)
- [Black](https://black.readthedocs.io/en/stable/)
- Anyone and everyone who finds joy in logs, if there is such a thing :) 
