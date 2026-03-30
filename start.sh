#!/bin/bash
# 快速启动脚本

cd "$(dirname "$0")"

echo "🚀 启动Token Web Monitor..."
echo "访问: http://localhost:8501"
echo "按 Ctrl+C 停止"

# 激活虚拟环境
source venv/bin/activate

streamlit run app.py --server.port 8501 --server.address 127.0.0.1 --server.headless true
