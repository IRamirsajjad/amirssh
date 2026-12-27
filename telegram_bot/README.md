# Future Telegram boundary

The desktop release does not start a Telegram bot and does not store a bot token. A future adapter should accept updates through an authorized bot integration, call the same `ListingService`/analytics use cases, and keep credentials in environment variables. It should not introduce a second database or bypass platform rules.
