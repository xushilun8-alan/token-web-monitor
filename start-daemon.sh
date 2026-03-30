#!/bin/bash
# Token Web Monitor Daemon Startup Script
# launchd 友好版：使用 exec 让 streamlit 成为服务主进程

cd /Users/xusl/Desktop/TokenLog/token-web
source venv/bin/activate
exec streamlit run app.py \
  --server.port 8501 \
  --server.address 127.0.0.1 \
  --server.headless true \
  --global.developmentMode=false \
  >> /Users/xusl/Desktop/TokenLog/token-web/token-web.log 2>&1