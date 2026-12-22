"""Modelos do banco de dados (SQLAlchemy + SQLite)."""

from datetime import date, time as dt_time

from sqlalchemy import Date, Float, ForeignKey, Time, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Funcao(Base):
    """Função/cargo exercido pelos colaboradores (ex.: Enfermeiro, Técnico)."""

    __tablename__ = "funcoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(unique=True)

    colaboradores: Mapped[list["Colaborador"]] = relationship(back_populates="funcao")


class Jornada(Base):
    """Jornada de trabalho (ex.: Manhã 07:00-15:00, Noite 19:00-07:00)."""

    __tablename__ = "jornadas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(unique=True)
    hora_inicio: Mapped[dt_time] = mapped_column(Time)
    hora_fim: Mapped[dt_time] = mapped_column(Time)
    horas_diaria: Mapped[float] = mapped_column(Float, default=8.0)


class Dia(Base):
    """Dia da semana com flag de útil/fim de semana para a geração de escalas."""

    __tablename__ = "dias"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(unique=True)  # segunda, terça, ...
    numero: Mapped[int] = mapped_column()  # 0 = segunda ... 6 = domingo (Python weekday)
    util: Mapped[bool] = mapped_column(default=True)


class Colaborador(Base):
    __tablename__ = "colaboradores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str]
    funcao_id: Mapped[int] = mapped_column(ForeignKey("funcoes.id"))

    funcao: Mapped[Funcao] = relationship(back_populates="colaboradores")
    escalas: Mapped[list["Escala"]] = relationship(back_populates="colaborador")


class Escala(Base):
    """Bloco de escala: um colaborador trabalhando em uma data, na sua jornada."""

    __tablename__ = "escalas"
    __table_args__ = (UniqueConstraint("colaborador_id", "data", name="uq_colab_data"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    colaborador_id: Mapped[int] = mapped_column(ForeignKey("colaboradores.id"))
    jornada_id: Mapped[int] = mapped_column(ForeignKey("jornadas.id"))
    data: Mapped[date] = mapped_column(Date, index=True)

    colaborador: Mapped[Colaborador] = relationship(back_populates="escalas")
    jornada: Mapped[Jornada] = relationship()

    @property
    def created_at(self):  # pragma: no cover
        return None
