import csv
from collections import defaultdict


def clean_string(value):
    """Очищает строку, возвращает None если значение невалидное"""
    if value is None:
        return None

    value_str = str(value).strip()

    # Список значений, которые считаются NULL
    null_values = ['', '0', 'unknown', 'Unknown', 'null', 'NULL', 'none', 'None', 'nan', 'NaN']

    if value_str in null_values:
        return None

    # Экранируем кавычки для SQL
    value_str = value_str.replace("'", "''")
    return value_str


def clean_numeric(value):
    """Очищает числовое значение, возвращает None если невалидное"""
    if value is None:
        return None

    value_str = str(value).strip()
    if not value_str or value_str in ['', '0', 'unknown', 'Unknown']:
        return None

    try:
        value_str = value_str.replace(',', '.')
        num = float(value_str)
        return num
    except (ValueError, TypeError):
        return None


def parse_location(location):
    """Разбирает строку локации"""
    if not location:
        return None, None, None

    location = clean_string(location)
    if not location:
        return None, None, None

    # Разделяем по символу »
    parts = location.split('»')
    parts = [p.strip() for p in parts]

    country = parts[0] if len(parts) > 0 else None
    region = parts[1] if len(parts) > 1 else None
    city = parts[2] if len(parts) > 2 else None

    return country, city, region


def validate_boat_record(row):
    """Проверяет, все ли обязательные поля есть в записи"""
    required_fields = {
        'Manufacturer': clean_string(row.get('Manufacturer')),
        'Boat Type': clean_string(row.get('Boat Type')),
        'Material': clean_string(row.get('Material')),
        'Condition': clean_string(row.get('Condition')),
        'Engine_Type': clean_string(row.get('Engine_Type')),
        'Year Built': clean_numeric(row.get('Year Built')),
        'Length': clean_numeric(row.get('Length')),
        'Width': clean_numeric(row.get('Width')),
        'Price_EUR': clean_numeric(row.get('Price_EUR')),
        'Location': row.get('Location')
    }

    # Проверяем, что все поля не NULL
    missing_fields = []
    for field, value in required_fields.items():
        if value is None or value == '':
            missing_fields.append(field)

    # Специальная проверка для Year Built (должен быть в разумных пределах)
    if 'Year Built' not in missing_fields:
        year = required_fields['Year Built']
        if year and (year < 1900 or year > 2026):
            missing_fields.append('Year Built (invalid year)')

    # Специальная проверка для длины и ширины
    if 'Length' not in missing_fields:
        length = required_fields['Length']
        if length and (length < 0.1 or length > 50):
            missing_fields.append('Length (out of range)')

    if 'Width' not in missing_fields:
        width = required_fields['Width']
        if width and (width < 0.1 or width > 20):
            missing_fields.append('Width (out of range)')

    # Проверка цены
    if 'Price_EUR' not in missing_fields:
        price = required_fields['Price_EUR']
        if price and price <= 0:
            missing_fields.append('Price_EUR (must be > 0)')

    return missing_fields == [], missing_fields, required_fields


