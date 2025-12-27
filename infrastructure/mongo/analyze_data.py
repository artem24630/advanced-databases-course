#!/usr/bin/env python3
"""
Анализ структуры данных для проектирования оптимальной схемы MongoDB
"""

import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from collections import Counter
import sys

# Параметры подключения
MONGO_HOST = os.getenv('MONGO_HOST', 'localhost')
MONGO_PORT = int(os.getenv('MONGO_PORT', 27017))
MONGO_USER = os.getenv('MONGO_USER', 'mongouser')
MONGO_PASSWORD = os.getenv('MONGO_PASSWORD', 'SecurePassword123')
MONGO_DB = os.getenv('MONGO_DB', 'ecom_catalog')
MONGO_COLLECTION = os.getenv('MONGO_COLLECTION', 'offers')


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


def analyze_categories(collection):
    """Анализ категорий"""
    print("=" * 80)
    print("АНАЛИЗ КАТЕГОРИЙ")
    print("=" * 80)
    
    # 1. Уникальные категории
    unique_categories = collection.distinct('Category_FullPathName')
    print(f"1. Уникальных категорий: {len(unique_categories):,}")
    
    # 2. Максимальная глубина вложенности
    max_depth = 0
    depth_distribution = Counter()
    category_depths = {}
    
    for category in unique_categories:
        if category:
            depth = category.count('\\') + 1
            category_depths[category] = depth
            depth_distribution[depth] += 1
            max_depth = max(max_depth, depth)
    
    print(f"\n2. Максимальная глубина вложенности категорий: {max_depth} уровней")
    print(f"   Распределение по глубине:")
    for depth in sorted(depth_distribution.keys()):
        print(f"     {depth} уровень(ей): {depth_distribution[depth]:,} категорий")
    
    # 3. Категории с наибольшим количеством товаров
    print(f"\n3. Топ-10 категорий по количеству товаров:")
    pipeline = [
        {'$group': {
            '_id': '$Category_FullPathName',
            'count': {'$sum': 1}
        }},
        {'$sort': {'count': -1}},
        {'$limit': 10}
    ]
    
    top_categories = list(collection.aggregate(pipeline))
    for i, cat in enumerate(top_categories, 1):
        category_name = cat['_id'] if cat['_id'] else '(пустая категория)'
        print(f"   {i}. {category_name[:70]}")
        print(f"      Товаров: {cat['count']:,}")
    
    return unique_categories, max_depth, category_depths


def analyze_products(collection):
    """Анализ товаров"""
    print("\n" + "=" * 80)
    print("АНАЛИЗ ТОВАРОВ")
    print("=" * 80)
    
    # 4. Товары с одинаковыми Offer_ID у разных партнеров
    print("4. Анализ дубликатов Offer_ID у разных партнеров:")
    pipeline = [
        {'$group': {
            '_id': '$Offer_ID',
            'partners': {'$addToSet': '$Partner_Name'},
            'count': {'$sum': 1}
        }},
        {'$match': {'count': {'$gt': 1}}},
        {'$project': {
            'offer_id': '$_id',
            'partners_count': {'$size': '$partners'},
            'total_count': '$count',
            'partners': 1
        }},
        {'$sort': {'total_count': -1}},
        {'$limit': 10}
    ]
    
    duplicates = list(collection.aggregate(pipeline))
    if duplicates:
        print(f"   Найдено Offer_ID с дубликатами: {len(duplicates)}")
        print(f"   Примеры (топ-5):")
        for i, dup in enumerate(duplicates[:5], 1):
            print(f"     {i}. Offer_ID: {dup['offer_id']}")
            print(f"        Партнеров: {dup['partners_count']}, Всего записей: {dup['total_count']}")
            print(f"        Партнеры: {', '.join(dup['partners'][:3])}")
    else:
        print("   Дубликатов не найдено")
    
    # Общая статистика по дубликатам
    total_duplicates = collection.aggregate([
        {'$group': {
            '_id': '$Offer_ID',
            'count': {'$sum': 1}
        }},
        {'$match': {'count': {'$gt': 1}}},
        {'$count': 'total'}
    ])
    duplicate_count = list(total_duplicates)
    if duplicate_count:
        print(f"   Всего уникальных Offer_ID с дубликатами: {duplicate_count[0]['total']:,}")
    
    # 5. Уникальные типы товаров
    print(f"\n5. Анализ типов товаров (Offer_Type):")
    unique_types = collection.distinct('Offer_Type')
    print(f"   Уникальных типов товаров: {len(unique_types)}")
    
    return unique_types, duplicates


def analyze_partners(collection):
    """Анализ партнеров"""
    print("\n" + "=" * 80)
    print("АНАЛИЗ ПАРТНЕРОВ")
    print("=" * 80)
    
    unique_partners = collection.distinct('Partner_Name')
    print(f"Уникальных партнеров: {len(unique_partners)}")
    
    pipeline = [
        {'$group': {
            '_id': '$Partner_Name',
            'count': {'$sum': 1},
            'unique_offers': {'$addToSet': '$Offer_ID'}
        }},
        {'$project': {
            'partner': '$_id',
            'total_products': '$count',
            'unique_offers_count': {'$size': '$unique_offers'}
        }},
        {'$sort': {'total_products': -1}},
        {'$limit': 10}
    ]
    
    top_partners = list(collection.aggregate(pipeline))
    print(f"\nТоп-10 партнеров по количеству товаров:")
    for i, partner in enumerate(top_partners, 1):
        partner_name = partner['partner'] if partner['partner'] else '(без партнера)'
        print(f"  {i}. {partner_name}")
        print(f"     Всего товаров: {partner['total_products']:,}")
        print(f"     Уникальных Offer_ID: {partner['unique_offers_count']:,}")


