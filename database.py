import sqlite3
from datetime import datetime
from typing import List, Dict, Optional
import json

DB_NAME = "leads.db"


def get_db():
    """Подключение к БД"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Чтобы возвращать словари
    return conn


def init_db():
    """Создание таблиц при первом запуске"""
    conn = get_db()
    cursor = conn.cursor()

    # Таблица заявок
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            comment TEXT,
            updated_at TEXT
        )
    ''')

    # Таблица для истории изменений
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lead_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id INTEGER,
            action TEXT,
            old_status TEXT,
            new_status TEXT,
            changed_at TEXT,
            FOREIGN KEY (lead_id) REFERENCES leads (id)
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ База данных инициализирована")


def create_lead(name: str, phone: str) -> Dict:
    """Создание новой заявки"""
    conn = get_db()
    cursor = conn.cursor()

    now = datetime.now().isoformat()

    cursor.execute('''
        INSERT INTO leads (name, phone, created_at, status, updated_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (name, phone, now, 'new', now))

    lead_id = cursor.lastrowid

    # Записываем в историю
    cursor.execute('''
        INSERT INTO lead_history (lead_id, action, changed_at)
        VALUES (?, ?, ?)
    ''', (lead_id, 'created', now))

    conn.commit()

    # Возвращаем созданную заявку
    cursor.execute('SELECT * FROM leads WHERE id = ?', (lead_id,))
    lead = dict(cursor.fetchone())

    conn.close()
    return lead


def get_all_leads(status: Optional[str] = None) -> List[Dict]:
    """Получение всех заявок с фильтрацией по статусу"""
    conn = get_db()
    cursor = conn.cursor()

    if status:
        cursor.execute('SELECT * FROM leads WHERE status = ? ORDER BY id DESC', (status,))
    else:
        cursor.execute('SELECT * FROM leads ORDER BY id DESC')

    leads = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return leads


def get_lead_by_id(lead_id: int) -> Optional[Dict]:
    """Получение одной заявки по ID"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM leads WHERE id = ?', (lead_id,))
    lead = cursor.fetchone()
    conn.close()
    return dict(lead) if lead else None


def update_lead_status(lead_id: int, new_status: str) -> Optional[Dict]:
    """Обновление статуса заявки"""
    conn = get_db()
    cursor = conn.cursor()

    # Получаем старый статус
    cursor.execute('SELECT status FROM leads WHERE id = ?', (lead_id,))
    old = cursor.fetchone()

    if not old:
        conn.close()
        return None

    old_status = old['status']
    now = datetime.now().isoformat()

    # Обновляем статус
    cursor.execute('''
        UPDATE leads 
        SET status = ?, updated_at = ?
        WHERE id = ?
    ''', (new_status, now, lead_id))

    # Записываем историю
    cursor.execute('''
        INSERT INTO lead_history (lead_id, action, old_status, new_status, changed_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (lead_id, 'status_change', old_status, new_status, now))

    conn.commit()

    # Возвращаем обновлённую заявку
    cursor.execute('SELECT * FROM leads WHERE id = ?', (lead_id,))
    lead = dict(cursor.fetchone())

    conn.close()
    return lead


def get_stats() -> Dict:
    """Получение статистики"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) as total FROM leads')
    total = cursor.fetchone()['total']

    cursor.execute('SELECT COUNT(*) as new FROM leads WHERE status = "new"')
    new = cursor.fetchone()['new']

    cursor.execute('SELECT COUNT(*) as processed FROM leads WHERE status = "processed"')
    processed = cursor.fetchone()['processed']

    # Дополнительная статистика
    cursor.execute('''
        SELECT DATE(created_at) as date, COUNT(*) as count
        FROM leads
        GROUP BY DATE(created_at)
        ORDER BY date DESC
        LIMIT 7
    ''')
    daily = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return {
        "total": total,
        "new": new,
        "processed": processed,
        "daily": daily
    }


def get_lead_history(lead_id: int) -> List[Dict]:
    """История изменений заявки"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM lead_history 
        WHERE lead_id = ? 
        ORDER BY changed_at DESC
    ''', (lead_id,))
    history = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return history


def delete_lead(lead_id: int) -> bool:
    """Удаление заявки (мягкое удаление)"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('UPDATE leads SET status = "deleted" WHERE id = ?', (lead_id,))
    conn.commit()

    affected = cursor.rowcount
    conn.close()

    return affected > 0


# Инициализируем БД при первом импорте
init_db()