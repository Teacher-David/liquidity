# alerter.py

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import config
import streamlit as st

def send_email_alert(subject, body):
    try:
        msg = MIMEMultipart()
        # config.EMAIL_SENDER 대신 st.secrets 사용
        msg['From'] = st.secrets["EMAIL"]["SENDER"]
        msg['To'] = st.secrets["EMAIL"]["RECEIVER"]
        msg['Subject'] = f"[유동성 모니터링 알림] {subject}"
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        # config 정보 대신 st.secrets 사용
        server.login(st.secrets["EMAIL"]["SENDER"], st.secrets["EMAIL"]["PASSWORD"])
        server.send_message(msg)
        server.quit()

        return "✅ 알림 이메일을 성공적으로 발송했습니다."
    except Exception as e:
        return f"❌ 알림 이메일 발송에 실패했습니다: {e}"