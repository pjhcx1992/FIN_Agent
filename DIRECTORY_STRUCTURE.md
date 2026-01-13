# 目录结构说明

## 整理日期
2025年1月9日

## 目录结构概览

```
fin-agent/
├── fin-agent/              # 核心应用程序
│   ├── fin_agent/          # 主要功能模块
│   │   ├── agent/          # AI Agent核心
│   │   ├── llm/            # 大语言模型集成
│   │   └── tools/          # 工具集
│   ├── main.py             # 主程序入口
│   ├── web_api.py          # Web API接口
│   ├── run_server.py       # 服务器启动脚本
│   └── start_server.sh     # 服务器启动Shell脚本
│
├── strategies/             # 量化策略（5个文件）
│   ├── enhanced_grid_strategy.py
│   ├── grid_trading_backtest.py
│   ├── grid_trading_with_fee_optimization.py
│   ├── fee_optimized_grid_trading_backtest_2years.py
│   └── optimized_high_winrate_strategy.py
│
├── analysis_templates/     # 分析模板（4个文件）
│   ├── stock_analysis_demo.py
│   ├── stock_analysis_template.py
│   ├── fundamental_technical_integration.py
│   └── strategy_optimization_analysis.py
│
├── backtest_scripts/       # 回测脚本（22个文件）
│   ├── agent_simulation.py
│   ├── batch_macd_backtest.py
│   ├── chip_sector_macd_backtest.py
│   ├── chip_sector_top100_backtest.py
│   ├── test_macd_batch.py
│   ├── complete_stock_backtest_details.py
│   ├── high_winrate_a_stock_backtest.py
│   ├── integrated_backtesting_system.py
│   ├── macd_multi_strategy_backtest.py
│   └── ... (其他回测脚本)
│
├── utilities/              # 工具脚本（6个文件）
│   ├── download_a_stock_history.py
│   ├── download_all_a_stock_history.py
│   ├── download_sample_a_stock_history.py
│   ├── init_db.py
│   ├── publish.py
│   └── setup.py
│
├── docs/                   # 文档（7个文件）
│   ├── backtest_summary_report.md
│   ├── fundamental_analysis_integration_guide.md
│   ├── high_winrate_a_stock_backtest_report.md
│   ├── stock_analysis_template_guide.md
│   ├── strategy_optimization_comprehensive_report.md
│   ├── top_turnover_backtest_summary.md
│   └── ROADMAP.md
│
├── config/                 # 配置文件（2个文件）
│   ├── .env.example
│   └── requirements.txt
│
├── backtest_results/       # 回测结果（包含CSV文件）
├── backtesting/            # 回测数据
├── data/                   # 数据文件
├── optimized_backtest_results/  # 优化回测结果
└── top_turnover_backtest_results/  # 换手率回测结果
```

## 整理说明

### 1. 已删除内容
- ✅ 删除了前端项目（frontend目录）
- ✅ 删除了重复的scripts目录
- ✅ 清理了大型日志文件

### 2. 文件迁移

#### 从 fin-agent/ 目录移出的文件：

**移至 backtest_scripts/**
- agent_simulation.py
- batch_macd_backtest.py
- chip_sector_macd_backtest.py
- chip_sector_top100_backtest.py
- test_macd_batch.py

**移至 backtest_results/**
- chip_macd_backtest_results_20250101_to_20251231.csv
- chip_top100_macd_backtest_results_20250101_to_20251231.csv

**移至 utilities/**
- init_db.py
- publish.py
- setup.py

**移至 docs/**
- ROADMAP.md

**复制至 config/**
- .env.example
- requirements.txt

### 3. 目录功能说明

#### fin-agent/
核心应用程序目录，包含：
- 主程序入口和API接口
- AI Agent核心功能
- 大语言模型集成
- 工具函数库
- 仅保留核心运行所需文件

#### strategies/
存放所有量化交易策略实现：
- 网格交易策略
- 高胜率策略
- 手续费优化策略

#### analysis_templates/
分析模板和框架：
- 个股分析模板
- 基本面技术面整合
- 策略优化分析

#### backtest_scripts/
所有回测脚本集中管理：
- MACD策略回测
- 多策略组合回测
- 行业板块回测
- 换手率回测

#### utilities/
工具和辅助脚本：
- 数据下载工具
- 数据库初始化
- 项目配置和发布

#### docs/
项目文档集中存放：
- 回测报告
- 使用指南
- 策略分析报告
- 项目路线图

#### config/
配置文件：
- 环境变量配置示例
- Python依赖包列表

#### 数据和结果目录
- backtest_results/: 回测结果CSV文件
- backtesting/: 回测原始数据
- data/: 股票历史数据
- optimized_backtest_results/: 优化策略回测结果
- top_turnover_backtest_results/: 高换手率股票回测结果

## 文件统计

- 策略文件: 5个
- 分析模板: 4个
- 回测脚本: 22个
- 工具脚本: 6个
- 文档文件: 7个
- 配置文件: 2个

## 后续建议

1. **定期清理**：建议定期清理回测结果目录，归档历史数据
2. **版本控制**：使用.gitignore排除data/和结果目录
3. **文档维护**：及时更新docs/中的文档
4. **模块化开发**：新功能按照现有目录结构组织

## 快速导航

- 运行策略: `python strategies/<strategy_file>.py`
- 执行回测: `python backtest_scripts/<backtest_file>.py`
- 个股分析: `python analysis_templates/stock_analysis_template.py`
- 下载数据: `python utilities/download_*.py`
- 启动服务: `cd fin-agent && ./start_server.sh`
