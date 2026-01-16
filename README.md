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
├── backtesting/            # 🚀 龙腾战法回测目录
│   ├── longtouzhanfa.py              # 龙腾战法（本地版）
│   ├── longtouzhanfa_joinquant.py    # 龙腾战法（聚宽版）
│   ├── longtouzhanfa_joinquant_README.md  # 聚宽版说明文档
│   ├── download_market_data.py       # 市场数据下载（PE/PB/市值）
│   ├── download_financial_data.py    # 财务数据下载
│   ├── download_historical_sentiment.py  # 历史情绪数据下载
│   ├── longtouzhanfa_joinquant_compare.log  # 最新回测对比日志
│   └── archive_logs/                 # 历史测试日志归档（39个）
├── strategies/             # 量化策略目录
│   ├── grid_trading/       # 网格交易策略
│   └── ...
├── analysis_templates/     # 分析模板目录
│   ├── stock_analysis_demo.py                 # 个股分析演示
│   ├── stock_analysis_template.py             # 个股分析模板
│   ├── fundamental_technical_integration.py   # 基本面技术面整合
│   └── strategy_optimization_analysis.py      # 策略优化分析
├── backtest_scripts/       # 回测脚本目录
│   ├── macd_multi_strategy_backtest.py        # MACD多策略回测
│   └── ...
├── utilities/              # 工具脚本目录
│   ├── download_a_stock_history.py            # 下载单个股票历史数据
│   ├── download_all_a_stock_history.py        # 下载所有A股历史数据
│   └── download_sample_a_stock_history.py     # 下载样本股票数据
├── docs/                   # 📚 文档目录
│   ├── backtest_summary_report.md             # 回测总结报告
│   ├── fundamental_analysis_integration_guide.md  # 基本面分析集成指南
│   ├── stock_analysis_template_guide.md       # 个股分析模板指南
│   ├── strategy_optimization_comprehensive_report.md  # 策略优化报告
│   ├── DIRECTORY_STRUCTURE.md                 # 目录结构说明
│   └── ...
├── data/                   # 数据文件目录
│   ├── all_a_stock_data_2years/  # A股2年历史行情数据
│   ├── market_data/              # 市场数据（PE/PB/市值）
│   ├── historical_sentiment/     # 历史情绪数据（预计算）
│   └── ...
├── config/                 # 配置文件目录
│   ├── .env.example        # 环境变量配置示例
│   └── requirements.txt    # Python依赖包列表
├── backtest_results/       # 回测结果目录
├── optimized_backtest_results/  # 优化回测结果
├── top_turnover_backtest_results/  # 换手率回测结果
├── archive_old_scripts/    # 历史脚本归档（31个旧文件）
└── README.md               # 项目说明文档
```

## 主要功能模块

### 1. 量化策略 (strategies/)
- **龙腾战法 (Dragon Momentum Strategy)**: 热门板块龙头捕捉，三重评分筛选，动能止盈系统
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

### 1. 🚀 龙腾战法 (Dragon Momentum Strategy)

**策略理念**: 捕捉市场热门板块中的强势龙头股，结合技术面、基本面、市场情绪三重筛选，在高动能阶段快速进出，实现高胜率与高收益的平衡。

**策略文件**: `backtesting/longtouzhanfa.py` (本地版) / `backtesting/longtouzhanfa_joinquant.py` (聚宽版)

#### 📊 评分体系 (总分105分)

**技术面评分 (75分)**
- 均线多头排列 (5/10/20日均线) - 20分
- 短期动量 (5日涨幅>8%) - 20分
- 价格位置 (20日高位区) - 20分
- 成交量放大 (>均量1.5倍) - 15分
- MACD金叉确认 - 15分
- 价格趋势强度 (10日内70%上涨日) - 15分
- 波动率控制 (<8%标准差) - 10分
- 资金流入 (连续4天流入) - 40分
- 资金流入加速 - 15分
- 大额资金流入 (>5%占比) - 30分

**基本面评分 (20分)**
- 市盈率 PE < 30 - 5分
- 市净率 PB < 3 - 5分
- 总市值 > 50亿 - 5分
- 换手率 < 10% (筹码稳定) - 5分

**市场情绪评分 (10分)**
- 短期涨跌幅 > 5% - 3分
- 成交额比 > 1.5倍 (资金关注) - 3分
- 60日相对强度 - 2分
- 当日涨速 > 0 (持续上涨) - 2分

#### 🎯 选股规则

**龙头股筛选** (门槛: 78分)
- 动态识别热门板块 (前2个最强板块)
- 每个板块选取前5只龙头
- 从500只高换手股票中筛选
- 要求满足技术面+基本面+情绪三重标准

**跟随者筛选** (门槛: 48分，可选)
- 在龙头板块中寻找中段优质股
- 剔除前10%龙头，从中段选取
- 纯技术指标评分，无市值限制
- 占比20% (3只持仓中约1只)

#### 💰 仓位管理

- **最大持仓**: 3只股票 (集中优质)
- **单只仓位**: 25%-30%
- **总仓位**: 90% (保留10%现金缓冲)
- **更新频率**: 5天更新一次股票池

#### 🛡️ 风险控制

**基础止损**
- 亏损超过 **6.5%** 立即止损

**动能止盈策略**
- 单日跌幅 > **3%** → 动能减弱，卖出
- 收益达到 **10%** 后回撤 **10%** → 保护利润，卖出
- 收益 > **6%** 且单日跌幅 > **3%** → 早期获利，卖出
- 涨停后回落 **12%** → 高位止盈，卖出

**跟踪止盈**
- 收益超过 **10%** 后，记录最高价
- 从最高点回落 **10%** → 跟踪止盈

#### 📈 回测表现

**回测周期**: 2024-01-13 至 2026-01-13 (约2年)
**初始资金**: 100,000元

| 指标 | 表现 |
|------|------|
| **累计收益率** | +45.94% |
| **年化收益率** | +28.31% |
| **最大回撤** | 25.90% |
| **夏普比率** | 0.538 |
| **胜率** | 42.5% |
| **交易次数** | 93次 (买53/卖40) |

#### 🔧 核心参数配置

```python
# 均线参数
ma_short = 5
ma_mid = 10
ma_long = 20

