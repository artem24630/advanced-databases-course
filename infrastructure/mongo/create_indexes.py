#!/usr/bin/env python3
"""
Создание индексов для оптимизации запросов
Задание 1.4: Индексы для иерархических данных
"""

import os
from pymongo import MongoClient, TEXT
from pymongo.errors import ConnectionFailure, OperationFailure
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
        print("✓ Подключение к MongoDB установлено\n")
        return client
    except ConnectionFailure as e:
        print(f"✗ Ошибка подключения к MongoDB: {e}")
        sys.exit(1)


def create_categories_indexes(db):
    """Создание индексов для коллекции categories"""
    print("=" * 80)
    print("СОЗДАНИЕ ИНДЕКСОВ ДЛЯ КОЛЛЕКЦИИ categories")
    print("=" * 80)
    
    collection = db['categories']
    
    # Проверка существования коллекции
    if collection.count_documents({}) == 0:
        print("⚠ Коллекция categories пуста или не существует")
        print("  Пропускаем создание индексов для categories\n")
        return
    
    indexes_created = []
    
    try:
        # 1. Текстовый индекс на поле path — для полнотекстового поиска по категориям
        print("1. Создание текстового индекса на поле path...")
        try:
            collection.create_index([('path', TEXT)], name='path_text')
            indexes_created.append('path_text')
            print("   ✓ Текстовый индекс на path создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Текстовый индекс на path уже существует")
            else:
                raise
        
        # 2. Индекс на поле path_array — для запросов "найти все подкатегории"
        print("2. Создание индекса на поле path_array...")
        try:
            collection.create_index('path_array', name='path_array_idx')
            indexes_created.append('path_array_idx')
            print("   ✓ Индекс на path_array создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Индекс на path_array уже существует")
            else:
                raise
        
        # 3. Составной индекс на поля partner и level — для выборок категорий определенного уровня у партнера
        print("3. Создание составного индекса на (partner, level)...")
        try:
            collection.create_index([('partner', 1), ('level', 1)], name='partner_level_idx')
            indexes_created.append('partner_level_idx')
            print("   ✓ Составной индекс на (partner, level) создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Составной индекс на (partner, level) уже существует")
            else:
                raise
        
        # 4. Индекс на поле metadata.total_products — для сортировки по популярности категорий
        print("4. Создание индекса на metadata.total_products...")
        try:
            collection.create_index('metadata.total_products', name='total_products_idx')
            indexes_created.append('total_products_idx')
            print("   ✓ Индекс на metadata.total_products создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Индекс на metadata.total_products уже существует")
            else:
                raise
        
        print(f"\n✓ Создано новых индексов для categories: {len(indexes_created)}")
        
    except Exception as e:
        print(f"✗ Ошибка при создании индексов для categories: {e}")
        import traceback
        traceback.print_exc()


def create_products_indexes(db):
    """Создание индексов для коллекции products"""
    print("\n" + "=" * 80)
    print("СОЗДАНИЕ ИНДЕКСОВ ДЛЯ КОЛЛЕКЦИИ products")
    print("=" * 80)
    
    collection = db['products']
    
    # Проверка существования коллекции
    if collection.count_documents({}) == 0:
        print("⚠ Коллекция products пуста или не существует")
        print("  Пропускаем создание индексов для products\n")
        return
    
    indexes_created = []
    
    try:
        # 1. Составной индекс на поля partner и category.id — для выборки товаров категории
        print("1. Создание составного индекса на (partner, category.id)...")
        try:
            collection.create_index([('partner', 1), ('category.id', 1)], name='partner_category_id_idx')
            indexes_created.append('partner_category_id_idx')
            print("   ✓ Составной индекс на (partner, category.id) создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Составной индекс на (partner, category.id) уже существует")
            else:
                raise
        
        # 2. Индекс на поле category.breadcrumbs.name — для поиска по любому уровню категории
        print("2. Создание индекса на category.breadcrumbs.name...")
        try:
            collection.create_index('category.breadcrumbs.name', name='breadcrumbs_name_idx')
            indexes_created.append('breadcrumbs_name_idx')
            print("   ✓ Индекс на category.breadcrumbs.name создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Индекс на category.breadcrumbs.name уже существует")
            else:
                raise
        
        # 3. Составной индекс на поля type и partner — для аналитики по типам товаров
        print("3. Создание составного индекса на (type, partner)...")
        try:
            collection.create_index([('type', 1), ('partner', 1)], name='type_partner_idx')
            indexes_created.append('type_partner_idx')
            print("   ✓ Составной индекс на (type, partner) создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Составной индекс на (type, partner) уже существует")
            else:
                raise
        
        # 4. Индекс на поле offer_id — для быстрого поиска товара по идентификатору
        print("4. Создание индекса на offer_id...")
        try:
            collection.create_index('offer_id', name='offer_id_idx')
            indexes_created.append('offer_id_idx')
            print("   ✓ Индекс на offer_id создан")
        except OperationFailure as e:
            if 'already exists' in str(e).lower() or 'duplicate' in str(e).lower():
                print("   ⚠ Индекс на offer_id уже существует")
            else:
                raise
        
        print(f"\n✓ Создано новых индексов для products: {len(indexes_created)}")
        
    except Exception as e:
        print(f"✗ Ошибка при создании индексов для products: {e}")
        import traceback
        traceback.print_exc()


