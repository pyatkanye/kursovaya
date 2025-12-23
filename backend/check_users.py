# check_users.py
from database import SessionLocal
import models
import hashlib


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def check_users():
    db = SessionLocal()

    print("🔐 ПРОВЕРКА ПОЛЬЗОВАТЕЛЕЙ:")
    print("=" * 50)

    users = db.query(models.User).all()

    for user in users:
        print(f"\n👤 {user.username}:")
        print(f"   ID: {user.id}")
        print(f"   Имя: {user.full_name}")
        print(f"   Роль: {user.role}")
        print(f"   Активен: {user.is_active}")
        print(f"   Хеш пароля: {user.password_hash[:20]}...")

        # Проверяем пароли
        test_passwords = {
            'admin': 'admin123',
            'electric': 'electric123',
            'security': 'security123'
        }

        if user.username in test_passwords:
            test_hash = hash_password(test_passwords[user.username])
            if test_hash == user.password_hash:
                print(f"   ✅ Пароль '{test_passwords[user.username]}' совпадает!")
            else:
                print(f"   ❌ Пароль не совпадает!")
                print(f"   Ожидаемый хеш: {test_hash[:20]}...")

    db.close()
    print("\n" + "=" * 50)

    # Показать правильные логины
    print("\n📋 ДЛЯ ВХОДА ИСПОЛЬЗУЙТЕ:")
    for user in users:
        password = {
            'admin': 'admin123',
            'electric': 'electric123',
            'security': 'security123'
        }.get(user.username, '???')
        print(f"   👤 {user.username} / {password}")


if __name__ == "__main__":
    check_users()