# Sistema de Escalas de Trabalho

Sistema de escalas com geração automática de plantões (5x2 e 12x36) e calendário de 3 semanas (semana atual + 2), com alertas de cobertura.

## Estrutura

```
backend/            FastAPI + SQLite
  app/
    main.py         Rotas da API + serve o frontend
    models.py       Colaborador, Funcao, Dia, Jornada, Escala
    schemas.py      Payloads Pydantic
    generator.py    Templates de geração (5x2, 12x36)
    seed.py         Dados iniciais
    database.py     Engine/sessão SQLite
  requirements.txt
frontend/           Vanilla JS servido pelo FastAPI
  index.html
  app.js
  styles.css
```

## Como rodar

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Acesse **http://127.0.0.1:8000**. O banco (`backend/escala.db`) é criado e populado com dados de exemplo no primeiro start.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET/POST | `/api/colaboradores` | Listar / cadastrar colaboradores |
| DELETE | `/api/colaboradores/{id}` | Excluir colaborador |
| GET/POST | `/api/funcoes` | Listar / cadastrar funções |
| GET/POST | `/api/jornadas` | Listar / cadastrar jornadas |
| GET/POST | `/api/dias` | Listar / cadastrar dias da semana |
| GET | `/api/escalas?data_inicio&data_fim` | Escalas no período |
| POST | `/api/escalas/gerar` | Gera escalas (`template`: `5x2` \| `12x36`) |
| DELETE | `/api/escalas?data_inicio&data_fim` | Remove escalas do período |
| GET | `/api/calendario?semanas=3` | Calendário: blocos + alertas de cobertura |

Exemplo de geração:

```bash
curl -X POST http://127.0.0.1:8000/api/escalas/gerar \
  -H "Content-Type: application/json" \
  -d '{"template":"12x36","data_inicio":"2026-12-21","data_fim":"2027-01-10"}'
```

## Regras de geração

- **5x2** — trabalha de segunda a sexta; com 4+ colaboradores divide em Manhã/Tarde para cobrir os dois turnos.
- **12x36** — ciclo de 12h de plantão / 36h de folga (padrão: 2 dias trabalhando, 1 de folga, escalonado por colaborador), alternando plantão Dia/Noite.
- A geração é **idempotente**: regenerar o mesmo período substitui as escalas anteriores.
- **Alertas de cobertura**: em cada dia útil, funções com colaborador cadastrado mas sem escala gerada aparecem como alerta no calendário.

## Docs interativas

Swagger em http://127.0.0.1:8000/docs
