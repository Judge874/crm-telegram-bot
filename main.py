from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List
import json
import os

app = FastAPI()

# Файл для хранения заявок
LEADS_FILE = "leads.json"


# Модель для валидации входящих данных
class LeadCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Имя не может быть пустым")
    phone: str = Field(..., min_length=1, description="Телефон не может быть пустым")


# Модель для ответа (с датой)
class LeadResponse(LeadCreate):
    created_at: str


# Загружаем существующие заявки из файла
def load_leads():
    if os.path.exists(LEADS_FILE):
        with open(LEADS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


# Сохраняем заявки в файл
def save_leads(leads):
    with open(LEADS_FILE, "w", encoding="utf-8") as f:
        json.dump(leads, f, ensure_ascii=False, indent=2)


# POST /lead - создание заявки
@app.post("/lead", response_model=LeadResponse)
async def create_lead(lead: LeadCreate):
    # Добавляем время создания
    lead_data = {
        "name": lead.name,
        "phone": lead.phone,
        "created_at": datetime.now().isoformat()
    }

    # Загружаем существующие, добавляем новую, сохраняем
    leads = load_leads()
    leads.append(lead_data)
    save_leads(leads)

    return lead_data


# GET /leads - получение всех заявок
@app.get("/leads", response_model=List[LeadResponse])
async def get_leads():
    return load_leads()


# Корневой эндпоинт для проверки
@app.get("/")
async def root():
    return {"message": "API заявок работает. Используй POST /lead и GET /leads"}