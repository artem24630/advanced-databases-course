#!/usr/bin/env python3
"""
Задание 3.1: Аналитика по категориям
Агрегация 1: Топ-10 категорий по количеству товаров с детальной статистикой
Агрегация 2: Иерархическая статистика по уровням категорий
"""

import os
import sys
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import json
from datetime import datetime

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')
PRODUCTS_COLLECTION = 'products'


def connect_to_mongodb():
    """Подключение к MongoDB"""
    try:
        connection_string = f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
        client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        print("✓ Подключение к MongoDB установлено\n")
        return client
    except ConnectionFailure as e:
        print(f"✗ Ошибка подключения к MongoDB: {e}")
        sys.exit(1)


def get_top_10_categories_by_products(collection):
    """
    Агрегация 1: Топ-10 категорий по количеству товаров с детальной статистикой
    
    Pipeline:
    - Группировка по category.id
    - Вычислить: общее количество товаров (count), название категории (взять из первого документа), полный путь категории
    - Отсортировать по количеству товаров (убывание)
    - Ограничить результат первыми 10 записями
    """
    print("=" * 80)
    print("АГРЕГАЦИЯ 1: Топ-10 категорий по количеству товаров")
    print("=" * 80)
    
    # Агрегационный pipeline
    pipeline = [
        # Фильтруем документы, у которых есть category.id
        {
            '$match': {
                'category.id': {'$exists': True, '$ne': ''}
            }
        },
        # Группируем по category.id
        {
            '$group': {
                '_id': '$category.id',
                # Количество товаров
                'count': {'$sum': 1},
                # Название категории из первого документа
                'category_name': {'$first': '$category.name'},
                # Полный путь категории из первого документа
                'category_full_path': {'$first': '$category.full_path'}
            }
        },
        # Сортируем по количеству товаров (убывание)
        {
            '$sort': {'count': -1}
        },
        # Ограничиваем первыми 10 записями
        {
            '$limit': 10
        },
        # Переименовываем поля для читаемости
        {
            '$project': {
                '_id': 0,
                'category_id': '$_id',
                'category_name': 1,
                'category_full_path': 1,
                'products_count': '$count'
            }
        }
    ]
    
    # Получаем explain для анализа производительности
    print("\n📊 Анализ плана выполнения (explain)...")
    execution_stats = {}
    execution_time_ms = 0
    
    try:
        # Используем explain() метод для получения статистики выполнения
        # Для агрегации explain работает через метод explain() на курсоре
        cursor = collection.aggregate(pipeline)
        explain_result = cursor.explain()
        
        # Извлекаем информацию о времени выполнения из explain
        if isinstance(explain_result, dict):
            # Для разных версий MongoDB структура может отличаться
            stages = explain_result.get('stages', [])
            if stages:
                for stage in stages:
                    if '$cursor' in stage:
                        cursor_stats = stage['$cursor'].get('executionStats', {})
                        if cursor_stats:
                            execution_stats = cursor_stats
                            execution_time_ms = cursor_stats.get('executionTimeMillis', 0)
                            break
                    elif 'executionStats' in stage:
                        execution_stats = stage['executionStats']
                        execution_time_ms = stage['executionStats'].get('executionTimeMillis', 0)
                        break
            
            # Альтернативный путь поиска
            if not execution_stats:
                execution_stats = explain_result.get('executionStats', {})
                execution_time_ms = execution_stats.get('executionTimeMillis', 0)
                
            # Если не нашли в executionStats, ищем в других местах
            if not execution_time_ms:
                # Пробуем найти в queryPlanner
                query_planner = explain_result.get('queryPlanner', {})
                if query_planner:
                    winning_plan = query_planner.get('winningPlan', {})
                    if winning_plan:
                        execution_stats = winning_plan
    except Exception as e:
        print(f"⚠ Не удалось получить explain: {e}")
        execution_stats = {}
    
    # Выполняем агрегацию
    print("🔄 Выполнение агрегации...")
    start_time = datetime.now()
    results = list(collection.aggregate(pipeline))
    end_time = datetime.now()
    execution_time = (end_time - start_time).total_seconds()
    
    # Выводим результаты
    print(f"\n✓ Агрегация выполнена за {execution_time:.3f} секунд")
    
    if execution_time_ms > 0:
        print(f"  Время выполнения (из explain): {execution_time_ms} мс")
    else:
        print(f"  Время выполнения (измерено): {execution_time * 1000:.2f} мс")
    
    print(f"\n📋 Результаты (топ-10 категорий):")
    print("=" * 120)
    print(f"{'№':<5} {'Category ID':<20} {'Название категории':<50} {'Количество товаров':<20}")
    print("-" * 120)
    
    for i, item in enumerate(results, 1):
        category_id = item.get('category_id', 'N/A') or 'N/A'
        category_name = item.get('category_name', 'N/A') or 'N/A'
        products_count = item.get('products_count', 0)
        print(f"{i:<5} {str(category_id)[:18]:<20} {category_name[:48]:<50} {products_count:>20,}")
    
    print("=" * 120)
    
    # Выводим полный путь для каждой категории
    print("\n📂 Полный путь категорий:")
    print("-" * 120)
    for i, item in enumerate(results, 1):
        category_id = item.get('category_id', 'N/A') or 'N/A'
        category_name = item.get('category_name', 'N/A') or 'N/A'
        category_full_path = item.get('category_full_path', 'N/A') or 'N/A'
        products_count = item.get('products_count', 0)
        print(f"\n{i}. Category ID: {category_id}")
        print(f"   Название: {category_name}")
        print(f"   Полный путь: {category_full_path}")
        print(f"   Количество товаров: {products_count:,}")
    
    # Интерпретация результатов
    print("\n" + "=" * 120)
    print("📊 ИНТЕРПРЕТАЦИЯ РЕЗУЛЬТАТОВ")
    print("=" * 120)
    
    if results:
        top_category = results[0]
        top_category_id = top_category.get('category_id', 'N/A')
        top_category_name = top_category.get('category_name', 'N/A')
        top_category_count = top_category.get('products_count', 0)
        
        print(f"\n🏆 Самая большая категория по количеству товаров:")
        print(f"   Category ID: {top_category_id}")
        print(f"   Название: {top_category_name}")
        print(f"   Количество товаров: {top_category_count:,}")
        
        # Вычисляем процент от общего количества товаров
        total_products = collection.count_documents({'category.id': {'$exists': True, '$ne': ''}})
        if total_products > 0:
            percentage = (top_category_count / total_products) * 100
            print(f"   Доля от общего количества товаров: {percentage:.2f}%")
        
        # Статистика по топ-10
        top10_total = sum(item.get('products_count', 0) for item in results)
        if total_products > 0:
            top10_percentage = (top10_total / total_products) * 100
            print(f"\n📈 Статистика по топ-10 категориям:")
            print(f"   Общее количество товаров в топ-10: {top10_total:,}")
            print(f"   Доля от общего количества товаров: {top10_percentage:.2f}%")
    
    # Сохраняем результаты в файл
    output_data = {
        'assignment': '3.1',
        'timestamp': datetime.now().isoformat(),
        'aggregation': 'Топ-10 категорий по количеству товаров',
        'execution_time_seconds': execution_time,
        'execution_stats': execution_stats,
        'results': results
    }
    
    output_file = 'assignment_3_1_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ Результаты сохранены в файл: {output_file}")
    
    return results, execution_time, execution_stats


