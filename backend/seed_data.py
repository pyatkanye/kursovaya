from database import SessionLocal
import models
from datetime import datetime
import random
import hashlib


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def seed_data():
    db = SessionLocal()

    try:
        print("🎯 Создаем тестовые данные...")

        # 1. ОРГАНИЗАЦИИ
        organizations = [
            models.Organization(
                name="ООО ВОТТАКОЕ",
                address="г. Москва, ул. Пушкина, д. 1",
                contact_phone="+7 (495) 123-45-67",
                description="IT компания, разработка программного обеспечения"
            ),
            models.Organization(
                name="МГТУ им. Баумана",
                address="г. Москва, 2-я Бауманская ул., д. 5",
                contact_phone="+7 (499) 263-60-11",
                description="Технический университет, учебное заведение"
            )
        ]
        db.add_all(organizations)
        db.flush()
        print("✅ Организации созданы")

        # 2. ЗДАНИЯ
        buildings = [
            models.Building(organization_id=1, name="Офисное здание",
                            address="г. Москва, ул. Пушкина, д. 1", floors=5),
            models.Building(organization_id=1, name="Технический корпус",
                            address="г. Москва, ул. Пушкина, д. 1 (во дворе)", floors=2),
            models.Building(organization_id=2, name="Главный учебный корпус",
                            address="г. Москва, 2-я Бауманская ул., д. 5", floors=7),
            models.Building(organization_id=2, name="Лабораторный корпус",
                            address="г. Москва, 2-я Бауманская ул., д. 7", floors=4),
        ]
        db.add_all(buildings)
        db.flush()
        print("✅ Здания созданы")

        # 3. ПОМЕЩЕНИЯ
        rooms = [
            # ООО ВОТТАКОЕ
            models.Room(building_id=1, name="Серверная комната",
                        room_type="server_room", floor=1, area=25.5),
            models.Room(building_id=1, name="Электрощитовая",
                        room_type="electrical_room", floor=1, area=15.0),
            models.Room(building_id=1, name="Офис разработки",
                        room_type="office", floor=2, area=35.0),
            models.Room(building_id=1, name="Переговорная №1",
                        room_type="meeting_room", floor=3, area=20.0),
            models.Room(building_id=2, name="Технический подвал",
                        room_type="basement", floor=-1, area=80.0),
            models.Room(building_id=2, name="Котельная",
                        room_type="boiler_room", floor=1, area=30.0),

            # МГТУ им. Баумана
            models.Room(building_id=3, name="Аудитория 101",
                        room_type="classroom", floor=1, area=60.0),
            models.Room(building_id=3, name="Аудитория 205",
                        room_type="classroom", floor=2, area=55.0),
            models.Room(building_id=3, name="Библиотека",
                        room_type="library", floor=3, area=120.0),
            models.Room(building_id=4, name="Лаборатория электроники",
                        room_type="laboratory", floor=3, area=45.0),
            models.Room(building_id=4, name="Лаборатория химии",
                        room_type="laboratory", floor=2, area=50.0),
            models.Room(building_id=4, name="Серверная кафедры",
                        room_type="server_room", floor=5, area=20.0),
        ]
        db.add_all(rooms)
        db.flush()
        print("✅ Помещения созданы")

        # 4. ПОЛЬЗОВАТЕЛИ (с паролями)
        users = [
            models.User(
                username="admin",
                password_hash=hash_password("admin123"),
                full_name="Главный администратор",
                role="admin",
                phone="+79160000001",
                telegram_chat_id="YOUR_CHAT_ID_1",  # Замените на реальный
                specialization="system_admin"
            ),
            models.User(
                username="electric",
                password_hash=hash_password("electric123"),
                full_name="Иванов А.С. - Главный электрик",
                role="responsible",
                phone="+79160000002",
                telegram_chat_id="YOUR_CHAT_ID_2",  # Замените на реальный
                specialization="electric"
            ),
            models.User(
                username="security",
                password_hash=hash_password("security123"),
                full_name="Петрова М.И. - Инженер безопасности",
                role="responsible",
                phone="+79160000003",
                telegram_chat_id="YOUR_CHAT_ID_3",  # Замените на реальный
                specialization="safety"
            ),
        ]
        db.add_all(users)
        db.flush()
        print("✅ Пользователи созданы")

        # 5. ДАТЧИКИ (с правильными значениями для water_leak)
        sensor_configs = {
            "temperature": {"normal": (18, 26), "critical": (0, 40), "unit": "°C"},
            "voltage": {"normal": (210, 230), "critical": (0, 250), "unit": "V"},
            "humidity": {"normal": (40, 60), "critical": (0, 100), "unit": "%"},
            "smoke": {"normal": (0, 5), "critical": (6, 100), "unit": "%"},
            "water_leak": {"normal": (0, 0), "critical": (1, 1), "unit": ""},
            "pressure": {"normal": (0.1, 1.1), "critical": (0, 2.0), "unit": "атм"}
        }

        sensors = []
        sensor_id = 1

        for room in rooms:
            for sensor_type, config in sensor_configs.items():
                # Для water_leak устанавливаем 0 (не протечка)
                current_value = 0 if sensor_type == "water_leak" else (
                                                                              config["normal"][0] + config["normal"][
                                                                          1]) / 2

                sensors.append(models.Sensor(
                    id=sensor_id,
                    room_id=room.id,
                    name=f"{sensor_type.capitalize()} датчик #{sensor_id}",
                    type=sensor_type,
                    normal_min=config["normal"][0],
                    normal_max=config["normal"][1],
                    critical_min=config["critical"][0],
                    critical_max=config["critical"][1],
                    current_value=current_value,  # Для water_leak = 0
                    status="normal",
                    is_active=True,
                    responsible_user_id=random.choice([2, 3]) if room.id <= 6 else random.choice([2, 3])
                ))
                sensor_id += 1

        db.add_all(sensors)
        print(f"✅ Датчики созданы: {len(sensors)} шт")

        # 6. УМНЫЕ РОЗЕТКИ
        devices = [
            models.Device(
                room_id=1,
                name="Розетка серверной стойки #1",
                type="socket",
                status="on",
                power_rating=2000,
                current_power=850,
                max_power=2500,
                auto_shutdown=True,
                responsible_user_id=2
            ),
            models.Device(
                room_id=1,
                name="Розетка серверной стойки #2",
                type="socket",
                status="on",
                power_rating=2000,
                current_power=920,
                max_power=2500,
                auto_shutdown=True,
                responsible_user_id=2
            ),
            models.Device(
                room_id=10,
                name="Розетка лабораторного стола",
                type="socket",
                status="on",
                power_rating=1500,
                current_power=1100,
                max_power=2000,
                auto_shutdown=True,
                responsible_user_id=3
            ),
        ]
        db.add_all(devices)
        print("✅ Умные розетки созданы")

        # 7. ПРАВИЛА УВЕДОМЛЕНИЙ
        rules = [
            models.NotificationRule(
                name="Критическое напряжение",
                sensor_type="voltage",
                condition="value > 240",
                severity="critical",
                message_template="⚡ КРИТИЧЕСКОЕ НАПРЯЖЕНИЕ {value}В\n📍 {sensor_name}\n🚨 Автоотключение розеток",
                user_specialization="electric",
                priority=1
            ),
            models.NotificationRule(
                name="Пожарная тревога",
                sensor_type="smoke",
                condition="value > 5",
                severity="critical",
                message_template="🔥 ПОЖАРНАЯ ТРЕВОГА\n📍 {sensor_name}: {value}%\n🚨 Немедленно проверьте помещение",
                user_specialization="safety",
                priority=1
            ),
            models.NotificationRule(
                name="Протечка воды",
                sensor_type="water_leak",
                condition="value == 1",
                severity="critical",
                message_template="💧 ПРОТЕЧКА ВОДЫ\n📍 {sensor_name}\n🔧 Срочная проверка required",
                user_specialization="electric",
                priority=1
            ),
            models.NotificationRule(
                name="Перегрев оборудования",
                sensor_type="temperature",
                condition="value > 35",
                severity="critical",
                message_template="🌡️ ПЕРЕГРЕВ ОБОРУДОВАНИЯ\n📍 {sensor_name}: {value}°C\n⚠️ Риск выхода из строя",
                user_specialization="safety",
                priority=2
            ),
        ]
        db.add_all(rules)
        print("✅ Правила уведомлений созданы")

        db.commit()
        print("\n" + "=" * 60)
        print("🎉 СИСТЕМА ГОТОВА К РАБОТЕ!")
        print("=" * 60)
        print("\n🔑 ДАННЫЕ ДЛЯ ВХОДА:")
        print("   Администратор: admin / admin123")
        print("   Электрик: electric / electric123")
        print("   Инженер безопасности: security / security123")
        print("\n⚠️  ВАЖНО: Замените YOUR_CHAT_ID_* на реальные Telegram chat_id")
        print("   в файле notification_service.py")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        db.rollback()
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()