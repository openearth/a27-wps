#%%
import os
import sys

env = sys.prefix

# Add Conda DLL directory
dll_path = os.path.join(env, "Library", "bin")

dll_handle = os.add_dll_directory(dll_path)

# Prioritize Conda libraries on PATH
os.environ["PATH"] = (
    dll_path + os.pathsep +
    os.environ["PATH"]
)

print("Python environment:", env)
print("DLL directory:", dll_path)

import pandas as pd
import configparser
import re
from sqlalchemy import create_engine, text
from pathlib import Path

def create_db_engine(config_path: Path):
    cf = configparser.RawConfigParser()
    cf.read(config_path)
    user     = cf.get("PostGIS", "USER")
    password = cf.get("PostGIS", "PASSWORD")
    host     = cf.get("PostGIS", "HOST")
    port     = cf.get("PostGIS", "PORT")
    database = cf.get("PostGIS", "DATABASE")
    return create_engine(
        f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}"
    )

df = pd.read_excel(r"C:\projecten\groundwater\a27\A27 - Bomenconditie Amelisweerdv2.xlsx", sheet_name='Compleet tm 2025-ongesorteerd', skiprows = 2)
config = r'C:\projecten\RWS\a27-wps\configuration.txt'

engine = create_db_engine(Path(config))

with engine.begin() as conn:
    conn.execute(text('''
        CREATE TABLE IF NOT EXISTS gws.boom_meting (
            boom_id bigint NOT NULL,
            datumtijd timestamp NOT NULL,
            conditie_text text,
            waarneming text,
            PRIMARY KEY (boom_id, datumtijd)
        )
    '''))

#%%

cols = ['Boomcode \nin shape', 'Boom\nsoort', 'Boom-nummer','Conditiebeeld op\n26 april 2019',
       'Waarnemingen 26 april 2019', 'Conditiebeeld op\n7 mei 2019',
       'Waarnemingen 7 mei 2019', 'Conditiebeeld op \n24 mei 2019 ',
       'Waarnemingen 24 mei 2019', 'Conditiebeeld op \n8 augustus 2019',
       'Waarnemingen 8 augustus 2019', 'Conditiebeeld op \n24 september 2019',
       'Waarnemingen 24 september 2019', 'Conditiebeeld op \n7 mei 2020',
       'Waarnemingen 7 mei 2020', 'Conditiebeeld op \n2 juli 2020',
       'Waarnemingen 2 juli 2020', 'Conditiebeeld op \n21 september 2020',
       'Waarnemingen 21 september 2020', 'Conditiebeeld op 22 oktober 2020',
       'Waarnemingen 22 oktober 2020', 'Conditiebeeld op \n29 mei 2021',
       'Waarnemingen 29 mei 2021', 'Conditiebeeld op \n18 juni 2021',
       'Waarnemingen 18 juni 2021', 'Conditiebeeld op \n22 juli 2021',
       'Waarnemingen 22 juli 2021', 'Conditiebeeld op \n30 september 2021',
       'Waarnemingen 30 september 2021', 'Conditiebeeld op \n14 juni 2022',
       'Waarnemingen 14 juni 2022', 'Conditiebeeld op \n27 juli 2022',
       'Waarnemingen 27 juli 2022', 'Conditiebeeld op \n6 september 2022',
       'Waarnemingen 6 september 2022', 'Conditiebeeld op \n18 oktober 2022',
       'Waarnemingen 18 oktober 2022', 'Conditiebeeld op \n30 mei 2023',
       'Waarnemingen  30 mei 2023', 'Conditiebeeld op \n11 augustus 2023',
       'Waarnemingen 11 augustus 2023',
       'Conditiebeeld op\n 28 september 2023 ',
       'Waarnemingen 28 september 2023', 'Conditiebeeld op \n26 oktober 2023',
       'Waarnemingen 26 oktober 2023', 'Conditiebeeld \n31 mei 2024',
       'Waarnemingen 31 mei 2024', 'Conditiebeeld \n7 juli 2024',
       'Waarnemingen 7 juli 2024', 'Conditiebeeld \n3 september 2024',
       'Waarnemingen 3 sptember 2024', 'Conditiebeeld \n23 oktober 2024',
       'Waarnemingen 23 oktober 2024', 'Conditiebeeld 25 juli 2025',
       'Waarnemingen 25 juli 2025', 'Conditiebeeld  26 september 2025',
       'Waarnemingen 26 september 2025', 'Conditiebeeld  24 oktober 2025',
       'Waarnemingen 24 oktober 2025', 'Conditiebeeld  28 mei 2026',
       'Waarnemingen 28 mei 2026', 'Conditiebeeld 31 juli 2026',
       'Waarnemingen 31 juli 2026', 'Conditiebeeld 30 augustus 2026',
       'Waarnemingen30 augustus 2026', 'Conditiebeeld  13 oktober 2026',
       'Waarnemingen 13 oktober 2026']

