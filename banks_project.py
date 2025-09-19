from bs4 import BeautifulSoup
import requests
import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime 

def log_progress(message):
    time_stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logfile = 'code_log.txt'
    with open(logfile,'a') as f:
        f.write(f"<{time_stamp}> : <{message}\n>")


def extract(url, table_attribs):
    response  = requests.get(url)
    response.raise_for_status()
    data = BeautifulSoup(response.text,'html.parser')
    df = pd.DataFrame(columns=table_attribs)
    tables = data.find_all('tbody')
    rows = tables[0].find_all('tr')
    for row in rows:
        col = row.find_all('td')
        if len(col) != 0:
            if col[1].find('a') is not None:
                rank = col[0].get_text(strip=True)
                bank_name = col[1].get_text(strip=True)
                #link_url = col[1]['href']
                market_cap = col[2].get_text(strip=True)
                data_dict = {'Rank':rank,'Bank_Name':bank_name,
                'MC_USD_Billion':float(market_cap)}
                df1 = pd.DataFrame(data_dict, index=[0])
                df = pd.concat([df,df1], ignore_index=True)
    return df


def transform(df, csv_path):
    exchange_df = pd.read_csv(csv_path)
    #exchange_rate = dict(zip(exchange_df.iloc[:, 0], exchange_df.iloc[:, 1]))
    exchange_rate = exchange_df.set_index('Currency').to_dict()['Rate']
    df['MC_GBP_Billion'] = [np.round(x*exchange_rate['GBP'],2) 
    for x in df['MC_USD_Billion']] 
    df['MC_EUR_Billion'] = [np.round(x*exchange_rate['EUR'],2) 
    for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [np.round(x*exchange_rate['INR'],2) 
    for x in df['MC_USD_Billion']]
    return df

def load_to_csv(df, output_path):
    df.to_csv(output_path,index=False)

def load_to_db(df, sql_connection, table_name):
    df.to_sql(table_name,sql_connection, if_exists='replace', index=False)

def run_query(query_statement, sql_connection):
    query_output = pd.read_sql(query_statement,sql_connection)
    print(query_output)


url = 'https://web.archive.org/web/20230908091635%20/https://en.wikipedia.org/wiki/List_of_largest_banks'
table_attribs = ['Rank','Bank_Name','MC_USD_Billion']
csv_path = 'exchange_rate.csv'
sql_connection = sqlite3.connect('Banks.db')
table_name = 'Largest_banks'
df = extract(url, table_attribs)
log_progress("Extracting data from url")
#print(df.head(10))
transformed_df = transform(df, csv_path)
log_progress("Transformed data by adding new column")
load_to_csv(transformed_df,'transform_data.csv')
log_progress("Load csv file ...")
load_to_db(transformed_df, sql_connection, table_name)
log_progress("Load SQLite database")
query_statement= f'SELECT * FROM {table_name}'
run_query(query_statement, sql_connection)
log_progress(query_statement)

query_statement_avg = f'SELECT AVG(MC_GBP_Billion) FROM {table_name}'
run_query(query_statement_avg, sql_connection)
log_progress(query_statement_avg)

query_statement_limit = f'SELECT Bank_Name FROM {table_name} LIMIT 5'
run_query(query_statement_avg, sql_connection)
log_progress(query_statement_limit)

#with pd.option_context("display.max_columns", None):
    #print(transformed_df.head())
    #print(transformed_df['MC_EUR_Billion'])
    #print("5th largest bank in billion EUR: ",transformed_df['MC_EUR_Billion'][4])