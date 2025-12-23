import asyncio
import random
from datetime import datetime, timedelta
from database import SessionLocal
import models
from notification_service import telegram_notifier


class SensorSimulator:
    def __init__(self):
        self.running = False
        self.update_interval = 10
        self.last_notification_time = {}

    def generate_realistic_value(self, sensor_type, previous_value=None):
        """Генерация реалистичных значений"""
        if sensor_type == "water_leak":
            return 1 if random.random() < 0.005 else 0

        chance = random.random()

        if chance < 0.02:  # 2% критика
            if sensor_type == "temperature":
                return random.choice([random.uniform(0, 15.9), random.uniform(28.1, 40)])
            elif sensor_type == "voltage":
                return random.choice([random.randint(0, 208), random.randint(232, 250)])
            elif sensor_type == "humidity":
                return random.choice([random.randint(0, 38), random.randint(62, 100)])
            elif sensor_type == "smoke":
                return random.randint(7, 20)
            elif sensor_type == "pressure":
                return random.choice([0, random.uniform(1.21, 1.5)])

        elif chance < 0.12:  # 10% предупреждение
            if sensor_type == "temperature":
                return random.choice([random.uniform(16, 17.9), random.uniform(27, 28)])
            elif sensor_type == "voltage":
                return random.choice([random.randint(209, 210), random.randint(230, 231)])
            elif sensor_type == "humidity":
                return random.choice([random.randint(39, 40), random.randint(60, 61)])
            elif sensor_type == "smoke":
                return 6
            elif sensor_type == "pressure":
                return random.choice([0, 1.2])

        # 88% норма
        if sensor_type == "temperature":
            return random.uniform(18, 26)
        elif sensor_type == "voltage":
            return random.randint(210, 230)
        elif sensor_type == "humidity":
            return random.randint(40, 60)
        elif sensor_type == "smoke":
            return random.randint(0, 5)
        elif sensor_type == "pressure":
            return random.uniform(0.1, 1.1)

        return random.uniform(0, 100)

    def determine_status(self, sensor, value):
        """Определение статуса датчика"""
        if not sensor.is_active:
            return "off"

        if sensor.type == "water_leak":
            return "critical" if value == 1 else "normal"

        if sensor.type == "pressure":
            if value == 0 or value >= 1.2:
                return "critical"
            if 0.1 <= value <= 1.1:
                return "normal"
            return "warning"

        if sensor.type == "voltage":
            if value < 209 or value > 231:
                return "critical"
            if 210 <= value <= 230:
                return "normal"
            if (209 <= value < 210) or (230 < value <= 231):
                return "warning"
            return "warning"

        if sensor.type == "temperature":
            if value < 16 or value > 28:
                return "critical"
            if 18 <= value <= 26:
                return "normal"
            if (16 <= value < 18) or (26 < value <= 28):
                return "warning"
            return "warning"

        if sensor.type == "humidity":
            if value < 39 or value > 61:
                return "critical"
            if 40 <= value <= 60:
                return "normal"
            if (39 <= value < 40) or (60 < value <= 61):
                return "warning"
            return "warning"

        if sensor.type == "smoke":
            if value > 6:
                return "critical"
            if 0 <= value <= 5:
                return "normal"
            if value == 6:
                return "warning"
            return "warning"

        return "warning"

    async def should_send_notification(self, sensor_id, severity):
        """Проверка, стоит ли отправлять уведомление"""
        now = datetime.utcnow()
        key = f"{sensor_id}_{severity}"

        if severity == "critical":
            min_interval = timedelta(minutes=5)
        else:
            min_interval = timedelta(minutes=15)

        if key in self.last_notification_time:
            last_time = self.last_notification_time[key]
            if now - last_time < min_interval:
                return False

        self.last_notification_time[key] = now
        return True

    async def update_sensors(self):
        """Обновление значений датчиков"""
        db = SessionLocal()
        try:
            sensors = db.query(models.Sensor).filter(
                models.Sensor.is_active == True
            ).all()

            for sensor in sensors:
                old_value = sensor.current_value
                new_value = self.generate_realistic_value(sensor.type, old_value)
                new_status = self.determine_status(sensor, new_value)

                old_status = sensor.status

                sensor.current_value = new_value
                sensor.status = new_status
                sensor.last_updated = datetime.utcnow()

                if new_value != old_value or new_status != old_status:
                    event = models.Event(
                        sensor_id=sensor.id,
                        value=new_value,
                        severity=new_status,
                        message=f"{sensor.name}: {new_value:.1f} ({new_status})"
                    )
                    db.add(event)

                    if new_status in ["critical", "warning"]:
                        if await self.should_send_notification(sensor.id, new_status):
                            await self.send_notification(sensor, event, db)

            db.commit()
            print(f"📊 Обновлено {len(sensors)} датчиков")

        except Exception as e:
            print(f"❌ Ошибка обновления датчиков: {e}")
            import traceback
            traceback.print_exc()
            db.rollback()
        finally:
            db.close()

    async def send_notification(self, sensor, event, db):
        """Отправка понятных уведомлений"""
        try:
            room = db.query(models.Room).filter(models.Room.id == sensor.room_id).first()
            building = db.query(models.Building).join(models.Room).filter(models.Room.id == sensor.room_id).first()
            organization = db.query(models.Organization).join(models.Building).filter(
                models.Building.id == building.id).first() if building else None

            room_name = room.name if room else "Неизвестно"
            building_name = building.name if building else "Неизвестно"
            org_name = organization.name if organization else "Неизвестно"

            # Форматируем значение
            if sensor.type == "water_leak":
                value_text = "ПРОТЕЧКА" if event.value == 1 else "Норма"
            elif sensor.type == "temperature" or sensor.type == "pressure":
                value_text = f"{event.value:.1f}{self.get_unit(sensor.type)}"
            else:
                value_text = f"{int(event.value)}{self.get_unit(sensor.type)}"

            # Определяем важность
            if event.severity == "critical":
                emoji = "🚨"
                urgency = "КРИТИЧЕСКАЯ СИТУАЦИЯ"
            else:
                emoji = "⚠️"
                urgency = "ПРЕДУПРЕЖДЕНИЕ"

            # Тип датчика на русском
            sensor_types_ru = {
                "temperature": "Температура",
                "voltage": "Напряжение",
                "humidity": "Влажность",
                "smoke": "Задымление",
                "water_leak": "Протечка воды",
                "pressure": "Давление"
            }

            sensor_type_ru = sensor_types_ru.get(sensor.type, sensor.type)

            # Создаем сообщение
            message = (
                f"{emoji} {urgency} - {sensor_type_ru}\n"
                f"Датчик: {sensor.name}\n"
                f"Значение: {value_text}\n"
                f"Местоположение: {room_name} → {building_name}\n"
                f"Время: {datetime.now().strftime('%H:%M:%S')}"
            )

            # Отправляем
            success = await telegram_notifier.send_notification(message)

            # Сохраняем в БД
            notification = models.Notification(
                event_id=event.id,
                user_id=sensor.responsible_user_id,
                message=message,
                status="sent" if success else "failed",
                notification_type="telegram",
                sent_at=datetime.utcnow() if success else None
            )
            db.add(notification)
            db.commit()

            print(f"📱 Уведомление: {sensor.name} - {event.severity}")

        except Exception as e:
            print(f"❌ Ошибка отправки уведомления: {e}")
            import traceback
            traceback.print_exc()

    def get_unit(self, sensor_type):
        """Получение единиц измерения"""
        units = {
            "temperature": "°C",
            "voltage": "В",
            "humidity": "%",
            "smoke": "%",
            "pressure": "атм"
        }
        return units.get(sensor_type, "")

    async def manage_power_safety(self):
        """Автоотключение розеток"""
        db = SessionLocal()
        try:
            voltage_sensors = db.query(models.Sensor).filter(
                models.Sensor.type == "voltage",
                models.Sensor.current_value > 231,
                models.Sensor.status == "critical",
                models.Sensor.is_active == True
            ).all()

            if voltage_sensors:
                devices = db.query(models.Device).filter(
                    models.Device.type == "socket",
                    models.Device.auto_shutdown == True,
                    models.Device.status == "on"
                ).all()

                for device in devices:
                    device.status = "off"
                    event = models.Event(
                        sensor_id=voltage_sensors[0].id,
                        value=voltage_sensors[0].current_value,
                        severity="critical",
                        message=f"АВТООТКЛЮЧЕНИЕ: {device.name} отключена"
                    )
                    db.add(event)

                db.commit()
                print(f"⚡ Автоотключено {len(devices)} розеток")

        except Exception as e:
            print(f"❌ Ошибка автоотключения: {e}")
            db.rollback()
        finally:
            db.close()

    async def run(self):
        """Главный цикл"""
        self.running = True
        print("🚀 Симулятор датчиков запущен")

        while self.running:
            try:
                await self.update_sensors()
                await self.manage_power_safety()
                await asyncio.sleep(self.update_interval)
            except Exception as e:
                print(f"❌ Ошибка: {e}")
                await asyncio.sleep(5)


sensor_simulator = SensorSimulator()


async def start_sensor_simulator():
    try:
        await sensor_simulator.run()
    except Exception as e:
        print(f"❌ Фатальная ошибка: {e}")


if __name__ == "__main__":
    print("🧪 Тестовый запуск...")
    db = SessionLocal()
    try:
        sensor_count = db.query(models.Sensor).count()
        print(f"📊 Датчиков в БД: {sensor_count}")
    finally:
        db.close()