CREATE TABLE IF NOT EXISTS usuarios (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash TEXT         NOT NULL
);

CREATE TABLE IF NOT EXISTS juegos (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(150) NOT NULL,
    descripcion TEXT         NOT NULL DEFAULT '',
    anio        INTEGER      NOT NULL CHECK (anio BETWEEN 1950 AND 2100),
    url         TEXT         NOT NULL DEFAULT '',
    imagen      TEXT         NOT NULL DEFAULT ''
);
