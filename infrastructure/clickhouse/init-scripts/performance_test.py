#!/usr/bin/env python3
"""
Скрипт для тестирования производительности ClickHouse
Сравнивает время выполнения запросов:
- С использованием материализованных представлений (МВ)
- С использованием сырых данных (прямые запросы к таблицам)
"""

import time
import statistics
from clickhouse_driver import Client
from typing import List, Dict, Tuple
import json
from datetime import datetime

import os
import sys

# Настройки подключения к ClickHouse
# Можно переопределить через переменные окружения
CLICKHOUSE_HOST = os.getenv('CLICKHOUSE_HOST', 'localhost')
CLICKHOUSE_PORT = int(os.getenv('CLICKHOUSE_PORT', '9000'))
CLICKHOUSE_DATABASE = os.getenv('CLICKHOUSE_DATABASE', 'ecom')
CLICKHOUSE_USER = os.getenv('CLICKHOUSE_USER', 'default')
CLICKHOUSE_PASSWORD = os.getenv('CLICKHOUSE_PASSWORD', 'changeme')

# Количество итераций для каждого запроса
ITERATIONS = int(os.getenv('ITERATIONS', '10'))


class PerformanceTester:
    def __init__(self):
        """Инициализация подключения к ClickHouse"""
        try:
            self.client = Client(
                host=CLICKHOUSE_HOST,
                port=CLICKHOUSE_PORT,
                database=CLICKHOUSE_DATABASE,
                user=CLICKHOUSE_USER,
                password=CLICKHOUSE_PASSWORD
            )
            print(f"✓ Подключение к ClickHouse установлено: {CLICKHOUSE_HOST}:{CLICKHOUSE_PORT}")
        except Exception as e:
            print(f"✗ Ошибка подключения к ClickHouse: {e}")
            raise

    def execute_query(self, query: str, description: str) -> List[float]:
        """
        Выполняет запрос несколько раз и возвращает список времен выполнения
        
        Args:
            query: SQL запрос
            description: Описание запроса для вывода
            
        Returns:
            Список времен выполнения в секундах
        """
        times = []
        
        print(f"\n  Тестирование: {description}")
        print(f"  Запрос: {query[:100]}...")
        
        for i in range(ITERATIONS):
            try:
                start_time = time.time()
                result = self.client.execute(query)
                end_time = time.time()
                execution_time = end_time - start_time
                times.append(execution_time)
                
                if i == 0:
                    print(f"    Итерация {i+1}: {execution_time:.4f}s (результатов: {len(result)})")
                else:
                    print(f"    Итерация {i+1}: {execution_time:.4f}s")
                    
            except Exception as e:
                print(f"    ✗ Ошибка на итерации {i+1}: {e}")
                return []
        
        return times

    def test_query_1_top_categories(self) -> Dict:
        """Тест 1: Топ-20 категорий по количеству товаров"""
        print("\n" + "="*80)
        print("ТЕСТ 1: Топ-20 категорий по количеству товаров")
        print("="*80)
        
        # Запрос с материализованным представлением
        query_mv = """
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
        """
        
        # Запрос с сырыми данными
        query_raw = """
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
        """
        
        times_mv = self.execute_query(query_mv, "С материализованным представлением")
        times_raw = self.execute_query(query_raw, "С сырыми данными")
        
        return {
            'test_name': 'Топ-20 категорий по количеству товаров',
            'mv_times': times_mv,
            'raw_times': times_raw
        }

    def test_query_2_top_brands(self) -> Dict:
        """Тест 2: Топ-30 брендов по количеству товаров"""
        print("\n" + "="*80)
        print("ТЕСТ 2: Топ-30 брендов по количеству товаров")
        print("="*80)
        
        # Запрос с материализованным представлением
        query_mv = """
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
        """
        
        # Запрос с сырыми данными
        query_raw = """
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
        """
        
        times_mv = self.execute_query(query_mv, "С материализованным представлением")
        times_raw = self.execute_query(query_raw, "С сырыми данными")
        
        return {
            'test_name': 'Топ-30 брендов по количеству товаров',
            'mv_times': times_mv,
            'raw_times': times_raw
        }

    def test_query_3_avg_products_per_brand(self) -> Dict:
        """Тест 3: Среднее количество товаров по брендам в категориях"""
        print("\n" + "="*80)
        print("ТЕСТ 3: Среднее количество товаров по брендам в категориях")
        print("="*80)
        
        # Запрос с материализованным представлением (не применимо, используем сырые данные)
        # Этот запрос требует детальной агрегации, МВ не помогает напрямую
        query_raw = """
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
            round(avg(products_per_brand), 2) AS avg_products_per_brand,
            quantile(0.5)(products_per_brand) AS median_products_per_brand,
            quantile(0.75)(products_per_brand) AS p75_products_per_brand,
            quantile(0.95)(products_per_brand) AS p95_products_per_brand,
            count() AS total_brands_in_category,
            sum(products_per_brand) AS total_products_in_category
        FROM brand_category_stats
        GROUP BY category_id
        ORDER BY avg_products_per_brand DESC
        LIMIT 20
        """
        
        times_raw = self.execute_query(query_raw, "С сырыми данными (МВ не применимо)")
        
        return {
            'test_name': 'Среднее количество товаров по брендам в категориях',
            'mv_times': [],  # МВ не применимо для этого запроса
            'raw_times': times_raw
        }

    def test_query_4_products_without_events(self) -> Dict:
        """Тест 4: Анализ товаров без пользовательских событий"""
        print("\n" + "="*80)
        print("ТЕСТ 4: Статистика по товарам без событий по категориям")
        print("="*80)
        
        # Запрос с сырыми данными
        query_raw = """
        SELECT
            category_id,
            count() AS products_without_events,
            uniqExact(vendor) AS unique_brands,
            uniqExact(seller_id) AS unique_sellers,
            round(avg(price), 2) AS avg_price,
            min(price) AS min_price,
            max(price) AS max_price
        FROM ecom.ecom_offers FINAL
        WHERE offer_id NOT IN (
            SELECT DISTINCT ContentUnitID
            FROM ecom.raw_events
        )
        GROUP BY category_id
        ORDER BY products_without_events DESC
        LIMIT 20
        """
        
        times_raw = self.execute_query(query_raw, "С сырыми данными")
        
        return {
            'test_name': 'Статистика по товарам без событий по категориям',
            'mv_times': [],  # МВ не применимо для этого запроса
            'raw_times': times_raw
        }

    def calculate_statistics(self, times: List[float]) -> Dict:
        """Вычисляет статистику по временам выполнения"""
        if not times:
            return {}
        
        return {
            'min': min(times),
            'max': max(times),
            'mean': statistics.mean(times),
            'median': statistics.median(times),
            'stdev': statistics.stdev(times) if len(times) > 1 else 0,
            'total': sum(times)
        }

    def run_all_tests(self) -> Dict:
        """Запускает все тесты и собирает результаты"""
        print("\n" + "="*80)
        print("НАЧАЛО ТЕСТИРОВАНИЯ ПРОИЗВОДИТЕЛЬНОСТИ")
        print("="*80)
        print(f"Количество итераций на тест: {ITERATIONS}")
        print(f"Время начала: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        results = []
        
        # Тест 1
        result1 = self.test_query_1_top_categories()
        results.append(result1)
        
        # Тест 2
        result2 = self.test_query_2_top_brands()
        results.append(result2)
        
        # Тест 3
        result3 = self.test_query_3_avg_products_per_brand()
        results.append(result3)
        
        # Тест 4
        result4 = self.test_query_4_products_without_events()
        results.append(result4)
        
        # Вычисляем статистику
        for result in results:
            if result['mv_times']:
                result['mv_stats'] = self.calculate_statistics(result['mv_times'])
            if result['raw_times']:
                result['raw_stats'] = self.calculate_statistics(result['raw_times'])
        
        return {
            'timestamp': datetime.now().isoformat(),
            'iterations': ITERATIONS,
            'tests': results
        }

    def print_summary(self, results: Dict):
        """Выводит сводку результатов"""
        print("\n" + "="*80)
        print("СВОДКА РЕЗУЛЬТАТОВ ТЕСТИРОВАНИЯ")
        print("="*80)
        
        for test in results['tests']:
            print(f"\n{test['test_name']}")
            print("-" * 80)
            
            if test.get('mv_stats'):
                mv_stats = test['mv_stats']
                print(f"  Материализованное представление (МВ):")
                print(f"    Среднее время: {mv_stats['mean']:.4f}s")
                print(f"    Медиана:       {mv_stats['median']:.4f}s")
                print(f"    Мин:           {mv_stats['min']:.4f}s")
                print(f"    Макс:          {mv_stats['max']:.4f}s")
                print(f"    Ст. отклонение: {mv_stats['stdev']:.4f}s")
            
            if test.get('raw_stats'):
                raw_stats = test['raw_stats']
                print(f"  Сырые данные:")
                print(f"    Среднее время: {raw_stats['mean']:.4f}s")
                print(f"    Медиана:       {raw_stats['median']:.4f}s")
                print(f"    Мин:           {raw_stats['min']:.4f}s")
                print(f"    Макс:          {raw_stats['max']:.4f}s")
                print(f"    Ст. отклонение: {raw_stats['stdev']:.4f}s")
            
            # Сравнение
            if test.get('mv_stats') and test.get('raw_stats'):
                speedup = raw_stats['mean'] / mv_stats['mean']
                print(f"  Ускорение (МВ vs сырые): {speedup:.2f}x")
                print(f"  Экономия времени: {((raw_stats['mean'] - mv_stats['mean']) / raw_stats['mean'] * 100):.1f}%")

    def save_results(self, results: Dict, filename: str = 'performance_results.json'):
        """Сохраняет результаты в JSON файл"""
        # Сохраняем в текущую директорию
        script_dir = os.path.dirname(os.path.abspath(__file__))
        filepath = os.path.join(script_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\n✓ Результаты сохранены в {filepath}")


def main():
    """Главная функция"""
    try:
        tester = PerformanceTester()
        results = tester.run_all_tests()
        tester.print_summary(results)
        tester.save_results(results)
        
        print("\n" + "="*80)
        print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
        print("="*80)
        
    except Exception as e:
        print(f"\n✗ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())

