# Настройка дашборда ClickHouse в Grafana

## Шаг 1: Добавить источник данных Prometheus

1. Откройте Grafana: http://localhost:3000
2. Войдите (admin/admin)
3. Перейдите в **Configuration** → **Data Sources** → **Add data source**
4. Выберите **Prometheus**
5. В поле **URL** укажите: `http://prometheus:9090`
6. Нажмите **Save & Test**

## Шаг 2: Импортировать готовый дашборд

### Вариант 1: Использовать официальный дашборд ClickHouse

1. Перейдите в **Dashboards** → **Import**
2. Введите ID дашборда: **14176** (ClickHouse Exporter)
3. Или используйте URL: https://grafana.com/grafana/dashboards/14176
4. Выберите источник данных **Prometheus**
5. Нажмите **Import**

### Вариант 2: Использовать дашборд для встроенных метрик ClickHouse

1. Перейдите в **Dashboards** → **Import**
2. Введите ID дашборда: **14176** или **14177**
3. Или создайте свой дашборд с панелями для метрик:
   - `ClickHouseMetrics_Read` - чтение данных
   - `ClickHouseMetrics_Write` - запись данных
   - `ClickHouseMetrics_Query` - запросы
   - `ClickHouseMetrics_Connection` - соединения
   - `ClickHouseMetrics_Disk` - использование диска
   - `ClickHouseMetrics_Memory` - использование памяти

## Шаг 3: Проверить метрики в Prometheus

1. Откройте Prometheus: http://localhost:9090
2. Перейдите в **Status** → **Targets**
3. Убедитесь, что `clickhouse:9363` имеет статус **UP**
4. В поиске введите `ClickHouse` чтобы увидеть доступные метрики

## Основные метрики ClickHouse

- `ClickHouseMetrics_Read` - количество прочитанных строк
- `ClickHouseMetrics_Write` - количество записанных строк
- `ClickHouseMetrics_Query` - количество запросов
- `ClickHouseMetrics_Connection` - количество соединений
- `ClickHouseMetrics_Disk` - использование диска
- `ClickHouseMetrics_Memory` - использование памяти
- `ClickHouseMetrics_QueryTime` - время выполнения запросов

## Проверка работы

После перезапуска контейнеров метрики ClickHouse должны автоматически собираться Prometheus:

```bash
docker-compose restart prometheus
```

Через несколько секунд метрики появятся в Prometheus и будут доступны для визуализации в Grafana.