def get_hierarchical_statistics_by_levels(collection):
    """
    Агрегация 2: Иерархическая статистика по уровням категорий
    
    Pipeline:
    - Развернуть массив category.breadcrumbs с помощью $unwind
    - Группировка по двум полям: уровню (breadcrumbs.level) и названию категории (breadcrumbs.name)
    - Подсчитать количество товаров на каждом уровне для каждой категории
    - Отсортировать: сначала по уровню (возрастание), затем по количеству товаров (убывание)
    - Ограничить первыми 30 записями
    """
    print("\n" + "=" * 80)
    print("АГРЕГАЦИЯ 2: Иерархическая статистика по уровням категорий")
    print("=" * 80)
    
    # Агрегационный pipeline
    pipeline = [
        # Фильтруем документы, у которых есть breadcrumbs
        {
            '$match': {
                'category.breadcrumbs': {'$exists': True, '$ne': []}
            }
        },
        # Разворачиваем массив breadcrumbs
        {
            '$unwind': '$category.breadcrumbs'
        },
        # Группируем по уровню и названию категории
        {
            '$group': {
                '_id': {
                    'level': '$category.breadcrumbs.level',
                    'name': '$category.breadcrumbs.name'
                },
                # Количество товаров на этом уровне для этой категории
                'products_count': {'$sum': 1}
            }
        },
        # Сортируем: сначала по уровню (возрастание), затем по количеству товаров (убывание)
        {
            '$sort': {
                '_id.level': 1,  # Возрастание по уровню
                'products_count': -1  # Убывание по количеству товаров
            }
        },
        # Ограничиваем первыми 30 записями
        {
            '$limit': 30
        },
        # Переименовываем поля для читаемости
        {
            '$project': {
                '_id': 0,
                'level': '$_id.level',
                'category_name': '$_id.name',
                'products_count': 1
            }
        }
    ]
    
    # Выполняем агрегацию
    print("🔄 Выполнение агрегации...")
    start_time = datetime.now()
    results = list(collection.aggregate(pipeline))
    end_time = datetime.now()
    execution_time = (end_time - start_time).total_seconds()
    
    # Выводим результаты
    print(f"\n✓ Агрегация выполнена за {execution_time:.3f} секунд")
    print(f"  Время выполнения (измерено): {execution_time * 1000:.2f} мс")
    
    print(f"\n📋 Результаты (30 строк):")
    print("=" * 100)
    print(f"{'№':<5} {'Уровень':<10} {'Название категории':<60} {'Количество товаров':<20}")
    print("-" * 100)
    
    for i, item in enumerate(results, 1):
        level = item.get('level', 'N/A')
        category_name = item.get('category_name', 'N/A') or 'N/A'
        products_count = item.get('products_count', 0)
        print(f"{i:<5} {level:<10} {category_name[:58]:<60} {products_count:>20,}")
    
    print("=" * 100)
    
    # Интерпретация результатов
    print("\n" + "=" * 100)
    print("📊 ИНТЕРПРЕТАЦИЯ РЕЗУЛЬТАТОВ")
    print("=" * 100)
    
    if results:
        # Группируем результаты по уровням для анализа
        by_level = {}
        for item in results:
            level = item.get('level')
            if level not in by_level:
                by_level[level] = []
            by_level[level].append(item)
        
        # Находим уровень с наибольшим количеством товаров
        level_totals = {}
        for level, items in by_level.items():
            level_totals[level] = sum(item.get('products_count', 0) for item in items)
        
        if level_totals:
            max_level = max(level_totals.items(), key=lambda x: x[1])
            print(f"\n🏆 Уровень с наибольшим количеством товаров:")
            print(f"   Уровень: {max_level[0]}")
            print(f"   Общее количество товаров на этом уровне: {max_level[1]:,}")
        
        # Топ-3 категории на каждом уровне (1-м, 2-м, 3-м)
        print(f"\n📈 Топ-3 категории на каждом уровне:")
        print("-" * 100)
        
        for level in sorted([l for l in by_level.keys() if l <= 3]):
            items = by_level[level]
            # Берем топ-3 для этого уровня
            top3 = sorted(items, key=lambda x: x.get('products_count', 0), reverse=True)[:3]
            
            print(f"\nУровень {level}:")
            for i, item in enumerate(top3, 1):
                category_name = item.get('category_name', 'N/A') or 'N/A'
                products_count = item.get('products_count', 0)
                print(f"  {i}. {category_name[:70]:<70} {products_count:>15,} товаров")
        
        # Статистика по всем уровням
        print(f"\n📊 Статистика по всем уровням в результатах:")
        print("-" * 100)
        for level in sorted(by_level.keys()):
            items = by_level[level]
            total = sum(item.get('products_count', 0) for item in items)
            print(f"  Уровень {level}: {len(items)} категорий, {total:,} товаров")
    
    # Сохраняем результаты в файл
    output_data = {
        'assignment': '3.1',
        'aggregation': 'Агрегация 2',
        'timestamp': datetime.now().isoformat(),
        'aggregation_name': 'Иерархическая статистика по уровням категорий',
        'execution_time_seconds': execution_time,
        'results': results
    }
    
    output_file = 'assignment_3_1_aggregation_2_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ Результаты сохранены в файл: {output_file}")
    
    return results, execution_time


