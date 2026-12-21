# ASTRALGRAM BOT

Закрытый Telegram-бот для управления запасами цифровых активов и запуска их зачисления в AstralGram. Telegram-бот — только административный интерфейс; источником остатков является SQLite-база, а фактическую выдачу обязан подтвердить сервер AstralGram.

## Уже реализовано

- Allowlist администраторов по Telegram ID; владелец по умолчанию `6238695604`.
- Владелец может добавлять/удалять администраторов командами `/addadmin ID` и `/deladmin ID`.
- Категории: `nft_gift`, `nft_username`, `nft_number`, `stars`, `verification`, `ton`, `astralgram_premium`.
- Добавление активов `/addasset CATEGORY ASSET_KEY JSON`.
- Просмотр остатков `/stock` (команда и кнопка панели) и свободных активов `/available`.
- Выдача `/issue ASSET_ID ASTRALGRAM_USER_ID` с атомарным резервированием, журналом и idempotency key.
- Сбой/неопределённый ответ не возвращает актив автоматически в доступный остаток — это защищает от двойной выдачи.
- Docker, непривилегированный пользователь, read-only filesystem, TLS-проверка и секреты только из `.env`.

## Запуск

1. Отзови токен, который ранее был опубликован в чате, через @BotFather (`/revoke`) и создай новый.
2. Скопируй `.env.example` в `.env`, заполни `BOT_TOKEN`. Не коммить `.env`.
3. Для локального запуска: `python -m venv .venv`, `pip install -r requirements.txt`, `python app.py`.
4. Для Docker: `docker compose up -d --build`.

## Контракт AstralGram Server API — требуется реализовать на сервере

Бот намеренно не считает товар выданным только потому, что команда была нажата. Он вызывает:

`POST /internal/astralgram/v1/issue`

Headers:

- `Authorization: Bearer <ASTRALGRAM_API_TOKEN>`
- `Idempotency-Key: <unique key>`

JSON body:

```json
{
  "asset_id": 123,
  "category": "stars",
  "asset_key": "stars-batch-001",
  "payload": {"amount": 100},
  "astralgram_user_id": "456789"
}
```

Успех должен возвращать HTTP 200 и `{"status":"issued","transaction_id":"..."}`. Сервер обязан проверять права, валидировать тип/владение активом, атомарно списывать актив, проверять idempotency key и не выполнять повторную выдачу. Повторный запрос с тем же ключом должен возвращать тот же результат. API должен быть доступен только по HTTPS и защищён отдельным токеном с минимальными правами.

До реализации и подключения этого endpoint выдача фактически не выполняется: бот безопасно откажет и оставит запись для сверки. Особенно важно: этот бот не может сам присвоить Telegram-верификацию, Stars, TON или NFT без соответствующей серверной/Telegram/on-chain логики.

## Категории и формат payload

- `nft_gift`: идентификатор подарка и данные коллекции.
- `nft_username`: collectible username / внутренний asset id.
- `nft_number`: collectible phone number / внутренний asset id.
- `stars`: `{"amount": 100}`.
- `verification`: тип/основание/срок — только если сервер поддерживает законный workflow верификации.
- `ton`: сумма в минимальных единицах и ссылка на подтверждённый перевод; не хранить seed phrase/private key.
- `astralgram_premium`: тариф и срок действия.

Не помещайте приватные ключи, seed-фразы, токены поставщиков или пароли в payload активов.
