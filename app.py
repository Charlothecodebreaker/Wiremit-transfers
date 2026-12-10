from decimal import Decimal
import os
from pathlib import Path
import sqlite3
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, status
import logging
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from fees import calculate_fee

BASE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = BASE_DIR / "schema.sql"
DEFAULT_DB_PATH = BASE_DIR / "wiremit.db"
ALLOWED_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("wiremit.security")

app = FastAPI(title="Wiremit Transfers API", version="0.1.0")

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


class TransferCreate(BaseModel):
    customerId: int = Field(..., gt=0)
    recipientId: int = Field(..., gt=0)
    amount: float


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    first_error = exc.errors()[0] if exc.errors() else {}
    message = first_error.get("msg", "Invalid request input.")
    return JSONResponse(status_code=400, content={"detail": message})


def get_db_path() -> str:
    return os.getenv("DATABASE_PATH", str(DEFAULT_DB_PATH))


def get_connection() -> sqlite3.Connection:
    db_path = get_db_path()
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    db_path = get_db_path()
    # Initialize schema and seed data only when using a new file-based SQLite DB
    if db_path != ":memory:" and not Path(db_path).exists():
        conn = get_connection()
        try:
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            conn.commit()
        finally:
            conn.close()


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def row_to_transfer_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": float(row["amount"]),
        "fee": float(row["fee"]),
        "total": float(row["total"]),
        "status": row["status"],
        "createdAt": row["created_at"],
    }


@app.get("/health")
def health_check():
    try:
        conn = get_connection()
        conn.execute("SELECT 1;")
        conn.close()
        return {"status": "ok"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unreachable: {exc}",
        )


@app.post("/transfers", status_code=status.HTTP_201_CREATED)
def create_transfer(payload: TransferCreate):
    try:
        fee = calculate_fee(payload.amount)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    amount_dec = Decimal(str(payload.amount)).quantize(Decimal("0.01"))
    total_dec = (amount_dec + fee).quantize(Decimal("0.01"))

    conn = get_connection()
    try:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?;", (payload.customerId,)
        ).fetchone()
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Customer {payload.customerId} does not exist.",
            )

        recipient = conn.execute(
            "SELECT id, customer_id FROM recipients WHERE id = ?;", (payload.recipientId,)
        ).fetchone()
        if not recipient:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Recipient {payload.recipientId} does not exist.",
            )
        if recipient["customer_id"] != payload.customerId:
            logger.warning("Recipient ownership mismatch customer_id=%s recipient_id=%s", payload.customerId, payload.recipientId)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Recipient {payload.recipientId} does not belong to customer {payload.customerId}.",
            )

        cursor = conn.execute(
            """
            INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (?, ?, ?, ?, ?, 'PENDING');
            """,
            (
                payload.customerId,
                payload.recipientId,
                float(amount_dec),
                float(fee),
                float(total_dec),
            ),
        )
        conn.commit()
        transfer_id = cursor.lastrowid
        logger.info("Transfer created transfer_id=%s customer_id=%s amount=%s", transfer_id, payload.customerId, amount_dec)

        row = conn.execute(
            "SELECT * FROM transfers WHERE id = ?;", (transfer_id,)
        ).fetchone()
        return row_to_transfer_dict(row)
    finally:
        conn.close()


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = ?;", (transfer_id,)
        ).fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Transfer {transfer_id} not found.",
            )
        return row_to_transfer_dict(row)
    finally:
        conn.close()


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = ?;", (transfer_id,)
        ).fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Transfer {transfer_id} not found.",
            )
        if row["status"] != "PENDING":
            logger.warning("Rejected cancel on non-pending transfer_id=%s status=%s", transfer_id, row["status"])
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot cancel transfer with status '{row['status']}'. Only PENDING transfers can be cancelled.",
            )

        conn.execute(
            "UPDATE transfers SET status = 'CANCELLED' WHERE id = ?;", (transfer_id,)
        )
        conn.commit()
        logger.info("Transfer cancelled transfer_id=%s", transfer_id)

        updated = conn.execute(
            "SELECT * FROM transfers WHERE id = ?;", (transfer_id,)
        ).fetchone()
        return row_to_transfer_dict(updated)
    finally:
        conn.close()


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(
    customer_id: int,
    status_filter: Optional[str] = Query(default=None, alias="status"),
):
    if status_filter is not None and status_filter not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status filter '{status_filter}'. Allowed values: PENDING, PAID, FAILED, CANCELLED.",
        )

    conn = get_connection()
    try:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?;", (customer_id,)
        ).fetchone()
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer {customer_id} not found.",
            )

        if status_filter:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = ? AND status = ?
                ORDER BY created_at DESC, id DESC;
                """,
                (customer_id, status_filter),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = ?
                ORDER BY created_at DESC, id DESC;
                """,
                (customer_id,),
            ).fetchall()

        return [row_to_transfer_dict(r) for r in rows]
    finally:
        conn.close()
