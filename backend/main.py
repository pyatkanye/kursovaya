
from fastapi import FastAPI, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session, joinedload
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import asyncio
from datetime import datetime, timedelta
from typing import Optional
import secrets
import hashlib
import os

from sensor_simulator import start_sensor_simulator
from database import SessionLocal, get_db
import models
from sqlalchemy.orm import Session


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

app = FastAPI(
    title="Security System API",
    description="Система мониторинга безопасности предприятия",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBasic()

# Хранилище сессий
user_sessions = {}




def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password


def create_session_token() -> str:
    return secrets.token_urlsafe(32)


def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Получение текущего пользователя из сессии"""
    session_token = request.cookies.get("session_token")

    if not session_token or session_token not in user_sessions:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Не авторизован"
        )

    user_id = user_sessions[session_token]
    user = db.query(models.User).filter(models.User.id == user_id).first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден или неактивен"
        )

    return user


#АВТОРИЗАЦИЯ

@app.post("/api/login")
async def login(
        request: Request,
        db: Session = Depends(get_db)
):
    """Вход в систему"""
    # Получаем Basic Auth из заголовка
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Basic "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация",
            headers={"WWW-Authenticate": "Basic"}
        )

    try:
        # Декодируем Base64
        import base64
        auth_decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
        username, password = auth_decoded.split(":", 1)
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный формат авторизации"
        )

    # Ищем пользователя
    user = db.query(models.User).filter(
        models.User.username == username,
        models.User.is_active == True
    ).first()

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль"
        )

    # Создаем сессию
    session_token = create_session_token()
    user_sessions[session_token] = user.id

    response = JSONResponse({
        "message": "Успешный вход",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role
        }
    })

    # Устанавливаем cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        max_age=3600 * 24,
        samesite="lax"
    )

    return response


@app.post("/api/logout")
async def logout(request: Request):
    """Выход из системы"""
    session_token = request.cookies.get("session_token")
    if session_token in user_sessions:
        del user_sessions[session_token]

    response = JSONResponse({"message": "Успешный выход"})
    response.delete_cookie("session_token")
    return response


@app.get("/api/me")
async def get_current_user_info(user: models.User = Depends(get_current_user)):
    """Информация о текущем пользователе"""
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "specialization": user.specialization
    }


# ЗАПУСК СИМУЛЯТОРА

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(start_sensor_simulator())
    print("🚀 Симулятор датчиков запущен в фоновом режиме")


# --- API ENDPOINTS С АВТОРИЗАЦИЕЙ ---

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "security-system"}


# Организации
@app.get("/api/organizations")
async def get_organizations(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    organizations = db.query(models.Organization).all()
    return organizations


# Здания
@app.get("/api/buildings")
async def get_buildings(
    organization_id: Optional[int] = None,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Building)
    if organization_id:
        query = query.filter(models.Building.organization_id == organization_id)
    return query.all()


# Помещения
@app.get("/api/rooms")
async def get_rooms(
    building_id: Optional[int] = None,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Room)
    if building_id:
        query = query.filter(models.Room.building_id == building_id)
    return query.all()


# Датчики
@app.get("/api/sensors")
async def get_sensors(
    room_id: Optional[int] = None,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Sensor)
    if room_id:
        query = query.filter(models.Sensor.room_id == room_id)

    sensors = query.all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "type": s.type,
            "current_value": s.current_value,
            "status": s.status,
            "room_id": s.room_id,
            "normal_min": s.normal_min,
            "normal_max": s.normal_max,
            "critical_min": s.critical_min,
            "critical_max": s.critical_max,
            "last_updated": s.last_updated.isoformat() if s.last_updated else None,
            "is_active": s.is_active
        }
        for s in sensors
    ]


# Устройства
@app.get("/api/devices")
async def get_devices(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    devices = db.query(models.Device).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "type": d.type,
            "status": d.status,
            "power_rating": d.power_rating,
            "current_power": d.current_power,
            "max_power": d.max_power,
            "auto_shutdown": d.auto_shutdown,
            "room_id": d.room_id,
            "responsible_user_id": d.responsible_user_id
        }
        for d in devices
    ]


# Статистика
@app.get("/api/stats")
async def get_stats(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    total_sensors = db.query(models.Sensor).count()
    critical_sensors = db.query(models.Sensor).filter(models.Sensor.status == "critical").count()
    warning_sensors = db.query(models.Sensor).filter(models.Sensor.status == "warning").count()
    total_events = db.query(models.Event).count()
    total_devices = db.query(models.Device).count()
    active_devices = db.query(models.Device).filter(models.Device.status == "on").count()

    return {
        "total_sensors": total_sensors,
        "critical_sensors": critical_sensors,
        "warning_sensors": warning_sensors,
        "normal_sensors": total_sensors - critical_sensors - warning_sensors,
        "total_events": total_events,
        "total_devices": total_devices,
        "active_devices": active_devices
    }


# --- УПРАВЛЕНИЕ С ПРОВЕРКОЙ ПРАВ ---

# Управление устройствами (доступно всем)
@app.get("/api/devices/{device_id}/toggle")
async def toggle_device(
    device_id: int,
    status: str,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    device = db.query(models.Device).filter(models.Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Устройство не найдено")

    old_status = device.status
    device.status = status

    event = models.Event(
        sensor_id=None,
        value=0,
        severity="normal",
        message=f"🔌 {user.full_name}: {device.name} {'включена' if status == 'on' else 'отключена'}"
    )
    db.add(event)
    db.commit()

    return {
        "message": f"Устройство {device.name} {'включено' if status == 'on' else 'отключено'}",
        "old_status": old_status,
        "new_status": status
    }


# Управление датчиками (только для администратора)
@app.get("/api/sensors/{sensor_id}/toggle")
async def toggle_sensor(
    sensor_id: int,
    activate: bool,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администратор может управлять датчиками"
        )

    sensor = db.query(models.Sensor).filter(models.Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Датчик не найден")

    sensor.is_active = activate
    if activate:
        if sensor.type == "temperature":
            sensor.current_value = 22.0
        elif sensor.type == "voltage":
            sensor.current_value = 220.0
        elif sensor.type == "smoke":
            sensor.current_value = 0.5
        elif sensor.type == "water_leak":
            sensor.current_value = 0
        elif sensor.type == "humidity":
            sensor.current_value = 50.0
        elif sensor.type == "pressure":
            sensor.current_value = 1.0
        sensor.status = "normal"
    else:
        sensor.status = "off"

    sensor.last_updated = datetime.utcnow()

    event = models.Event(
        sensor_id=sensor_id,
        value=sensor.current_value,
        severity="normal",
        message=f"🔧 {user.full_name}: Датчик {sensor.name} {'включен' if activate else 'отключен'}"
    )
    db.add(event)
    db.commit()

    return {
        "message": f"Датчик {sensor.name} {'включен' if activate else 'отключен'}",
        "sensor_id": sensor_id,
        "is_active": activate,
        "status": sensor.status,
        "current_value": sensor.current_value
    }


# Сброс всех розеток
@app.get("/api/devices/reset-all")
async def reset_all_devices(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администратор может выполнять сброс"
        )

    sockets = db.query(models.Device).filter(models.Device.type == "socket").all()
    reset_count = 0

    for socket in sockets:
        if socket.status == "off":
            socket.status = "on"
            reset_count += 1

    event = models.Event(
        sensor_id=None,
        value=0,
        severity="normal",
        message=f"🔌 СБРОС: {reset_count} розеток включено ({user.full_name})"
    )
    db.add(event)
    db.commit()

    return {
        "message": f"Включено {reset_count} розеток",
        "reset_count": reset_count
    }


# Тестовые endpoints
@app.get("/test-all-critical")
async def test_all_critical(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администратор может выполнять тесты"
        )

    sensors = db.query(models.Sensor).filter(models.Sensor.is_active == True).all()

    for sensor in sensors:
        if sensor.type == "temperature":
            sensor.current_value = 38.0
        elif sensor.type == "voltage":
            sensor.current_value = 245.0
        elif sensor.type == "smoke":
            sensor.current_value = 8.0
        elif sensor.type == "water_leak":
            sensor.current_value = 1
        elif sensor.type == "humidity":
            sensor.current_value = 85.0
        elif sensor.type == "pressure":
            sensor.current_value = 1.5

        sensor.status = "critical"
        sensor.last_updated = datetime.utcnow()

        event = models.Event(
            sensor_id=sensor.id,
            value=sensor.current_value,
            severity="critical",
            message=f"🔴 ТЕСТ: Критическое состояние {sensor.current_value}"
        )
        db.add(event)

    db.commit()
    return {"message": f"Все {len(sensors)} датчиков в критическом состоянии"}


@app.get("/test-reset-sensors")
async def test_reset_sensors(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администратор может выполнять тесты"
        )

    sensors = db.query(models.Sensor).all()

    for sensor in sensors:
        if sensor.type == "temperature":
            sensor.current_value = 22.0
        elif sensor.type == "voltage":
            sensor.current_value = 220.0
        elif sensor.type == "smoke":
            sensor.current_value = 0.5
        elif sensor.type == "water_leak":
            sensor.current_value = 0
        elif sensor.type == "humidity":
            sensor.current_value = 50.0
        elif sensor.type == "pressure":
            sensor.current_value = 1.0

        sensor.status = "normal"
        sensor.is_active = True
        sensor.last_updated = datetime.utcnow()

    db.commit()
    return {"message": f"Все {len(sensors)} датчиков сброшены"}


# Тест Telegram уведомлений
@app.get("/test-telegram")
async def test_telegram(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Только администратор"
        )

    from notification_service import telegram_notifier

    # Тестовая отправка
    success = await telegram_notifier.test_notification()
    return {"status": "success" if success else "error", "message": "Тест отправлен"}


# --- СТАТИЧЕСКИЕ ФАЙЛЫ ---

# Раздача статики
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# Главная страница - перенаправление
@app.get("/")
async def root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/login.html")
async def serve_login():
    return FileResponse(os.path.join(FRONTEND_DIR, "login.html"))

@app.get("/dashboard.html")
async def serve_dashboard():
    return FileResponse(os.path.join(FRONTEND_DIR, "dashboard.html"))

# Для всех остальных маршрутов фронтенда
@app.get("/{path:path}")
async def serve_frontend(path: str):
    file_path = os.path.join(FRONTEND_DIR, path)
    if os.path.exists(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)