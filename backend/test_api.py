# test_api.py
import requests
import json

BASE_URL = "http://localhost:8000/api"


def test_api():
    print("🔍 Тестирование API...")
    print("=" * 60)

    # 1. Войдем в систему
    print("1. Тестируем вход...")
    try:
        login_response = requests.post(
            f"{BASE_URL}/login",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Basic " + "YWRtaW46YWRtaW4xMjM="  # admin:admin123 в base64
            }
        )
        print(f"   Статус: {login_response.status_code}")
        if login_response.ok:
            print("   ✅ Вход успешен")
            # Сохраняем куки для следующих запросов
            cookies = login_response.cookies
            session_cookie = cookies.get_dict().get("session_token")
            print(f"   🍪 Session cookie: {session_cookie[:20]}..." if session_cookie else "   ❌ Нет session cookie")
        else:
            print(f"   ❌ Ошибка: {login_response.text}")
            return
    except Exception as e:
        print(f"   ❌ Ошибка соединения: {e}")
        return

    # 2. Тестируем endpoints с авторизацией
    endpoints = [
        "/organizations",
        "/buildings",
        "/rooms",
        "/sensors",
        "/devices",
        "/stats",
        "/me"
    ]

    for endpoint in endpoints:
        print(f"\n2. Тестируем {endpoint}...")
        try:
            response = requests.get(
                f"{BASE_URL}{endpoint}",
                cookies=login_response.cookies
            )
            print(f"   Статус: {response.status_code}")

            if response.ok:
                try:
                    data = response.json()
                    if isinstance(data, list):
                        print(f"   ✅ Данные: {len(data)} записей")
                        if len(data) > 0 and endpoint in ["/organizations", "/buildings", "/rooms"]:
                            print(f"   📝 Пример: {data[0]}")
                    elif isinstance(data, dict):
                        print(f"   ✅ Данные получены")
                        print(f"   📝 Ключи: {list(data.keys())}")
                except:
                    print(f"   ⚠️  Ответ не JSON: {response.text[:100]}...")
            else:
                print(f"   ❌ Ошибка: {response.text}")
        except Exception as e:
            print(f"   ❌ Ошибка соединения: {e}")

    print("\n" + "=" * 60)
    print("📋 РЕЗЮМЕ:")
    print("-" * 60)


if __name__ == "__main__":
    test_api()