#!/bin/bash
# Скрипт быстрого деплоя на VPS
# Запускать: bash deploy.sh

set -e

echo "=== Установка зависимостей системы ==="
apt-get update -qq
apt-get install -y python3 python3-pip python3-venv -qq

echo "=== Создание виртуального окружения ==="
python3 -m venv venv
source venv/bin/activate

echo "=== Установка Python-пакетов ==="
pip install -q -r requirements.txt

echo "=== Создание .env из шаблона (если нет) ==="
if [ ! -f .env ]; then
  cp .env.example .env
  echo ""
  echo "⚠️  Файл .env создан. ОБЯЗАТЕЛЬНО заполните его перед запуском:"
  echo "    nano .env"
  echo ""
fi

echo "=== Создание папки для базы данных ==="
mkdir -p data

echo "=== Установка systemd-сервиса ==="
WORK_DIR=$(pwd)
cat > /etc/systemd/system/beauty-bot.service << EOF
[Unit]
Description=Beauty Salon Telegram Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=${WORK_DIR}
ExecStart=${WORK_DIR}/venv/bin/python -m bot.bot
Restart=always
RestartSec=10
EnvironmentFile=${WORK_DIR}/.env
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable beauty-bot

echo ""
echo "✅ Готово! Теперь:"
echo "   1. Заполните .env: nano .env"
echo "   2. Запустите бота: systemctl start beauty-bot"
echo "   3. Проверьте статус: systemctl status beauty-bot"
echo "   4. Логи: journalctl -u beauty-bot -f"
