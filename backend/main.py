from fastapi import FastAPI, HTTPException, status
import psycopg2
import os
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Platforma Zbiórek API")

DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/zbiorka_db")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Błędne dane wejściowe", "errors": exc.errors()},
    )


class ZbiorkaIn(BaseModel):
    cel: str = Field(..., min_length=3, max_length=255)
    zebrano: float = Field(default=0, ge=0)


class WplataIn(BaseModel):
    darczynca: str = Field(..., min_length=2, max_length=100)
    kwota: float = Field(..., gt=0)


@app.get("/health")
def health():
    try:
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        cur.close()
        conn.close()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Błąd połączenia z bazą: {str(e)}",
        )


@app.get("/api/zbiorki")
def get_zbiorki():
    zbiorki = []
    db_status = "Brak połączenia"
    try:
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        cur.execute("SELECT id, cel, zebrano FROM zbiorki ORDER BY id;")
        rows = cur.fetchall()
        zbiorki = [{"id": r[0], "cel": r[1], "zebrano": float(r[2])} for r in rows]
        db_status = "Połączono z PostgreSQL"
        cur.close()
        conn.close()
    except Exception as e:
        db_status = f"Błąd bazy: {str(e)}"
    return {
        "status_bazy": db_status,
        "zbiorki": zbiorki,
    }


@app.get("/api/zbiorki/{zbiorka_id}")
def get_zbiorka(zbiorka_id: int):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute("SELECT id, cel, zebrano FROM zbiorki WHERE id = %s;", (zbiorka_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zbiórka nie została znaleziona")
    return {"id": row[0], "cel": row[1], "zebrano": float(row[2])}


@app.post("/api/zbiorki", status_code=status.HTTP_201_CREATED)
def create_zbiorka(payload: ZbiorkaIn):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO zbiorki (cel, zebrano) VALUES (%s, %s) RETURNING id, cel, zebrano;",
        (payload.cel, payload.zebrano),
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    return {"id": row[0], "cel": row[1], "zebrano": float(row[2])}


@app.put("/api/zbiorki/{zbiorka_id}")
def update_zbiorka(zbiorka_id: int, payload: ZbiorkaIn):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute(
        "UPDATE zbiorki SET cel = %s, zebrano = %s WHERE id = %s RETURNING id, cel, zebrano;",
        (payload.cel, payload.zebrano, zbiorka_id),
    )
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zbiórka nie została znaleziona")
    return {"id": row[0], "cel": row[1], "zebrano": float(row[2])}


@app.delete("/api/zbiorki/{zbiorka_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_zbiorka(zbiorka_id: int):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute("DELETE FROM zbiorki WHERE id = %s RETURNING id;", (zbiorka_id,))
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zbiórka nie została znaleziona")


@app.get("/api/zbiorki/{zbiorka_id}/wplaty")
def get_wplaty(zbiorka_id: int):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute("SELECT id FROM zbiorki WHERE id = %s;", (zbiorka_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zbiórka nie została znaleziona")
    cur.execute(
        "SELECT id, zbiorka_id, darczynca, kwota, data_wplaty FROM wplaty WHERE zbiorka_id = %s ORDER BY data_wplaty DESC, id DESC;",
        (zbiorka_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    wplaty = [
        {
            "id": r[0],
            "zbiorka_id": r[1],
            "darczynca": r[2],
            "kwota": float(r[3]),
            "data_wplaty": r[4].strftime("%Y-%m-%d %H:%M"),
        }
        for r in rows
    ]
    return {"zbiorka_id": zbiorka_id, "wplaty": wplaty}


@app.post("/api/zbiorki/{zbiorka_id}/wplaty", status_code=status.HTTP_201_CREATED)
def create_wplata(zbiorka_id: int, payload: WplataIn):
    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    cur.execute("SELECT id FROM zbiorki WHERE id = %s;", (zbiorka_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zbiórka nie została znaleziona")
    cur.execute(
        "INSERT INTO wplaty (zbiorka_id, darczynca, kwota) VALUES (%s, %s, %s) RETURNING id, zbiorka_id, darczynca, kwota, data_wplaty;",
        (zbiorka_id, payload.darczynca, payload.kwota),
    )
    row = cur.fetchone()
    cur.execute(
        "UPDATE zbiorki SET zebrano = zebrano + %s WHERE id = %s;",
        (payload.kwota, zbiorka_id),
    )
    conn.commit()
    cur.close()
    conn.close()
    return {
        "id": row[0],
        "zbiorka_id": row[1],
        "darczynca": row[2],
        "kwota": float(row[3]),
        "data_wplaty": row[4].strftime("%Y-%m-%d %H:%M"),
    }
