# Тестирование производительности ClickHouse

## Описание

Этот документ описывает процесс тестирования производительности запросов в ClickHouse, сравнивая время выполнения запросов с использованием материализованных представлений (МВ) и сырых данных.

## Требования

- Python 3.7+
- Библиотека `clickhouse-driver`: `pip install clickhouse-driver`
- Запущенный контейнер ClickHouse
- Загруженные данные в таблицы `ecom_offers` и `raw_events`
- Заполненные материализованные представления `catalog_by_category_mv` и `catalog_by_brand_mv`

## Установка зависимостей

```bash
pip install clickhouse-driver
```

## Запуск тестирования

### Вариант 1: Прямое выполнение

```bash
cd infrastructure/clickhouse/init-scripts
python3 performance_test.py
```

### Вариант 2: Через Docker (если ClickHouse в контейнере)

Если ClickHouse запущен в Docker и недоступен на localhost:9000, можно использовать port forwarding:

```bash
# В отдельном терминале
docker port clickhouse-dev 9000

# Или пробросить порт
docker run -it --rm --network host clickhouse/clickhouse-client:latest \
  --host localhost --port 9000
```

Затем измените в скрипте `performance_test.py`:
```python
CLICKHOUSE_HOST = 'localhost'  # или IP контейнера
CLICKHOUSE_PORT = 9000
```

## Тестовые запросы

### Тест 1: Топ-20 категорий по количеству товаров

**С МВ:**
```sql
SELECT
    category_id,
    total_products,
    unique_sellers,
    unique_brands,
    round(total_price / total_products, 2) AS avg_price,
    min_price,
    max_price
FROM ecom.catalog_by_category_mv FINAL
ORDER BY total_products DESC
LIMIT 20
```

**С сырыми данными:**
```sql
SELECT
    category_id,
    count() AS total_products,
    uniqExact(seller_id) AS unique_sellers,
    uniqExact(vendor) AS unique_brands,
    round(sum(price) / count(), 2) AS avg_price,
    min(price) AS min_price,
    max(price) AS max_price
FROM ecom.ecom_offers FINAL
GROUP BY category_id
ORDER BY total_products DESC
LIMIT 20
```

### Тест 2: Топ-30 брендов по количеству товаров

**С МВ:**
```sql
SELECT
    vendor,
    total_products,
    unique_sellers,
    unique_categories,
    round(total_price / total_products, 2) AS avg_price,
    min_price,
    max_price
FROM ecom.catalog_by_brand_mv FINAL
ORDER BY total_products DESC
LIMIT 30
```

**С сырыми данными:**
```sql
SELECT
    vendor,
    count() AS total_products,
    uniqExact(seller_id) AS unique_sellers,
    uniqExact(category_id) AS unique_categories,
    round(sum(price) / count(), 2) AS avg_price,
    min(price) AS min_price,
    max(price) AS max_price
FROM ecom.ecom_offers FINAL
GROUP BY vendor
ORDER BY total_products DESC
LIMIT 30
```

### Тест 3: Среднее количество товаров по брендам в категориях

Этот запрос требует детальной агрегации, поэтому МВ не применимо напрямую.

### Тест 4: Статистика по товарам без событий

Этот запрос требует JOIN между таблицами, поэтому МВ не применимо.

## Метрики

Для каждого запроса измеряются:

- **Минимальное время** выполнения
- **Максимальное время** выполнения
- **Среднее время** выполнения
- **Медианное время** выполнения
- **Стандартное отклонение**

## Результаты

Результаты сохраняются в файл `performance_results.json` в формате:

```json
{
  "timestamp": "2025-12-20T10:00:00",
  "iterations": 10,
  "tests": [
    {
      "test_name": "Топ-20 категорий по количеству товаров",
      "mv_times": [0.001, 0.002, ...],
      "raw_times": [0.050, 0.055, ...],
      "mv_stats": {
        "min": 0.001,
        "max": 0.002,
        "mean": 0.0015,
        "median": 0.0015,
        "stdev": 0.0003
      },
      "raw_stats": {
        "min": 0.050,
        "max": 0.055,
        "mean": 0.052,
        "median": 0.052,
        "stdev": 0.001
      }
    }
  ]
}
```

## Интерпретация результатов

### Ускорение (Speedup)

Ускорение вычисляется как отношение среднего времени выполнения запроса с сырыми данными к среднему времени с МВ:

```
Speedup = Среднее_время_сырые / Среднее_время_МВ
```

Например, если запрос с сырыми данными выполняется за 0.5 секунды, а с МВ за 0.05 секунды, то ускорение составляет 10x.

### Экономия времени

Экономия времени в процентах:

```
Экономия = ((Время_сырые - Время_МВ) / Время_сырые) * 100%
```

## Ожидаемые результаты

На основе типичных характеристик ClickHouse:

1. **Топ-20 категорий**: МВ должно быть в 10-100 раз быстрее
2. **Топ-30 брендов**: МВ должно быть в 10-100 раз быстрее
3. **Сложные запросы**: МВ не применимо, но можно сравнить оптимизацию запросов

## Рекомендации

1. Используйте МВ для часто выполняемых агрегатных запросов
2. Регулярно обновляйте МВ через `OPTIMIZE TABLE ... FINAL`
3. Мониторьте размер МВ и время их обновления
4. Для сложных запросов с JOIN используйте индексы и правильную структуру данных

## Устранение проблем

### Ошибка подключения

Если скрипт не может подключиться к ClickHouse:

1. Проверьте, что контейнер запущен: `docker ps | grep clickhouse`
2. Проверьте доступность порта: `telnet localhost 9000`
3. Проверьте настройки подключения в скрипте

### Медленные запросы

Если запросы выполняются очень медленно:

1. Проверьте количество данных в таблицах
2. Выполните `OPTIMIZE TABLE ... FINAL` для слияния частей
3. Проверьте использование индексов через `EXPLAIN`

### Пустые результаты

Если МВ пустые:

1. Убедитесь, что МВ заполнены данными
2. Проверьте, что данные загружены в исходные таблицы
3. Выполните запросы из `02-materialized-views.sql` для заполнения МВ
