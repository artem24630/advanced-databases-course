#!/usr/bin/env python3
"""
Скрипт для проверки подключения к MongoDB и создания тестовой базы данных
"""

import sys
import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')


def check_connection():
    """Проверка подключения к MongoDB"""
    print("=" * 60)
    print("Проверка подключения к MongoDB")
    print("=" * 60)
    
    try:
        connection_string = f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
        print(f"Подключение к: {MONGO_HOST}:{MONGO_PORT}")
        
        client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
        
        # Проверка ping
        result = client.admin.command('ping')
        print(f"✓ Успешное подключение к MongoDB")
        print(f"  Ответ сервера: {result}")
        
        # Получение информации о сервере
        server_info = client.server_info()
        print(f"\n📊 Информация о сервере:")
        print(f"  Версия MongoDB: {server_info.get('version', 'N/A')}")
        print(f"  Платформа: {server_info.get('targetMinOS', 'N/A')}")
        
        return client
        
    except ConnectionFailure as e:
        print(f"✗ Ошибка подключения к MongoDB: {e}")
        print("\nПроверьте:")
        print("  1. Запущен ли контейнер MongoDB: docker compose ps")
        print("  2. Правильность параметров подключения")
        print("  3. Доступность порта 27017")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Неожиданная ошибка: {e}")
        sys.exit(1)


def check_database(client):
    """Проверка и создание тестовой базы данных"""
    print("\n" + "=" * 60)
    print("Проверка базы данных")
    print("=" * 60)
    
    try:
        db = client[MONGO_DB]
        
        # Проверка существования базы данных
        db_list = client.list_database_names()
        if MONGO_DB in db_list:
            print(f"✓ База данных '{MONGO_DB}' существует")
        else:
            print(f"⚠ База данных '{MONGO_DB}' не существует, будет создана при первом использовании")
        
        # Создание тестовой коллекции
        from datetime import datetime
        test_collection = db['test_collection']
        test_doc = {
            'test': True,
            'message': 'Test document for connection verification',
            'timestamp': datetime.now()
        }
        
        result = test_collection.insert_one(test_doc)
        print(f"✓ Тестовая коллекция создана")
        print(f"  Вставлен документ с ID: {result.inserted_id}")
        
        # Проверка чтения
        retrieved = test_collection.find_one({'_id': result.inserted_id})
        if retrieved:
            print(f"✓ Успешное чтение документа")
        
        # Удаление тестового документа
        test_collection.delete_one({'_id': result.inserted_id})
        print(f"✓ Тестовый документ удален")
        
        # Статистика по коллекциям
        collections = db.list_collection_names()
        print(f"\n📊 Коллекции в базе данных '{MONGO_DB}':")
        if collections:
            for coll_name in collections:
                count = db[coll_name].count_documents({})
                print(f"  - {coll_name}: {count} документов")
        else:
            print("  (нет коллекций)")
        
        print(f"\n✓ База данных '{MONGO_DB}' готова к использованию")
        
    except OperationFailure as e:
        print(f"✗ Ошибка при работе с базой данных: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Неожиданная ошибка: {e}")
        sys.exit(1)


def check_python_environment():
    """Проверка Python окружения"""
    print("\n" + "=" * 60)
    print("Проверка Python окружения")
    print("=" * 60)
    
    try:
        import pandas as pd
        print(f"✓ pandas установлен: версия {pd.__version__}")
    except ImportError:
        print("✗ pandas не установлен")
        print("  Установите: pip install pandas")
        return False
    
    try:
        import pymongo
        print(f"✓ pymongo установлен: версия {pymongo.__version__}")
    except ImportError:
        print("✗ pymongo не установлен")
        print("  Установите: pip install pymongo")
        return False
    
    try:
        import pyarrow
        print(f"✓ pyarrow установлен: версия {pyarrow.__version__}")
    except ImportError:
        print("⚠ pyarrow не установлен (требуется для чтения Parquet)")
        print("  Установите: pip install pyarrow")
    
    # Проверка возможности чтения Parquet
    try:
        parquet_file = os.path.join(os.path.dirname(__file__), 
                                   'ozon_inference_2025_10_17_offers_2025_10_17.pq')
        if os.path.exists(parquet_file):
            df = pd.read_parquet(parquet_file, nrows=1)
            print(f"✓ Parquet файл доступен для чтения")
            print(f"  Колонки: {list(df.columns)[:5]}... (всего {len(df.columns)})")
        else:
            print(f"⚠ Parquet файл не найден: {parquet_file}")
    except Exception as e:
        print(f"⚠ Ошибка при чтении Parquet файла: {e}")
    
    return True


def main():
    """Основная функция"""
    # Проверка Python окружения
    if not check_python_environment():
        print("\n✗ Python окружение не готово")
        sys.exit(1)
    
    # Проверка подключения
    client = check_connection()
    
    # Проверка базы данных
    check_database(client)
    
    print("\n" + "=" * 60)
    print("✓ Все проверки пройдены успешно!")
    print("=" * 60)
    print(f"\nПодключение к MongoDB:")
    print(f"  Host: {MONGO_HOST}:{MONGO_PORT}")
    print(f"  Database: {MONGO_DB}")
    print(f"  User: {MONGO_USER}")
    print(f"\nСтрока подключения для MongoDB Compass:")
    print(f"  mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/{MONGO_DB}")
    
    client.close()


if __name__ == '__main__':
    main()

