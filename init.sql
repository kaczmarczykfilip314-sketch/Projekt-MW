CREATE TABLE IF NOT EXISTS zbiorki (
    id SERIAL PRIMARY KEY,
    cel TEXT NOT NULL,
    zebrano NUMERIC(10, 2) NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS wplaty (
    id SERIAL PRIMARY KEY,
    zbiorka_id INTEGER NOT NULL REFERENCES zbiorki(id) ON DELETE CASCADE,
    darczynca TEXT NOT NULL,
    kwota NUMERIC(10, 2) NOT NULL CHECK (kwota > 0),
    data_wplaty TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO zbiorki (cel, zebrano) VALUES
    ('Schronisko dla zwierząt', 1500.00),
    ('Odbudowa świetlicy', 5400.00),
    ('Dzieci z Afryki', 6721.37);

INSERT INTO wplaty (zbiorka_id, darczynca, kwota) VALUES
    (1, 'Jan Kowalski', 1000.00),
    (1, 'Anna Nowak', 500.00),
    (2, 'Piotr Wiśniewski', 3400.00),
    (2, 'Marek Zieliński', 2000.00),
    (3, 'Adam Dębniak', 6721.37);