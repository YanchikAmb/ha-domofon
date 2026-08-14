# Домофон

Интеграция Home Assistant: звонок с панели Dahua ASI через Asterisk/SIP Core, открытие двери и журнал проходов.

После установки в мастере указываются IP, логины и пароли — dialplan, WSS и SIP Core прописываются сами.

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=YanchikAmb&repository=ha-domofon&category=integration)

## Установка через HACS

Пока репозиторий не в официальном store HACS — добавляется как **custom repository**.

1. HACS → три точки → **Custom repositories**
2. URL: `https://github.com/YanchikAmb/ha-domofon`
3. Категория: **Integration** → Add
4. HACS → Integrations → **Домофон** → Download
5. Рестарт Home Assistant
6. Настройки → Устройства и службы → Добавить интеграцию → **Домофон**

Либо кнопка «Open your Home Assistant» выше — она сразу открывает этот репозиторий в HACS.

## Что поставить заранее (один раз)

| Что | Зачем |
|---|---|
| Add-on [Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons) | SIP АТС, auto_add → номера 100 (ПК) и 105 (планшет) |
| Add-on NGINX SSL proxy | `wss://домен/sip/ws` (HTTPS обязателен) |
| HACS: [SIP Core](https://github.com/TECH7Fox/sip-hass-card) | popup и зелёная трубка |
| HACS: [Dahua](https://github.com/rroller/dahua) | камера + события AccessControl / DoorStatus |
| HACS: Browser Mod | рингтон на ПК (необязательно) |
| Пользователи HA `admin` и `tablet` | ПК в браузере, планшет Companion |

На панели: SIP-сервер = IP HA, номер **8001**, вызов на **9901**.

В options NGINX SSL proxy: `customize.active: true`, затем рестарт аддона — интеграция кладёт сниппет `/sip/` в `/share`.

## Мастер настройки

- IP панели, логин/пароль CGI
- внутренний IP HA и публичный hostname
- пароль softphone (как в Asterisk auto_add), SIP-пароль 8001, пароль AMI
- камера, notify планшета, пользователи ПК и планшета
- имена проходов: `99:Антон, 101:HA / удалённо`

## Карточка Lovelace

Готовый YAML: [`examples/lovelace.yaml`](examples/lovelace.yaml). Вставить на дашборд вручную (Overview интеграция не трогает).

## Сервисы

- `domofon.unlock` — открыть дверь и сбросить вызов
- `domofon.unlock_keep_call` — открыть, разговор не рвать
- `domofon.hangup` — AMI hangup
- `domofon.simulate_call` — тест UI без панели

## Лицензия

MIT
