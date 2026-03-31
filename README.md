# Token消耗监控 Web

OpenClaw Token消耗监控系统的 Web 可视化界面，基于 Streamlit 构建。

## 功能特性

- 📊 **可视化监控**：Token消耗趋势折线图、模型费用分布饼图
- 📋 **模型详情**：各模型的轮次、总费用、输入/输出/缓存Token明细
- 💰 **定价管理**：支持手工编辑模型单价（自动持久化到 `pricing.json`）
- 📅 **日期范围**：支持任意区间查询，自动聚合所有历史会话
- 📥 **数据导出**：支持 CSV / Excel / JSON 格式导出
- 🔄 **配置热加载**：修改定价后无需重启，自动重新计算

## 环境要求

- Python 3.14+
- macOS / Linux

## 安装依赖

```bash
cd token-web
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 启动服务

```bash
# 方式1：直接运行（调试用）
streamlit run app.py --server.port 8501 --server.address 127.0.0.1

# 方式2：后台运行
./start-daemon.sh

# 方式3：systemd 开机自启（Linux）
sudo cp token-web.service /etc/systemd/system/
sudo systemctl enable token-web
sudo systemctl start token-web
```

访问：**http://localhost:8501**

## 项目结构

```
token-web/
├── app.py              # Streamlit 主应用
├── config.py           # 配置管理（定价表、过滤规则、持久化）
├── parser.py           # 数据解析（聚合所有历史 sessions.jsonl）
├── pricing.json        # 模型定价配置（自动生成）
├── requirements.txt    # Python 依赖
├── CHANGELOG.md        # 变更日志
├── start-daemon.sh     # 后台启动脚本
├── start.sh            # 快速手动启动
├── token-web.service   # systemd 服务配置（Linux）
├── .streamlit/
│   └── config.toml     # Streamlit UI 配置
└── README.md
```

## 配置说明

### 模型定价

在 Web 界面直接编辑「定价参考」表格，修改后**自动保存**到 `pricing.json`，重启后自动加载。

### 模型过滤

侧边栏多选框控制要统计哪些模型，默认全选。

## 数据来源

解析 `~/.openclaw/agents/main/sessions/` 下**所有** `.jsonl` 会话文件，按日期范围聚合统计。

## License

MIT
