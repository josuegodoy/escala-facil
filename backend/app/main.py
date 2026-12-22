"""API principal — FastAPI (rotas, calendário e alertas de cobertura)."""

from datetime import date, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .database import get_db, init_db
from .generator import gerar_escalas
from .models import Colaborador, Dia, Escala, Funcao, Jornada
from .schemas import (
    CalendarioOut,
    ColaboradorIn,
    ColaboradorOut,
    DiaIn,
    DiaOut,
    EscalaBloco,
    EscalaOut,
    FuncaoIn,
    FuncaoOut,
    GerarEscalaIn,
    JornadaIn,
    JornadaOut,
)
from .seed import seed_if_empty

app = FastAPI(title="Sistema de Escalas", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    db = next(get_db())
    try:
        seed_if_empty(db)
    finally:
        db.close()


# ---------------------------------------------------------------- CRUD ----

@app.get("/api/funcoes", response_model=list[FuncaoOut])
def listar_funcoes(db: Session = Depends(get_db)):
    return db.query(Funcao).order_by(Funcao.nome).all()


@app.post("/api/funcoes", response_model=FuncaoOut, status_code=201)
def criar_funcao(payload: FuncaoIn, db: Session = Depends(get_db)):
    if db.query(Funcao).filter_by(nome=payload.nome).first():
        raise HTTPException(409, "Função já cadastrada")
    funcao = Funcao(nome=payload.nome)
    db.add(funcao)
    db.commit()
    db.refresh(funcao)
    return funcao


@app.delete("/api/funcoes/{funcao_id}", status_code=204)
def excluir_funcao(funcao_id: int, db: Session = Depends(get_db)):
    funcao = db.get(Funcao, funcao_id)
    if not funcao:
        raise HTTPException(404, "Função não encontrada")
    if funcao.colaboradores:
        raise HTTPException(409, "Função possui colaboradores")
    db.delete(funcao)
    db.commit()


@app.get("/api/jornadas", response_model=list[JornadaOut])
def listar_jornadas(db: Session = Depends(get_db)):
    return db.query(Jornada).order_by(Jornada.hora_inicio).all()


@app.post("/api/jornadas", response_model=JornadaOut, status_code=201)
def criar_jornada(payload: JornadaIn, db: Session = Depends(get_db)):
    if db.query(Jornada).filter_by(nome=payload.nome).first():
        raise HTTPException(409, "Jornada já cadastrada")
    jornada = Jornada(**payload.model_dump())
    db.add(jornada)
    db.commit()
    db.refresh(jornada)
    return jornada


@app.get("/api/dias", response_model=list[DiaOut])
def listar_dias(db: Session = Depends(get_db)):
    return db.query(Dia).order_by(Dia.numero).all()


@app.post("/api/dias", response_model=DiaOut, status_code=201)
def criar_dia(payload: DiaIn, db: Session = Depends(get_db)):
    if db.query(Dia).filter_by(nome=payload.nome).first():
        raise HTTPException(409, "Dia já cadastrado")
    dia = Dia(**payload.model_dump())
    db.add(dia)
    db.commit()
    db.refresh(dia)
    return dia


@app.get("/api/colaboradores", response_model=list[ColaboradorOut])
def listar_colaboradores(db: Session = Depends(get_db)):
    return db.query(Colaborador).order_by(Colaborador.nome).all()


@app.post("/api/colaboradores", response_model=ColaboradorOut, status_code=201)
def criar_colaborador(payload: ColaboradorIn, db: Session = Depends(get_db)):
    if not db.get(Funcao, payload.funcao_id):
        raise HTTPException(422, "Função não encontrada")
    colab = Colaborador(nome=payload.nome, funcao_id=payload.funcao_id)
    db.add(colab)
    db.commit()
    db.refresh(colab)
    return colab


@app.delete("/api/colaboradores/{colaborador_id}", status_code=204)
def excluir_colaborador(colaborador_id: int, db: Session = Depends(get_db)):
    colab = db.get(Colaborador, colaborador_id)
    if not colab:
        raise HTTPException(404, "Colaborador não encontrado")
    db.delete(colab)
    db.commit()


# ------------------------------------------------------------- Escalas ----

@app.get("/api/escalas", response_model=list[EscalaOut])
def listar_escalas(
    data_inicio: date = Query(default=None),
    data_fim: date = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Escala)
    if data_inicio:
        q = q.filter(Escala.data >= data_inicio)
    if data_fim:
        q = q.filter(Escala.data <= data_fim)
    return q.order_by(Escala.data, Escala.colaborador_id).all()


@app.post("/api/escalas/gerar")
def gerar(payload: GerarEscalaIn, db: Session = Depends(get_db)):
    try:
        total = gerar_escalas(
            db,
            template=payload.template,
            data_inicio=payload.data_inicio,
            data_fim=payload.data_fim,
            colaborador_ids=payload.colaborador_ids,
            jornada_id=payload.jornada_id,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"criadas": total}


@app.delete("/api/escalas")
def limpar_escalas(
    data_inicio: date = Query(...),
    data_fim: date = Query(...),
    db: Session = Depends(get_db),
):
    total = (
        db.query(Escala)
        .filter(Escala.data.between(data_inicio, data_fim))
        .delete()
    )
    db.commit()
    return {"removidas": total}


# ------------------------------------------------------------ Calendário --

@app.get("/api/calendario", response_model=CalendarioOut)
def calendario(
    semanas: int = Query(default=3, ge=1, le=8, description="Semanas a exibir (1 = só a atual)"),
    db: Session = Depends(get_db),
):
    """Calendário da semana atual + semanas seguintes (padrão: 3 semanas = 21 dias).

    Retorna blocos (data, jornada, função) e alertas de cobertura: funções
    sem nenhum colaborador escalado em dias úteis do período.
    """
    hoje = date.today()
    inicio = hoje - timedelta(days=hoje.weekday())  # segunda-feira
    fim = inicio + timedelta(weeks=semanas) - timedelta(days=1)

    escalas = (
        db.query(Escala)
        .filter(Escala.data.between(inicio, fim))
        .order_by(Escala.data)
        .all()
    )
    blocos = [
        EscalaBloco(
            data=e.data,
            colaborador_id=e.colaborador.id,
            colaborador=e.colaborador.nome,
            jornada=e.jornada.nome,
            funcao=e.colaborador.funcao.nome,
        )
        for e in escalas
    ]

    # Alertas de cobertura: em dias úteis, cada função com ao menos um
    # colaborador cadastrado precisa de ao menos uma escala por dia.
    funcoes_com_pessoal = (
        db.query(Funcao)
        .join(Colaborador, Colaborador.funcao_id == Funcao.id)
        .distinct()
        .all()
    )
    escalado = {(b.data, b.funcao) for b in blocos}
    alertas = []
    dia = inicio
    while dia <= fim:
        if dia.weekday() < 5:  # dias úteis
            for funcao in funcoes_com_pessoal:
                if (dia, funcao.nome) not in escalado:
                    alertas.append(
                        {
                            "data": dia,
                            "funcao": funcao.nome,
                            "motivo": "Nenhum colaborador escalado neste dia",
                        }
                    )
        dia += timedelta(days=1)

    return CalendarioOut(inicio=inicio, fim=fim, escalas=blocos, alertas=alertas)


# ------------------------------------------------------ Frontend (estático)

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
