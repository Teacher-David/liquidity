# data_collector.py

import pandas as pd
from fredapi import Fred
import yfinance as yf
import config
import os
import certifi
import streamlit as st 

os.environ['SSL_CERT_FILE'] = certifi.where()

def fetch_all_data():
    """
    FRED와 yfinance에서 모든 경제/시장 지표 데이터를 가져옵니다. (v3.0)
    """
    start_date = '2010-01-01'
    
    # --- 1. FRED 데이터 수집 ---
    fred = Fred(api_key=st.secrets["88dbd6dd7f66d80f39c1a4ae198011e1"]) 
    fred_series_ids = {
        'WALCL': '연준총자산',
        'FEDFUNDS': '기준금리',
        'CPIAUCSL': '소비자물가지수',
        'UNRATE': '실업률'  # 실업률 추가
    }
    fred_data_list = []
    for series_id, name in fred_series_ids.items():
        data = fred.get_series(series_id, start_date=start_date)
        fred_data_list.append(data.rename(name))
    
    fred_df = pd.concat(fred_data_list, axis=1)

    # --- 2. yfinance 데이터 수집 ---
    yf_tickers = {
        'DX-Y.NYB': '달러인덱스',
        '^TNX': '미10년국채금리',
        'GC=F': '금선물',      # 금 선물 추가
        'CL=F': '원유선물',    # WTI 원유 선물 추가
        '^VIX': 'VIX지수'       # VIX 지수 추가
    }
    yf_df = yf.download(list(yf_tickers.keys()), start=start_date)['Close']
    yf_df = yf_df.rename(columns=yf_tickers)

    # --- 3. 데이터 통합 ---
    combined_df = pd.concat([fred_df, yf_df], axis=1)
    combined_df = combined_df.fillna(method='ffill')
    combined_df = combined_df.dropna()
    
    return combined_df

if __name__ == '__main__':
    data = fetch_all_data()
    if data is not None:
        print(data.tail())