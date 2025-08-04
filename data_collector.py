# data_collector.py (최종 수정본)

import pandas as pd
from fredapi import Fred
import yfinance as yf
import streamlit as st  # 'config' 대신 streamlit 임포트
import os
import certifi

os.environ['SSL_CERT_FILE'] = certifi.where()

def fetch_all_data():
    """
    FRED와 yfinance에서 모든 경제/시장 지표 데이터를 가져옵니다. (v5.0)
    """
    start_date = '2010-01-01'
    
    # --- 1. FRED 데이터 수집 ---
    fred = Fred(api_key=st.secrets["FRED_API_KEY"])
    fred_series_ids = {
        'WALCL': '연준총자산',
        'FEDFUNDS': '기준금리',
        'CPIAUCSL': '소비자물가지수',
        'UNRATE': '실업률'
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
        'GC=F': '금선물',
        'CL=F': '원유선물',
        '^VIX': 'VIX지수'
    }
    yf_df = yf.download(list(yf_tickers.keys()), start=start_date)['Close']
    yf_df = yf_df.rename(columns=yf_tickers)

    # --- 3. 데이터 통합 ---
    combined_df = pd.concat([fred_df, yf_df], axis=1)
    combined_df = combined_df.fillna(method='ffill')
    combined_df = combined_df.dropna()
    
    return combined_df
