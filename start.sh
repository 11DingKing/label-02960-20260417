#!/bin/bash
# 游戏音频管理器启动脚本

cd "$(dirname "$0")/backend"

# 检查依赖
if ! python3 -c "import PyQt6" 2>/dev/null; then
    echo "📦 安装依赖..."
    pip3 install -r requirements.txt
fi

# 检查测试音频
if [ ! -d "demo" ] || [ -z "$(ls -A demo/*.wav 2>/dev/null)" ]; then
    echo "🎵 生成测试音频..."
    python3 generate_demo_audio.py
fi

# 启动程序
echo "🚀 启动游戏音频管理器..."
python3 main.py
