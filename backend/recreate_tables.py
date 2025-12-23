from database import Base, engine
import models

print("🗑️ Удаляем старую базу данных...")
Base.metadata.drop_all(bind=engine)

print("🔄 Создаем новые таблицы со всеми полями...")
Base.metadata.create_all(bind=engine)

print("✅ База данных пересоздана с актуальной структурой!")
print("📊 Теперь в таблицах есть все поля:")
print("   • organizations: description")
print("   • users: phone, specialization, telegram_chat_id")
print("   • sensors: current_value, status, last_updated")
print("   • devices: current_power, max_power, auto_shutdown")