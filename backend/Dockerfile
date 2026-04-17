FROM python:3.11-slim

# 安装系统依赖（包括 X11 和音频支持）
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libxcb-xinerama0 \
    libxkbcommon0 \
    libdbus-1-3 \
    libxcb-cursor0 \
    libegl1 \
    libxcb-icccm4 \
    libxcb-image0 \
    libxcb-keysyms1 \
    libxcb-randr0 \
    libxcb-render-util0 \
    libxcb-shape0 \
    libsdl2-2.0-0 \
    libsdl2-mixer-2.0-0 \
    x11-apps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 生成测试音频
RUN python generate_demo_audio.py

ENV PYTHONUNBUFFERED=1

# 注意：GUI应用需要X11转发才能显示
# Linux: xhost +local:docker && docker run -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix ...
# 默认使用 offscreen 模式用于测试
ENV QT_QPA_PLATFORM=${QT_QPA_PLATFORM:-offscreen}

CMD ["python", "main.py"]
