"""Geração automática de escalas: templates 5x2 e 12x36."""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from .models import Colaborador, Escala, Jornada


def _jornada_default(db: Session, template: str) -> Jornada | None:
    """Jornada padrão por template: Noite (12h) para 12x36; nada para 5x2."""
    if template != "12x36":
        return None
    return db.query(Jornada).filter(Jornada.nome == "12x36 Noite").first()


def gerar_escalas(
    db: Session,
    template: str,
    data_inicio: date,
    data_fim: date,
    colaborador_ids: list[int] | None = None,
    jornada_id: int | None = None,
) -> int:
    """Gera blocos de escala e retorna a quantidade criada.

    5x2   — cada colaborador trabalha dias úteis consecutivos, alternando
            folgas de fim de semana (segunda a sexta no padrão brasileiro).
            Distribui os colaboradores em turnos para evitar sobreposição
            total: metade em Manhã, outra metade em Tarde, quando houver 4+.
    12x36 — 12h de trabalho / 36h de folga: a cada 2 dias de plantão, 1 de
            folga, alternando Dia/Noite por colaborador (offset inicial).
    """
    if data_fim < data_inicio:
        raise ValueError("data_fim deve ser >= data_inicio")

    q = db.query(Colaborador)
    if colaborador_ids:
        q = q.filter(Colaborador.id.in_(colaborador_ids))
    colaboradores = q.order_by(Colaborador.id).all()
    if not colaboradores:
        return 0

    jornada: Jornada | None = None
    if jornada_id is not None:
        jornada = db.get(Jornada, jornada_id)
    elif template == "5x2":
        jornada = db.query(Jornada).filter(Jornada.nome == "Manhã").first()
    else:
        jornada = _jornada_default(db, template)
    if jornada is None:
        raise ValueError("Jornada não encontrada para o template")

    # Limpa o período para regeneração idempotente.
    db.query(Escala).filter(Escala.data.between(data_inicio, data_fim)).delete()
    db.flush()

    total = 0
    current = data_inicio
    while current <= data_fim:
        if template == "5x2":
            dias_uteis = (current.weekday() < 5)  # seg–sex
        else:
            dias_uteis = True

        for idx, colab in enumerate(colaboradores):
            if template == "5x2":
                if not dias_uteis:
                    continue
                # Alterna turnos por grupo para cobrir manhã e tarde.
                if len(colaboradores) >= 4:
                    grupo = idx // max(1, len(colaboradores) // 2)
                    nome_jornada = "Manhã" if grupo == 0 else "Tarde"
                    j = db.query(Jornada).filter(Jornada.nome == nome_jornada).first() or jornada
                else:
                    j = jornada
            else:
                # Ciclo 12x36 por colaborador: 2 dias de plantão, 1 de folga.
                offset = idx % 3  # escalona as folgas entre colaboradores
                if (current.toordinal() + offset) % 3 == 2:
                    continue
                # Alterna plantão dia/noite a cada ciclo completo de 3 dias.
                ciclo = (current.toordinal() + offset) // 3
                nome_jornada = "12x36 Dia" if (idx + ciclo) % 2 == 0 else "12x36 Noite"
                j = db.query(Jornada).filter(Jornada.nome == nome_jornada).first() or jornada

            existe = (
                db.query(Escala)
                .filter_by(colaborador_id=colab.id, data=current)
                .first()
            )
            if existe:
                continue
            db.add(Escala(colaborador_id=colab.id, jornada_id=j.id, data=current))
            total += 1

        current += timedelta(days=1)

    db.commit()
    return total
