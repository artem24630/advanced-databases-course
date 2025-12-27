#!/usr/bin/env python3
"""
Создание коллекции товаров (products) с денормализованной информацией о категориях
Паттерн: Embedded Documents
"""

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
from datetime import datetime, timezone
from pathlib import Path
import sys
import os

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')
PRODUCTS_COLLECTION = 'products'

# Путь к parquet файлу
PARQUET_FILE = Path(__file__).parent / 'ozon_inference_2025_10_17_offers_2025_10_17.pq'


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
    Парсинг пути категории для создания breadcrumbs
    Возвращает: (name, full_path_normalized, breadcrumbs)
    """
    if not full_path:
        return None, None, []
    
    # Заменяем обратные слеши на прямые
    full_path_normalized = full_path.replace('\\', '/')
    
    # Разбиваем на элементы
    path_parts = [part.strip() for part in full_path_normalized.split('/') if part.strip()]
    
    if not path_parts:
        return None, None, []
    
    # Название категории - последний элемент
    name = path_parts[-1]
    
    # Создаем breadcrumbs
    breadcrumbs = []
    for level, part in enumerate(path_parts, start=1):
        breadcrumbs.append({
            'level': level,
            'name': part
        })
    
    return name, full_path_normalized, breadcrumbs


def create_product_document(row, now):
    """
    Создание документа товара с денормализованной информацией о категории
    """
    partner = str(row.get('Partner_Name', '')).strip()
    offer_id = str(row.get('Offer_ID', '')).strip()
    offer_name = str(row.get('Offer_Name', '')).strip()
    offer_type = str(row.get('Offer_Type', '')).strip()
    category_id = str(row.get('Category_ID', '')).strip()
    category_full_path = str(row.get('Category_FullPathName', '')).strip()
    
    # Пропускаем записи с пустыми ключевыми полями
    if not offer_id or not offer_name:
        return None
    
    # Формируем _id: "partner_offerid" (например, "_ozon1606856085")
    # Формат: "_{partner}{offer_id}" (подчеркивание только в начале)
    doc_id = f"{partner}{offer_id}"
    
    # Парсим категорию
    category_name, category_full_path_normalized, breadcrumbs = parse_category_path(category_full_path)
    
    # Создаем документ
    document = {
        '_id': doc_id,
        'partner': partner,
        'offer_id': offer_id,
        'name': offer_name,
        'type': offer_type,
        'category': {
            'id': category_id,
            'name': category_name if category_name else '',
            'full_path': category_full_path_normalized if category_full_path_normalized else '',
            'breadcrumbs': breadcrumbs
        },
        'created_at': now,
        'updated_at': now
    }
    
    return document


def load_and_transform_data():
    """Загрузка данных из Parquet и преобразование в документы"""
    if not PARQUET_FILE.exists():
        print(f"✗ Файл не найден: {PARQUET_FILE}")
        sys.exit(1)
    
    print(f"📖 Чтение данных из {PARQUET_FILE.name}...")
    try:
        df = pd.read_parquet(PARQUET_FILE)
        print(f"✓ Загружено строк: {len(df):,}")
        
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
        initial_count = len(df)
        df = df.dropna(subset=['Offer_ID', 'Offer_Name'])
        dropped_count = initial_count - len(df)
        if dropped_count > 0:
            print(f"  Удалено строк с пустыми ключевыми полями: {dropped_count:,}")
        
        print(f"✓ Обрабатывается записей: {len(df):,}")
        
        # Преобразование в документы
        print("📝 Преобразование данных в документы...")
        now = datetime.now(timezone.utc)
        documents = []
        
        for idx, row in df.iterrows():
            doc = create_product_document(row, now)
            if doc:
                documents.append(doc)
            
            if (idx + 1) % 100000 == 0:
                print(f"  Обработано: {idx + 1:,}/{len(df):,}", end='\r')
        
        print(f"\n✓ Сформировано документов: {len(documents):,}")
        return documents
        
    except Exception as e:
        print(f"✗ Ошибка при чтении Parquet файла: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def insert_products(db, documents):
    """Вставка товаров в коллекцию"""
    print(f"\n📥 Вставка товаров в коллекцию {PRODUCTS_COLLECTION}...")
    
    collection = db[PRODUCTS_COLLECTION]
    
    # Очистка коллекции перед загрузкой
    print("  Очистка существующей коллекции...")
    collection.delete_many({})
    
    # Вставка батчами
    batch_size = 1000
    total_inserted = 0
    
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i + batch_size]
        try:
            result = collection.insert_many(batch, ordered=False)
            total_inserted += len(result.inserted_ids)
        except OperationFailure as e:
            # Если есть дубликаты, вставляем по одному
            for doc in batch:
                try:
                    collection.insert_one(doc)
                    total_inserted += 1
                except OperationFailure:
                    pass  # Пропускаем дубликаты
        
        if (i + batch_size) % 100000 == 0 or i + batch_size >= len(documents):
            print(f"  Вставлено товаров: {total_inserted:,}/{len(documents):,}", end='\r')
    
    print(f"\n✓ Успешно вставлено товаров: {total_inserted:,}")
    
    # Создание индексов
    print("\n📇 Создание индексов...")
    try:
        collection.create_index('partner')
        collection.create_index('offer_id')
        collection.create_index('type')
        collection.create_index('category.id')
        collection.create_index('category.full_path')
        collection.create_index([('partner', 1), ('offer_id', 1)], unique=True)
        print("✓ Индексы созданы")
    except Exception as e:
        print(f"⚠ Предупреждение при создании индексов: {e}")


def generate_statistics(db):
    """Генерация статистики по товарам"""
    print("\n" + "=" * 80)
    print("СТАТИСТИКА ПО ТОВАРАМ")
    print("=" * 80)
    
    collection = db[PRODUCTS_COLLECTION]
    
    # Общее количество товаров
    total_products = collection.count_documents({})
    print(f"\nОбщее количество товаров: {total_products:,}")
    
    # Топ-5 типов товаров по частоте встречаемости
    print("\nТоп-5 типов товаров по частоте встречаемости:")
    pipeline = [
        {
            '$group': {
                '_id': '$type',
                'count': {'$sum': 1}
            }
        },
        {
            '$sort': {'count': -1}
        },
        {
            '$limit': 5
        },
        {
            '$project': {
                'type': '$_id',
                'count': 1,
                '_id': 0
            }
        }
    ]
    
    top_types = list(collection.aggregate(pipeline))
    for i, item in enumerate(top_types, 1):
        product_type = item['type'] if item['type'] else '(без типа)'
        count = item['count']
        percentage = (count / total_products) * 100 if total_products > 0 else 0
        print(f"  {i}. {product_type[:60]}")
        print(f"     Количество: {count:,} ({percentage:.2f}%)")
    
    # Распределение товаров по партнерам
    print("\nРаспределение товаров по партнерам:")
    pipeline = [
        {
            '$group': {
                '_id': '$partner',
                'count': {'$sum': 1}
            }
        },
        {
            '$sort': {'count': -1}
        },
        {
            '$project': {
                'partner': '$_id',
                'count': 1,
                '_id': 0
            }
        }
    ]
    
    partner_distribution = list(collection.aggregate(pipeline))
    for item in partner_distribution:
        partner = item['partner'] if item['partner'] else '(без партнера)'
        count = item['count']
        percentage = (count / total_products) * 100 if total_products > 0 else 0
        print(f"  {partner}: {count:,} товаров ({percentage:.2f}%)")
    
    # Пример документа с полной структурой
    print("\n" + "=" * 80)
    print("ПРИМЕР ДОКУМЕНТА С ПОЛНОЙ СТРУКТУРОЙ")
    print("=" * 80)
    sample = collection.find_one()
    if sample:
        import json
        # Преобразуем ISODate в строку для вывода
        sample_display = json.loads(json.dumps(sample, default=str, ensure_ascii=False, indent=2))
        print(json.dumps(sample_display, ensure_ascii=False, indent=2))
    else:
        print("  Документы не найдены")


def main():
    """Основная функция"""
    print("=" * 80)
    print("СОЗДАНИЕ КОЛЛЕКЦИИ ТОВАРОВ (products)")
    print("Паттерн: Embedded Documents (денормализация категорий)")
    print("=" * 80)
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    
    # Загрузка и преобразование данных
    documents = load_and_transform_data()
    
    # Вставка в MongoDB
    insert_products(db, documents)
    
    # Генерация статистики
    generate_statistics(db)
    
    print("\n" + "=" * 80)
    print("✓ Коллекция products успешно создана!")
    print("=" * 80)
    
    client.close()


if __name__ == '__main__':
    main()