# 仓位管理
max_stock_num = 3          # 最多持仓3只
max_position_ratio = 0.30  # 单只最大30%
min_position_ratio = 0.25  # 单只最小25%

# 风险控制
stop_loss_ratio = 0.065    # 止损6.5%
momentum_weak_threshold = -0.03  # 动能减弱-3%
drawdown_threshold = 0.10  # 回撤触发10%
min_profit_target = 0.10   # 最低目标收益10%

# 选股门槛
leader_threshold = 78      # 龙头股78分
follower_threshold = 48    # 跟随者48分

# 板块配置
max_sectors = 2            # 最多2个板块
sector_top_n = 5           # 每板块5只龙头
update_interval = 5        # 5天更新一次

# 评分权重
fundamental_weight = 0.20  # 基本面20%
sentiment_weight = 0.10    # 情绪10%
```

#### 📁 相关文件

**本地版本**:
- 策略文件: `backtesting/longtouzhanfa.py`
- 回测日志: `backtesting/longtouzhanfa_*.log`

**聚宽平台版本**:
- 策略文件: `backtesting/longtouzhanfa_joinquant.py`
- 适配说明: `backtesting/longtouzhanfa_joinquant_README.md`

**数据文件**:
- 历史行情: `data/all_a_stock_data_2years/`
- 市场数据: `data/market_data/` (PE、PB、市值)
- 历史情绪: `data/historical_sentiment/` (预计算情绪数据)

#### 🎓 策略特点

✅ **优势**:
1. 三重评分体系，筛选质量高
2. 动能止盈策略，及时锁定利润
3. 快速止损机制，控制回撤
4. 集中持仓，放大收益
5. 动态板块识别，紧跟市场热点

⚠️ **风险提示**:
1. 集中持仓（3只），波动较大
2. 依赖市场热点，震荡市表现一般
3. 高换手率，手续费成本较高
4. 需要及时更新股票池（5天/次）
5. 历史回测不代表未来收益

#### 🚀 使用方法

**本地回测**:
```bash
python backtesting/longtouzhanfa.py 2025-01-01 2026-01-11
```

**聚宽平台**:
1. 登录 [聚宽量化平台](https://www.joinquant.com/)
2. 新建策略，复制 `longtouzhanfa_joinquant.py` 全部内容
3. 设置回测参数：初始资金10万，时间段自选
4. 运行回测，查看结果

---

### 2. 多因子选股策略
结合大模型生成的股票基本面情绪评分（正面/中性/负面）与现有技术面分析工具输出，通过加权综合评分进行选股决策。

### 3. 个股分析模板
提供全面的个股分析框架，包括：
- 核心亮点识别
- 风险因素分析
- 技术面分析（均线、MACD、RSI、KDJ、布林带）
- 基本面分析（估值、财务健康、成长潜力）
- 操作策略建议

### 4. 策略回测系统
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
