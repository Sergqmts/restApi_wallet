# Wallet API

REST API для работы с кошельками пользователей.

## Запуск

```bash
docker-compose up --build
```

## API Endpoints

- `POST /api/v1/wallets` - создать кошелёк
- `GET /api/v1/wallets/{wallet_id}` - получить баланс
- `POST /api/v1/wallets/{wallet_id}/operation` - операция (DEPOSIT/WITHDRAW)

## Запуск тестов

```bash
# Создать БД для тестов
createdb wallet_test_db

# Запустить тесты
pytest tests/
```