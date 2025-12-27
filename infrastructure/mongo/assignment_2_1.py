#!/usr/bin/env python3
"""
Задание 2.1: Навигация по иерархии категорий
Выполнение запросов к коллекции categories с анализом использования индексов
"""

import os
import sys
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import json

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')
CATEGORIES_COLLECTION = 'categories'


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


def format_explain_result(explain_result):
    """Форматирование результата explain() для вывода информации об индексе"""
    execution_stats = explain_result.get('executionStats', {})
    winning_plan = explain_result.get('queryPlanner', {}).get('winningPlan', {})
    
    # Рекурсивно ищем IXSCAN в плане выполнения
    def find_ixscan(plan):
        stage = plan.get('stage', 'UNKNOWN')
        if stage == 'IXSCAN':
            index_name = plan.get('indexName', 'unknown')
            index_keys = plan.get('keyPattern', {})
            return index_name, index_keys
        elif 'inputStage' in plan:
            return find_ixscan(plan['inputStage'])
        return None, None
    
    # Определяем тип сканирования
    stage = winning_plan.get('stage', 'UNKNOWN')
    
    if stage == 'COLLSCAN':
        return "COLLSCAN (полное сканирование коллекции, индекс не использован)"
    elif stage == 'IXSCAN':
        index_name = winning_plan.get('indexName', 'unknown')
        index_keys = winning_plan.get('keyPattern', {})
        return f"IXSCAN (использован индекс: {index_name}, ключи: {index_keys})"
    elif stage == 'FETCH':
        # Если есть вложенный план, проверяем его
        input_stage = winning_plan.get('inputStage', {})
        index_name, index_keys = find_ixscan(input_stage)
        if index_name:
            return f"FETCH + IXSCAN (использован индекс: {index_name}, ключи: {index_keys})"
        return f"FETCH (стадия: {stage})"
    elif stage == 'LIMIT':
        # Для LIMIT проверяем вложенные стадии
        input_stage = winning_plan.get('inputStage', {})
        index_name, index_keys = find_ixscan(input_stage)
        if index_name:
            return f"LIMIT + FETCH + IXSCAN (использован индекс: {index_name}, ключи: {index_keys})"
        return f"LIMIT (стадия выполнения)"
    else:
        # Для других стадий также ищем IXSCAN
        index_name, index_keys = find_ixscan(winning_plan)
        if index_name:
            return f"{stage} + IXSCAN (использован индекс: {index_name}, ключи: {index_keys})"
        return f"{stage} (стадия выполнения)"


def query_1_root_categories(collection):
    """
    Запрос 1: Найти все категории первого уровня (корневые) для партнера "_ozon"
    Условие: level = 1 и partner = "_ozon"
    """
    print("=" * 80)
    print("ЗАПРОС 1: Корневые категории для партнера '_ozon'")
    print("=" * 80)
    print("Условие: level = 1 и partner = '_ozon'\n")
    
    # Выполнение запроса
    query = {
        'level': 1,
        'partner': '_ozon'
    }
    
    results = list(collection.find(query))
    count = len(results)
    
    print(f"Количество найденных документов: {count}\n")
    
    # Первые 3 результата
    print("Первые 3 результата:")
    for i, doc in enumerate(results[:3], 1):
        print(f"\n{i}. Название: {doc.get('name', 'N/A')}")
        print(f"   Количество товаров: {doc.get('metadata', {}).get('total_products', 0):,}")
        print(f"   Путь: {doc.get('path', 'N/A')}")
        print(f"   ID категории: {doc.get('category_id', 'N/A')}")
    
    # Анализ использования индекса
    print("\n" + "-" * 80)
    print("АНАЛИЗ ИСПОЛЬЗОВАНИЯ ИНДЕКСА:")
    print("-" * 80)
    explain_result = collection.find(query).explain()
    index_info = format_explain_result(explain_result)
    print(index_info)
    
    # Дополнительная информация из executionStats
    execution_stats = explain_result.get('executionStats', {})
    if execution_stats:
        print(f"Документов проверено: {execution_stats.get('totalDocsExamined', 'N/A')}")
        print(f"Документов возвращено: {execution_stats.get('nReturned', 'N/A')}")
        print(f"Время выполнения: {execution_stats.get('executionTimeMillis', 'N/A')} мс")
    
    print("\n")
    return {
        'query': 'Корневые категории для партнера _ozon',
        'count': count,
        'results': results[:3],
        'explain': explain_result
    }


