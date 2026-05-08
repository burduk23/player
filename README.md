# Telegram Player Remote

Проект позволяет удаленно управлять воспроизведением видео в браузере (через Chrome Extension) с помощью Telegram-бота.

## Описание архитектуры

Система состоит из двух основных компонентов:
1. **Python Backend (Telegram Bot + WebSocket Server)**: Бот принимает команды от администратора в Telegram и пересылает их через WebSocket-соединение подключенному браузерному расширению.
2. **Chrome Extension**: Расширение подключается к WebSocket-серверу, получает команды (например, пауза, воспроизведение, перемотка) и выполняет их на активной вкладке с видеоплеером.

## Развертывание Backend-части на Ubuntu

Для работы сервера потребуется Python 3.8+ и `systemd` для управления процессом.

### 1. Установка зависимостей и подготовка окружения

Обновите пакеты и установите необходимые утилиты:
```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip git -y
```

Склонируйте репозиторий (или скопируйте файлы проекта) в директорию, например `/opt/tg-player-remote`:
```bash
sudo mkdir -p /opt/tg-player-remote
# Скопируйте файлы проекта в /opt/tg-player-remote
cd /opt/tg-player-remote
```

Создайте виртуальное окружение и установите зависимости:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Настройка переменных окружения

Создайте файл `.env` в корневой директории проекта:
```bash
nano /opt/tg-player-remote/.env
```

Добавьте в него следующие строки, заменив значения на свои:
```env
BOT_TOKEN=ваш_токен_бота_от_BotFather
ADMIN_TG_ID=ваш_telegram_id
```

### 3. Настройка systemd сервиса

Создайте файл сервиса для автоматического запуска:
```bash
sudo nano /etc/systemd/system/tg-player.service
```

Вставьте следующую конфигурацию (убедитесь, что пути соответствуют вашим):
```ini
[Unit]
Description=Telegram Player Remote Backend
After=network.target

[Service]
User=root
WorkingDirectory=/opt/tg-player-remote
Environment="PATH=/opt/tg-player-remote/venv/bin"
ExecStart=/opt/tg-player-remote/venv/bin/python main.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 4. Запуск сервиса

Перезагрузите конфигурацию systemd, включите автозапуск и запустите сервис:
```bash
sudo systemctl daemon-reload
sudo systemctl enable tg-player.service
sudo systemctl start tg-player.service
```

Проверить статус сервиса можно командой:
```bash
sudo systemctl status tg-player.service
```

Сервер будет запущен и начнет слушать WebSocket-соединения на порту `8000`.

### 5. Настройка кнопок бота

По умолчанию база данных кнопок (`buttons.db`) пуста. Для добавления кнопок управления используйте команду `/add_btn` в Telegram-боте:
```
/add_btn "Название" действие значение
```
Пример добавления кнопки перемотки вперед на 15 секунд:
```
/add_btn "+15 сек" forward 15
```

Примеры добавления других кнопок:

Перемотка назад на 15 секунд:
```
/add_btn "-15 сек" rewind 15
```

Пауза / Воспроизведение:
```
/add_btn "⏯ Пауза" pause 0
```

Пропустить заставку:
```
/add_btn "⏭ Заставка" skip_intro 0
```

Следующая серия:
```
/add_btn "⏭ След. серия" next_episode 0
```

## Установка Chrome Extension

1. Откройте браузер Google Chrome (или любой браузер на базе Chromium).
2. Перейдите на страницу управления расширениями: `chrome://extensions/`.
3. В правом верхнем углу включите **Режим разработчика** (Developer mode).
4. Нажмите кнопку **Загрузить распакованное расширение** (Load unpacked).
5. Выберите папку `extension` из скачанного проекта.
6. Расширение будет установлено и автоматически попытается подключиться к WebSocket-серверу по адресу `ws://localhost:8000/ws` (или другому, если вы изменили настройки в `extension/background.js`).
