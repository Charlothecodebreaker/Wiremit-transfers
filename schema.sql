PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS recipients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    country TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS transfers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    recipient_id INTEGER NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 10.0 AND amount <= 1000.0),
    fee REAL NOT NULL CHECK (fee >= 2.0),
    total REAL NOT NULL CHECK (total >= amount + fee - 0.0001 AND total <= amount + fee + 0.0001),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (recipient_id) REFERENCES recipients(id)
);

INSERT INTO customers (full_name, email, created_at) VALUES
    ('Tinashe Moyo', 'tinashe.example@wiremit-test.local', datetime('now', '-45 days')),
    ('Rudo Chikwanda', 'rudo.example@wiremit-test.local', datetime('now', '-30 days')),
    ('Farai Ncube', 'farai.example@wiremit-test.local', datetime('now', '-20 days')),
    ('Tariro Dube', 'tariro.example@wiremit-test.local', datetime('now', '-10 days'));

INSERT INTO recipients (customer_id, full_name, country, created_at) VALUES
    (1, 'Nyasha Moyo', 'South Africa', datetime('now', '-40 days')),
    (1, 'Kuda Moyo', 'United Kingdom', datetime('now', '-25 days')),
    (2, 'Tendai Chikwanda', 'Botswana', datetime('now', '-28 days')),
    (3, 'Chipo Ncube', 'South Africa', datetime('now', '-18 days')),
    (3, 'Simba Ncube', 'Canada', datetime('now', '-12 days'));

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1, 100.00, 3.00, 103.00, 'PENDING', datetime('now', '-3 hours')),
    (2, 3, 50.00, 2.00, 52.00, 'PENDING', datetime('now', '-15 minutes')),
    (3, 4, 200.00, 6.00, 206.00, 'PENDING', datetime('now', '-5 hours')),
    (1, 1, 250.00, 7.50, 257.50, 'PAID', datetime('now', '-4 days')),
    (1, 2, 500.00, 15.00, 515.00, 'PAID', datetime('now', '-2 days')),
    (2, 3, 100.00, 3.00, 103.00, 'PAID', datetime('now', '-6 days')),
    (3, 5, 80.00, 2.40, 82.40, 'PAID', datetime('now', '-1 day')),
    (1, 1, 66.67, 2.00, 68.67, 'FAILED', datetime('now', '-3 days')),
    (2, 3, 150.00, 4.50, 154.50, 'CANCELLED', datetime('now', '-5 days')),
    (1, 2, 300.00, 9.00, 309.00, 'PAID', datetime('now', '-35 days')),
    (3, 4, 400.00, 12.00, 412.00, 'PAID', datetime('now', '-40 days'));
