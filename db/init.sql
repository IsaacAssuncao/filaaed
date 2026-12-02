-- Roda uma unica vez, quando o volume do Postgres e criado pela primeira vez.
-- O container web nao cria tabela: quem guarda o esquema e o container do banco.

CREATE TABLE IF NOT EXISTS duvidas (
    id SERIAL PRIMARY KEY,
    autor VARCHAR(80) NOT NULL,
    tema VARCHAR(120) NOT NULL,
    texto VARCHAR(1000) NOT NULL,
    respondida BOOLEAN NOT NULL DEFAULT FALSE,
    criada_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO duvidas (autor, tema, texto) VALUES
    ('Antonio', 'Pipeline', 'Qual a diferença prática entre um pipeline e um processador superescalar?'),
    ('Isaac', 'Cache', 'Por que um loop pequeno fica muito mais rápido na segunda execução?'),
    ('Igor', 'Virtualização', 'O Docker substitui a máquina virtual ou roda em cima dela?');
