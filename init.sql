CREATE TABLE IF NOT EXISTS registros (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL,
    comuna      VARCHAR(20)  NOT NULL,
    carrera     VARCHAR(50)  NOT NULL,
    fecha       TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);