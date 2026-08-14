# Установка

Ставить через **HACS** (custom repository), не копировать папки руками.

Репозиторий: https://github.com/YanchikAmb/ha-domofon

1. HACS → Custom repositories → URL репозитория, категория Integration.
2. Download **Домофон** → рестарт HA.
3. Настройки → Добавить интеграцию → **Домофон**.
4. Заранее: Asterisk (TECH7Fox, auto_add), NGINX SSL (`customize.active`), SIP Core, Dahua (rroller), пользователи ПК и планшета.

Панель: SIP-сервер = IP HA, номер 8001, звонит на 9901.

Карточка проходов: `examples/lovelace.yaml`. Overview интеграция не меняет.

Если объект уже работает на yaml-пакете `conf/domofon.yaml` — интеграцию **не включать**, будет двойной webhook.