def main():
    """Основная функция"""
    print("=" * 80)
    print("ЗАДАНИЕ 3.1: Аналитика по категориям")
    print("Агрегация 1: Топ-10 категорий по количеству товаров")
    print("=" * 80)
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    collection = db[PRODUCTS_COLLECTION]
    
    # Проверка наличия данных
    total_products = collection.count_documents({})
    print(f"Всего товаров в коллекции: {total_products:,}\n")
    
    if total_products == 0:
        print("⚠ Коллекция products пуста. Загрузите данные с помощью create_products.py")
        client.close()
        return
    
    # Выполнение агрегации 1
    results_1, execution_time_1, execution_stats = get_top_10_categories_by_products(collection)
    
    # Выполнение агрегации 2
    results_2, execution_time_2 = get_hierarchical_statistics_by_levels(collection)
    
    print("\n" + "=" * 80)
    print("✓ Задание 3.1 выполнено успешно!")
    print("=" * 80)
    print(f"\n📊 Сводка:")
    print(f"  Агрегация 1: {execution_time_1:.3f} секунд")
    print(f"  Агрегация 2: {execution_time_2:.3f} секунд")
    print(f"  Общее время: {execution_time_1 + execution_time_2:.3f} секунд")
    
    client.close()


if __name__ == '__main__':
    main()