def query_2_subcategories(collection):
    """
    Запрос 2: Найти все подкатегории (любого уровня), которые входят в "Строительство и ремонт"
    Использовать поле path_array и оператор поиска в массиве
    """
    print("=" * 80)
    print("ЗАПРОС 2: Подкатегории в 'Строительство и ремонт'")
    print("=" * 80)
    print("Условие: 'Строительство и ремонт' в path_array\n")
    
    # Выполнение запроса с использованием $in для поиска в массиве
    query = {
        'path_array': 'Строительство и ремонт'
    }
    
    results = list(collection.find(query))
    count = len(results)
    
    print(f"Количество найденных документов: {count}\n")
    
    # Первые 3 результата
    print("Первые 3 результата:")
    for i, doc in enumerate(results[:3], 1):
        print(f"\n{i}. Название: {doc.get('name', 'N/A')}")
        print(f"   Количество товаров: {doc.get('metadata', {}).get('total_products', 0):,}")
        print(f"   Уровень: {doc.get('level', 'N/A')}")
        print(f"   Путь: {doc.get('path', 'N/A')}")
        print(f"   ID категории: {doc.get('category_id', 'N/A')}")
    
    # Анализ использования индекса
    print("\n" + "-" * 80)
    print("АНАЛИЗ ИСПОЛЬЗОВАНИЯ ИНДЕКСА:")
    print("-" * 80)
    explain_result = collection.find(query).explain()
    index_info = format_explain_result(explain_result)
    print(index_info)
    
    # Дополнительная информация из executionStats
    execution_stats = explain_result.get('executionStats', {})
    if execution_stats:
        print(f"Документов проверено: {execution_stats.get('totalDocsExamined', 'N/A')}")
        print(f"Документов возвращено: {execution_stats.get('nReturned', 'N/A')}")
        print(f"Время выполнения: {execution_stats.get('executionTimeMillis', 'N/A')} мс")
    
    print("\n")
    return {
        'query': 'Подкатегории в Строительство и ремонт',
        'count': count,
        'results': results[:3],
        'explain': explain_result
    }


def query_3_top_categories(collection):
    """
    Запрос 3: Топ-10 самых "населенных" категорий по количеству товаров
    Сортировка по metadata.total_products (по убыванию)
    """
    print("=" * 80)
    print("ЗАПРОС 3: Топ-10 категорий по количеству товаров")
    print("=" * 80)
    print("Сортировка: metadata.total_products (по убыванию)\n")
    
    # Выполнение запроса с сортировкой
    query = {}
    sort_criteria = [('metadata.total_products', -1)]
    
    results = list(collection.find(query).sort(sort_criteria).limit(10))
    count = len(results)
    
    print(f"Количество найденных документов: {count}\n")
    
    # Первые 3 результата (из топ-10)
    print("Первые 3 результата (из топ-10):")
    for i, doc in enumerate(results[:3], 1):
        print(f"\n{i}. Название: {doc.get('name', 'N/A')}")
        print(f"   Количество товаров: {doc.get('metadata', {}).get('total_products', 0):,}")
        print(f"   Уровень: {doc.get('level', 'N/A')}")
        print(f"   Путь: {doc.get('path', 'N/A')}")
        print(f"   Партнер: {doc.get('partner', 'N/A')}")
    
    # Анализ использования индекса
    print("\n" + "-" * 80)
    print("АНАЛИЗ ИСПОЛЬЗОВАНИЯ ИНДЕКСА:")
    print("-" * 80)
    explain_result = collection.find(query).sort(sort_criteria).limit(10).explain()
    index_info = format_explain_result(explain_result)
    print(index_info)
    
    # Дополнительная информация из executionStats
    execution_stats = explain_result.get('executionStats', {})
    if execution_stats:
        print(f"Документов проверено: {execution_stats.get('totalDocsExamined', 'N/A')}")
        print(f"Документов возвращено: {execution_stats.get('nReturned', 'N/A')}")
        print(f"Время выполнения: {execution_stats.get('executionTimeMillis', 'N/A')} мс")
    
    print("\n")
    return {
        'query': 'Топ-10 категорий по количеству товаров',
        'count': count,
        'results': results[:3],
        'explain': explain_result
    }


def save_results(all_results):
    """Сохранение результатов в JSON файл"""
    output_file = 'assignment_2_1_results.json'
    
    # Подготовка данных для сохранения
    output_data = {}
    for i, result in enumerate(all_results, 1):
        query_key = f'query_{i}'
        output_data[query_key] = {
            'description': result['query'],
            'count': result['count'],
            'first_3_results': [
                {
                    'name': doc.get('name', 'N/A'),
                    'total_products': doc.get('metadata', {}).get('total_products', 0),
                    'level': doc.get('level', 'N/A'),
                    'path': doc.get('path', 'N/A'),
                    'category_id': doc.get('category_id', 'N/A'),
                    'partner': doc.get('partner', 'N/A')
                }
                for doc in result['results']
            ],
            'index_usage': format_explain_result(result['explain']),
            'execution_stats': result['explain'].get('executionStats', {})
        }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"✓ Результаты сохранены в файл: {output_file}\n")


def main():
    """Основная функция"""
    print("=" * 80)
    print("ЗАДАНИЕ 2.1: НАВИГАЦИЯ ПО ИЕРАРХИИ КАТЕГОРИЙ")
    print("=" * 80)
    print()
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    collection = db[CATEGORIES_COLLECTION]
    
    # Проверка наличия коллекции
    if CATEGORIES_COLLECTION not in db.list_collection_names():
        print(f"✗ Коллекция '{CATEGORIES_COLLECTION}' не найдена.")
        print("  Сначала создайте коллекцию категорий, выполнив create_categories.py")
        sys.exit(1)
    
    total_categories = collection.count_documents({})
    print(f"✓ Найдено категорий в коллекции: {total_categories:,}\n")
    
    # Выполнение запросов
    all_results = []
    
    result1 = query_1_root_categories(collection)
    all_results.append(result1)
    
    result2 = query_2_subcategories(collection)
    all_results.append(result2)
    
    result3 = query_3_top_categories(collection)
    all_results.append(result3)
    
    # Сохранение результатов
    save_results(all_results)
    
    print("=" * 80)
    print("✓ ЗАДАНИЕ 2.1 ВЫПОЛНЕНО")
    print("=" * 80)
    
    client.close()


if __name__ == '__main__':
    main()

