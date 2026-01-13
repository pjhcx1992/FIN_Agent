# fin-agent - A股量化交易分析系统

## 项目目录结构

```
fin-agent/
├── fin-agent/              # 核心代码目录
│   ├── fin_agent/          # 主要功能模块
│   │   ├── agent/          # AI Agent核心
│   │   ├── llm/            # 大语言模型集成
│   │   ├── tools/          # 工具集（AKShare、技术指标等）
│   │   ├── backtest.py     # 回测引擎
│   │   ├── database.py     # 数据库管理
│   │   └── ...
│   ├── web_api.py          # Web API接口
│   └── ...
├── strategies/             # 量化策略目录
│   ├── enhanced_grid_strategy.py              # 增强型网格策略
│   ├── grid_trading_backtest.py               # 网格交易回测
│   ├── grid_trading_with_fee_optimization.py  # 手续费优化网格策略
│   ├── fee_optimized_grid_trading_backtest_2years.py  # 两年网格回测
│   └── optimized_high_winrate_strategy.py     # 高胜率优化策略
├── analysis_templates/     # 分析模板目录
│   ├── stock_analysis_demo.py                 # 个股分析演示
│   ├── stock_analysis_template.py             # 个股分析模板
│   ├── fundamental_technical_integration.py   # 基本面技术面整合
│   └── strategy_optimization_analysis.py      # 策略优化分析
├── backtest_scripts/       # 回测脚本目录
│   ├── complete_stock_backtest_details.py     # 完整股票回测
│   ├── high_winrate_a_stock_backtest.py       # 高胜率A股回测
│   ├── integrated_backtesting_system.py       # 集成回测系统
│   ├── macd_multi_strategy_backtest.py        # MACD多策略回测
│   └── ...
├── utilities/              # 工具脚本目录
│   ├── download_a_stock_history.py            # 下载单个股票历史数据
│   ├── download_all_a_stock_history.py        # 下载所有A股历史数据
│   └── download_sample_a_stock_history.py     # 下载样本股票数据
├── docs/                   # 文档目录
│   ├── backtest_summary_report.md             # 回测总结报告
│   ├── fundamental_analysis_integration_guide.md  # 基本面分析集成指南
│   ├── stock_analysis_template_guide.md       # 个股分析模板指南
│   ├── strategy_optimization_comprehensive_report.md  # 策略优化报告
│   └── ...
├── config/                # 配置文件目录
│   ├── .env.example       # 环境变量配置示例
│   └── requirements.txt   # Python依赖包列表
├── backtest_results/      # 回测结果目录
├── backtesting/           # 回测数据目录
├── data/                  # 数据文件目录
├── optimized_backtest_results/  # 优化回测结果
└── top_turnover_backtest_results/  # 换手率回测结果
```

## 主要功能模块

### 1. 量化策略 (strategies/)
- **网格交易策略**: 动态网格、手续费优化、市场状态识别
- **高胜率策略**: 多指标共振、动态止损止盈
- **策略优化**: 参数优化、风险管理

### 2. 分析模板 (analysis_templates/)
- **个股分析**: 综合基本面和技术面分析
- **策略分析**: 策略性能分析和优化建议
- **基本面整合**: 大模型驱动的基本面情绪分析

### 3. 回测系统 (backtest_scripts/)
- **MACD策略回测**: 多策略组合回测
- **高胜率回测**: A股换手率前100股票回测
- **集成回测**: 统一回测框架

### 4. 工具集 (utilities/)
- **数据下载**: A股历史数据获取
- **数据处理**: 数据清洗和格式化
- **数据库初始化**: init_db.py
- **项目发布**: publish.py
- **项目配置**: setup.py

## 快速开始

### 安装依赖
```bash
cd fin-agent
pip install -r requirements.txt
```

### 运行示例

#### 1. 个股分析
```bash
python analysis_templates/stock_analysis_demo.py
```

#### 2. 策略回测
```bash
python backtest_scripts/macd_multi_strategy_backtest.py
```

#### 3. 数据下载
```bash
python utilities/download_sample_a_stock_history.py
```

## 核心功能

### 1. 多因子选股策略
结合大模型生成的股票基本面情绪评分（正面/中性/负面）与现有技术面分析工具输出，通过加权综合评分进行选股决策。

### 2. 个股分析模板
提供全面的个股分析框架，包括：
- 核心亮点识别
- 风险因素分析
- 技术面分析（均线、MACD、RSI、KDJ、布林带）
- 基本面分析（估值、财务健康、成长潜力）
- 操作策略建议

### 3. 策略回测系统
- 支持多种策略回测
- 详细的交易记录
- 性能指标分析
- 风险评估

## 技术栈

- **数据源**: AKShare
- **技术指标**: MACD, RSI, KDJ, 布林带, ATR
- **大语言模型**: DeepSeek
- **数据库**: SQLite
- **Web框架**: Flask

## 注意事项

1. **数据获取**: 使用AKShare获取A股数据，注意API调用频率
2. **手续费**: 回测中已考虑A股真实手续费（佣金、印花税、过户费）
3. **风险管理**: 所有策略均包含风险控制机制
4. **回测结果**: 历史回测结果不代表未来收益，仅供参考

## 文档

详细文档请查看 `docs/` 目录。

## License

MIT License
