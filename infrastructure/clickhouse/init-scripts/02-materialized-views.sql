-- =============================================
-- МАТЕРИАЛИЗОВАННЫЕ ПРЕДСТАВЛЕНИЯ ДЛЯ АНАЛИТИКИ
-- =============================================

USE ecom;

-- =============================================
-- МАТЕРИАЛИЗОВАННОЕ ПРЕДСТАВЛЕНИЕ: АГРЕГАТЫ ПО КАТЕГОРИЯМ
-- =============================================
-- Автоматически обновляется при вставке данных в ecom_offers
-- Используем ReplacingMergeTree для хранения актуальных агрегатов

CREATE MATERIALIZED VIEW IF NOT EXISTS ecom.catalog_by_category_mv
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY (category_id)
AS SELECT
    category_id,
    count() AS total_products,
    uniqExact(seller_id) AS unique_sellers,
    uniqExact(vendor) AS unique_brands,
    sum(price) AS total_price,
    min(price) AS min_price,
    max(price) AS max_price,
    now() AS updated_at
FROM ecom.ecom_offers
GROUP BY category_id;

-- =============================================
-- МАТЕРИАЛИЗОВАННОЕ ПРЕДСТАВЛЕНИЕ: АГРЕГАТЫ ПО БРЕНДАМ
-- =============================================
-- Автоматически обновляется при вставке данных в ecom_offers
-- Используем ReplacingMergeTree для хранения актуальных агрегатов

CREATE MATERIALIZED VIEW IF NOT EXISTS ecom.catalog_by_brand_mv
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY (vendor)
AS SELECT
    vendor,
    count() AS total_products,
    uniqExact(seller_id) AS unique_sellers,
    uniqExact(category_id) AS unique_categories,
    sum(price) AS total_price,
    min(price) AS min_price,
    max(price) AS max_price,
    now() AS updated_at
FROM ecom.ecom_offers
GROUP BY vendor;

-- =============================================
-- ПЕРВОНАЧАЛЬНОЕ ЗАПОЛНЕНИЕ МАТЕРИАЛИЗОВАННЫХ ПРЕДСТАВЛЕНИЙ
-- =============================================
-- Выполните эти запросы после создания представлений,
-- если в таблице ecom_offers уже есть данные
-- Материализованные представления автоматически заполняются только для новых данных

-- Заполнение агрегатов по категориям
INSERT INTO ecom.catalog_by_category_mv
SELECT
    category_id,
    count() AS total_products,
    uniqExact(seller_id) AS unique_sellers,
    uniqExact(vendor) AS unique_brands,
    sum(price) AS total_price,
    min(price) AS min_price,
    max(price) AS max_price,
    now() AS updated_at
FROM ecom.ecom_offers
GROUP BY category_id;

-- Заполнение агрегатов по брендам
INSERT INTO ecom.catalog_by_brand_mv
SELECT
    vendor,
    count() AS total_products,
    uniqExact(seller_id) AS unique_sellers,
    uniqExact(category_id) AS unique_categories,
    sum(price) AS total_price,
    min(price) AS min_price,
    max(price) AS max_price,
    now() AS updated_at
FROM ecom.ecom_offers
GROUP BY vendor;

