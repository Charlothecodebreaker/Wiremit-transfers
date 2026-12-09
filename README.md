\# Wiremit Transfers Service (GT Engineering Practical)



First version of Wiremit's USD transfers API built with Python, FastAPI, and SQLite.



\## Where I Chose to Focus and Why



Coming from a cybersecurity background, I focused on \*\*backend input validation, data integrity, and defensive design\*\*:

\- \*\*Strict validation \& safe queries:\*\* All SQL queries use parameterized placeholders (`?`) to prevent SQL injection, and database `CHECK` constraints enforce transfer limits (`USD 10–1,000`) and allowed statuses (`PENDING`, `PAID`, `FAILED`, `CANCELLED`).

\- \*\*Exact financial arithmetic:\*\* Fee calculations (`3%` with a `USD 2.00` minimum) use Python's `Decimal` module (`ROUND\_HALF\_UP`) rather than binary floats to avoid rounding errors.

\- \*\*Secrets \& environment hygiene:\*\* Configuration is driven by environment variables (`.env.example`), and local database files and `.env` files are excluded via `.gitignore`.



\## How to Start the Service



\### Option A: Run with Docker Compose (recommended)

1\. Copy `.env.example` to `.env` (optional; sensible defaults are provided):

&#x20;  ```bash

&#x20;  cp .env.example .env



