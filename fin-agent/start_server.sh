#!/bin/bash
# Fin-Agent Web API 启动脚本

echo "启动 Fin-Agent Web API 服务..."

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 检查虚拟环境是否存在
if [ -d "$SCRIPT_DIR/.venv" ]; then
    echo "激活虚拟环境..."
    source "$SCRIPT_DIR/.venv/bin/activate"
else
    echo "警告: 未找到虚拟环境，尝试直接运行..."
fi

# 进入项目目录并启动服务
cd "$SCRIPT_DIR"
echo "在目录: $(pwd) 启动服务..."

# 启动 Web API 服务
python3 web_api.py