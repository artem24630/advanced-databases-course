#!/usr/bin/env python3
"""
Задание 2.2: Работа с товарами и вложенными документами
Выполнение запросов к коллекции products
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


def query_1_construction_stapler_with_pneumatic_tools(collection):
    """
    Запрос 1: Найти все товары типа "Степлер строительный", 
    у которых в иерархии категорий (breadcrumbs) есть уровень "Пневмоинструменты"
    """
    print("=" * 80)
    print("ЗАПРОС 1: Степлеры строительные с категорией 'Пневмоинструменты'")
    print("=" * 80)
    
    # Условие: type = "Степлер строительный" И category.breadcrumbs.name содержит "Пневмоинструменты"
    query = {
        'type': 'Степлер строительный',
        'category.breadcrumbs.name': 'Пневмоинструменты'
    }
    
    # Выполняем запрос
    results = list(collection.find(query).limit(3))
    total_count = collection.count_documents(query)
    
    print(f"\nНайдено товаров: {total_count:,}")
    print(f"\nПримеры документов (первые 3):")
    print("-" * 80)
    
    for i, doc in enumerate(results, 1):
        print(f"\nДокумент {i}:")
        print(f"  _id: {doc.get('_id')}")
        print(f"  Название: {doc.get('name', 'N/A')}")
        print(f"  Тип: {doc.get('type', 'N/A')}")
        print(f"  Партнер: {doc.get('partner', 'N/A')}")
        print(f"  Категория: {doc.get('category', {}).get('name', 'N/A')}")
        print(f"  Breadcrumbs:")
        breadcrumbs = doc.get('category', {}).get('breadcrumbs', [])
        for bc in breadcrumbs:
            print(f"    - Уровень {bc.get('level')}: {bc.get('name')}")
    
    return total_count, results


def query_2_products_level_4(collection):
    """
    Запрос 2: Найти товары, которые находятся на 4-м уровне иерархии категорий
    Использовать размер массива breadcrumbs или проверку существования 4-го элемента
    """
    print("\n" + "=" * 80)
    print("ЗАПРОС 2: Товары на 4-м уровне иерархии категорий")
    print("=" * 80)
    
    # Используем $expr для проверки размера массива breadcrumbs
    # Товары на 4-м уровне имеют ровно 4 элемента в breadcrumbs
    query = {
        '$expr': {
            '$eq': [
                {'$size': {'$ifNull': ['$category.breadcrumbs', []]}},
                4
            ]
        }
    }
    
    # Выполняем запрос
    results = list(collection.find(query).limit(3))
    total_count = collection.count_documents(query)
    
    print(f"\nНайдено товаров: {total_count:,}")
    print(f"\nПримеры документов (первые 3):")
    print("-" * 80)
    
    for i, doc in enumerate(results, 1):
        print(f"\nДокумент {i}:")
        print(f"  _id: {doc.get('_id')}")
        print(f"  Название: {doc.get('name', 'N/A')}")
        print(f"  Тип: {doc.get('type', 'N/A')}")
        print(f"  Партнер: {doc.get('partner', 'N/A')}")
        breadcrumbs = doc.get('category', {}).get('breadcrumbs', [])
        print(f"  Breadcrumbs (уровень {len(breadcrumbs)}):")
        for bc in breadcrumbs:
            print(f"    - Уровень {bc.get('level')}: {bc.get('name')}")
    
    return total_count, results


def query_3_products_by_first_level_category(collection):
    """
    Запрос 3: Найти количество товаров в каждой категории 1-го уровня
    Группировка: взять первый элемент из category.breadcrumbs (level = 1)
    Подсчитать количество товаров в каждой группе
    """
    print("\n" + "=" * 80)
    print("ЗАПРОС 3: Количество товаров по категориям 1-го уровня")
    print("=" * 80)
    
    # Агрегация для группировки по категориям 1-го уровня
    pipeline = [
        # Фильтруем документы, у которых есть breadcrumbs
        {
            '$match': {
                'category.breadcrumbs': {'$exists': True, '$ne': []}
            }
        },
        # Добавляем поле с названием категории 1-го уровня
        {
            '$addFields': {
                'first_level_category': {
                    '$arrayElemAt': [
                        {
                            '$filter': {
                                'input': '$category.breadcrumbs',
                                'as': 'bc',
                                'cond': {'$eq': ['$$bc.level', 1]}
                            }
                        },
                        0
                    ]
                }
            }
        },
        # Группируем по названию категории 1-го уровня
        {
            '$group': {
                '_id': '$first_level_category.name',
                'count': {'$sum': 1}
            }
        },
        # Сортируем по количеству товаров (по убыванию)
        {
            '$sort': {'count': -1}
        },
        # Переименовываем поля для читаемости
        {
            '$project': {
                '_id': 0,
                'category_name': '$_id',
                'products_count': '$count'
            }
        }
    ]
    
    # Выполняем агрегацию
    results = list(collection.aggregate(pipeline))
    total_categories = len(results)
    total_products = sum(item['products_count'] for item in results)
    
    print(f"\nНайдено категорий 1-го уровня: {total_categories}")
    print(f"Общее количество товаров: {total_products:,}")
    print(f"\nРаспределение товаров по категориям 1-го уровня:")
    print("-" * 80)
    print(f"{'№':<5} {'Название категории':<50} {'Количество товаров':<20}")
    print("-" * 80)
    
    for i, item in enumerate(results, 1):
        category_name = item.get('category_name', 'N/A') or 'N/A'
        count = item.get('products_count', 0)
        print(f"{i:<5} {category_name[:48]:<50} {count:>20,}")
    
    # Сохраняем результаты в файл для дальнейшего использования
    output_file = 'assignment_2_2_query3_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ Результаты запроса 3 сохранены в файл: {output_file}")
    
    return results


def save_results_to_file(query1_count, query1_samples, query2_count, query2_samples, query3_results):
    """Сохранение всех результатов в JSON файл"""
    results = {
        'assignment': '2.2',
        'timestamp': datetime.now().isoformat(),
        'query_1': {
            'description': 'Товары типа "Степлер строительный" с категорией "Пневмоинструменты"',
            'total_count': query1_count,
            'samples': []
        },
        'query_2': {
            'description': 'Товары на 4-м уровне иерархии категорий',
            'total_count': query2_count,
            'samples': []
        },
        'query_3': {
            'description': 'Количество товаров по категориям 1-го уровня',
            'total_categories': len(query3_results),
            'total_products': sum(item['products_count'] for item in query3_results),
            'results': query3_results
        }
    }
    
    # Преобразуем примеры документов в JSON-совместимый формат
    for doc in query1_samples:
        doc_copy = json.loads(json.dumps(doc, default=str, ensure_ascii=False))
        results['query_1']['samples'].append(doc_copy)
    
    for doc in query2_samples:
        doc_copy = json.loads(json.dumps(doc, default=str, ensure_ascii=False))
        results['query_2']['samples'].append(doc_copy)
    
    output_file = 'assignment_2_2_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ Все результаты сохранены в файл: {output_file}")


def main():
    """Основная функция"""
    print("=" * 80)
    print("ЗАДАНИЕ 2.2: Работа с товарами и вложенными документами")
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
    
    # Выполнение запросов
    query1_count, query1_samples = query_1_construction_stapler_with_pneumatic_tools(collection)
    query2_count, query2_samples = query_2_products_level_4(collection)
    query3_results = query_3_products_by_first_level_category(collection)
    
    # Сохранение результатов
    save_results_to_file(query1_count, query1_samples, query2_count, query2_samples, query3_results)
    
    print("\n" + "=" * 80)
    print("✓ Все запросы выполнены успешно!")
    print("=" * 80)
    
    client.close()


if __name__ == '__main__':
    main()

