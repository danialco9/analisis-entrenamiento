-- Modelo de datos: un ejercicio tiene músculos secundarios, una sesión tiene series.
CREATE TABLE ejercicios (
    ejercicio      VARCHAR PRIMARY KEY,
    grupo          VARCHAR NOT NULL,
    equipo         VARCHAR,
    tipo           VARCHAR NOT NULL CHECK (tipo IN ('Compuesto', 'Aislamiento')),
    peso_corporal  BOOLEAN NOT NULL
);

CREATE TABLE ejercicio_secundarios (
    ejercicio  VARCHAR NOT NULL REFERENCES ejercicios (ejercicio),
    grupo      VARCHAR NOT NULL,
    PRIMARY KEY (ejercicio, grupo)
);

CREATE TABLE sesiones (
    sesion_id        INTEGER PRIMARY KEY,
    fecha            DATE NOT NULL,
    hora             VARCHAR NOT NULL,
    rutina           VARCHAR NOT NULL,
    rutina_inferida  BOOLEAN NOT NULL,
    notas            VARCHAR
);

CREATE TABLE series (
    serie_id          INTEGER PRIMARY KEY,
    sesion_id         INTEGER NOT NULL REFERENCES sesiones (sesion_id),
    ejercicio         VARCHAR NOT NULL REFERENCES ejercicios (ejercicio),
    serie             INTEGER NOT NULL,
    calentamiento     BOOLEAN NOT NULL,
    kg                DECIMAL(6, 2),
    reps              INTEGER,
    rir               DECIMAL(3, 1),
    peso_corporal_kg  DECIMAL(5, 2),   -- solo en ejercicios con el propio cuerpo
    carga_kg          DECIMAL(6, 2),   -- kg + peso corporal cuando corresponde
    kg_sospechoso     BOOLEAN NOT NULL,
    reps_sospechosas  BOOLEAN NOT NULL,
    valida            BOOLEAN NOT NULL  -- ni calentamiento ni dato sospechoso
);

CREATE TABLE medidas (
    fecha       DATE PRIMARY KEY,
    peso_kg     DECIMAL(5, 2),
    grasa_pct   DECIMAL(4, 1),
    cintura_cm  DECIMAL(5, 1),
    pecho_cm    DECIMAL(5, 1),
    brazo_cm    DECIMAL(5, 1),
    muslo_cm    DECIMAL(5, 1),
    notas       VARCHAR
);