df = df[cols]

def rename_measurement_columns(df):
    months = {
        'januari': 1, 'februari': 2, 'maart': 3, 'april': 4,
        'mei': 5, 'juni': 6, 'juli': 7, 'augustus': 8,
        'september': 9, 'sptember': 9, 'oktober': 10,
        'november': 11, 'december': 12,
    }

    def rename(column):
        match = re.fullmatch(
            r'\s*(waarnamingen?|waarnemingen?|conditiebeeld)\s*'
            r'(?:op\s+)?(\d{1,2})\s+([a-z]+|\d{1,2})\s+(\d{4}|\d{2})\s*',
            column, flags=re.IGNORECASE,
        )
        if not match:
            return column
        kind, day, month, year = match.groups()
        month = int(month) if month.isdigit() else months.get(month.lower())
        if month is None or not 1 <= month <= 12:
            return column
        prefix = 'description' if kind.lower() == 'conditiebeeld' else 'Conditie'
        return f'{prefix}_{int(day):02d}_{month:02d}_{year[-2:]}'

    return df.rename(columns=rename)


df = rename_measurement_columns(df)
bomen = df['Boomcode \nin shape'].dropna().to_list()
for boom in bomen:
    df_boom = df[df['Boomcode \nin shape'] == boom].copy()

    measurement_columns = [
        column for column in df_boom.columns
        if re.match(r'^(?:description|Conditie)_\d{2}_\d{2}_\d{2}$', str(column))
    ]
    id_columns = [column for column in df_boom.columns if column not in measurement_columns]

    df_boom = df_boom.melt(
        id_vars=id_columns,
        value_vars=measurement_columns,
        var_name='meting',
        value_name='waarde',
    )

    parsed = df_boom['meting'].str.extract(
        r'^(description|Conditie)_(\d{2}_\d{2}_\d{2})$'
    )
    df_boom['datumtijd'] = pd.to_datetime(
        parsed[1], format='%d_%m_%y', errors='coerce'
    )
    df_boom['kolom'] = parsed[0].map(
        lambda kind: 'conditie' if kind == 'description' else 'waarneming'
    )

    df_boom = (df_boom
               .drop_duplicates(subset=id_columns + ['datumtijd', 'kolom'], keep='last')
               .pivot(index=id_columns + ['datumtijd'], columns = 'kolom', values='waarde',)
               .reset_index()
               )

    waarnemingen = df_boom.copy()
    print(waarnemingen)
    print(boom)
    
    with engine.begin() as conn:
        boom_id = conn.execute(
            text('SELECT boom_id FROM gws.boom WHERE boomnaam = :boomnaam'),
            {'boomnaam': boom},
        ).scalar_one_or_none()

        if boom_id is not None and not waarnemingen.empty:
            records = [
                {
                    'boom_id': boom_id,
                    'datumtijd': row.datumtijd,
                    'conditie_text': row.conditie,
                    'waarneming': row.waarneming,
                }
                for row in waarnemingen.itertuples(index=False)
            ]
            conn.execute(
                text('''
                    INSERT INTO gws.boom_meting (boom_id, datumtijd, conditie_text, waarneming)
                    VALUES (:boom_id, :datumtijd, :conditie_text, :waarneming)
                    ON CONFLICT (boom_id, datumtijd)
                    DO UPDATE SET conditie_text = EXCLUDED.conditie_text,
                                  waarneming = EXCLUDED.waarneming
                '''),
                records,
            )

#formatting data -> for loop so for each boom filter data which is needed, convert to right format and upsert into the database
# %%
#find boomnaam to find the boom id
strsql = """select b.boomnaam, b.boom_id, m.datumtijd, m.conditie_text from gws.boom b
join gws.boom_meting m on b.boom_id = m.boom_id
where b.boomnaam = '{naam}'""".format(naam=df['Boom-\ncode'][0])
with engine.connect() as conn:
    result = conn.execute(text(strsql))
    df_meting = pd.DataFrame(result.fetchall(), columns=result.keys())


## upsert to only enter the description per datetime
# %%
