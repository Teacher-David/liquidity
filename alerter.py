# alerter.py (최종 수정본)

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit as st  # 'config' 대신 streamlit 임포트

def send_email_alert(subject, body):
    """지정된 주소로 이메일 알림을 보냅니다."""
    try:
        # 이메일 메시지 생성
        msg = MIMEMultipart()
        msg['From'] = st.secrets["EMAIL"]["SENDER"]
        msg['To'] = st.secrets["EMAIL"]["RECEIVER"]
        msg['Subject'] = f"[유동성 모니터링 알림] {subject}"
        msg.attach(MIMEText(body, 'plain'))

        # Gmail SMTP 서버에 연결
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(st.secrets["EMAIL"]["SENDER"], st.secrets["EMAIL"]["PASSWORD"])
        
        # 이메일 발송
        server.send_message(msg)
        server.quit()
        
        return "✅ 알림 이메일을 성공적으로 발송했습니다."
    except Exception as e:
        return f"❌ 알림 이메일 발송에 실패했습니다: {e}"
