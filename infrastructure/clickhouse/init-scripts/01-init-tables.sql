-- =============================================
-- СКРИПТ ИНИЦИАЛИЗАЦИИ БАЗЫ ДАННЫХ CLICKHOUSE
-- Выполните вручную после запуска контейнера
-- =============================================

-- Создать базу данных для приложения
CREATE DATABASE IF NOT EXISTS ecom;

-- Использовать базу данных
USE ecom;

-- =============================================
-- СОЗДАНИЕ ТАБЛИЦЫ КАТАЛОГА ТОВАРОВ
-- =============================================

-- Таблица каталога товаров (ecom_offers)
-- Движок ReplacingMergeTree для автоматической замены дубликатов
-- Данные загружаются из Parquet файлов за сутки
CREATE TABLE IF NOT EXISTS ecom.ecom_offers
(
    offer_id String COMMENT 'Уникальный идентификатор товара',
    price Decimal64(2) COMMENT 'Цена товара',
    seller_id String COMMENT 'Идентификатор продавца',
    category_id String COMMENT 'Идентификатор категории',
    vendor String COMMENT 'Производитель/бренд',
    updated_at DateTime MATERIALIZED now() COMMENT 'Время обновления записи (автоматически)'
)
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY (offer_id)
SETTINGS index_granularity = 8192;

-- =============================================
-- СОЗДАНИЕ ТАБЛИЦЫ СОБЫТИЙ ПОЛЬЗОВАТЕЛЕЙ
-- =============================================

-- Таблица событий пользователей (raw_events)
-- Движок MergeTree для хранения событий
-- Данные загружаются из Parquet файлов
-- Связь с ecom_offers: ContentUnitID = offer_id
CREATE TABLE IF NOT EXISTS ecom.raw_events
(
    Hour Int32 COMMENT 'Час события (0-23)',
    DeviceTypeName String COMMENT 'Тип устройства',
    ApplicationName String COMMENT 'Название приложения',
    OSName String COMMENT 'Операционная система',
    ProvinceName String COMMENT 'Название провинции/региона',
    ContentUnitID String COMMENT 'Идентификатор контента (связь с offer_id)'
)
ENGINE = MergeTree()
PARTITION BY Hour
ORDER BY (ContentUnitID, Hour)
SETTINGS index_granularity = 8192;

-- =============================================
-- КОММЕНТАРИИ ПО СТРУКТУРЕ
-- =============================================
-- 
-- ecom_offers:
--   - ReplacingMergeTree автоматически удаляет дубликаты при слиянии частей
--   - Ключ сортировки: offer_id (уникальный идентификатор товара)
--   - Версия: updated_at (последняя версия записи сохраняется)
-- 
-- raw_events:
--   - MergeTree для эффективного хранения событий
--   - Партиционирование по месяцу (toYYYYMM(Hour)) для оптимизации запросов
--   - Ключ сортировки: ContentUnitID, Hour (для быстрого поиска событий по товару)
--   - Связь с ecom_offers: ContentUnitID = offer_id
-- 
-- Для загрузки данных из Parquet используйте:
-- INSERT INTO ecom.ecom_offers SELECT * FROM file('path/to/file.parquet', Parquet)
-- INSERT INTO ecom.raw_events SELECT * FROM file('path/to/file.parquet', Parquet)

