import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re

sns.set_theme(style="whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)

print("Загрузка данных...")
df = pd.read_csv('boat_data.csv')

print(f"Исходный размер датасета: {df.shape[0]} строк, {df.shape[1]} столбцов")
print(f"\nНазвания колонок:\n{df.columns.tolist()}")
print(f"\nПервые 5 строк:\n{df.head()}")

print("\n" + "="*50)
print("ПРЕДОБРАБОТКА ДАННЫХ")
print("="*50)

print(f"\nКоличество пропущенных значений до очистки:")
print(df.isnull().sum())

df_clean = df.dropna()
print(f"\nУдалено строк с пропусками: {df.shape[0] - df_clean.shape[0]}")
print(f"Размер после удаления пропусков: {df_clean.shape[0]} строк")

numeric_columns = ['Year Built', 'Length', 'Width', 'Number of views last 7 days']
for col in numeric_columns:
    if col in df_clean.columns:
        df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')

def extract_price(price_str):
    if pd.isna(price_str):
        return np.nan
    numbers = re.findall(r'[\d,]+(?:\.\d+)?', str(price_str))
    if numbers:
        return float(numbers[0].replace(',', ''))
    return np.nan

def extract_currency(price_str):
    if pd.isna(price_str):
        return None
    price_str = str(price_str).strip()
    if price_str[:3].upper() in ['EUR', 'USD', 'GBP', 'CHF', 'DKK', 'SEK', 'NOK']:
        return price_str[:3].upper()
    elif len(price_str) > 0 and price_str[0] in ['£', '$', '€']:
        if price_str[0] == '£':
            return 'GBP'
        elif price_str[0] == '$':
            return 'USD'
        elif price_str[0] == '€':
            return 'EUR'
    return 'EUR'

df_clean['Price_original'] = df_clean['Price'].apply(extract_price)
df_clean['Currency'] = df_clean['Price'].apply(extract_currency)

exchange_rates = {
    'EUR': 1.0,
    'USD': 1.17,
    'GBP': 0.867,
    'CHF': 0.911,
    'DKK': 7.46,
    'SEK': 10.78,
    'NOK': 10.78
}

def convert_to_eur(price, currency):
    if pd.isna(price) or pd.isna(currency):
        return np.nan
    if currency in exchange_rates:
        return price / exchange_rates[currency]
    return price

df_clean['Price_EUR'] = df_clean.apply(
    lambda row: convert_to_eur(row['Price_original'], row['Currency']),
    axis=1
)

df_clean = df_clean.dropna(subset=['Price_EUR'])
print(f"\nРазмер после обработки цены: {df_clean.shape[0]} строк")

def extract_condition(type_str):
    if pd.isna(type_str):
        return None
    type_str = str(type_str).lower()
    if 'new' in type_str:
        return 'New'
    elif 'used' in type_str:
        return 'Used'
    return 'Unknown'

def extract_engine(type_str):
    if pd.isna(type_str):
        return None
    type_str = str(type_str)
    if 'Diesel' in type_str:
        return 'Diesel'
    elif 'Unleaded' in type_str or 'Gasoline' in type_str:
        return 'Gasoline'
    elif 'Electric' in type_str:
        return 'Electric'
    return 'Other'

df_clean['Condition'] = df_clean['Type'].apply(extract_condition)
df_clean['Engine_Type'] = df_clean['Type'].apply(extract_engine)

df_clean['Price_EUR'] = df_clean['Price_EUR'].round(3)

columns_to_drop = ['Price', 'Price_original', 'Currency', 'Type']
df_clean = df_clean.drop(columns=[col for col in columns_to_drop if col in df_clean.columns])

df_clean.to_csv('boat_data_cleaned.csv', index=False, encoding='utf-8')
print("\nОчищенные данные сохранены в файл 'boat_data_cleaned.csv'")
print(f"Итоговые колонки: {df_clean.columns.tolist()}")

print("\n" + "="*50)
print("ОСНОВНАЯ СТАТИСТИКА")
print("="*50)
print(df_clean[['Year Built', 'Length', 'Width', 'Price_EUR', 'Number of views last 7 days']].describe())

print(f"\nТоп-5 типов лодок:")
print(df_clean['Boat Type'].value_counts().head())

print(f"\nТоп-5 производителей:")
print(df_clean['Manufacturer'].value_counts().head())

print("\n" + "="*50)
print("СОЗДАНИЕ ГРАФИКОВ")
print("="*50)

fig1 = plt.figure(figsize=(10, 6))
sns.histplot(data=df_clean, x='Length', bins=30, kde=True, color='skyblue')
plt.title('Распределение длин лодок', fontsize=14, fontweight='bold')
plt.xlabel('Длина (метры)', fontsize=12)
plt.ylabel('Количество', fontsize=12)
plt.axvline(df_clean['Length'].mean(), color='red', linestyle='--',
            label=f'Среднее: {df_clean["Length"].mean():.2f}м')
plt.legend()
plt.tight_layout()
plt.savefig('plot_1_length_distribution.png', dpi=300, bbox_inches='tight')
print("График 1 сохранен в файл 'plot_1_length_distribution.png'")
plt.show()

fig2 = plt.figure(figsize=(10, 6))
price_limit = df_clean['Price_EUR'].quantile(0.95)
df_plot = df_clean[df_clean['Price_EUR'] <= price_limit]
sns.scatterplot(data=df_plot, x='Price_EUR', y='Number of views last 7 days',
                alpha=0.6, color='coral')
plt.title('Зависимость просмотров от цены в EUR (до 95 перцентиля)', fontsize=14, fontweight='bold')
plt.xlabel('Цена (EUR)', fontsize=12)
plt.ylabel('Просмотры за 7 дней', fontsize=12)
z = np.polyfit(df_plot['Price_EUR'], df_plot['Number of views last 7 days'], 1)
p = np.poly1d(z)
plt.plot(df_plot['Price_EUR'].sort_values(), p(df_plot['Price_EUR'].sort_values()),
         "r--", alpha=0.8, linewidth=2)
plt.tight_layout()
plt.savefig('plot_2_price_vs_views.png', dpi=300, bbox_inches='tight')
print("График 2 сохранен в файл 'plot_2_price_vs_views.png'")
plt.show()

fig3 = plt.figure(figsize=(12, 7))
top_manufacturers = df_clean['Manufacturer'].value_counts().head(10)
top_manufacturers.plot(kind='barh', color='lightgreen')
plt.title('Топ-10 производителей по количеству лодок', fontsize=14, fontweight='bold')
plt.xlabel('Количество лодок', fontsize=12)
plt.ylabel('Производитель', fontsize=12)
for i, v in enumerate(top_manufacturers.values):
    plt.text(v + 5, i, str(v), va='center', fontweight='bold')
plt.tight_layout()
plt.savefig('plot_3_top_manufacturers.png', dpi=300, bbox_inches='tight')
print("График 3 сохранен в файл 'plot_3_top_manufacturers.png'")
plt.show()

fig4 = plt.figure(figsize=(12, 10))
material_counts = df_clean['Material'].value_counts()
top_materials = material_counts.head(5)
other_materials = pd.Series({'Другие': material_counts.iloc[5:].sum()})
material_plot = pd.concat([top_materials, other_materials])

colors = plt.cm.Set3(np.linspace(0, 1, len(material_plot)))
wedges, texts, autotexts = plt.pie(
    material_plot.values,
    labels=None,
    autopct='%1.1f%%',
    pctdistance=0.75,
    colors=colors,
    startangle=90
)
plt.setp(autotexts, size=11, weight="bold")
plt.legend(
    wedges,
    material_plot.index,
    title="Материалы",
    loc="center left",
    bbox_to_anchor=(1, 0, 0.5, 1)
)
plt.title('Распределение материалов лодок', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('plot_4_material_distribution.png', dpi=300, bbox_inches='tight')
print("График 4 сохранен в файл 'plot_4_material_distribution.png'")
plt.show()

print("\n" + "="*50)
print("ДОПОЛНИТЕЛЬНЫЕ ИНСАЙТЫ")
print("="*50)

print(f"\nСредняя цена лодки (EUR): {df_clean['Price_EUR'].mean():.3f}")
print(f"Медианная цена лодки (EUR): {df_clean['Price_EUR'].median():.3f}")

print(f"\nСредняя длина лодки: {df_clean['Length'].mean():.2f} м")
print(f"Средняя ширина лодки: {df_clean['Width'].mean():.2f} м")

print(f"\nСредний год постройки: {df_clean['Year Built'].mean():.0f}")
print(f"Самая новая лодка: {df_clean['Year Built'].max():.0f}")
print(f"Самая старая лодка: {df_clean['Year Built'].min():.0f}")

print(f"\nСреднее количество просмотров за 7 дней: {df_clean['Number of views last 7 days'].mean():.2f}")
print(f"Максимальное количество просмотров: {df_clean['Number of views last 7 days'].max():.0f}")

correlation = df_clean[['Price_EUR', 'Number of views last 7 days']].corr().iloc[0, 1]
print(f"\nКорреляция между ценой и просмотрами: {correlation:.3f}")

print("\n✅ Анализ завершен успешно!")