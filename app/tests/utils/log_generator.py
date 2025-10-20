import random
from datetime import datetime, timedelta
from pathlib import Path


def random_date(start_year=2020, end_year=2025):
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31, 23, 59, 59)
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)


def generate_fake_logs(num_entries: int = 100, to_file: str | None = None) -> str:
    """
    Generate Apache Common Log Format entries for testing (2020–2025 date range).
    Optionally save them to a file.
    """
    ips = [f"192.168.1.{i}" for i in range(1, 10)]
    urls = ["/index.html", "/login", "/dashboard", "/logout", "/profile", "/settings"]
    methods = ["GET", "POST", "PUT", "DELETE"]
    statuses = [200, 201, 302, 400, 403, 404, 500]

    log_lines = []

    for _ in range(num_entries):
        ip = random.choice(ips)
        method = random.choice(methods)
        url = random.choice(urls)
        protocol = "HTTP/1.1"
        status = random.choice(statuses)
        bytes_sent = random.randint(200, 10000)
        dt = random_date()
        timestamp = dt.strftime("%d/%b/%Y:%H:%M:%S -0700")

        log_lines.append(
            f'{ip} - - [{timestamp}] "{method} {url} {protocol}" {status} {bytes_sent}'
        )

    log_data = "\n".join(log_lines)

    if to_file:
        Path(to_file).parent.mkdir(parents=True, exist_ok=True)
        with open(to_file, "w", encoding="utf-8") as f:
            f.write(log_data)
        print(f"✅ Generated {num_entries} log entries → {to_file}")

    return log_data


if __name__ == "__main__":
    # Default: write 200 logs to tests/data/sample.log
    output_path = "app/tests/data/access_log_generated_sample_lg.log"
    generate_fake_logs(200, output_path)
