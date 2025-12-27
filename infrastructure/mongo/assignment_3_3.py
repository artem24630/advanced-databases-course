#!/usr/bin/env python3
"""
Задание 3.3: Анализ структуры категорий
Агрегация А: Распределение категорий по уровням и партнерам
Агрегация Б: Категории-"листья" (конечные категории без подкатегорий)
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


def aggregation_a_distribution_by_levels_and_partners(collection):
    """
    Агрегация А: Распределение категорий по уровням и партнерам
    
    Pipeline:
    - Группировка по partner и level
    - Подсчитать количество категорий и сумму товаров для каждой комбинации
    - Отсортировать по партнеру и уровню
    """
    print("=" * 80)
    print("АГРЕГАЦИЯ А: Распределение категорий по уровням и партнерам")
    print("=" * 80)
    
    # Агрегационный pipeline
    pipeline = [
        # Группируем по partner и level
        {
            '$group': {
                '_id': {
                    'partner': '$partner',
                    'level': '$level'
                },
                # Количество категорий
                'categories_count': {'$sum': 1},
                # Сумма товаров (из metadata.total_products)
                'total_products': {'$sum': '$metadata.total_products'}
            }
        },
        # Сортируем по партнеру и уровню
        {
            '$sort': {
                '_id.partner': 1,
                '_id.level': 1
            }
        },
        # Переименовываем поля для читаемости
        {
            '$project': {
                '_id': 0,
                'partner': '$_id.partner',
                'level': '$_id.level',
                'categories_count': 1,
                'total_products': 1
            }
        }
    ]
    
    # Выполняем агрегацию
    print("🔄 Выполнение агрегации...")
    start_time = datetime.now()
    results = list(collection.aggregate(pipeline))
    end_time = datetime.now()
    execution_time = (end_time - start_time).total_seconds()
    
    # Выводим результаты
    print(f"\n✓ Агрегация выполнена за {execution_time:.3f} секунд")
    print(f"  Время выполнения (измерено): {execution_time * 1000:.2f} мс")
    
    print(f"\n📋 Результаты (распределение категорий по уровням и партнерам):")
    print("=" * 120)
    print(f"{'№':<5} {'Партнер':<20} {'Уровень':<10} {'Количество категорий':<25} {'Сумма товаров':<20}")
    print("-" * 120)
    
    for i, item in enumerate(results, 1):
        partner = item.get('partner', 'N/A') or 'N/A'
        level = item.get('level', 'N/A')
        categories_count = item.get('categories_count', 0)
        total_products = item.get('total_products', 0)
        print(f"{i:<5} {str(partner)[:18]:<20} {level:<10} {categories_count:>25,} {total_products:>20,}")
    
    print("=" * 120)
    
    # Статистика
    print("\n" + "=" * 120)
    print("📊 СТАТИСТИКА")
    print("=" * 120)
    
    # Инициализация переменных
    total_categories = 0
    total_products_sum = 0
    average_depth = 0
    
    if results:
        # Общее количество категорий
        total_categories = sum(item.get('categories_count', 0) for item in results)
        total_products_sum = sum(item.get('total_products', 0) for item in results)
        
        print(f"\nОбщее количество категорий: {total_categories:,}")
        print(f"Общее количество товаров: {total_products_sum:,}")
        
        # Группировка по партнерам
        by_partner = {}
        for item in results:
            partner = item.get('partner', 'N/A') or 'N/A'
            if partner not in by_partner:
                by_partner[partner] = {'categories': 0, 'products': 0}
            by_partner[partner]['categories'] += item.get('categories_count', 0)
            by_partner[partner]['products'] += item.get('total_products', 0)
        
        print(f"\n📊 Распределение по партнерам:")
        print("-" * 120)
        for partner in sorted(by_partner.keys()):
            stats = by_partner[partner]
            print(f"  {partner}: {stats['categories']:,} категорий, {stats['products']:,} товаров")
        
        # Группировка по уровням
        by_level = {}
        for item in results:
            level = item.get('level', 'N/A')
            if level not in by_level:
                by_level[level] = {'categories': 0, 'products': 0}
            by_level[level]['categories'] += item.get('categories_count', 0)
            by_level[level]['products'] += item.get('total_products', 0)
        
        print(f"\n📊 Распределение по уровням:")
        print("-" * 120)
        for level in sorted(by_level.keys()):
            stats = by_level[level]
            print(f"  Уровень {level}: {stats['categories']:,} категорий, {stats['products']:,} товаров")
        
        # Вычисляем среднюю глубину категорий
        # Средняя глубина = сумма (уровень * количество категорий на этом уровне) / общее количество категорий
        weighted_sum = sum(item.get('level', 0) * item.get('categories_count', 0) for item in results)
        if total_categories > 0:
            average_depth = weighted_sum / total_categories
            print(f"\n📊 Средняя глубина категорий: {average_depth:.2f}")
    
    # Сохраняем результаты в файл
    output_data = {
        'assignment': '3.3',
        'aggregation': 'А',
        'aggregation_name': 'Распределение категорий по уровням и партнерам',
        'timestamp': datetime.now().isoformat(),
        'execution_time_seconds': execution_time,
        'results': results,
        'statistics': {
            'total_categories': total_categories,
            'total_products': total_products_sum,
            'average_depth': average_depth
        }
    }
    
    output_file = 'assignment_3_3_aggregation_a_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ Результаты сохранены в файл: {output_file}")
    
    return results, execution_time


def aggregation_b_leaf_categories(collection):
    """
    Агрегация Б: Категории-"листья" (конечные категории без подкатегорий)
    
    Pipeline:
    - Использовать $lookup для самосоединения коллекции categories
    - Найти категории, для которых не существует других категорий с parent_path равным их path
    - Отфильтровать те, у которых массив дочерних категорий пустой
    - Показать топ-10 листьев по количеству товаров
    """
    print("\n" + "=" * 80)
    print("АГРЕГАЦИЯ Б: Категории-\"листья\" (конечные категории без подкатегорий)")
    print("=" * 80)
    
    # Агрегационный pipeline
    pipeline = [
        # Используем $lookup для самосоединения: находим все категории, 
        # у которых parent_path равен path текущей категории (т.е. дочерние категории)
        {
            '$lookup': {
                'from': 'categories',
                'let': {'current_path': '$path'},
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$eq': ['$parent_path', '$$current_path']
                            }
                        }
                    }
                ],
                'as': 'children'
            }
        },
        # Фильтруем только те категории, у которых массив дочерних категорий пустой
        {
            '$match': {
                'children': {'$size': 0}
            }
        },
        # Сортируем по количеству товаров (убывание)
        {
            '$sort': {'metadata.total_products': -1}
        },
        # Ограничиваем первыми 10 записями
        {
            '$limit': 10
        },
        # Формируем финальную структуру результата
        {
            '$project': {
                '_id': 0,
                'category_id': 1,
                'name': 1,
                'path': 1,
                'level': 1,
                'partner': 1,
                'total_products': '$metadata.total_products'
            }
        }
    ]
    
    # Выполняем агрегацию
    print("🔄 Выполнение агрегации...")
    start_time = datetime.now()
    results = list(collection.aggregate(pipeline))
    end_time = datetime.now()
    execution_time = (end_time - start_time).total_seconds()
    
    # Выводим результаты
    print(f"\n✓ Агрегация выполнена за {execution_time:.3f} секунд")
    print(f"  Время выполнения (измерено): {execution_time * 1000:.2f} мс")
    
    print(f"\n📋 Результаты (топ-10 категорий-листьев по количеству товаров):")
    print("=" * 140)
    print(f"{'№':<5} {'Category ID':<20} {'Название категории':<50} {'Уровень':<10} {'Партнер':<15} {'Количество товаров':<20}")
    print("-" * 140)
    
    for i, item in enumerate(results, 1):
        category_id = item.get('category_id', 'N/A') or 'N/A'
        name = item.get('name', 'N/A') or 'N/A'
        level = item.get('level', 'N/A')
        partner = item.get('partner', 'N/A') or 'N/A'
        total_products = item.get('total_products', 0)
        print(f"{i:<5} {str(category_id)[:18]:<20} {name[:48]:<50} {level:<10} {str(partner)[:13]:<15} {total_products:>20,}")
    
    print("=" * 140)
    
    # Выводим полный путь для каждой категории
    print("\n📂 Полный путь категорий-листьев:")
    print("-" * 140)
    for i, item in enumerate(results, 1):
        category_id = item.get('category_id', 'N/A') or 'N/A'
        name = item.get('name', 'N/A') or 'N/A'
        path = item.get('path', 'N/A') or 'N/A'
        level = item.get('level', 'N/A')
        partner = item.get('partner', 'N/A') or 'N/A'
        total_products = item.get('total_products', 0)
        print(f"\n{i}. Category ID: {category_id}")
        print(f"   Название: {name}")
        print(f"   Полный путь: {path}")
        print(f"   Уровень: {level}")
        print(f"   Партнер: {partner}")
        print(f"   Количество товаров: {total_products:,}")
    
    # Анализ результатов
    print("\n" + "=" * 140)
    print("📊 АНАЛИЗ РЕЗУЛЬТАТОВ")
    print("=" * 140)
    
    if results:
        # Находим категории с очень большим количеством товаров
        # Порог для "очень большого количества" - медиана * 2 или топ-3
        products_counts = [item.get('total_products', 0) for item in results]
        if products_counts:
            max_products = max(products_counts)
            avg_products = sum(products_counts) / len(products_counts)
            median_products = sorted(products_counts)[len(products_counts) // 2]
            
            print(f"\n📈 Статистика по топ-10 категориям-листьям:")
            print(f"   Максимальное количество товаров: {max_products:,}")
            print(f"   Среднее количество товаров: {avg_products:,.0f}")
            print(f"   Медианное количество товаров: {median_products:,}")
            
            # Категории-кандидаты на разбиение (с очень большим количеством товаров)
            threshold = max(median_products * 2, sorted(products_counts, reverse=True)[2] if len(products_counts) >= 3 else median_products)
            candidates = [item for item in results if item.get('total_products', 0) >= threshold]
            
            if candidates:
                print(f"\n⚠ Категории-листья с очень большим количеством товаров (потенциальные кандидаты на разбиение):")
                print(f"   Порог: {threshold:,.0f} товаров")
                print("-" * 140)
                for item in candidates:
                    name = item.get('name', 'N/A') or 'N/A'
                    path = item.get('path', 'N/A') or 'N/A'
                    total_products = item.get('total_products', 0)
                    print(f"   • {name}")
                    print(f"     Путь: {path}")
                    print(f"     Товаров: {total_products:,}")
            else:
                print(f"\n✓ Все категории-листья имеют разумное количество товаров")
                print(f"   (нет категорий с количеством товаров >= {threshold:,.0f})")
    
    # Сохраняем результаты в файл
    output_data = {
        'assignment': '3.3',
        'aggregation': 'Б',
        'aggregation_name': 'Категории-"листья" (конечные категории без подкатегорий)',
        'timestamp': datetime.now().isoformat(),
        'execution_time_seconds': execution_time,
        'results': results
    }
    
    output_file = 'assignment_3_3_aggregation_b_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n✓ Результаты сохранены в файл: {output_file}")
    
    return results, execution_time


def main():
    """Основная функция"""
    print("=" * 80)
    print("ЗАДАНИЕ 3.3: Анализ структуры категорий")
    print("Агрегация А: Распределение категорий по уровням и партнерам")
    print("Агрегация Б: Категории-\"листья\" (конечные категории без подкатегорий)")
    print("=" * 80)
    
    # Подключение
    client = connect_to_mongodb()
    db = client[MONGO_DB]
    collection = db[CATEGORIES_COLLECTION]
    
    # Проверка наличия данных
    total_categories = collection.count_documents({})
    print(f"Всего категорий в коллекции: {total_categories:,}\n")
    
    if total_categories == 0:
        print("⚠ Коллекция categories пуста. Сначала создайте категории с помощью create_categories.py")
        client.close()
        return
    
    # Выполнение агрегации А
    results_a, execution_time_a = aggregation_a_distribution_by_levels_and_partners(collection)
    
    # Выполнение агрегации Б
    results_b, execution_time_b = aggregation_b_leaf_categories(collection)
    
    # Итоговый вывод
    print("\n" + "=" * 80)
    print("✓ Задание 3.3 выполнено успешно!")
    print("=" * 80)
    print(f"\n📊 Сводка:")
    print(f"  Агрегация А: {execution_time_a:.3f} секунд")
    print(f"  Агрегация Б: {execution_time_b:.3f} секунд")
    print(f"  Общее время: {execution_time_a + execution_time_b:.3f} секунд")
    
    # Выводы
    print("\n" + "=" * 80)
    print("📝 ВЫВОДЫ")
    print("=" * 80)
    
    if results_a:
        # Вычисляем среднюю глубину категорий из результатов агрегации А
        total_categories = sum(item.get('categories_count', 0) for item in results_a)
        weighted_sum = sum(item.get('level', 0) * item.get('categories_count', 0) for item in results_a)
        if total_categories > 0:
            average_depth = weighted_sum / total_categories
            print(f"\n1. Средняя глубина категорий: {average_depth:.2f}")
    
    if results_b:
        # Анализ категорий-листьев
        products_counts = [item.get('total_products', 0) for item in results_b]
        if products_counts:
            max_products = max(products_counts)
            avg_products = sum(products_counts) / len(products_counts)
            median_products = sorted(products_counts)[len(products_counts) // 2]
            threshold = max(median_products * 2, sorted(products_counts, reverse=True)[2] if len(products_counts) >= 3 else median_products)
            candidates = [item for item in results_b if item.get('total_products', 0) >= threshold]
            
            print(f"\n2. Анализ категорий-листьев:")
            print(f"   Найдено категорий-листьев в топ-10: {len(results_b)}")
            if candidates:
                print(f"   Категорий-листьев с очень большим количеством товаров (>= {threshold:,.0f}): {len(candidates)}")
                print(f"   Это потенциальные кандидаты на разбиение на подкатегории.")
            else:
                print(f"   Все категории-листья имеют разумное количество товаров.")
    
    client.close()


if __name__ == '__main__':
    main()