def generate_sql_inserts(csv_file):
    """Генерирует SQL скрипт для вставки данных"""

    # Словари для уникальных значений
    manufacturers = {}
    boat_types = {}
    materials = {}
    conditions = {}
    engine_types = {}
    locations = {}

    # Счетчики ID
    next_id = {
        'manufacturer': 1,
        'boat_type': 1,
        'material': 1,
        'condition': 1,
        'engine_type': 1,
        'location': 1
    }

    boats = []
    stats = {
        'total': 0,
        'valid': 0,
        'skipped': 0,
        'skip_reasons': defaultdict(int),
        'skip_examples': defaultdict(list)
    }

    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row_num, row in enumerate(reader, start=2):
            stats['total'] += 1

            # Проверяем валидность записи
            is_valid, missing_fields, cleaned_data = validate_boat_record(row)

            if not is_valid:
                stats['skipped'] += 1
                reason = f"Missing: {', '.join(missing_fields)}"
                stats['skip_reasons'][reason] += 1

                # Сохраняем примеры (максимум 3 на каждый тип ошибки)
                if len(stats['skip_examples'][reason]) < 3:
                    stats['skip_examples'][reason].append({
                        'row_num': row_num,
                        'manufacturer': row.get('Manufacturer', 'N/A'),
                        'boat_type': row.get('Boat Type', 'N/A'),
                        'missing': missing_fields
                    })
                continue

            # Извлекаем очищенные данные
            manufacturer = cleaned_data['Manufacturer']
            boat_type = cleaned_data['Boat Type']
            material = cleaned_data['Material']
            condition = cleaned_data['Condition']
            engine_type = cleaned_data['Engine_Type']
            year_built = int(cleaned_data['Year Built']) if cleaned_data['Year Built'] else None
            length = cleaned_data['Length']
            width = cleaned_data['Width']
            price = cleaned_data['Price_EUR']

            # Обработка локации
            location_raw = row.get('Location')
            country, city, region = parse_location(location_raw)
            loc_key = (country, city, region)

            # Добавляем в справочники
            if manufacturer not in manufacturers:
                manufacturers[manufacturer] = next_id['manufacturer']
                next_id['manufacturer'] += 1

            if boat_type not in boat_types:
                boat_types[boat_type] = next_id['boat_type']
                next_id['boat_type'] += 1

            if material not in materials:
                materials[material] = next_id['material']
                next_id['material'] += 1

            if condition not in conditions:
                conditions[condition] = next_id['condition']
                next_id['condition'] += 1

            if engine_type not in engine_types:
                engine_types[engine_type] = next_id['engine_type']
                next_id['engine_type'] += 1

            if any(loc_key) and loc_key not in locations:
                locations[loc_key] = next_id['location']
                next_id['location'] += 1

            # Обработка views
            views_raw = row.get('Number of views last 7 days')
            try:
                views = int(float(views_raw)) if views_raw else 0
            except:
                views = 0

            # Добавляем лодку
            boats.append({
                'manufacturer': manufacturer,
                'boat_type': boat_type,
                'material': material,
                'location': loc_key,
                'condition': condition,
                'engine_type': engine_type,
                'year_built': year_built,
                'length': length,
                'width': width,
                'views': views,
                'price': price
            })

            stats['valid'] += 1

    # Генерация SQL
    sql_lines = []
    sql_lines.append("-- ========================================")
    sql_lines.append("-- СКРИПТ ЗАПОЛНЕНИЯ БАЗЫ ДАННЫХ ЛОДОК")
    sql_lines.append("-- ========================================")
    sql_lines.append(f"-- Всего обработано записей: {stats['total']}")
    sql_lines.append(f"-- Валидных записей: {stats['valid']}")
    sql_lines.append(f"-- Пропущено записей: {stats['skipped']}")
    sql_lines.append("-- ========================================\n")

    # 1. Manufacturers
    if manufacturers:
        sql_lines.append("-- 1. Заполнение Manufacturers")
        sql_lines.append("-- ========================================")
        for name, mid in manufacturers.items():
            sql_lines.append(
                f"INSERT INTO Manufacturers (manufacturer_id, name) VALUES ({mid}, '{name}') ON CONFLICT (name) DO NOTHING;")
        sql_lines.append("")

    # 2. Boat_Types
    if boat_types:
        sql_lines.append("-- 2. Заполнение Boat_Types")
        sql_lines.append("-- ========================================")
        for name, tid in boat_types.items():
            sql_lines.append(
                f"INSERT INTO Boat_Types (boat_type_id, type_name) VALUES ({tid}, '{name}') ON CONFLICT (type_name) DO NOTHING;")
        sql_lines.append("")

    # 3. Materials
    if materials:
        sql_lines.append("-- 3. Заполнение Materials")
        sql_lines.append("-- ========================================")
        for name, mid in materials.items():
            sql_lines.append(
                f"INSERT INTO Materials (material_id, material_name) VALUES ({mid}, '{name}') ON CONFLICT (material_name) DO NOTHING;")
        sql_lines.append("")

    # 4. Conditions
    if conditions:
        sql_lines.append("-- 4. Заполнение Conditions")
        sql_lines.append("-- ========================================")
        for name, cid in conditions.items():
            sql_lines.append(
                f"INSERT INTO Conditions (condition_id, condition_name) VALUES ({cid}, '{name}') ON CONFLICT (condition_name) DO NOTHING;")
        sql_lines.append("")

    # 5. Engine_Types
    if engine_types:
        sql_lines.append("-- 5. Заполнение Engine_Types")
        sql_lines.append("-- ========================================")
        for name, eid in engine_types.items():
            sql_lines.append(
                f"INSERT INTO Engine_Types (engine_type_id, engine_name) VALUES ({eid}, '{name}') ON CONFLICT (engine_name) DO NOTHING;")
        sql_lines.append("")

    # 6. Locations
    if locations:
        sql_lines.append("-- 6. Заполнение Locations")
        sql_lines.append("-- ========================================")
        for (country, city, region), lid in locations.items():
            country_str = f"'{country}'" if country else "NULL"
            city_str = f"'{city}'" if city else "NULL"
            region_str = f"'{region}'" if region else "NULL"
            sql_lines.append(
                f"INSERT INTO Locations (location_id, country, city, region) VALUES ({lid}, {country_str}, {city_str}, {region_str}) ON CONFLICT DO NOTHING;")
        sql_lines.append("")

    # 7. Boats
    sql_lines.append("-- 7. Заполнение Boats")
    sql_lines.append("-- ========================================")

    for i, boat in enumerate(boats, 1):
        mid = manufacturers[boat['manufacturer']]
        tid = boat_types[boat['boat_type']]
        mid_val = materials[boat['material']]
        cid = conditions[boat['condition']]
        eid = engine_types[boat['engine_type']]
        lid = locations.get(boat['location']) if any(boat['location']) else None

        if lid is None:
            # Если нет локации, пропускаем эту лодку
            stats['skipped'] += 1
            stats['valid'] -= 1
            continue

        sql_lines.append(
            f"INSERT INTO Boats (manufacturer_id, boat_type_id, material_id, location_id, "
            f"condition_id, engine_type_id, year_built, length, width, views_last_7_days, price_eur) "
            f"VALUES ({mid}, {tid}, {mid_val}, {lid}, {cid}, {eid}, "
            f"{boat['year_built']}, {boat['length']:.2f}, {boat['width']:.2f}, {boat['views']}, {boat['price']:.2f});"
        )

    sql_lines.append("")
    sql_lines.append("-- ========================================")
    sql_lines.append("-- КОНЕЦ СКРИПТА")
    sql_lines.append("-- ========================================")

    # Вывод подробной статистики
    print("\n" + "=" * 80)
    print("📊 СТАТИСТИКА ОБРАБОТКИ CSV ФАЙЛА")
    print("=" * 80)
    print(f"\n📄 Всего строк в CSV:              {stats['total']}")
    print(f"✅ Валидных записей:               {stats['valid']}")
    print(f"❌ Пропущено записей:              {stats['skipped']}")

    if stats['skip_reasons']:
        print(f"\n📋 ПРИЧИНЫ ПРОПУСКОВ:")
        print("-" * 80)
        for reason, count in sorted(stats['skip_reasons'].items(), key=lambda x: x[1], reverse=True):
            print(f"   • {reason}: {count} записей ({count / stats['total'] * 100:.1f}%)")

            # Показываем примеры
            if reason in stats['skip_examples']:
                print(f"     Примеры:")
                for example in stats['skip_examples'][reason][:2]:
                    print(f"       - Строка {example['row_num']}: {example['manufacturer']} - {example['boat_type']}")
                    print(f"         Отсутствуют: {', '.join(example['missing'])}")

    print(f"\n📈 УНИКАЛЬНЫХ ЗНАЧЕНИЙ В СПРАВОЧНИКАХ:")
    print("-" * 80)
    print(f"   • Manufacturers:   {len(manufacturers)}")
    print(f"   • Boat_Types:      {len(boat_types)}")
    print(f"   • Materials:       {len(materials)}")
    print(f"   • Conditions:      {len(conditions)}")
    print(f"   • Engine_Types:    {len(engine_types)}")
    print(f"   • Locations:       {len(locations)}")
    print("=" * 80)

    return '\n'.join(sql_lines), stats


# Генерация SQL
if __name__ == "__main__":
    csv_file = "boat_data_cleaned.csv"
    sql_script, stats = generate_sql_inserts(csv_file)

    if stats['valid'] > 0:
        with open("insert_boats_data.sql", "w", encoding="utf-8") as f:
            f.write(sql_script)
        print(f"\n✅ SQL скрипт сохранен в файл 'insert_boats_data.sql'")
        print(f"   📝 Будет добавлено {stats['valid']} лодок из {stats['total']}")
        print(f"   📏 Размер файла: ~{len(sql_script) // 1024} KB")
    else:
        print("\n❌ Нет валидных записей для вставки!")
        print("   Проверьте данные в CSV файле")