from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import List, Optional
import database as db

app = FastAPI(title="CRM Заявки API", version="2.0")


# Модели данных
class LeadCreate(BaseModel):
    name: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=6)

    @validator('name')
    def name_not_empty(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Имя не может быть пустым')
        return v.strip()

    @validator('phone')
    def phone_valid(cls, v):
        v = v.strip()
        if len(v) < 6:
            raise ValueError('Телефон должен содержать минимум 6 символов')
        return v


class LeadResponse(BaseModel):
    id: int
    name: str
    phone: str
    created_at: str
    status: str
    updated_at: Optional[str] = None


class LeadUpdate(BaseModel):
    status: str = Field(..., pattern='^(new|processed|deleted)$')  # ← ЗДЕСЬ pattern вместо regex


def format_date(date_str: str) -> str:
    """Форматирует дату из ISO в красивый вид"""
    if not date_str:
        return ""
    dt = datetime.fromisoformat(date_str)
    return dt.strftime("%d.%m.%Y %H:%M")


# Эндпоинты
@app.post("/lead", response_model=LeadResponse)
async def create_lead(lead: LeadCreate):
    """Создание новой заявки"""
    new_lead = db.create_lead(lead.name, lead.phone)

    # Форматируем дату для ответа
    new_lead["created_at"] = format_date(new_lead["created_at"])
    if new_lead.get("updated_at"):
        new_lead["updated_at"] = format_date(new_lead["updated_at"])

    return new_lead


@app.get("/leads", response_model=List[LeadResponse])
async def get_leads(status: Optional[str] = Query(None, pattern='^(new|processed|deleted)$')):
    """Получение всех заявок (с фильтрацией по статусу)"""
    leads = db.get_all_leads(status)

    # Форматируем даты
    for lead in leads:
        lead["created_at"] = format_date(lead["created_at"])
        if lead.get("updated_at"):
            lead["updated_at"] = format_date(lead["updated_at"])

    return leads


@app.get("/lead/{lead_id}", response_model=LeadResponse)
async def get_lead(lead_id: int):
    """Получение одной заявки по ID"""
    lead = db.get_lead_by_id(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    lead["created_at"] = format_date(lead["created_at"])
    if lead.get("updated_at"):
        lead["updated_at"] = format_date(lead["updated_at"])

    return lead


@app.put("/lead/{lead_id}")
async def update_lead(lead_id: int, update: LeadUpdate):
    """Обновление статуса заявки"""
    lead = db.update_lead_status(lead_id, update.status)
    if not lead:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    return {"message": f"Статус заявки #{lead_id} изменён на {update.status}"}


@app.get("/stats")
async def get_stats():
    """Расширенная статистика"""
    return db.get_stats()


@app.get("/lead/{lead_id}/history")
async def get_history(lead_id: int):
    """История изменений заявки"""
    history = db.get_lead_history(lead_id)
    if not history:
        raise HTTPException(status_code=404, detail="История не найдена")

    for item in history:
        if item.get("changed_at"):
            item["changed_at"] = format_date(item["changed_at"])

    return history


@app.delete("/lead/{lead_id}")
async def delete_lead(lead_id: int):
    """Удаление заявки"""
    deleted = db.delete_lead(lead_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    return {"message": f"Заявка #{lead_id} удалена"}


@app.get("/")
async def root():
    return {
        "message": "CRM API v2.0 с базой данных",
        "endpoints": {
            "leads": "/leads",
            "create": "/lead (POST)",
            "stats": "/stats",
            "docs": "/docs"
        }
    }