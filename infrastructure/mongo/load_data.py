#!/usr/bin/env python3
"""
Скрипт для загрузки данных из Parquet файла в MongoDB
Поля: Partner_Name, Category_ID, Category_FullPathName, Offer_ID, Offer_Name, Offer_Type
"""

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
import sys
import os
from pathlib import Path

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')
MONGO_COLLECTION = os.getenv('MONGO_COLLECTION', 'offers')

# Путь к parquet файлу
PARQUET_FILE = Path(__file__).parent / 'ozon_inference_2025_10_17_offers_2025_10_17.pq'


def connect_to_mongodb():
    """Подключение к MongoDB"""
    try:
        connection_string = f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
        client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
        # Проверка подключения
        client.admin.command('ping')
        print(f"✓ Успешное подключение к MongoDB на {MONGO_HOST}:{MONGO_PORT}")
        return client
    except ConnectionFailure as e:
        print(f"✗ Ошибка подключения к MongoDB: {e}")
        sys.exit(1)


def load_parquet_data():
    """Загрузка данных из Parquet файла"""
    if not PARQUET_FILE.exists():
        print(f"✗ Файл не найден: {PARQUET_FILE}")
        sys.exit(1)
    
    print(f"📖 Чтение данных из {PARQUET_FILE.name}...")
    try:
        df = pd.read_parquet(PARQUET_FILE)
        print(f"✓ Загружено строк: {len(df)}")
        
        # Проверка наличия необходимых колонок
        required_columns = ['Partner_Name', 'Category_ID', 'Category_FullPathName', 
                           'Offer_ID', 'Offer_Name', 'Offer_Type']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            print(f"✗ Отсутствуют колонки: {missing_columns}")
            print(f"  Доступные колонки: {list(df.columns)}")
            sys.exit(1)
        
        # Выбор только необходимых колонок
        df = df[required_columns]
        
        # Удаление строк с пустыми значениями в ключевых полях
        df = df.dropna(subset=['Offer_ID', 'Offer_Name'])
        
        # Преобразование в список словарей для MongoDB
        records = df.to_dict('records')
        print(f"✓ Подготовлено записей для вставки: {len(records)}")
        
        return records
    except Exception as e:
        print(f"✗ Ошибка при чтении Parquet файла: {e}")
        sys.exit(1)


def insert_to_mongodb(client, records):
    """Вставка данных в MongoDB"""
    db = client[MONGO_DB]
    collection = db[MONGO_COLLECTION]
    
    try:
        # Очистка коллекции перед загрузкой (опционально)
        print(f"🗑️  Очистка коллекции {MONGO_COLLECTION}...")
        collection.delete_many({})
        
        # Вставка данных батчами по 1000 записей
        print(f"📥 Вставка данных в коллекцию {MONGO_COLLECTION}...")
        batch_size = 1000
        total_inserted = 0
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            result = collection.insert_many(batch)
            total_inserted += len(result.inserted_ids)
            print(f"  Вставлено записей: {total_inserted}/{len(records)}", end='\r')
        
        print(f"\n✓ Успешно вставлено записей: {total_inserted}")
        
        # Создание индексов
        print("📇 Создание индексов...")
        collection.create_index("Offer_ID", unique=True)
        collection.create_index("Category_ID")
        collection.create_index("Partner_Name")
        collection.create_index("Offer_Type")
        print("✓ Индексы созданы")
        
        # Статистика
        stats = collection.count_documents({})
        print(f"\n📊 Статистика коллекции:")
        print(f"  Всего документов: {stats}")
        print(f"  Коллекция: {MONGO_DB}.{MONGO_COLLECTION}")
        
    except OperationFailure as e:
        print(f"✗ Ошибка при вставке данных: {e}")
        sys.exit(1)


def main():
    """Основная функция"""
    print("=" * 60)
    print("Загрузка данных в MongoDB")
    print("=" * 60)
    
    # Подключение к MongoDB
    client = connect_to_mongodb()
    
    # Загрузка данных из Parquet
    records = load_parquet_data()
    
    # Вставка в MongoDB
    insert_to_mongodb(client, records)
    
    print("\n" + "=" * 60)
    print("✓ Загрузка завершена успешно!")
    print("=" * 60)
    
    client.close()


if __name__ == '__main__':
    main()

