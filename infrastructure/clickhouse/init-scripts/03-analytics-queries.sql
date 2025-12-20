-- =============================================
-- АНАЛИТИЧЕСКИЕ ЗАПРОСЫ
-- =============================================
-- Примечание: Для выполнения нескольких запросов используйте:
-- clickhouse-client --multiquery < 03-analytics-queries.sql
-- Или выполняйте запросы по отдельности

-- =============================================
-- ЗАПРОС 1: ТОП-20 КАТЕГОРИЙ ПО КОЛИЧЕСТВУ ТОВАРОВ
-- =============================================

-- Используем FINAL для получения актуальных данных из ReplacingMergeTree
SELECT
    category_id,
    total_products,
    unique_sellers,
    unique_brands,
    total_price / total_products AS avg_price,
    min_price,
    max_price
FROM ecom.catalog_by_category_mv FINAL
ORDER BY total_products DESC
LIMIT 20;

-- =============================================
-- ЗАПРОС 2: ТОП-30 БРЕНДОВ ПО КОЛИЧЕСТВУ ТОВАРОВ
-- =============================================

-- Используем FINAL для получения актуальных данных из ReplacingMergeTree
SELECT
    vendor,
    total_products,
    unique_sellers,
    unique_categories,
    total_price / total_products AS avg_price,
    min_price,
    max_price
FROM ecom.catalog_by_brand_mv FINAL
ORDER BY total_products DESC
LIMIT 30;

-- =============================================
-- ЗАПРОС 3: СРЕДНЕЕ КОЛИЧЕСТВО ТОВАРОВ ПО БРЕНДАМ В КАТЕГОРИЯХ
-- =============================================

-- Среднее количество товаров по брендам в каждой категории
SELECT
    category_id,
    avg(products_per_brand) AS avg_products_per_brand,
    min(products_per_brand) AS min_products_per_brand,
    max(products_per_brand) AS max_products_per_brand,
    count() AS brands_count
FROM (
    SELECT
        category_id,
        vendor,
        count() AS products_per_brand
    FROM ecom.ecom_offers FINAL
    GROUP BY category_id, vendor
)
GROUP BY category_id
ORDER BY avg_products_per_brand DESC;

-- Более детальный вариант: среднее количество товаров по брендам в категориях
-- с разбивкой по категориям
SELECT
    category_id,
    vendor,
    count() AS products_count,
    avg(price) AS avg_price
FROM ecom.ecom_offers FINAL
GROUP BY category_id, vendor
ORDER BY category_id, products_count DESC;

-- Итоговая статистика: среднее количество товаров по брендам в категориях
WITH brand_category_stats AS (
    SELECT
        category_id,
        vendor,
        count() AS products_per_brand
    FROM ecom.ecom_offers FINAL
    GROUP BY category_id, vendor
)
SELECT
    category_id,
    avg(products_per_brand) AS avg_products_per_brand,
    quantile(0.5)(products_per_brand) AS median_products_per_brand,
    quantile(0.75)(products_per_brand) AS p75_products_per_brand,
    quantile(0.95)(products_per_brand) AS p95_products_per_brand,
    count() AS total_brands_in_category,
    sum(products_per_brand) AS total_products_in_category
FROM brand_category_stats
GROUP BY category_id
ORDER BY avg_products_per_brand DESC;

-- =============================================
-- ЗАПРОС 4: АНАЛИЗ ТОВАРОВ БЕЗ ПОЛЬЗОВАТЕЛЬСКИХ СОБЫТИЙ
-- =============================================

-- Товары без событий (основной запрос)
-- Используем FINAL для получения актуальных данных из ReplacingMergeTree
SELECT
    offer_id,
    category_id,
    vendor,
    price,
    seller_id
FROM ecom.ecom_offers FINAL
WHERE offer_id NOT IN (
    SELECT DISTINCT ContentUnitID
    FROM ecom.raw_events
)
ORDER BY offer_id;

-- Статистика по товарам без событий по категориям
SELECT
    category_id,
    count() AS products_without_events,
    uniqExact(vendor) AS unique_brands,
    uniqExact(seller_id) AS unique_sellers,
    avg(price) AS avg_price,
    min(price) AS min_price,
    max(price) AS max_price
FROM ecom.ecom_offers FINAL
WHERE offer_id NOT IN (
    SELECT DISTINCT ContentUnitID
    FROM ecom.raw_events
)
GROUP BY category_id
ORDER BY products_without_events DESC;

-- Статистика по товарам без событий по брендам
SELECT
    vendor,
    count() AS products_without_events,
    uniqExact(category_id) AS unique_categories,
    uniqExact(seller_id) AS unique_sellers,
    avg(price) AS avg_price,
    min(price) AS min_price,
    max(price) AS max_price
FROM ecom.ecom_offers FINAL
WHERE offer_id NOT IN (
    SELECT DISTINCT ContentUnitID
    FROM ecom.raw_events
)
GROUP BY vendor
ORDER BY products_without_events DESC;

-- Детальный анализ: процент товаров без событий по категориям
WITH category_stats AS (
    SELECT
        category_id,
        count() AS total_products,
        countIf(has_events = 0) AS products_without_events
    FROM (
        SELECT
            category_id,
            offer_id,
            if(offer_id IN (SELECT DISTINCT ContentUnitID FROM ecom.raw_events), 1, 0) AS has_events
        FROM ecom.ecom_offers FINAL
    )
    GROUP BY category_id
)
SELECT
    category_id,
    total_products,
    products_without_events,
    round(products_without_events * 100.0 / total_products, 2) AS percentage_without_events
FROM category_stats
ORDER BY percentage_without_events DESC;

-- Детальный анализ: процент товаров без событий по брендам
WITH brand_stats AS (
    SELECT
        vendor,
        count() AS total_products,
        countIf(has_events = 0) AS products_without_events
    FROM (
        SELECT
            vendor,
            offer_id,
            if(offer_id IN (SELECT DISTINCT ContentUnitID FROM ecom.raw_events), 1, 0) AS has_events
        FROM ecom.ecom_offers FINAL
    )
    GROUP BY vendor
)
SELECT
    vendor,
    total_products,
    products_without_events,
    round(products_without_events * 100.0 / total_products, 2) AS percentage_without_events
FROM brand_stats
WHERE total_products > 0
ORDER BY percentage_without_events DESC, total_products DESC;

