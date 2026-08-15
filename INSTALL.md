# Установка

Полная инструкция — в [README](README.md). Здесь порядок без лишнего.

## 1. Сначала вручную (интеграция это не ставит)

1. HTTPS на HA (домен + сертификат).
2. Add-on **Asterisk** (TECH7Fox): Configuration — `ami_password`, `auto_add: true`, `auto_add_secret`, `video_support: false`, сертификат из `/ssl/`. Start. Нужны номера **100** и **105** (auto_add по person). Подробно в README.
3. Add-on **NGINX SSL proxy**: домен, `customize.active: true`.
4. HACS: **SIP Core**, **Dahua** (rroller). По желанию Browser Mod.
5. Dahua: добавить панель, должна быть камера.
6. Пользователи HA для ПК (браузер) и планшета (Companion).
7. На панели: SIP-сервер = IP HA, номер **8001**, вызов на **9901**.

## 2. Потом Домофон

HACS → Custom repositories → `https://github.com/YanchikAmb/ha-domofon` → Integration → Download → рестарт → Добавить интеграцию **Домофон**.

Пароли в мастере = auto_add Asterisk, SIP 8001 на панели, AMI.

После мастера: рестарт NGINX SSL proxy (подхватит `/share/nginx_proxy_default_sip.conf`).

Карточка проходов: `examples/lovelace.yaml`. Overview не меняется.

Если объект уже на yaml-пакете `conf/domofon.yaml` — интеграцию не включать (двойной webhook).
