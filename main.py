from datetime import datetime
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import create_engine, Column, Integer, String, TIMESTAMP
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from pydantic import BaseModel

import shutil
import os


# -------------------------------------------------------------
# CONFIGURACIÓN DE FASTAPI
# -------------------------------------------------------------
app = FastAPI()

# Habilitar carpeta estática para ver imágenes desde /uploads/archivo.jpg
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Habilitar CORS para permitir acceso desde cualquier cliente
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------------------------------------------------
# CONEXIÓN A TU BASE DE DATOS REAL
# -------------------------------------------------------------
DATABASE_URL = "mysql+pymysql://root:desarroll@localhost/imagenes_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


# -------------------------------------------------------------
# MODELO SQLALCHEMY — TABLA REAL: imagenes
# -------------------------------------------------------------
class Foto(Base):
    __tablename__ = "imagenes"  # Tu tabla existente en MariaDB

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(255), nullable=False)
    content_type = Column(String(100))
    uploaded_at = Column(TIMESTAMP, default=datetime.utcnow)


# Crear la tabla si no existe (no borrará tu data existente)
Base.metadata.create_all(bind=engine)


# -------------------------------------------------------------
# ESQUEMA Pydantic para respuestas
# -------------------------------------------------------------
class FotoSchema(BaseModel):
    id: int
    filename: str
    filepath: str
    content_type: Optional[str]
    uploaded_at: Optional[datetime]

    class Config:
        from_attributes = True



# -------------------------------------------------------------
# ENDPOINT: Subir foto
# -------------------------------------------------------------
@app.post("/fotos/")
async def subir_foto(file: UploadFile = File(...)):
    db = SessionLocal()
    try:
        os.makedirs("uploads", exist_ok=True)  # garantizar carpeta uploads

        ruta = f"uploads/{file.filename}"

        # guardar archivo físicamente
        with open(ruta, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        nueva_foto = Foto(
            filename=file.filename,
            filepath=ruta,
            content_type=file.content_type
        )

        db.add(nueva_foto)
        db.commit()
        db.refresh(nueva_foto)

        return {
            "mensaje": "Foto subida correctamente",
            "foto": FotoSchema.from_orm(nueva_foto),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

    finally:
        db.close()


# -------------------------------------------------------------
# ENDPOINT: Listar fotos
# -------------------------------------------------------------
@app.get("/fotos/")
def listar_fotos():
    db = SessionLocal()
    try:
        fotos = db.query(Foto).all()
        return [FotoSchema.from_orm(f) for f in fotos]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

    finally:
        db.close()
