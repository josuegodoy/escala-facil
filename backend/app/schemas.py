"""Schemas Pydantic — payloads de entrada e saída da API."""

from datetime import date, datetime, time as dt_time

from pydantic import BaseModel, ConfigDict, Field


class FuncaoIn(BaseModel):
    nome: str = Field(min_length=2, max_length=80)


class FuncaoOut(FuncaoIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class JornadaIn(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    hora_inicio: dt_time
    hora_fim: dt_time
    horas_diaria: float = 8.0


class JornadaOut(JornadaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class DiaIn(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    numero: int = Field(ge=0, le=6)
    util: bool = True


class DiaOut(DiaIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ColaboradorIn(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    funcao_id: int


class ColaboradorOut(ColaboradorIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    funcao: FuncaoOut


class EscalaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    data: date
    colaborador: ColaboradorOut
    jornada: JornadaOut


class GerarEscalaIn(BaseModel):
    template: str = Field(pattern="^(5x2|12x36)$")
    data_inicio: date
    data_fim: date
    colaborador_ids: list[int] | None = None  # None = todos
    jornada_id: int | None = None  # obrigatório p/ 5x2; padrão Noite p/ 12x36


class EscalaBloco(BaseModel):
    """Bloco exibido no calendário: data + jornada + função do colaborador."""

    data: date
    colaborador_id: int
    colaborador: str
    jornada: str
    funcao: str


class AlertaCobertura(BaseModel):
    """Conflito de cobertura: função sem ninguém em um dia do período."""

    data: date
    funcao: str
    motivo: str


class CalendarioOut(BaseModel):
    inicio: date
    fim: date
    escalas: list[EscalaBloco]
    alertas: list[AlertaCobertura]
