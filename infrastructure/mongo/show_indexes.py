#!/usr/bin/env python3
"""
Вывод индексов в формате, аналогичном db.collection.getIndexes()
Для скриншота задания 1.4
"""

import os
import json
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import sys

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')


def connect_to_mongodb():
    """Подключение к MongoDB"""
    try:
        connection_string = f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
        client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        return client
    except ConnectionFailure as e:
        print(f"✗ Ошибка подключения к MongoDB: {e}")
        sys.exit(1)


def format_index(index):
    """Форматирование индекса для вывода"""
    result = {
        'v': index.get('v', 2),
        'key': index.get('key', {}),
        'name': index.get('name', 'unnamed')
    }
    
    if index.get('unique'):
        result['unique'] = True
    if index.get('sparse'):
        result['sparse'] = True
    if index.get('background'):
        result['background'] = True
    if 'textIndexVersion' in index:
        result['textIndexVersion'] = index.get('textIndexVersion')
    if 'weights' in index:
        result['weights'] = index.get('weights')
    
    return result


def main():
    """Основная функция"""
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    
    print("=" * 80)
    print("ВЫВОД ИНДЕКСОВ (аналог db.collection.getIndexes())")
    print("=" * 80)
    
    for collection_name in ['categories', 'products']:
        print(f"\n{'=' * 80}")
        print(f"db.{collection_name}.getIndexes()")
        print('=' * 80)
        
        collection = db[collection_name]
        
        try:
            indexes = list(collection.list_indexes())
            
            # Форматируем индексы
            formatted_indexes = [format_index(idx) for idx in indexes]
            
            # Выводим в формате JSON (как в MongoDB)
            print(json.dumps(formatted_indexes, indent=2, ensure_ascii=False, default=str))
            
        except Exception as e:
            print(f"Ошибка: {e}")
    
    print("\n" + "=" * 80)
    client.close()


if __name__ == '__main__':
    main()

