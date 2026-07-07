import os
import secrets
from typing import Optional
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# Configuração do Banco de Dados SQLite para Tarefas
DATABASE_URL = "sqlite:///./tarefas.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Inicialização do FastAPI
app = FastAPI(
    title="API de Tarefas",
    description="API para gerenciar uma lista de tarefas (To-Do List) persistente",
    version="1.0.0",
    contact={
        "name": "Lucas Ormond Lobo",
        "email": "lucasormonddev@gmail.com"
    }
)

# Configurações de Autenticação
usuario = "lucas"
senha = "123456"
security = HTTPBasic()

# Modelo do Banco de Dados (SQLAlchemy)
class TarefaDB(Base):
    __tablename__ = "tarefas"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String, index=True)
    descricao = Column(String, nullable=True)
    concluida = Column(Boolean, default=False)

# Modelo de Validação de Dados (Pydantic)
class Tarefa(BaseModel):
    titulo: str
    descricao: Optional[str] = None
    concluida: bool = False

# Cria as tabelas no SQLite caso não existam
Base.metadata.create_all(bind=engine)

# Dependency para obter a sessão do banco
def sessao_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Função de Autenticação
def autenticar_usuario(credentials: HTTPBasicCredentials = Depends(security)):
    is_username_correct = secrets.compare_digest(credentials.username, usuario)
    is_password_correct = secrets.compare_digest(credentials.password, senha)

    if not (is_username_correct and is_password_correct):
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Basic"},
        )

# ENDPOINTS

#LISTAR TAREFAS (Com paginação)
@app.get("/tarefas")
def get_tarefas(
    page: int = 1, 
    size: int = 10,  
    db: Session = Depends(sessao_db),
    credentials: HTTPBasicCredentials = Depends(autenticar_usuario)
):
    if page < 1 or size < 1:
        raise HTTPException(status_code=400, detail="Page ou size com valores inválidos.")
    
    tarefas = db.query(TarefaDB).offset((page - 1) * size).limit(size).all()

    if not tarefas:
        return {"message": "Nenhuma tarefa cadastrada no momento."}
    
    total_tarefas = db.query(TarefaDB).count()

    return {
        "page": page, 
        "size": size, 
        "total": total_tarefas, 
        "tarefas": [
            {
                "id": t.id, 
                "titulo": t.titulo, 
                "descricao": t.descricao, 
                "concluida": t.concluida
            } for t in tarefas
        ]
    }

# ADICIONAR TAREFA (Evita duplicados com o mesmo título)
@app.post("/adiciona")
def post_tarefa(
    tarefa: Tarefa, 
    db: Session = Depends(sessao_db), 
    credentials: HTTPBasicCredentials = Depends(autenticar_usuario)
):
    db_tarefa = db.query(TarefaDB).filter(TarefaDB.titulo == tarefa.titulo).first()
    if db_tarefa:
        raise HTTPException(status_code=400, detail="Uma tarefa com esse título já existe!")
    
    nova_tarefa = TarefaDB(
        titulo=tarefa.titulo, 
        descricao=tarefa.descricao, 
        concluida=tarefa.concluida
    )
    db.add(nova_tarefa)
    db.commit()
    db.refresh(nova_tarefa)

    return {"message": "A tarefa foi criada com sucesso!"}

# ATUALIZAR TAREFA
@app.put("/atualiza/{id_tarefa}")
def put_tarefa(
    id_tarefa: int, 
    tarefa: Tarefa, 
    db: Session = Depends(sessao_db), 
    credentials: HTTPBasicCredentials = Depends(autenticar_usuario)
):
    db_tarefa = db.query(TarefaDB).filter(TarefaDB.id == id_tarefa).first()
    if not db_tarefa:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada no banco de dados.")
    
    db_tarefa.titulo = tarefa.titulo
    db_tarefa.descricao = tarefa.descricao
    db_tarefa.concluida = tarefa.concluida
    
    db.commit()

    return {"message": "Tarefa atualizada com sucesso!"}

# 4. DELETAR TAREFA
@app.delete("/deleta/{id_tarefa}")
def delete_tarefa(
    id_tarefa: int, 
    db: Session = Depends(sessao_db), 
    credentials: HTTPBasicCredentials = Depends(autenticar_usuario)
):
    db_tarefa = db.query(TarefaDB).filter(TarefaDB.id == id_tarefa).first()
    if not db_tarefa:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada no banco de dados.")
    
    db.delete(db_tarefa)
    db.commit()

    return {"message": "Tarefa deletada com sucesso!"}