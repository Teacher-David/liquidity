# dashboard.py

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

from data_collector import fetch_all_data
from analysis import calculate_liquidity_index, predict_future_liquidity
from alerter import send_email_alert

# --- 페이지 기본 설정 ---
st.set_page_config(page_title="종합 경제 대시보드 FINAL", page_icon="🏆", layout="wide")

# --- 대시보드 제목 ---
st.title("🏆 최종 완성: 개인 맞춤형 종합 경제 대시보드 (v4.4)")

# --- 데이터 로딩 (캐시 및 세션 상태 활용) ---
if 'last_load_time' not in st.session_state:
    st.session_state.last_load_time = None

@st.cache_data(ttl=3600)
def load_data():
    data = fetch_all_data()
    st.session_state.last_load_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return data

raw_data = load_data()

# --- 사이드바: 컨트롤 패널 ---
with st.sidebar:
    st.header("⚙️ 컨트롤 패널")
    
    if st.session_state.last_load_time:
        st.caption(f"데이터 최종 업데이트: {st.session_state.last_load_time}")

    period_options = {"최근 1년": 1, "최근 2년": 2, "최근 5년": 5, "전체 기간": 15}
    selected_period_str = st.selectbox("그래프 조회 기간 선택", options=period_options.keys(), index=1)
    selected_period_years = period_options[selected_period_str]

    all_indicators = ['연준총자산', '기준금리', '소비자물가지수', '실업률', '달러인덱스', '미10년국채금리', '금선물', '원유선물', 'VIX지수']
    default_indicators = ['연준총자산', '기준금리', '소비자물가지수', '실업률', '달러인덱스', '미10년국채금리', '금선물', '원유선물', 'VIX지수']
    selected_indicators = st.multiselect("종합 지수에 포함할 지표 선택", options=all_indicators, default=default_indicators)

    st.subheader("종합 지수 가중치 조절")
    weights = {}
    with st.expander("가중치 상세 설정"):
        default_weights = {
            '연준총자산': 0.30, '기준금리': -0.20, '소비자물가지수': -0.10, '실업률': -0.05,
            '달러인덱스': -0.10, '미10년국채금리': -0.10, '금선물': -0.05, '원유선물': -0.05, 'VIX지수': -0.05
        }
        for indicator in selected_indicators:
            weights[indicator] = st.slider(f"{indicator} 가중치", -1.0, 1.0, default_weights.get(indicator, 0.0), 0.05)