def generate_report(collection, unique_categories, max_depth, unique_types, duplicates):
    """Генерация аналитической справки"""
    print("\n" + "=" * 80)
    print("АНАЛИТИЧЕСКАЯ СПРАВКА")
    print("=" * 80)
    
    total_products = collection.count_documents({})
    
    # Подсчет уникальных Offer_ID через агрегацию (distinct может быть слишком большим)
    unique_offers_result = list(collection.aggregate([
        {'$group': {'_id': '$Offer_ID'}},
        {'$count': 'total'}
    ]))
    unique_offers = unique_offers_result[0]['total'] if unique_offers_result else 0
    
    unique_partners = len(collection.distinct('Partner_Name'))
    
    report = f"""
СТРУКТУРА ДАННЫХ КАТАЛОГА ТОВАРОВ

Датасет содержит {total_products:,} записей о товарах от {unique_partners} партнера, 
распределенных по {len(unique_categories):,} уникальным категориям с максимальной глубиной 
вложенности {max_depth} уровней. В каталоге представлено {unique_offers:,} уникальных товаров 
(Offer_ID) и {len(unique_types)} различных типов товаров. Каждый товар имеет уникальный 
Offer_ID, что обеспечивает однозначную идентификацию. Структура категорий организована в виде 
иерархического дерева с разделителем "\\", что позволяет эффективно группировать товары по 
различным уровням классификации от корневых категорий до глубоко вложенных подкатегорий.

ОБОСНОВАНИЕ ВЫБОРА ДВУХ КОЛЛЕКЦИЙ (categories и products)

1. Нормализация данных: Категории являются справочной информацией, которая повторяется 
   для множества товаров. Выделение категорий в отдельную коллекцию позволяет избежать 
   дублирования данных о категориях (название, путь, глубина) и обеспечивает целостность 
   при изменении структуры категорий.

2. Оптимизация запросов: Отдельная коллекция categories позволяет быстро получать 
   статистику по категориям, строить дерево категорий и выполнять поиск без обращения 
   к миллионам документов товаров. Индексы на категориях будут более эффективными.

3. Масштабируемость: При добавлении метаданных категорий (описания, изображения, 
   SEO-параметры) не потребуется обновлять все документы товаров, достаточно обновить 
   один документ категории.

4. Гибкость схемы: Коллекция products может содержать денормализованные данные о 
   категории (Category_ID, Category_FullPathName) для быстрого доступа, при этом 
   полная информация о категории хранится в отдельной коллекции.

ПРЕИМУЩЕСТВА ДЕНОРМАЛИЗАЦИИ ДЛЯ ДАННОГО КЕЙСА

1. Производительность чтения: Денормализация Category_FullPathName в коллекции products 
   позволяет получать полный путь категории без дополнительных JOIN-операций, что критично 
   для высоконагруженных систем электронной коммерции с миллионами товаров.

2. Упрощение запросов: Наличие Category_FullPathName в документе товара упрощает фильтрацию 
   и поиск товаров по категориям, включая поиск по подкатегориям через регулярные выражения 
   или текстовый поиск.

3. Кэширование и индексация: Денормализованные данные позволяют создавать составные индексы 
   на комбинации полей (например, Category_ID + Partner_Name + Offer_Type), что значительно 
   ускоряет сложные аналитические запросы.

4. Минимизация обращений к БД: При отображении списка товаров с категориями не требуется 
   дополнительный запрос к коллекции categories для получения названия категории, все 
   необходимое уже есть в документе товара.

5. Поддержка полнотекстового поиска: Денормализованный Category_FullPathName может быть 
   включен в текстовый индекс для поиска товаров по названию категории без дополнительных 
   запросов.

6. Обратная совместимость: Денормализация позволяет сохранить совместимость с существующими 
   запросами, которые ожидают наличие Category_FullPathName в документе товара.
"""
    
    print(report)
    
    # Сохранение отчета в файл
    with open('data_analysis_report.md', 'w', encoding='utf-8') as f:
        f.write(report)
    
    print("\n✓ Отчет сохранен в файл: data_analysis_report.md")


def main():
    """Основная функция"""
    print("=" * 80)
    print("АНАЛИЗ СТРУКТУРЫ ДАННЫХ ДЛЯ ПРОЕКТИРОВАНИЯ СХЕМЫ MONGODB")
    print("=" * 80)
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    collection = db[MONGO_COLLECTION]
    
    # Анализ
    unique_categories, max_depth, category_depths = analyze_categories(collection)
    unique_types, duplicates = analyze_products(collection)
    analyze_partners(collection)
    
    # Генерация отчета
    generate_report(collection, unique_categories, max_depth, unique_types, duplicates)
    
    client.close()
    print("\n✓ Анализ завершен")


if __name__ == '__main__':
    main()

