#!/usr/bin/env python3
"""
Проверка структуры документов в коллекции categories
"""

import os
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
        return client
    except ConnectionFailure as e:
        print(f"✗ Ошибка подключения к MongoDB: {e}")
        return None


def verify_structure(client):
    """Проверка структуры документов"""
    db = client[MONGO_DB]
    collection = db[CATEGORIES_COLLECTION]
    
    print("=" * 80)
    print("ПРОВЕРКА СТРУКТУРЫ ДОКУМЕНТОВ КАТЕГОРИЙ")
    print("=" * 80)
    
    # Получаем несколько примеров документов
    samples = list(collection.find().limit(3))
    
    if not samples:
        print("✗ Коллекция пуста")
        return
    
    print(f"\n✓ Найдено документов: {collection.count_documents({}):,}")
    print(f"\nПримеры документов:\n")
    
    for i, doc in enumerate(samples, 1):
        print(f"Пример {i}:")
        print(f"  _id: {doc.get('_id')}")
        print(f"  partner: {doc.get('partner')}")
        print(f"  category_id: {doc.get('category_id')}")
        print(f"  name: {doc.get('name')}")
        print(f"  path: {doc.get('path')}")
        print(f"  path_array: {doc.get('path_array')}")
        print(f"  level: {doc.get('level')}")
        print(f"  parent_path: {doc.get('parent_path')}")
        print(f"  metadata.total_products: {doc.get('metadata', {}).get('total_products')}")
        print(f"  metadata.last_updated: {doc.get('metadata', {}).get('last_updated')}")
        print()
    
    # Проверка обязательных полей
    print("Проверка обязательных полей:")
    required_fields = ['_id', 'partner', 'category_id', 'name', 'path', 'path_array', 'level', 'metadata']
    
    all_valid = True
    for field in required_fields:
        count = collection.count_documents({field: {'$exists': True}})
        total = collection.count_documents({})
        if count == total:
            print(f"  ✓ {field}: присутствует во всех документах")
        else:
            print(f"  ✗ {field}: отсутствует в {total - count} документах")
            all_valid = False
    
    if all_valid:
        print("\n✓ Все обязательные поля присутствуют во всех документах")
    else:
        print("\n✗ Некоторые обязательные поля отсутствуют")


if __name__ == '__main__':
    client = connect_to_mongodb()
    if client:
        verify_structure(client)
        client.close()


