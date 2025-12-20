-- =============================================
-- СКРИПТ ЗАГРУЗКИ КАТАЛОГА ТОВАРОВ ИЗ CSV
-- Загружает данные из файла 10ozon.csv в таблицу ecom_offers
-- =============================================

-- Использовать базу данных
USE ecom;

-- =============================================
-- ЗАГРУЗКА ДАННЫХ ИЗ CSV ФАЙЛА
-- =============================================

-- Загрузка данных из CSV файла 10ozon.csv
-- Первая колонка (индекс) пропускается
-- Структура CSV: пустая колонка, offer_id, price, seller_id, category_id, vendor
-- Структура таблицы: offer_id, price, seller_id, category_id, vendor, updated_at (автоматически)

INSERT INTO ecom.ecom_offers (offer_id, price, seller_id, category_id, vendor)
SELECT 
    offer_id,
    toDecimal64(price, 2) as price,
    toString(seller_id) as seller_id,
    toString(category_id) as category_id,
    coalesce(vendor, '') as vendor  -- Заменяем NULL на пустую строку
FROM file('10ozon.csv', CSVWithNames, 'index String, offer_id String, price Float64, seller_id String, category_id String, vendor String')
WHERE offer_id != 'offer_id'  -- Пропускаем заголовок
  AND offer_id != ''          -- Пропускаем пустые строки
  AND offer_id IS NOT NULL;

-- =============================================
-- ПРОВЕРКА ЗАГРУЗКИ
-- =============================================

-- Проверка количества загруженных записей
SELECT 
    count() as total_offers,
    count(DISTINCT offer_id) as unique_offers,
    count(DISTINCT category_id) as unique_categories,
    count(DISTINCT vendor) as unique_vendors,
    min(price) as min_price,
    max(price) as max_price,
    avg(price) as avg_price
FROM ecom.ecom_offers FINAL;

-- Показать примеры загруженных данных
SELECT * 
FROM ecom.ecom_offers FINAL
LIMIT 10;

