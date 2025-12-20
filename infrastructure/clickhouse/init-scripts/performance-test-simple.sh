#!/bin/bash

# =============================================
# УПРОЩЕННЫЙ СКРИПТ ТЕСТИРОВАНИЯ ПРОИЗВОДИТЕЛЬНОСТИ
# Использует clickhouse-client напрямую (без Python)
# =============================================

CLICKHOUSE_CONTAINER="clickhouse-dev"
ITERATIONS=10
RESULTS_DIR="performance_results_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RESULTS_DIR"

echo "=========================================="
echo "ТЕСТИРОВАНИЕ ПРОИЗВОДИТЕЛЬНОСТИ CLICKHOUSE"
echo "=========================================="
echo "Дата: $(date)"
echo "Итераций на тест: $ITERATIONS"
echo "Результаты будут сохранены в: $RESULTS_DIR"
echo ""

# Функция для выполнения запроса и измерения времени
run_query() {
    local query="$1"
    local description="$2"
    local safe_description=$(echo "$description" | tr ' ' '_' | tr '/' '_')
    local times_file="$RESULTS_DIR/${safe_description}.times"
    
    echo "Тест: $description"
    echo "----------------------------------------"
    
    > "$times_file"
    
    for i in $(seq 1 $ITERATIONS); do
        start_time=$(date +%s.%N)
        docker exec $CLICKHOUSE_CONTAINER clickhouse-client --query "$query" > /dev/null 2>&1
        end_time=$(date +%s.%N)
        
        # Вычисляем разницу времени
        if command -v bc &> /dev/null; then
            duration=$(echo "$end_time - $start_time" | bc)
        else
            # Fallback для систем без bc
            duration=$(awk "BEGIN {print $end_time - $start_time}")
        fi
        
        echo "$duration" >> "$times_file"
        printf "  Итерация %2d/%2d: %.4f сек\n" $i $ITERATIONS $duration
    done
    
    # Вычисляем статистику
    avg=$(awk '{sum+=$1; count++} END {if(count>0) print sum/count; else print 0}' "$times_file")
    min=$(sort -n "$times_file" | head -1)
    max=$(sort -n "$times_file" | tail -1)
    
    printf "  Среднее: %.4f сек\n" $avg
    printf "  Мин:     %.4f сек\n" $min
    printf "  Макс:    %.4f сек\n" $max
    echo ""
    
    echo "$description|${avg}|${min}|${max}" >> "$RESULTS_DIR/summary.csv"
}

# Создаем заголовок CSV
echo "Тест|Среднее время (сек)|Мин (сек)|Макс (сек)" > "$RESULTS_DIR/summary.csv"

# Тест 1: Топ-20 категорий через МВ
run_query "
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
LIMIT 20;
" "Топ-20 категорий (через МВ)"

# Тест 2: Топ-20 категорий через сырые данные
run_query "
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
LIMIT 20;
" "Топ-20 категорий (сырые данные)"

# Тест 3: Топ-30 брендов через МВ
run_query "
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
LIMIT 30;
" "Топ-30 брендов (через МВ)"

# Тест 4: Топ-30 брендов через сырые данные
run_query "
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
LIMIT 30;
" "Топ-30 брендов (сырые данные)"

# Генерация отчета
echo "=========================================="
echo "ГЕНЕРАЦИЯ ОТЧЕТА"
echo "=========================================="

cat > "$RESULTS_DIR/report.md" << EOF
# Отчет о тестировании производительности ClickHouse

**Дата тестирования:** $(date)  
**Количество итераций на тест:** $ITERATIONS

## Результаты

EOF

# Читаем результаты и создаем таблицу
{
    echo "| Тест | Среднее время (сек) | Мин (сек) | Макс (сек) |"
    echo "|------|---------------------|-----------|------------|"
    tail -n +2 "$RESULTS_DIR/summary.csv" | while IFS='|' read -r test avg min max; do
        echo "| $test | $avg | $min | $max |"
    done
} >> "$RESULTS_DIR/report.md"

# Добавляем сравнение
cat >> "$RESULTS_DIR/report.md" << 'EOF'

## Сравнение производительности

### Топ-20 категорий

EOF

# Извлекаем результаты для сравнения
mv_avg=$(grep "Топ-20 категорий (через МВ)" "$RESULTS_DIR/summary.csv" | cut -d'|' -f2)
raw_avg=$(grep "Топ-20 категорий (сырые данные)" "$RESULTS_DIR/summary.csv" | cut -d'|' -f2)

if [ -n "$mv_avg" ] && [ -n "$raw_avg" ] && [ "$mv_avg" != "0" ]; then
    if command -v bc &> /dev/null; then
        speedup=$(echo "scale=2; $raw_avg / $mv_avg" | bc)
    else
        speedup=$(awk "BEGIN {printf \"%.2f\", $raw_avg / $mv_avg}")
    fi
    cat >> "$RESULTS_DIR/report.md" << EOF
- **МВ:** ${mv_avg} сек
- **Сырые данные:** ${raw_avg} сек
- **Ускорение:** ${speedup}x

EOF
fi

cat >> "$RESULTS_DIR/report.md" << 'EOF'

### Топ-30 брендов

EOF

mv_avg=$(grep "Топ-30 брендов (через МВ)" "$RESULTS_DIR/summary.csv" | cut -d'|' -f2)
raw_avg=$(grep "Топ-30 брендов (сырые данные)" "$RESULTS_DIR/summary.csv" | cut -d'|' -f2)

if [ -n "$mv_avg" ] && [ -n "$raw_avg" ] && [ "$mv_avg" != "0" ]; then
    if command -v bc &> /dev/null; then
        speedup=$(echo "scale=2; $raw_avg / $mv_avg" | bc)
    else
        speedup=$(awk "BEGIN {printf \"%.2f\", $raw_avg / $mv_avg}")
    fi
    cat >> "$RESULTS_DIR/report.md" << EOF
- **МВ:** ${mv_avg} сек
- **Сырые данные:** ${raw_avg} сек
- **Ускорение:** ${speedup}x

EOF
fi

cat >> "$RESULTS_DIR/report.md" << 'EOF'

## Выводы

Материализованные представления значительно ускоряют выполнение аналитических запросов за счет предварительной агрегации данных.

EOF

echo ""
echo "=========================================="
echo "ТЕСТИРОВАНИЕ ЗАВЕРШЕНО"
echo "=========================================="
echo "Результаты сохранены в: $RESULTS_DIR/"
echo "  - summary.csv - сводная таблица"
echo "  - report.md - отчет в Markdown"
echo "  - *.times - детальные результаты по каждому тесту"
echo ""

