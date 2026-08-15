# Домофон

Звонок с панели Dahua ASI в Home Assistant: popup SIP, открытие двери, журнал проходов.

**Интеграция не ставит Asterisk, SIP Core, Dahua и NGINX.** Это только мастер и связка. Сначала ставятся зависимости ниже, потом HACS → Домофон.

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=YanchikAmb&repository=ha-domofon&category=integration)

---

## Что должно быть установлено заранее

Без этого мастер Домофона бесполезен: он не качает аддоны и не регистрирует SIP-номера.

### Обязательно

| Что | Где взять | Зачем |
|---|---|---|
| Home Assistant OS / Supervised, **HTTPS** с нормальным сертификатом | свой домен | SIP в браузере идёт по `wss://…/sip/ws`, по HTTP не заведётся |
| Add-on **[Asterisk](https://github.com/TECH7Fox/asterisk-hass-addons)** (TECH7Fox) | Supervisor → Add-on Store → репозиторий TECH7Fox | АТС: панель 8001 звонит на 9901, трубки 100 (ПК) и 105 (планшет) |
| Add-on **NGINX Home Assistant SSL proxy** (официальный) | Supervisor → Add-on Store | прокси `/sip/` на Asterisk HTTP 8090 |
| HACS | [hacs.xyz](https://hacs.xyz) | дальше SIP Core, Dahua, этот репозиторий |
| **[SIP Core](https://github.com/TECH7Fox/sip-hass-card)** | HACS → Integration | зелёная трубка и popup вызова |
| **[Dahua](https://github.com/rroller/dahua)** (rroller) | HACS → Integration | камера + события AccessControl / DoorStatus |
| Пользователи HA для ПК и планшета | Настройки → Пользователи | SIP Core вешает 100/105 на их ID |
| Companion на планшете | приложение HA | входящий notify / рингтон на планшете |

### По желанию

| Что | Зачем |
|---|---|
| HACS: **Browser Mod** | рингтон на ПК в браузере |
| Lovelace-карточка из `examples/lovelace.yaml` | дверь и журнал проходов на дашборде (Overview интеграция **не** трогает) |

---

## Asterisk — установка и настройки

Интеграция **не меняет** вкладку Configuration аддона. Её заполняешь ты. Потом Домофон допишет dialplan в `custom/`.

### 1. Поставить аддон

1. Supervisor → Add-on Store → три точки → **Repositories**  
   `https://github.com/TECH7Fox/asterisk-hass-addons`
2. Install **Asterisk** (TECH7Fox). Не путать с другими PBX.
3. Открой **Configuration** и сохрани так:

```yaml
ami_password: AmiSecret123        # свой пароль, тот же в мастере Домофона
auto_add: true
auto_add_secret: HaSipSecret123   # пароль трубок 100/105, тот же в мастере
video_support: false
register_ingress_entry: true
generate_ssl_cert: false          # true только если в /ssl нет сертификата
certfile: fullchain.pem
keyfile: privkey.pem
mailbox: false
log_level: info
```

| Поле | Нужно для Домофона |
|---|---|
| **ami_password** | обязательно. Пользователь AMI = `admin`, порт `5038`. Сброс вызова идёт через AMI |
| **auto_add** | `true`. Для каждого **person** в HA создаётся SIP-номер с 100, 101, 102… |
| **auto_add_secret** | один пароль на все auto_add-трубки. В мастере — «пароль softphone 100/105» |
| **video_support** | `false`. Картинка с камеры Dahua, не SIP-видео |
| **generate_ssl_cert** | `false`, если сертификат уже лежит в `/ssl/` (Let's Encrypt / NGINX). Иначе `true` |
| **certfile / keyfile** | `fullchain.pem` и `privkey.pem` из `/ssl/` |

Остальное (mailbox, sounds) не нужно.

4. **Start** аддона. Он в host-сети: панель стучится на **IP HA, UDP 5060**.

### 2. Номера, которые ждёт Домофон

Dialplan звонит на **100 (ПК) и 105 (планшет)**. Они должны существовать.

`auto_add` нумерует **person** по порядку: первый = 100, второй = 101, … шестой = 105.

- Если person мало, **105 не появится** — планшет не зазвонит по SIP.
- Кто какой номер: файл  
  `/addon_configs/<id>_asterisk/asterisk/default/pjsip_default.conf`  
  (или `sip_default.conf`).

Нужны person в HA хотя бы на ПК и на планшет; чтобы был номер 105 — шесть person либо поправь соответствие в том файле. Пароль у 100 и 105 = `auto_add_secret`.

Панель **8001** auto_add не создаёт — её пропишет интеграция.

### 3. Что Домофон пишет сам (после мастера)

В `/addon_configs/<id>_asterisk/asterisk/custom/`:

| Файл | Содержание |
|---|---|
| `extensions.conf` | вход **9901** → webhook + `Dial(PJSIP/100&PJSIP/105)` |
| `pjsip_custom.conf` | endpoint панели **8001** |
| `manager.conf` | AMI `admin` + твой `ami_password` |
| `http.conf` | HTTP/WSS на **8090** (NGINX `/sip/` → сюда) |

Если папки аддона нет — копия в `/config/asterisk_domofon`, копируй в `custom/` руками.

**После мастера обязателен рестарт аддона Asterisk** (custom подхватывается на старте). Потом рестарт NGINX SSL proxy.

### 4. Проверка

В аддоне Asterisk → STDIN / CLI:

```text
pjsip show endpoints
```

Должны быть **100**, **105**, **8001**. 100 и 105 — `Avail` когда SIP Core открыт под теми пользователями HA. 8001 — `Avail`, когда панель зарегистрировалась.

---

## NGINX SSL proxy — как поставить

1. Supervisor → Add-on Store → **NGINX Home Assistant SSL proxy** → Install → Start.
2. В options: домен, сертификат, и обязательно:

```yaml
customize:
  active: true
```

3. Рестарт аддона **после** мастера Домофона: интеграция кладёт сниппет `/share/nginx_proxy_default_sip.conf` (`location /sip/` → `172.30.32.1:8090`).
4. Публичный hostname в мастере = тот же домен, без `https://`. Пример: `diamond11.hassio.by` → WSS будет `wss://diamond11.hassio.by/sip/ws`.

Не публикуй Asterisk как `:8091` наружу. Нужен только путь `/sip/` через NGINX.

---

## SIP Core и Dahua

1. HACS → **SIP Core** → Download → рестарт HA → добавь интеграцию SIP Core (достаточно заглушки, Домофон перепишет options: WSS, 100/105, кнопки двери).
2. HACS → **Dahua** → Download → рестарт → добавь панель (IP, логин/пароль CGI). Должна появиться камера.
3. Пользователи: кто сидит в браузере на ПК и кто залогинен в Companion на планшете. Их **ID** (не логин) понадобятся в мастере.

---

## Панель Dahua ASI

На самой панели (веб или экран):

| Параметр | Значение |
|---|---|
| SIP-сервер | внутренний IP Home Assistant |
| SIP-номер панели | **8001** |
| Пароль SIP | тот же, что в мастере «SIP-пароль панели 8001» |
| Кого вызывать | **9901** |

---

## Что интеграция делает сама (после зависимостей)

- webhook `domofon_ring` / `domofon_answered` / `domofon_ended`
- dialplan Asterisk, endpoint 8001, AMI, HTTP 8090
- сниппет NGINX `/sip/`
- options SIP Core (WSS, popup, кнопки Открыть / Сбросить)
- скрытый дашборд `/domofon-sip` и JS
- сущности двери, журнала проходов, сервисы unlock / hangup

Не делает: установку аддонов, сертификат HTTPS, аккаунт на панели, карточку на Overview.

---

## Установка Домофона (только после списка выше)

1. HACS → три точки → **Custom repositories**
2. URL: `https://github.com/YanchikAmb/ha-domofon`, категория **Integration**
3. HACS → Integrations → **Домофон** → Download (бери последний релиз, сейчас 1.0.4+)
4. Рестарт Home Assistant
5. Настройки → Устройства и службы → Добавить интеграцию → **Домофон**

Если HACS показывает старую версию: меню репозитория → **Обновить информацию**, затем скачать новый тег.

---

## Мастер

1. **Панель** — IP, логин/пароль CGI (те же, что в интеграции Dahua).
2. **SIP / Asterisk**
   - внутренний IP HA
   - публичный hostname (как в NGINX)
   - пароль softphone 100/105 = Asterisk auto_add
   - SIP-пароль 8001 = пароль на панели
   - пароль AMI = из Asterisk
3. **Камера и кто отвечает** — можно пустым и подтвердить. Потом добить в настройках:
   - камера: `camera.…`
   - notify планшета: `notify.mobile_app_…`
   - колонка ПК: `media_player.browser_mod_…` (если есть Browser Mod)
   - пользователи ПК и планшета: **ID** из Настройки → Пользователи
   - проходы: `99:Антон, 101:HA / удалённо`

---

## Карточка Lovelace

[`examples/lovelace.yaml`](examples/lovelace.yaml) — вставить на дашборд вручную.

## Сервисы

- `domofon.unlock` — открыть дверь и сбросить вызов
- `domofon.unlock_keep_call` — открыть, разговор не рвать
- `domofon.hangup` — AMI hangup
- `domofon.simulate_call` — тест UI без панели

## Лицензия

MIT
