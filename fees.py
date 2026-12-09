from decimal import Decimal, ROUND_HALF_UP

MIN_AMOUNT = Decimal("10.00")
MAX_AMOUNT = Decimal("1000.00")
FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")


def calculate_fee(amount) -> Decimal:
    """Calculate a 3% transfer fee (minimum USD 2.00) for amounts in USD 10..1000."""
    try:
        dec_amount = Decimal(str(amount))
    except Exception as exc:
        raise ValueError("Amount must be a valid number.") from exc

    if dec_amount.is_nan() or dec_amount.is_infinite():
        raise ValueError("Amount must be a finite number.")

    if dec_amount < MIN_AMOUNT or dec_amount > MAX_AMOUNT:
        raise ValueError(f"Amount must be between {MIN_AMOUNT} and {MAX_AMOUNT} USD.")

    raw_fee = dec_amount * FEE_RATE
    effective_fee = raw_fee if raw_fee > MIN_FEE else MIN_FEE
    return effective_fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
