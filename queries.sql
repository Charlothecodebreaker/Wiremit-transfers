SELECT
    t.id AS transfer_id,
    c.full_name AS customer_name,
    r.full_name AS recipient_name,
    t.amount,
    t.fee,
    t.total,
    t.status,
    t.created_at
FROM transfers t
JOIN customers c ON t.customer_id = c.id
JOIN recipients r ON t.recipient_id = r.id
WHERE t.status = 'PENDING'
  AND datetime(t.created_at) < datetime('now', '-1 hour')
ORDER BY t.created_at ASC;

SELECT
    c.id AS customer_id,
    c.full_name AS customer_name,
    COALESCE(SUM(t.amount), 0) AS total_amount,
    COALESCE(SUM(t.fee), 0) AS total_fees
FROM customers c
LEFT JOIN transfers t
    ON c.id = t.customer_id
   AND strftime('%Y-%m', t.created_at) = strftime('%Y-%m', 'now')
GROUP BY c.id, c.full_name
ORDER BY total_amount DESC;

SELECT
    c.id AS customer_id,
    c.full_name,
    c.email,
    c.created_at
FROM customers c
LEFT JOIN transfers t ON c.id = t.customer_id
WHERE t.id IS NULL
ORDER BY c.id ASC;
