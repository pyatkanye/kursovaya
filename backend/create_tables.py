from database import engine, Base
from models import *

if __name__ == "__main__":
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Таблицы базы данных созданы успешно!")
        print("📊 Созданные таблицы:")
        tables = [
            "🏢 organizations",
            "🏛️ buildings",
            "🚪 rooms",
            "👤 users",
            "🌡️ sensors",
            "📅 events",
            "💡 devices",
            "📋 notification_rules",
            "🔔 notifications"
        ]
        for table in tables:
            print(f"   {table}")
    except Exception as e:
        print(f"❌ Ошибка создания таблиц: {e}")