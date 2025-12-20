-- =============================================
-- СКРИПТ ЗАГРУЗКИ СОБЫТИЙ ИЗ PARQUET
-- Загружает данные из файла events.parquet в таблицу raw_events
-- =============================================

USE ecom;

-- =============================================
-- ПЕРЕСОЗДАНИЕ ТАБЛИЦЫ С HOUR КАК ЧИСЛОМ
-- =============================================

-- Удаляем таблицу если существует
DROP TABLE IF EXISTS ecom.raw_events;

-- Создаем таблицу с Hour как Int32 (число 0-23)
CREATE TABLE ecom.raw_events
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
-- ЗАГРУЗКА ДАННЫХ ИЗ PARQUET ФАЙЛА
-- =============================================

-- Загружаем все данные из Parquet файла
-- Файл должен находиться в /var/lib/clickhouse/user_files/events.parquet
INSERT INTO ecom.raw_events (Hour, DeviceTypeName, ApplicationName, OSName, ProvinceName, ContentUnitID)
SELECT 
    hour AS Hour,
    coalesce(toString(DeviceTypeName), '') AS DeviceTypeName,
    coalesce(toString(ApplicationName), '') AS ApplicationName,
    coalesce(toString(OSName), '') AS OSName,
    coalesce(toString(ProvinceName), '') AS ProvinceName,
    toString(coalesce(ContentUnitID, '')) AS ContentUnitID
FROM file('events.parquet', Parquet)
SETTINGS 
    max_insert_block_size = 2000000,
    max_memory_usage = 20000000000,
    max_execution_time = 600,
    max_threads = 4;

-- =============================================
-- ПРОВЕРКА ЗАГРУЗКИ
-- =============================================

-- Проверка количества загруженных записей
SELECT 
    'Загрузка завершена' as status,
    count() as total_events,
    count(DISTINCT ContentUnitID) as unique_products,
    count(DISTINCT DeviceTypeName) as unique_devices,
    count(DISTINCT ApplicationName) as unique_apps,
    count(DISTINCT OSName) as unique_os,
    count(DISTINCT ProvinceName) as unique_provinces,
    min(Hour) as min_hour,
    max(Hour) as max_hour
FROM ecom.raw_events;

-- Показать примеры загруженных данных
SELECT * 
FROM ecom.raw_events
LIMIT 10;