def get_indexes_info(db, collection_name):
    """Получение информации об индексах коллекции"""
    collection = db[collection_name]
    
    try:
        # Получаем список индексов
        indexes = collection.list_indexes()
        index_list = list(indexes)
        
        # Получаем статистику коллекции
        stats = db.command('collStats', collection_name)
        
        return index_list, stats
    except Exception as e:
        print(f"⚠ Ошибка при получении информации об индексах для {collection_name}: {e}")
        return [], {}


def format_bytes(bytes_size):
    """Форматирование размера в байтах"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} PB"


def display_indexes_info(db):
    """Отображение информации об индексах"""
    print("\n" + "=" * 80)
    print("ИНФОРМАЦИЯ ОБ ИНДЕКСАХ")
    print("=" * 80)
    
    for collection_name in ['categories', 'products']:
        print(f"\n{'=' * 80}")
        print(f"КОЛЛЕКЦИЯ: {collection_name}")
        print('=' * 80)
        
        index_list, stats = get_indexes_info(db, collection_name)
        
        if not index_list:
            print("  Коллекция не существует или пуста")
            continue
        
        # Вывод списка индексов
        print(f"\n📇 Список индексов (всего: {len(index_list)}):")
        print("-" * 80)
        
        for idx in index_list:
            idx_name = idx.get('name', 'unnamed')
            idx_key = idx.get('key', {})
            
            # Формируем описание ключей индекса
            key_parts = []
            for key, direction in idx_key.items():
                if direction == 1:
                    key_parts.append(f"{key} (asc)")
                elif direction == -1:
                    key_parts.append(f"{key} (desc)")
                elif direction == 'text':
                    key_parts.append(f"{key} (text)")
                else:
                    key_parts.append(f"{key} ({direction})")
            
            key_str = ", ".join(key_parts) if key_parts else "нет ключей"
            
            # Дополнительная информация
            extra_info = []
            if idx.get('unique'):
                extra_info.append("UNIQUE")
            if idx.get('sparse'):
                extra_info.append("SPARSE")
            if idx.get('background'):
                extra_info.append("BACKGROUND")
            
            extra_str = f" [{', '.join(extra_info)}]" if extra_info else ""
            
            print(f"  • {idx_name}: {key_str}{extra_str}")
        
        # Статистика по размерам
        if stats:
            total_size = stats.get('size', 0)
            index_size = stats.get('totalIndexSize', 0)
            storage_size = stats.get('storageSize', 0)
            index_storage_size = stats.get('indexSize', 0)
            count = stats.get('count', 0)
            
            print(f"\n📊 Статистика коллекции:")
            print("-" * 80)
            print(f"  Количество документов: {count:,}")
            print(f"  Размер данных: {format_bytes(total_size)}")
            print(f"  Размер хранилища: {format_bytes(storage_size)}")
            print(f"  Размер индексов: {format_bytes(index_size)}")
            if index_storage_size and index_storage_size != index_size:
                print(f"  Размер хранилища индексов: {format_bytes(index_storage_size)}")
            
            # Процент индексов от данных
            if total_size > 0:
                index_percentage = (index_size / total_size) * 100
                print(f"\n  📈 Индексы занимают {index_percentage:.2f}% от размера данных")
                
                # Рекомендации MongoDB
                print(f"\n  💡 Рекомендации MongoDB:")
                if index_percentage < 10:
                    print(f"     ✓ Отлично! Индексы занимают менее 10% от данных")
                elif index_percentage < 20:
                    print(f"     ✓ Хорошо! Индексы занимают менее 20% от данных")
                elif index_percentage < 50:
                    print(f"     ⚠ Приемлемо. Индексы занимают {index_percentage:.1f}% от данных")
                    print(f"     Рекомендуется следить за ростом индексов")
                else:
                    print(f"     ⚠ Внимание! Индексы занимают {index_percentage:.1f}% от данных")
                    print(f"     Рекомендуется пересмотреть стратегию индексирования")
            
            # Соотношение с размером хранилища
            if storage_size > 0:
                storage_percentage = (index_storage_size / storage_size) * 100 if index_storage_size else (index_size / storage_size) * 100
                print(f"  📦 Индексы занимают {storage_percentage:.2f}% от размера хранилища")


def main():
    """Основная функция"""
    print("=" * 80)
    print("СОЗДАНИЕ ИНДЕКСОВ ДЛЯ ОПТИМИЗАЦИИ ЗАПРОСОВ")
    print("Задание 1.4: Индексы для иерархических данных")
    print("=" * 80)
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    
    # Создание индексов
    create_categories_indexes(db)
    create_products_indexes(db)
    
    # Вывод информации об индексах
    display_indexes_info(db)
    
    print("\n" + "=" * 80)
    print("✓ Создание индексов завершено!")
    print("=" * 80)
    print("\n💡 Для просмотра индексов в MongoDB Compass:")
    print("   1. Откройте коллекцию")
    print("   2. Перейдите на вкладку 'Indexes'")
    print("   3. Или выполните в mongosh: db.categories.getIndexes()")
    print("      и db.products.getIndexes()")
    
    client.close()


if __name__ == '__main__':
    main()

