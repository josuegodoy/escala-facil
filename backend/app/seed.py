"""Dados iniciais: dias da semana, jornadas típicas e exemplos."""

from datetime import time as dt_time

from sqlalchemy.orm import Session

from .models import Colaborador, Dia, Funcao, Jornada

DIAS = [
    ("segunda", 0, True),
    ("terça", 1, True),
    ("quarta", 2, True),
    ("quinta", 3, True),
    ("sexta", 4, True),
    ("sábado", 5, False),
    ("domingo", 6, False),
]

JORNADAS = [
    ("Manhã", dt_time(7, 0), dt_time(15, 0), 8.0),
    ("Tarde", dt_time(15, 0), dt_time(23, 0), 8.0),
    ("Noite", dt_time(19, 0), dt_time(7, 0), 12.0),
    ("12x36 Dia", dt_time(7, 0), dt_time(19, 0), 12.0),
    ("12x36 Noite", dt_time(19, 0), dt_time(7, 0), 12.0),
]


def seed_if_empty(db: Session) -> None:
    if db.query(Dia).count() == 0:
        for nome, numero, util in DIAS:
            db.add(Dia(nome=nome, numero=numero, util=util))

    if db.query(Jornada).count() == 0:
        for nome, inicio, fim, horas in JORNADAS:
            db.add(Jornada(nome=nome, hora_inicio=inicio, hora_fim=fim, horas_diaria=horas))

    db.flush()

    if db.query(Funcao).count() == 0:
        enfermeiro = Funcao(nome="Enfermeiro")
        tecnico = Funcao(nome="Técnico de Enfermagem")
        recepcionista = Funcao(nome="Recepcionista")
        db.add_all([enfermeiro, tecnico, recepcionista])
        db.flush()

        if db.query(Colaborador).count() == 0:
            db.add_all(
                [
                    Colaborador(nome="Ana Souza", funcao_id=enfermeiro.id),
                    Colaborador(nome="Bruno Lima", funcao_id=enfermeiro.id),
                    Colaborador(nome="Carla Dias", funcao_id=tecnico.id),
                    Colaborador(nome="Diego Alves", funcao_id=recepcionista.id),
                ]
            )

    db.commit()
