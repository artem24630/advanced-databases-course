#!/usr/bin/env python3
"""
Создание коллекции категорий (categories) с применением паттерна Materialized Path
"""

import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from datetime import datetime, timezone
from collections import defaultdict
import sys

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')
PRODUCTS_COLLECTION = os.getenv('MONGO_COLLECTION', 'offers')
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


def parse_category_path(full_path):
    """
    Парсинг пути категории
    Возвращает: (name, path, path_array, level, parent_path)
    """
    if not full_path:
        return None, None, [], 0, None
    
    # Заменяем обратные слеши на прямые
    path_normalized = full_path.replace('\\', '/')
    
    # Разбиваем на элементы
    path_array = [part.strip() for part in path_normalized.split('/') if part.strip()]
    
    if not path_array:
        return None, None, [], 0, None
    
    # Название категории - последний элемент
    name = path_array[-1]
    
    # Полный путь
    path = '/'.join(path_array)
    
    # Уровень вложенности
    level = len(path_array)
    
    # Путь к родительской категории
    parent_path = '/'.join(path_array[:-1]) if level > 1 else None
    
    return name, path, path_array, level, parent_path


def aggregate_categories(collection):
    """
    Агрегация категорий из коллекции товаров
    Возвращает словарь: (partner, category_id) -> {data, count}
    """
    print("📊 Агрегация категорий из коллекции товаров...")
    
    pipeline = [
        {
            '$group': {
                '_id': {
                    'partner': '$Partner_Name',
                    'category_id': '$Category_ID',
                    'category_path': '$Category_FullPathName'
                },
                'count': {'$sum': 1}
            }
        },
        {
            '$project': {
                'partner': '$_id.partner',
                'category_id': '$_id.category_id',
                'category_path': '$_id.category_path',
                'total_products': '$count'
            }
        }
    ]
    
    categories_data = {}
    batch_size = 1000
    processed = 0
    
    for doc in collection.aggregate(pipeline, allowDiskUse=True):
        partner = doc.get('partner', '')
        category_id = doc.get('category_id', '')
        category_path = doc.get('category_path', '')
        total_products = doc.get('total_products', 0)
        
        key = (partner, category_id)
        
        # Парсим путь категории
        name, path, path_array, level, parent_path = parse_category_path(category_path)
        
        if name is None:
            continue
        
        categories_data[key] = {
            'partner': partner,
            'category_id': str(category_id),
            'category_path': category_path,
            'name': name,
            'path': path,
            'path_array': path_array,
            'level': level,
            'parent_path': parent_path,
            'total_products': total_products
        }
        
        processed += 1
        if processed % batch_size == 0:
            print(f"  Обработано категорий: {processed:,}", end='\r')
    
    print(f"\n✓ Обработано уникальных категорий: {len(categories_data):,}")
    return categories_data


def create_category_documents(categories_data):
    """
    Создание документов категорий для вставки в MongoDB
    """
    print("\n📝 Формирование документов категорий...")
    
    documents = []
    now = datetime.now(timezone.utc)
    
    for (partner, category_id), data in categories_data.items():
        # Формируем _id: "partner_categoryid"
        doc_id = f"{partner}_{category_id}"
        
        document = {
            '_id': doc_id,
            'partner': data['partner'],
            'category_id': data['category_id'],
            'name': data['name'],
            'path': data['path'],
            'path_array': data['path_array'],
            'level': data['level'],
            'parent_path': data['parent_path'],
            'metadata': {
                'total_products': data['total_products'],
                'last_updated': now
            }
        }
        
        documents.append(document)
    
    print(f"✓ Сформировано документов: {len(documents):,}")
    return documents


def insert_categories(db, documents):
    """
    Вставка категорий в коллекцию
    """
    print("\n📥 Вставка категорий в коллекцию...")
    
    collection = db[CATEGORIES_COLLECTION]
    
    # Очистка коллекции перед загрузкой
    print("  Очистка существующей коллекции...")
    collection.delete_many({})
    
    # Вставка батчами
    batch_size = 1000
    total_inserted = 0
    
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i + batch_size]
        result = collection.insert_many(batch)
        total_inserted += len(result.inserted_ids)
        print(f"  Вставлено категорий: {total_inserted:,}/{len(documents):,}", end='\r')
    
    print(f"\n✓ Успешно вставлено категорий: {total_inserted:,}")
    
    # Создание индексов
    print("\n📇 Создание индексов...")
    collection.create_index('partner')
    collection.create_index('category_id')
    collection.create_index('level')
    collection.create_index('path')
    collection.create_index('parent_path')
    collection.create_index([('partner', 1), ('category_id', 1)], unique=True)
    print("✓ Индексы созданы")


def generate_statistics(db):
    """
    Генерация статистики по категориям
    """
    print("\n" + "=" * 80)
    print("СТАТИСТИКА ПО КАТЕГОРИЯМ")
    print("=" * 80)
    
    collection = db[CATEGORIES_COLLECTION]
    
    # Общее количество категорий
    total_categories = collection.count_documents({})
    print(f"Общее количество категорий: {total_categories:,}")
    
    # Распределение по уровням
    print("\nРаспределение по уровням вложенности:")
    pipeline = [
        {
            '$group': {
                '_id': '$level',
                'count': {'$sum': 1}
            }
        },
        {
            '$sort': {'_id': 1}
        }
    ]
    
    level_distribution = list(collection.aggregate(pipeline))
    for item in level_distribution:
        level = item['_id']
        count = item['count']
        percentage = (count / total_categories) * 100
        print(f"  Уровень {level}: {count:,} категорий ({percentage:.1f}%)")
    
    # Топ-10 категорий по количеству товаров
    print("\nТоп-10 категорий по количеству товаров:")
    top_categories = collection.find().sort('metadata.total_products', -1).limit(10)
    for i, cat in enumerate(top_categories, 1):
        print(f"  {i}. {cat['name']} (уровень {cat['level']})")
        print(f"     Путь: {cat['path'][:70]}")
        print(f"     Товаров: {cat['metadata']['total_products']:,}")
    
    # Статистика по партнерам
    print("\nСтатистика по партнерам:")
    pipeline = [
        {
            '$group': {
                '_id': '$partner',
                'count': {'$sum': 1},
                'total_products': {'$sum': '$metadata.total_products'}
            }
        }
    ]
    
    partner_stats = list(collection.aggregate(pipeline))
    for stat in partner_stats:
        partner = stat['_id'] if stat['_id'] else '(без партнера)'
        print(f"  {partner}: {stat['count']:,} категорий, {stat['total_products']:,} товаров")


def main():
    """Основная функция"""
    print("=" * 80)
    print("СОЗДАНИЕ КОЛЛЕКЦИИ КАТЕГОРИЙ (categories)")
    print("=" * 80)
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    products_collection = db[PRODUCTS_COLLECTION]
    
    # Проверка наличия данных
    products_count = products_collection.count_documents({})
    if products_count == 0:
        print("✗ Коллекция товаров пуста. Сначала загрузите данные.")
        sys.exit(1)
    
    print(f"✓ Найдено товаров в коллекции: {products_count:,}\n")
    
    # Агрегация категорий
    categories_data = aggregate_categories(products_collection)
    
    # Создание документов
    documents = create_category_documents(categories_data)
    
    # Вставка в MongoDB
    insert_categories(db, documents)
    
    # Генерация статистики
    generate_statistics(db)
    
    print("\n" + "=" * 80)
    print("✓ Коллекция categories успешно создана!")
    print("=" * 80)
    
    client.close()


if __name__ == '__main__':
    main()

