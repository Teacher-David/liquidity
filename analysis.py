# analysis.py

import pandas as pd
from prophet import Prophet

def calculate_liquidity_index(df, weights_dict, selected_indicators):
    """
    사용자가 선택한 지표와 가중치를 기반으로 '종합 유동성 지수'를 계산합니다. (v5.0)
    """
    def z_score_normalize(series):
        return (series - series.mean()) / series.std()

    normalized_df = pd.DataFrame(index=df.index)
    
    # 사용자가 선택한 지표들만 정규화
    for indicator in selected_indicators:
        if indicator in df.columns:
            normalized_df[indicator] = z_score_normalize(df[indicator])

    # 사용자가 선택한 지표와 조절한 가중치로 종합 지수 계산
    liquidity_index = 0
    for indicator in selected_indicators:
        if indicator in normalized_df.columns:
            # 선택되지 않은 지표의 가중치가 weights_dict에 없을 수 있으므로 확인
            if indicator in weights_dict:
                liquidity_index += normalized_df[indicator] * weights_dict[indicator]
    
    result_df = df.copy()
    result_df['종합유동성지수'] = liquidity_index
    
    return result_df

def predict_future_liquidity(df):
    """
    Prophet 모델을 사용하여 미래 유동성 지수를 예측합니다.
    """
    prophet_df = df[['종합유동성지수']].reset_index()
    prophet_df.columns = ['ds', 'y']
    
    # 주간 계절성은 그래프 왜곡이 있어 최종 버전에서는 False로 기본 설정
    model = Prophet(changepoint_prior_scale=0.05, seasonality_mode='multiplicative', daily_seasonality=False, weekly_seasonality=False, yearly_seasonality=True)
    model.fit(prophet_df)

    future = model.make_future_dataframe(periods=90, freq='D')
    forecast = model.predict(future)
    
    return model, forecast