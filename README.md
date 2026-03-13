# 🎵 Spotify Аналитик — Твой Музыкальный Вайб

Flask-приложение, которое подключается к Spotify и делает глубокий разбор твоего музыкального вкуса.

## Что показывает

- **Архетип слушателя** — определяется по валентности и энергии топ-треков
  (Euphoric Party Animal / Melancholic Poet / Intense Rebel / Cozy Sunshine Dreamer / Balanced Explorer)
- **Аудио-параметры** — энергия, позитивность, танцевальность, акустика, инструментальность, живость речи
- **Топ жанров** — горизонтальные бары с количеством
- **Активность по дням недели** — тепловая карта из недавно воспроизведённых треков
- **Активность по часам** — барчарт (когда ты слушаешь больше всего)
- **Индекс редкости** — насколько нишевую музыку ты слушаешь (0–100%)
- **Топ-5 треков и артистов** — с обложками и рейтингом популярности
- **3 временных периода** — 4 недели / 6 месяцев / всё время

---

## Установка

### 1. Зависимости

```bash
pip install flask requests
```

### 2. Создать приложение в Spotify

1. Зайди на [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard)
2. Нажми **Create App**
3. Заполни:
   - App name: `Spotify Аналитик` (любое)
   - Redirect URI: `http://localhost:5000/callback`
4. Скопируй **Client ID** и **Client Secret**

### 3. Настроить переменные окружения

**Linux / macOS:**
```bash
export SPOTIFY_CLIENT_ID="твой_client_id"
export SPOTIFY_CLIENT_SECRET="твой_client_secret"
export SPOTIFY_REDIRECT_URI="http://localhost:5000/callback"
export FLASK_SECRET="любая_случайная_строка"
```

**Windows (PowerShell):**
```powershell
$env:SPOTIFY_CLIENT_ID="твой_client_id"
$env:SPOTIFY_CLIENT_SECRET="твой_client_secret"
$env:SPOTIFY_REDIRECT_URI="http://localhost:5000/callback"
$env:FLASK_SECRET="любая_случайная_строка"
```

**Или создай файл `.env` и загружай через python-dotenv:**
```
SPOTIFY_CLIENT_ID=твой_client_id
SPOTIFY_CLIENT_SECRET=твой_client_secret
SPOTIFY_REDIRECT_URI=http://localhost:5000/callback
FLASK_SECRET=supersecret123
```

### 4. Запуск

```bash
python app.py
```

Открой браузер: [http://localhost:5000](http://localhost:5000)

---

## Структура проекта

```
spotify-analyst/
├── app.py                  # Flask-приложение (OAuth + аналитика)
├── templates/
│   ├── index.html          # Лендинг
│   ├── dashboard.html      # Дашборд аналитики
│   └── error.html          # Страница ошибки
└── README.md
```

---

## Как работает

1. Пользователь нажимает «Войти через Spotify»
2. Spotify OAuth 2.0 Authorization Code Flow — получаем `access_token`
3. Запрашиваем Spotify API:
   - `/me/top/tracks` — топ треки (до 50)
   - `/me/top/artists` — топ артисты (до 50)
   - `/me/player/recently-played` — последние 50 прослушиваний
   - `/audio-features?ids=...` — аудио-параметры треков (batch, до 100)
4. Вычисляем агрегаты и рендерим дашборд

---

## Требования

- Python 3.8+
- Flask
- requests
- Аккаунт Spotify (бесплатный подходит)