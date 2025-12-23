import asyncio
from database import SessionLocal
import models


TELEGRAM_BOT_TOKEN = "8575388944:AAHTFtanJ7lj0dAcdjD4hvr3IiPLGNa1enQ"


YOUR_CHAT_ID = "565981046"



class TelegramNotifier:
    def __init__(self, bot_token, your_chat_id):
        self.bot_token = bot_token
        self.your_chat_id = your_chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"

    async def send_notification(self, message):
        """Отправка уведомления ТОЛЬКО вам (игнорируем chat_id из БД)"""
        try:
            import requests
            url = f"{self.base_url}/sendMessage"
            payload = {
                'chat_id': self.your_chat_id,  
                'text': message,
                'parse_mode': 'HTML'
            }
            response = requests.post(url, json=payload, timeout=10)

            if response.status_code == 200:
                print(f"✅ Уведомление отправлено вам в Telegram")
                return True
            else:
                print(f"❌ Ошибка Telegram API: {response.status_code}")
                return False

        except ImportError:
            # Если requests не установлен
            print(f"📱 [ЗАГЛУШКА] Уведомление для вас:")
            print(f"   {message}")
            return True
        except Exception as e:
            print(f"❌ Ошибка отправки в Telegram: {e}")
            return False

    async def test_notification(self):
        """Тестовое уведомление ТОЛЬКО вам"""
        test_message = "🔔 ТЕСТ: Система уведомлений работает!\n✅ Все уведомления будут приходить вам"
        return await self.send_notification(test_message)


# ==== ИНИЦИАЛИЗАЦИЯ ====

if TELEGRAM_BOT_TOKEN == "ВАШ_ТОКЕН_БОТА" or YOUR_CHAT_ID == "ВАШ_CHAT_ID":
    print("⚠️  ВНИМАНИЕ: Настройте Telegram!")
    print(f"  Токен бота: {'✅ Установлен' if TELEGRAM_BOT_TOKEN != 'ВАШ_ТОКЕН_БОТА' else '❌ Не настроен'}")
    print(f"  Ваш chat_id: {'❌ Не настроен' if YOUR_CHAT_ID == 'ВАШ_CHAT_ID' else '✅ Установлен'}")
    print("\n  Как настроить:")
    print("  1. Узнайте ваш chat_id через @userinfobot в Telegram")
    print("  2. Замените 'ВАШ_CHAT_ID' на ваш цифровой ID")
    print("  3. Перезапустите систему")


    # Заглушка для тестов
    class MockNotifier:
        async def send_notification(self, message):
            print(f"📱 [ЗАГЛУШКА] Уведомление для вас:")
            print(f"   {message}")
            return True

        async def test_notification(self):
            print("📱 [ЗАГЛУШКА] Тестовое уведомление отправлено вам")
            return True


    telegram_notifier = MockNotifier()
else:
    # Инициализируем с вашими настройками
    telegram_notifier = TelegramNotifier(TELEGRAM_BOT_TOKEN, YOUR_CHAT_ID)
    print(f"✅ Telegram настроен для отправки уведомлений вам")
    print(f"   Токен: {TELEGRAM_BOT_TOKEN[:10]}...")
    print(f"   Ваш chat_id: {YOUR_CHAT_ID}")