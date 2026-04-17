# 🎮 Game Audio Manager - Sonar Style Mixer

基于 Python 的 GUI 桌面应用，模拟类似 Sonar（游戏音频中间件如 Wwise/FMOD 的混音器概念）的功能，能够对游戏内不同来源的声音进行分类管理和音量控制。

## How to Run

### 本地运行（推荐）

```bash
# 1. 安装依赖
cd backend
pip install -r requirements.txt

# 2. 生成测试音频文件
python generate_demo_audio.py

# 3. 运行程序
python main.py
```

### 使用启动脚本

```bash
./start.sh
```

### Docker 运行说明

⚠️ **注意**：本项目是 GUI 桌面应用，Docker 容器默认无法显示图形界面。

如需在 Docker 中运行，需要配置 X11 转发：

**Linux 系统**：
```bash
xhost +local:docker
docker compose up --build
```

**macOS 系统**：
需要安装 XQuartz 并配置 X11 转发。

**建议**：对于 GUI 应用，推荐使用本地运行方式。

## Services

| 服务 | 说明 |
|------|------|
| backend | Python GUI 音频管理器 (PyQt6) |

## 测试账号

无需账号，直接运行即可。

## 题目内容

基于Python的GUI桌面应用，模拟类似Sonar（游戏音频中间件如Wwise/FMOD的混音器概念）的功能，能够对游戏内不同来源（BGM、SFX、UI音效、环境音、语音等）的声音进行分类管理和音量控制，支持音频文件的加载、分组、混音播放及音量调节。

---

## 功能特性

### 🎚️ 多声道分组管理
- **主音量控制** - 全局音量调节和静音
- **分类音量** - BGM、SFX、Voice、Ambient、UI 等 6 种分类
- **独立音频源** - 每个音频文件独立控制
- **Solo/Mute** - 独奏和静音功能

### 🎵 音频播放控制
- 播放/暂停/停止
- 循环播放
- 优先级系统 (1-10 级)

### 📊 音量淡入淡出
- 可配置淡入时间
- 可配置淡出时间
- 平滑音量过渡

### 📈 音频可视化
- **波形显示** - 音频波形图（注：当前版本使用模拟波形数据，真实波形分析需要 librosa 库）
- **电平表** - 实时音量电平
- **峰值指示** - 峰值保持显示

### 💾 预设配置
- 5 种内置预设（Default、Competitive、Cinematic、Night、Streaming）
- 自定义预设保存
- 预设导入/导出 (JSON)

### 🎨 现代化 UI 设计
- 深色主题
- 专业混音器布局
- 响应式设计
- 流畅动画效果

---

## 项目结构

```
2960/
├── backend/
│   ├── main.py              # 主程序入口
│   ├── core/
│   │   ├── __init__.py
│   │   └── audio_engine.py  # 音频引擎核心 (~600行)
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── main_window.py   # 主窗口 (~700行)
│   │   └── widgets.py       # 自定义组件 (~700行)
│   ├── assets/              # 资源文件
│   ├── presets/             # 预设文件
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 技术栈

- **Python 3.11**
- **PyQt6** - GUI 框架
- **Pygame** - 音频播放
- **NumPy** - 数值计算/波形处理
- **Docker** - 容器化部署

## 音频分类

| 分类 | 颜色 | 说明 |
|------|------|------|
| MASTER | 🔴 红色 | 主音量控制 |
| BGM | 🟢 青色 | 背景音乐 |
| SFX | 🔵 蓝色 | 音效 |
| VOICE | 🟢 绿色 | 语音/对话 |
| AMBIENT | 🟡 黄色 | 环境音 |
| UI | 🟣 紫色 | UI 音效 |

## 预设说明

| 预设 | 说明 |
|------|------|
| Default | 默认平衡配置，所有分类 100% |
| Competitive | 竞技模式，关闭 BGM，强化音效 |
| Cinematic | 影院模式，增强 BGM 和环境音 |
| Night | 夜间模式，整体降低音量 |
| Streaming | 直播模式，平衡各音源 |

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| Ctrl+O | 打开音频文件 |
| Ctrl+S | 保存配置 |
| Ctrl+Q | 退出程序 |

## API 使用示例

```python
from core.audio_engine import AudioEngine, AudioCategory

# 创建引擎
engine = AudioEngine()

# 添加音频源
source = engine.add_source("bgm.mp3", "背景音乐", "bgm")

# 设置音量
engine.set_master_volume(0.8)
engine.set_category_volume("bgm", 0.7)
engine.set_source_volume(source.id, 0.9)

# 播放控制
engine.play(source.id)
engine.pause(source.id)
engine.stop(source.id)

# 应用预设
engine.apply_preset("competitive")

# 保存/导出预设
engine.save_preset("my_preset", "我的自定义预设")
engine.export_preset("my_preset", "my_preset.json")
```

## 截图

运行程序后可看到：
- 左侧：混音器通道条（主音量 + 分类 + 音频源）
- 右侧：音频源列表、波形显示、电平表
- 顶部：传输控制、预设选择
- 底部：状态栏

## 代码统计

| 文件 | 行数 |
|------|------|
| audio_engine.py | ~650 行 |
| main_window.py | ~700 行 |
| widgets.py | ~700 行 |
| main.py | ~50 行 |
| **总计** | **~2100 行** |
