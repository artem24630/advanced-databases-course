# MongoDB 7.x Setup

## Описание

Настройка MongoDB 7.x для работы с каталогом товаров из Parquet файла.

## Компоненты

- **MongoDB 7.0** - NoSQL база данных
- **Python скрипты** для загрузки и проверки данных
- **MongoDB Compass** - GUI клиент (устанавливается отдельно)

## Требования

- Docker Desktop 24.x+
- Docker Compose v2.x+
- Python 3.8+
- MongoDB Compass (опционально, для GUI)

## Быстрый старт

### 1. Запуск MongoDB

MongoDB уже добавлен в общий `docker-compose.yml`. Запустите все сервисы:

```bash
cd infrastructure/postgres
docker compose up -d mongodb
```

Или запустите всю инфраструктуру:

```bash
docker compose up -d
```

### 2. Проверка состояния

```bash
docker compose ps mongodb
```

Контейнер должен быть в статусе "Up (healthy)".

### 3. Установка Python зависимостей

```bash
cd infrastructure/mongo
pip install -r requirements.txt
```

Или установите глобально:

```bash
pip install pymongo pandas pyarrow
```

### 4. Проверка подключения

```bash
python check_connection.py
```

Скрипт проверит:
- Подключение к MongoDB
- Создание тестовой базы данных `ecom_catalog`
- Доступность Python окружения
- Возможность чтения Parquet файла

### 5. Загрузка данных

```bash
python load_data.py
```

Скрипт загрузит данные из `ozon_inference_2025_10_17_offers_2025_10_17.pq` в коллекцию `offers`.

## Параметры подключения

- **Host**: localhost
- **Port**: 27017
- **Database**: ecom_catalog
- **Username**: mongouser
- **Password**: SecurePassword123

## Установка MongoDB Compass

### macOS

```bash
# Через Homebrew
brew install --cask mongodb-compass

# Или скачайте с официального сайта
# https://www.mongodb.com/try/download/compass
```

### Windows

1. Скачайте установщик с [официального сайта](https://www.mongodb.com/try/download/compass)
2. Запустите установщик и следуйте инструкциям

### Linux

```bash
# Ubuntu/Debian
wget https://downloads.mongodb.com/compass/mongodb-compass_1.40.0_amd64.deb
sudo dpkg -i mongodb-compass_1.40.0_amd64.deb

# Или через Snap
sudo snap install mongodb-compass
```

## Подключение через MongoDB Compass

1. Откройте MongoDB Compass
2. Вставьте строку подключения:
   ```
   mongodb://mongouser:SecurePassword123@localhost:27017/ecom_catalog?authSource=admin
   ```
3. Нажмите "Connect"

## Подключение через mongosh

```bash
# Внутри контейнера
docker exec -it mongodb-dev mongosh -u mongouser -p SecurePassword123 --authenticationDatabase admin

# Или установите mongosh локально
# macOS: brew install mongosh
# Затем:
mongosh "mongodb://mongouser:SecurePassword123@localhost:27017/ecom_catalog?authSource=admin"
```

## Структура данных

### Коллекция: offers

Каждый документ представляет один товар:

```json
{
  "_id": ObjectId("..."),
  "Partner_Name": "Название партнера",
  "Category_ID": "ID категории",
  "Category_FullPathName": "Полный путь категории",
  "Offer_ID": "Уникальный ID товара",
  "Offer_Name": "Название товара",
  "Offer_Type": "Тип товара"
}
```

### Индексы

- `Offer_ID` (unique) - уникальный индекс на ID товара
- `Category_ID` - индекс для быстрого поиска по категории
- `Partner_Name` - индекс для фильтрации по партнеру
- `Offer_Type` - индекс для фильтрации по типу товара

## Полезные команды mongosh

```javascript
// Переключение на базу данных
use ecom_catalog

// Подсчет документов
db.offers.countDocuments()

// Поиск товаров по категории
db.offers.find({ Category_ID: "123" }).limit(10)

// Поиск товаров по партнеру
db.offers.find({ Partner_Name: "Партнер" }).limit(10)

// Агрегация: количество товаров по категориям
db.offers.aggregate([
  { $group: { _id: "$Category_ID", count: { $sum: 1 } } },
  { $sort: { count: -1 } },
  { $limit: 10 }
])

// Агрегация: количество товаров по партнерам
db.offers.aggregate([
  { $group: { _id: "$Partner_Name", count: { $sum: 1 } } },
  { $sort: { count: -1 } }
])
```

## Переменные окружения

Вы можете настроить параметры подключения через переменные окружения:

```bash
export MONGO_HOST=localhost
export MONGO_PORT=27017
export MONGO_USER=mongouser
export MONGO_PASSWORD=SecurePassword123
export MONGO_DB=ecom_catalog
export MONGO_COLLECTION=offers

python load_data.py
```

## Решение проблем

### Контейнер не запускается

```bash
# Посмотреть логи
docker compose logs mongodb

# Проверить порт (возможно занят)
# macOS/Linux
lsof -i :27017

# Windows PowerShell
netstat -ano | findstr :27017
```

### Ошибка подключения

1. Убедитесь, что контейнер запущен: `docker compose ps`
2. Проверьте логи: `docker compose logs mongodb`
3. Проверьте параметры подключения (username, password)
4. Убедитесь, что используете правильный `authSource=admin` для root пользователя

### Ошибка при чтении Parquet

```bash
# Убедитесь, что установлен pyarrow
pip install pyarrow

# Проверьте наличие файла
ls -lh infrastructure/mongo/ozon_inference_2025_10_17_offers_2025_10_17.pq
```

### Ошибка "pymongo не установлен"

```bash
pip install pymongo pandas pyarrow
```

## Структура файлов

```
infrastructure/mongo/
├── README.md                                    # Эта документация
├── requirements.txt                            # Python зависимости
├── check_connection.py                         # Скрипт проверки подключения
├── load_data.py                                # Скрипт загрузки данных
├── ozon_inference_2025_10_17_offers_2025_10_17.pq  # Исходные данные
└── ozon_inference_2025_10_17_sample_2025_10_17.xlsx  # Пример данных
```

## Следующие шаги

После успешной загрузки данных вы можете:

1. Изучить данные через MongoDB Compass
2. Выполнить аналитические запросы через mongosh
3. Создать индексы для оптимизации запросов
4. Настроить репликацию (если нужно)
5. Интегрировать с приложением через pymongo

