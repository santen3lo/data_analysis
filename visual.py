import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import create_engine

plt.rcParams['font.size'] = 12
plt.rcParams['figure.figsize'] = (12, 8)
sns.set_style("whitegrid")

USER_NUMBER = "502832"

DB_CONFIG = {
    'host': 'postgrepro.dc-edu.ru',
    'port': 5432,
    'database': 'dbstud',
    'user': f'bk_{USER_NUMBER}_2026',
    'password': f'bk_{USER_NUMBER}'
}

SCHEMA = f'bk_{USER_NUMBER}_2026'


def get_engine():
    connection_string = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    return create_engine(connection_string)


def execute_query(engine, query):
    return pd.read_sql(query, engine)


def visualize_queries():
    engine = get_engine()

    queries = {
        'query1': f"""
            SELECT b.boat_id, b.length, b.width, b.price_eur, b.year_built, bt.type_name 
            FROM {SCHEMA}.Boats b 
            JOIN {SCHEMA}.Manufacturers m ON b.manufacturer_id = m.manufacturer_id 
            JOIN {SCHEMA}.Boat_Types bt ON b.boat_type_id = bt.boat_type_id 
            WHERE m.name = 'Linder power boats' 
            ORDER BY b.price_eur DESC;
        """,

        'query2': f"""
            SELECT boat_id, length, width, price_eur, year_built 
            FROM {SCHEMA}.Boats 
            WHERE price_eur BETWEEN 100000 AND 200000  
            ORDER BY price_eur;
        """,

        'query3': f"""
            SELECT bt.type_name, COUNT(*) AS boat_count, 
                   ROUND(AVG(b.price_eur), 2) AS avg_price,
                   MIN(b.price_eur) AS min_price, 
                   MAX(b.price_eur) AS max_price
            FROM {SCHEMA}.Boats b 
            JOIN {SCHEMA}.Boat_Types bt ON b.boat_type_id = bt.boat_type_id 
            GROUP BY bt.type_name 
            ORDER BY boat_count DESC;
        """,

        'query4': f"""
            SELECT b.boat_id, b.price_eur, b.views_last_7_days, m.name AS manufacturer, bt.type_name 
            FROM {SCHEMA}.Boats b 
            JOIN {SCHEMA}.Manufacturers m ON b.manufacturer_id = m.manufacturer_id 
            JOIN {SCHEMA}.Boat_Types bt ON b.boat_type_id = bt.boat_type_id 
            ORDER BY b.views_last_7_days DESC 
            LIMIT 10;
        """,

        'query5': f"""
            SELECT l.country, COUNT(*) AS boat_count, ROUND(AVG(b.price_eur), 2) AS avg_price
            FROM {SCHEMA}.Boats b 
            JOIN {SCHEMA}.Locations l ON b.location_id = l.location_id 
            WHERE l.country IS NOT NULL 
            GROUP BY l.country 
            ORDER BY boat_count DESC 
            LIMIT 10;
        """,

        'query6': f"""
            SELECT b.boat_id, b.year_built, b.price_eur, m.name AS manufacturer, bt.type_name 
            FROM {SCHEMA}.Boats b 
            JOIN {SCHEMA}.Manufacturers m ON b.manufacturer_id = m.manufacturer_id 
            JOIN {SCHEMA}.Boat_Types bt ON b.boat_type_id = bt.boat_type_id 
            WHERE b.year_built >= 2000 AND b.year_built IS NOT NULL
            ORDER BY b.year_built;
        """,

        'query7': f"""
            SELECT m.name AS manufacturer, COUNT(DISTINCT b.boat_type_id) AS boat_types_count, 
                   COUNT(*) AS total_boats, ROUND(AVG(b.price_eur), 2) AS avg_price
            FROM {SCHEMA}.Boats b 
            JOIN {SCHEMA}.Manufacturers m ON b.manufacturer_id = m.manufacturer_id 
            GROUP BY m.name 
            HAVING COUNT(DISTINCT b.boat_type_id) >= 2 
            ORDER BY boat_types_count DESC 
            LIMIT 10;
        """
    }

    print("Выполнение запросов и создание графиков...")
    print("=" * 60)

    df1 = execute_query(engine, queries['query1'])
    if not df1.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        axes[0].barh(df1['type_name'].head(10), df1['price_eur'].head(10), color='skyblue')
        axes[0].set_xlabel('Цена (EUR)')
        axes[0].set_title('Цены лодок Linder power boats по типам')
        axes[0].invert_yaxis()
        axes[1].scatter(df1['year_built'], df1['price_eur'], alpha=0.6, color='green')
        axes[1].set_xlabel('Год выпуска')
        axes[1].set_ylabel('Цена (EUR)')
        axes[1].set_title('Зависимость цены от года выпуска (Linder)')
        plt.tight_layout()
        plt.savefig('vis/query1_linder_boats.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ График 1 сохранен: vis/query1_linder_boats.png (найдено {len(df1)} лодок)")
    else:
        print(f"✗ График 1: данные не найдены")

    df2 = execute_query(engine, queries['query2'])
    if not df2.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        axes[0].hist(df2['price_eur'], bins=30, color='coral', edgecolor='black')
        axes[0].set_xlabel('Цена (EUR)')
        axes[0].set_ylabel('Количество лодок')
        axes[0].set_title('Распределение цен (100000-200000 EUR)')
        axes[1].scatter(df2['length'], df2['price_eur'], alpha=0.5, color='purple', s=30)
        axes[1].set_xlabel('Длина (м)')
        axes[1].set_ylabel('Цена (EUR)')
        axes[1].set_title('Зависимость цены от длины')
        plt.tight_layout()
        plt.savefig('vis/query2_price_range.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ График 2 сохранен: vis/query2_price_range.png (найдено {len(df2)} лодок)")
    else:
        print(f"✗ График 2: данные не найдены")

    df3 = execute_query(engine, queries['query3'])
    if not df3.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        top_types = df3.head(10)
        axes[0].bar(top_types['type_name'], top_types['boat_count'], color='teal')
        axes[0].set_xlabel('Тип лодки')
        axes[0].set_ylabel('Количество')
        axes[0].set_title('Топ-10 типов лодок по популярности')
        axes[0].tick_params(axis='x', rotation=45)
        axes[1].barh(top_types['type_name'], top_types['avg_price'], color='orange')
        axes[1].set_xlabel('Средняя цена (EUR)')
        axes[1].set_title('Средняя цена по типам лодок')
        axes[1].invert_yaxis()
        plt.tight_layout()
        plt.savefig('vis/query3_boat_types_stats.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ График 3 сохранен: vis/query3_boat_types_stats.png")
    else:
        print(f"✗ График 3: данные не найдены")

    df4 = execute_query(engine, queries['query4'])
    if not df4.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        axes[0].barh(df4['manufacturer'], df4['views_last_7_days'], color='red')
        axes[0].set_xlabel('Просмотры за 7 дней')
        axes[0].set_title('Топ-10 лодок по просмотрам (производители)')
        axes[0].invert_yaxis()
        axes[1].scatter(df4['views_last_7_days'], df4['price_eur'], alpha=0.6, color='blue', s=80)
        axes[1].set_xlabel('Просмотры за 7 дней')
        axes[1].set_ylabel('Цена (EUR)')
        axes[1].set_title('Зависимость просмотров от цены')
        plt.tight_layout()
        plt.savefig('vis/query4_top_views.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ График 4 сохранен: vis/query4_top_views.png")
    else:
        print(f"✗ График 4: данные не найдены")

    df5 = execute_query(engine, queries['query5'])
    if not df5.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        axes[0].bar(df5['country'], df5['boat_count'], color='steelblue')
        axes[0].set_xlabel('Страна')
        axes[0].set_ylabel('Количество лодок')
        axes[0].set_title('Топ-10 стран по количеству объявлений')
        axes[0].tick_params(axis='x', rotation=45)
        axes[1].barh(df5['country'], df5['avg_price'], color='green')
        axes[1].set_xlabel('Средняя цена (EUR)')
        axes[1].set_title('Средняя цена лодок по странам')
        axes[1].invert_yaxis()
        plt.tight_layout()
        plt.savefig('vis/query5_countries_stats.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ График 5 сохранен: vis/query5_countries_stats.png")
    else:
        print(f"✗ График 5: данные не найдены")

    df6 = execute_query(engine, queries['query6'])
    if not df6.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        price_by_year = df6.groupby('year_built')['price_eur'].agg(['mean', 'count']).reset_index()
        axes[0].plot(price_by_year['year_built'], price_by_year['mean'], marker='o', linewidth=2, color='darkblue',
                     markersize=8)
        axes[0].set_xlabel('Год выпуска')
        axes[0].set_ylabel('Средняя цена (EUR)')
        axes[0].set_title('Динамика средней цены лодок по годам')
        axes[1].bar(price_by_year['year_built'], price_by_year['count'], color='darkgreen')
        axes[1].set_xlabel('Год выпуска')
        axes[1].set_ylabel('Количество лодок')
        axes[1].set_title('Количество лодок по годам выпуска')
        axes[1].tick_params(axis='x', rotation=45)
        plt.tight_layout()
        plt.savefig('vis/query6_price_dynamics.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(
            f"✓ График 6 сохранен: vis/query6_price_dynamics.png (найдено {len(df6)} лодок, {len(price_by_year)} годов)")
    else:
        print(f"✗ График 6: данные не найдены")

    df7 = execute_query(engine, queries['query7'])
    if not df7.empty:
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        axes[0].barh(df7['manufacturer'], df7['boat_types_count'], color='darkorange')
        axes[0].set_xlabel('Количество типов лодок')
        axes[0].set_title('Производители с разнообразным ассортиментом')
        axes[0].invert_yaxis()
        axes[1].scatter(df7['total_boats'], df7['avg_price'], s=df7['boat_types_count'] * 50, alpha=0.6, color='brown')
        axes[1].set_xlabel('Всего лодок')
        axes[1].set_ylabel('Средняя цена (EUR)')
        axes[1].set_title('Соотношение: количество лодок vs средняя цена')
        plt.tight_layout()
        plt.savefig('vis/query7_manufacturers_diversity.png', dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ График 7 сохранен: vis/query7_manufacturers_diversity.png")
    else:
        print(f"✗ График 7: данные не найдены")

    engine.dispose()
    print("=" * 60)
    print("Все графики успешно сохранены в папку 'vis'!")


if __name__ == "__main__":
    import os

    if not os.path.exists('vis'):
        os.makedirs('vis')
    visualize_queries()