# --- 메인 로직: 데이터 처리 및 예측 ---
if raw_data is not None and selected_indicators:
    data = calculate_liquidity_index(raw_data, weights, selected_indicators)
    model, forecast = predict_future_liquidity(data)
    
    last_actual_date = data.index.max()
    start_date_for_view = last_actual_date - pd.DateOffset(years=selected_period_years)
    view_data = data[data.index >= start_date_for_view]
    view_forecast = forecast[forecast['ds'] >= start_date_for_view]
    
    tab1, tab2, tab3 = st.tabs(["종합 분석 및 예측", "상관관계 분석", "개별 지표 상세"])

    with tab1:
        st.header("📈 종합 유동성 지수")
        
        events = {
            '2024-12-18': 'FOMC', '2025-01-15': 'CPI', '2025-01-29': 'FOMC', '2025-02-12': 'CPI', 
            '2025-03-07': '고용', '2025-03-19': 'FOMC', '2025-04-10': 'CPI', '2025-04-30': 'FOMC', 
            '2025-05-02': '고용', '2025-06-12': 'CPI', '2025-06-18': 'FOMC', '2025-07-03': '고용', '2025-07-30': 'FOMC'
        }
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=view_data.index, y=view_data['종합유동성지수'], mode='lines', name='실제 유동성 지수', line=dict(color='lightskyblue', width=2)))
        future_forecast = view_forecast[view_forecast['ds'] > last_actual_date]
        fig.add_trace(go.Scatter(x=future_forecast['ds'], y=future_forecast['yhat'], mode='lines', name='미래 예측', line=dict(color='royalblue', width=2, dash='dash')))
        fig.add_trace(go.Scatter(x=view_forecast['ds'], y=view_forecast['yhat_upper'], mode='lines', name='불확실성 상한', line=dict(width=0), showlegend=False))
        fig.add_trace(go.Scatter(x=view_forecast['ds'], y=view_forecast['yhat_lower'], mode='lines', name='불확실성 하한', line=dict(width=0), fillcolor='rgba(128, 128, 128, 0.2)', fill='tonexty', showlegend=False))
        
        for date_str, name in events.items():
            event_date = pd.to_datetime(date_str)
            if start_date_for_view <= event_date <= last_actual_date:
                fig.add_vline(x=event_date, line_width=1, line_dash="dot", line_color="rgba(255, 100, 100, 0.8)")
                fig.add_annotation(x=event_date, y=1, yref="paper", text=name, showarrow=False, xanchor="left", yanchor="top", font=dict(color="rgba(255, 100, 100, 0.8)", size=12), bgcolor="rgba(255, 255, 255, 0.5)")
        
        fig.add_vline(x=last_actual_date, line_width=2, line_dash="dash", line_color="gray")
        fig.update_layout(title=f'종합 유동성 지수: 과거 {selected_period_years}년 데이터 및 향후 90일 예측', legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fig, use_container_width=True)

        latest_index = data['종합유동성지수'].iloc[-1]
        alert_threshold = st.number_input("알림을 받을 임계값을 입력하세요:", value=-1.0, step=0.1, key="alert_threshold_main")
        if latest_index < alert_threshold:
            st.warning(f"경고: 최신 유동성 지수({latest_index:.2f})가 설정된 임계값({alert_threshold})보다 낮습니다!")
        else:
            st.success(f"현재 유동성 지수({latest_index:.2f})는 임계값({alert_threshold})보다 높아 안정적입니다.")

        csv = data.to_csv(index=True).encode('utf-8-sig')
        st.download_button(label="분석 데이터 다운로드 (CSV)", data=csv, file_name='liquidity_analysis_data.csv', mime='text/csv')

    with tab2:
        st.header("🔗 지표 간 상관관계 분석")
        st.info("선택된 지표들이 서로 얼마나 유사하게 움직이는지 보여줍니다. 1에 가까우면 같이 움직이고, -1에 가까우면 반대로 움직입니다.")
        corr_matrix = raw_data[selected_indicators].corr()
        corr_fig = go.Figure(data=go.Heatmap(z=corr_matrix.values, x=corr_matrix.columns, y=corr_matrix.columns, colorscale='RdBu_r', zmin=-1, zmax=1))
        corr_fig.update_layout(title='상관관계 히트맵')
        st.plotly_chart(corr_fig, use_container_width=True)

    with tab3:
        st.header("📊 개별 지표 상세 분석 및 차트")
        st.info("각 지표의 제목을 클릭하면 상세 설명과 함께 지난 2년간의 변동 그래프를 팝오버로 확인할 수 있습니다.")
        
        # --- ⭐️ 여기가 수정된 부분입니다 ⭐️ ---
        # 누락되었던 help_texts 딕셔너리 정의 추가
        help_texts = {
            "연준총자산": "미국 연준(Fed)이 보유한 총자산의 규모. 상승은 유동성 공급(QE), 하락은 유동성 흡수(QT)를 의미합니다.",
            "기준금리": "미국 정책 금리. 상승은 유동성 긴축, 하락은 유동성 확대를 의미합니다.",
            "소비자물가지수": "인플레이션 핵심 지표. 상승은 긴축 가능성을 높여 유동성 감소 요인으로 작용할 수 있습니다.",
            "실업률": "경제의 건강 상태를 나타내는 지표. 상승은 경기 침체 신호로, 유동성에 부정적인 영향을 줄 수 있습니다.",
            "달러인덱스": "주요 통화 대비 달러 가치. 상승은 달러 강세 및 안전자산 선호 심리를 나타냅니다.",
            "미10년국채금리": "글로벌 무위험수익률. 상승은 안전자산 매력도를 높여 위험자산에는 부정적일 수 있습니다.",
            "금선물": "대표적인 안전 자산. 가격 상승은 시장의 불안 심리 및 안전자산 선호 증가를 의미합니다.",
            "원유선물": "글로벌 핵심 원자재. 가격 상승은 인플레이션 압력을 높여 긴축 요인으로 작용할 수 있습니다.",
            "VIX지수": "S&P 500 지수 옵션의 변동성을 나타내는 '공포 지수'. 상승은 시장의 불안감과 불확실성 증가를 의미합니다."
        }
        
        cols = st.columns(2)
        col_index = 0
        for indicator in all_indicators:
            with cols[col_index % 2]:
                with st.popover(f"**{indicator}**", use_container_width=True):
                    st.caption(help_texts.get(indicator, "설명 없음"))
                    modal_data = data[data.index >= start_date_for_view]
                    modal_fig = go.Figure()
                    modal_fig.add_trace(go.Scatter(x=modal_data.index, y=modal_data[indicator], mode='lines', name=indicator, line=dict(color='lightskyblue')))
                    modal_fig.update_layout(title=f"{indicator} 지난 {selected_period_years}년 변동 추이", xaxis_title="날짜", yaxis_title="값", margin=dict(t=50, b=10, l=10, r=10))
                    st.plotly_chart(modal_fig, use_container_width=True)
                st.markdown("---")
            col_index += 1

else:
    st.error("데이터 로딩에 실패했거나, 사이드바에서 분석할 지표를 선택해주세요.")