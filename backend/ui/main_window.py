"""
主窗口 - 游戏音频管理器
现代化深色主题设计
"""
import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QSlider, QFrame, QScrollArea, QFileDialog,
    QComboBox, QSpinBox, QCheckBox, QGroupBox, QSplitter, QMessageBox,
    QProgressBar, QToolBar, QStatusBar, QMenu, QMenuBar, QDialog,
    QLineEdit, QTextEdit, QDialogButtonBox, QListWidget, QListWidgetItem,
    QTabWidget, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import (
    QAction, QIcon, QPainter, QColor, QLinearGradient, QPen, QBrush,
    QFont, QPainterPath
)
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.audio_engine import AudioEngine, AudioCategory, PlaybackState
from ui.widgets import (
    ChannelStrip, MasterStrip, WaveformWidget, LevelMeter,
    PresetPanel, TransportControls
)


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 初始化音频引擎
        self.engine = AudioEngine()
        
        # 设置回调
        self.engine.on_level_update = self._on_level_update
        self.engine.on_state_change = self._on_state_change
        
        # UI组件引用
        self.channel_strips: dict = {}
        self.level_meters: dict = {}
        
        # 初始化UI
        self._init_ui()
        self._init_menu()
        self._init_toolbar()
        self._init_statusbar()
        
        # 启动定时器更新UI
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_ui)
        self.update_timer.start(50)  # 20fps
        
        # 加载示例音频
        self._load_demo_sources()
    
    def _init_ui(self):
        """初始化UI"""
        self.setWindowTitle("🎮 Game Audio Manager - Sonar Style Mixer")
        self.setMinimumSize(1400, 900)
        self.resize(1600, 1000)
        
        # 设置深色主题
        self.setStyleSheet(self._get_stylesheet())
        
        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        
        # 主布局
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 顶部区域 - 传输控制和预设
        top_frame = QFrame()
        top_frame.setObjectName("topFrame")
        top_layout = QHBoxLayout(top_frame)
        
        # 传输控制
        self.transport = TransportControls()
        self.transport.play_all.connect(self._play_all)
        self.transport.stop_all.connect(self._stop_all)
        self.transport.pause_all.connect(self._pause_all)
        top_layout.addWidget(self.transport)
        
        top_layout.addStretch()
        
        # 预设选择
        preset_group = QFrame()
        preset_layout = QHBoxLayout(preset_group)
        preset_layout.setContentsMargins(0, 0, 0, 0)
        
        preset_label = QLabel("预设:")
        preset_label.setStyleSheet("color: #888; font-weight: bold;")
        preset_layout.addWidget(preset_label)
        
        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(150)
        self._update_preset_list()
        self.preset_combo.currentTextChanged.connect(self._on_preset_changed)
        preset_layout.addWidget(self.preset_combo)
        
        save_preset_btn = QPushButton("💾 保存")
        save_preset_btn.clicked.connect(self._save_preset)
        preset_layout.addWidget(save_preset_btn)
        
        top_layout.addWidget(preset_group)
        
        main_layout.addWidget(top_frame)
        
        # 主内容区域 - 分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 左侧 - 混音器通道
        mixer_frame = QFrame()
        mixer_frame.setObjectName("mixerFrame")
        mixer_layout = QVBoxLayout(mixer_frame)
        
        mixer_header = QLabel("🎚️ 混音器")
        mixer_header.setStyleSheet("font-size: 16px; font-weight: bold; color: #fff; padding: 5px;")
        mixer_layout.addWidget(mixer_header)
        
        # 通道滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.channels_widget = QWidget()
        self.channels_layout = QHBoxLayout(self.channels_widget)
        self.channels_layout.setSpacing(5)
        self.channels_layout.setContentsMargins(5, 5, 5, 5)
        
        # 主音量通道
        self.master_strip = MasterStrip(self.engine)
        self.channels_layout.addWidget(self.master_strip)
        
        # 分隔线
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet("background-color: #444;")
        self.channels_layout.addWidget(sep)
        
        # 分类通道
        for cat in AudioCategory:
            if cat != AudioCategory.MASTER:
                strip = ChannelStrip(cat.value, self.engine, is_category=True)
                self.channels_layout.addWidget(strip)
                self.channel_strips[f"cat_{cat.value}"] = strip
        
        # 分隔线
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.VLine)
        sep2.setStyleSheet("background-color: #444;")
        self.channels_layout.addWidget(sep2)
        
        self.channels_layout.addStretch()
        
        scroll.setWidget(self.channels_widget)
        mixer_layout.addWidget(scroll)
        
        splitter.addWidget(mixer_frame)
        
        # 右侧 - 音频源列表和波形
        right_panel = QFrame()
        right_panel.setObjectName("rightPanel")
        right_layout = QVBoxLayout(right_panel)
        
        # 音频源标签页
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #444; background: #2a2a2a; }
            QTabBar::tab { background: #333; color: #888; padding: 8px 16px; margin-right: 2px; }
            QTabBar::tab:selected { background: #444; color: #fff; }
            QTabBar::tab:hover { background: #3a3a3a; }
        """)
        
        # 音频源列表
        sources_tab = QWidget()
        sources_layout = QVBoxLayout(sources_tab)
        
        # 添加按钮
        add_btn_layout = QHBoxLayout()
        add_audio_btn = QPushButton("➕ 添加音频文件")
        add_audio_btn.clicked.connect(self._add_audio_file)
        add_btn_layout.addWidget(add_audio_btn)
        add_btn_layout.addStretch()
        sources_layout.addLayout(add_btn_layout)
        
        # 音频源列表
        self.sources_list = QListWidget()
        self.sources_list.setStyleSheet("""
            QListWidget { background: #1e1e1e; border: none; }
            QListWidget::item { padding: 10px; border-bottom: 1px solid #333; }
            QListWidget::item:selected { background: #3a3a3a; }
            QListWidget::item:hover { background: #2a2a2a; }
        """)
        self.sources_list.itemClicked.connect(self._on_source_selected)
        sources_layout.addWidget(self.sources_list)
        
        tabs.addTab(sources_tab, "🎵 音频源")
        
        # 波形显示
        waveform_tab = QWidget()
        waveform_layout = QVBoxLayout(waveform_tab)
        
        self.waveform_widget = WaveformWidget()
        waveform_layout.addWidget(self.waveform_widget)
        
        # 波形下方的控制
        wave_controls = QHBoxLayout()
        self.position_label = QLabel("00:00 / 00:00")
        self.position_label.setStyleSheet("color: #888;")
        wave_controls.addWidget(self.position_label)
        wave_controls.addStretch()
        waveform_layout.addLayout(wave_controls)
        
        tabs.addTab(waveform_tab, "📊 波形")
        
        # 电平表
        levels_tab = QWidget()
        levels_layout = QVBoxLayout(levels_tab)
        
        self.levels_widget = QWidget()
        self.levels_grid = QGridLayout(self.levels_widget)
        levels_layout.addWidget(self.levels_widget)
        levels_layout.addStretch()
        
        tabs.addTab(levels_tab, "📈 电平")
        
        right_layout.addWidget(tabs)
        
        splitter.addWidget(right_panel)
        
        # 设置分割比例
        splitter.setSizes([900, 500])
        
        main_layout.addWidget(splitter)
    
    def _init_menu(self):
        """初始化菜单"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        open_action = QAction("打开音频文件...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._add_audio_file)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        import_preset = QAction("导入预设...", self)
        import_preset.triggered.connect(self._import_preset)
        file_menu.addAction(import_preset)
        
        export_preset = QAction("导出预设...", self)
        export_preset.triggered.connect(self._export_preset)
        file_menu.addAction(export_preset)
        
        file_menu.addSeparator()
        
        save_action = QAction("保存配置", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_config)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑")
        
        reset_action = QAction("重置所有音量", self)
        reset_action.triggered.connect(self._reset_volumes)
        edit_menu.addAction(reset_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _init_toolbar(self):
        """初始化工具栏"""
        toolbar = QToolBar()
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setStyleSheet("""
            QToolBar { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(45,45,65,0.95), stop:1 rgba(30,30,50,0.98));
                border: none; 
                padding: 8px 15px;
                spacing: 10px;
                border-bottom: 1px solid rgba(255,255,255,0.1);
            }
            QToolButton { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(80,80,120,0.8), stop:1 rgba(60,60,100,0.9));
                color: #fff;
                border: 1px solid rgba(255,255,255,0.15);
                padding: 10px 20px;
                margin: 3px;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
            }
            QToolButton:hover { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(100,100,150,0.9), stop:1 rgba(80,80,130,0.95));
                border: 1px solid rgba(255,255,255,0.3);
            }
            QToolButton:pressed { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,60,100,0.9), stop:1 rgba(50,50,90,0.95));
            }
        """)
        
        # 添加按钮 - 蓝色
        add_action = toolbar.addAction("+ 添加")
        add_action.triggered.connect(self._add_audio_file)
        # 设置添加按钮为蓝色
        for widget in toolbar.children():
            if hasattr(widget, 'defaultAction') and widget.defaultAction() == add_action:
                widget.setStyleSheet("""
                    QToolButton {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(59,130,246,0.5), stop:1 rgba(37,99,235,0.6));
                        color: #60a5fa;
                        border: 1px solid rgba(59,130,246,0.5);
                        font-size: 14px;
                    }
                    QToolButton:hover {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(59,130,246,0.6), stop:1 rgba(37,99,235,0.7));
                        border: 1px solid rgba(59,130,246,0.7);
                    }
                """)
        
        toolbar.addSeparator()
        
        # 播放按钮 - 绿色
        play_action = toolbar.addAction("▶ 全部播放")
        play_action.triggered.connect(self._play_all)
        for widget in toolbar.children():
            if hasattr(widget, 'defaultAction') and widget.defaultAction() == play_action:
                widget.setStyleSheet("""
                    QToolButton {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(34,197,94,0.5), stop:1 rgba(22,163,74,0.6));
                        color: #4ade80;
                        border: 1px solid rgba(34,197,94,0.5);
                    }
                    QToolButton:hover {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(34,197,94,0.6), stop:1 rgba(22,163,74,0.7));
                        border: 1px solid rgba(34,197,94,0.7);
                    }
                """)
        
        # 停止按钮 - 红色
        stop_action = toolbar.addAction("⏹ 全部停止")
        stop_action.triggered.connect(self._stop_all)
        for widget in toolbar.children():
            if hasattr(widget, 'defaultAction') and widget.defaultAction() == stop_action:
                widget.setStyleSheet("""
                    QToolButton {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(239,68,68,0.5), stop:1 rgba(220,38,38,0.6));
                        color: #f87171;
                        border: 1px solid rgba(239,68,68,0.5);
                    }
                    QToolButton:hover {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(239,68,68,0.6), stop:1 rgba(220,38,38,0.7));
                        border: 1px solid rgba(239,68,68,0.7);
                    }
                """)
        
        toolbar.addSeparator()
        
        # 保存按钮 - 紫色
        save_action = toolbar.addAction("💾 保存")
        save_action.triggered.connect(self._save_config)
        for widget in toolbar.children():
            if hasattr(widget, 'defaultAction') and widget.defaultAction() == save_action:
                widget.setStyleSheet("""
                    QToolButton {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(139,92,246,0.5), stop:1 rgba(124,58,237,0.6));
                        color: #a78bfa;
                        border: 1px solid rgba(139,92,246,0.5);
                    }
                    QToolButton:hover {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(139,92,246,0.6), stop:1 rgba(124,58,237,0.7));
                        border: 1px solid rgba(139,92,246,0.7);
                    }
                """)
        
        self.addToolBar(toolbar)
    
    def _init_statusbar(self):
        """初始化状态栏"""
        self.statusbar = QStatusBar()
        self.statusbar.setStyleSheet("background: #1e1e1e; color: #888;")
        self.setStatusBar(self.statusbar)
        
        self.status_label = QLabel("就绪")
        self.statusbar.addWidget(self.status_label)
        
        self.sources_count_label = QLabel("音频源: 0")
        self.statusbar.addPermanentWidget(self.sources_count_label)
    
    def _get_stylesheet(self) -> str:
        """获取样式表 - 现代化玻璃拟态设计"""
        return """
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0f0f1a, stop:0.5 #1a1a2e, stop:1 #16213e);
            }
            QFrame#topFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.1), stop:1 rgba(255,255,255,0.05));
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 16px;
                padding: 15px;
            }
            QFrame#mixerFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(30,30,50,0.9), stop:1 rgba(20,20,40,0.95));
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 16px;
            }
            QFrame#rightPanel {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(30,30,50,0.9), stop:1 rgba(20,20,40,0.95));
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 16px;
            }
            QLabel {
                color: #e0e0e0;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4a4a6a, stop:1 #3a3a5a);
                color: #ffffff;
                border: 1px solid rgba(255,255,255,0.15);
                padding: 10px 20px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5a5a7a, stop:1 #4a4a6a);
                border: 1px solid rgba(255,255,255,0.25);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3a3a5a, stop:1 #2a2a4a);
            }
            QComboBox {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3a3a5a, stop:1 #2a2a4a);
                color: #ffffff;
                border: 1px solid rgba(255,255,255,0.15);
                padding: 8px 15px;
                border-radius: 8px;
                font-size: 13px;
            }
            QComboBox:hover {
                border: 1px solid rgba(100,150,255,0.5);
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background: #2a2a4a;
                color: #ffffff;
                selection-background-color: #4a90d9;
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 8px;
            }
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:horizontal {
                background: rgba(255,255,255,0.05);
                height: 8px;
                border-radius: 4px;
                margin: 2px;
            }
            QScrollBar::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6366f1, stop:1 #8b5cf6);
                border-radius: 4px;
                min-width: 30px;
            }
            QScrollBar::handle:horizontal:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #818cf8, stop:1 #a78bfa);
            }
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
                background: transparent;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
            QMenuBar {
                background: transparent;
                color: #b0b0b0;
                padding: 5px;
            }
            QMenuBar::item {
                padding: 8px 15px;
                border-radius: 6px;
            }
            QMenuBar::item:selected {
                background: rgba(255,255,255,0.1);
                color: #ffffff;
            }
            QMenu {
                background: #2a2a4a;
                color: #e0e0e0;
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 10px;
                padding: 8px;
            }
            QMenu::item {
                padding: 10px 30px;
                border-radius: 6px;
            }
            QMenu::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6366f1, stop:1 #8b5cf6);
            }
            QMenu::separator {
                height: 1px;
                background: rgba(255,255,255,0.1);
                margin: 5px 10px;
            }
            QTabWidget::pane {
                border: 1px solid rgba(255,255,255,0.1);
                background: rgba(30,30,50,0.5);
                border-radius: 12px;
            }
            QTabBar::tab {
                background: rgba(255,255,255,0.05);
                color: #888;
                padding: 10px 20px;
                margin-right: 4px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                font-weight: 500;
            }
            QTabBar::tab:selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(99,102,241,0.3), stop:1 rgba(99,102,241,0.1));
                color: #fff;
                border-bottom: 2px solid #6366f1;
            }
            QTabBar::tab:hover:!selected {
                background: rgba(255,255,255,0.1);
                color: #ccc;
            }
            QListWidget {
                background: rgba(20,20,40,0.5);
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 10px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 12px;
                border-radius: 8px;
                margin: 2px;
                color: #e0e0e0;
            }
            QListWidget::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(99,102,241,0.4), stop:1 rgba(139,92,246,0.4));
                border: 1px solid rgba(99,102,241,0.5);
            }
            QListWidget::item:hover:!selected {
                background: rgba(255,255,255,0.05);
            }
        """
    
    def _load_demo_sources(self):
        """加载演示音频源"""
        import os
        demo_dir = os.path.join(os.path.dirname(__file__), '..', 'demo')
        
        # 真实音频文件列表
        demo_sources = [
            ("背景音乐 - 主题曲", "bgm", "bgm_theme.wav"),
            ("战斗BGM", "bgm", "bgm_battle.wav"),
            ("枪声 - AK47", "sfx", "sfx_gunshot.wav"),
            ("爆炸音效", "sfx", "sfx_explosion.wav"),
            ("脚步声 - 草地", "sfx", "sfx_footstep.wav"),
            ("NPC对话 - 任务", "voice", "voice_npc.wav"),
            ("玩家语音", "voice", "voice_player.wav"),
            ("森林环境音", "ambient", "ambient_forest.wav"),
            ("城市背景音", "ambient", "ambient_city.wav"),
            ("UI点击音", "ui", "ui_click.wav"),
            ("UI提示音", "ui", "ui_notify.wav"),
        ]
        
        for name, category, filename in demo_sources:
            file_path = os.path.join(demo_dir, filename)
            
            if not os.path.exists(file_path):
                print(f"警告: 文件不存在 {file_path}")
                continue
            
            source_id = f"demo_{len(self.engine.sources)}"
            from core.audio_engine import AudioSource
            import numpy as np
            
            source = AudioSource(
                id=source_id,
                name=name,
                file_path=file_path,
                category=category,
                volume=0.7 + np.random.random() * 0.3,
                waveform_data=(np.random.random(200) * 0.6 + 0.2).tolist(),
                duration=30 + np.random.random() * 120
            )
            self.engine.sources[source_id] = source
            self.engine.level_data[source_id] = 0.0
            
            # 添加通道条
            self._add_source_strip(source)
        
        self._update_sources_list()
        self._update_status()
    
    def _add_source_strip(self, source):
        """添加音频源通道条"""
        strip = ChannelStrip(source.id, self.engine, is_category=False, source=source)
        
        # 在stretch之前插入
        count = self.channels_layout.count()
        self.channels_layout.insertWidget(count - 1, strip)
        
        self.channel_strips[source.id] = strip
    
    def _update_sources_list(self):
        """更新音频源列表"""
        self.sources_list.clear()
        
        for source_id, source in self.engine.sources.items():
            item = QListWidgetItem()
            
            # 获取分类颜色
            cat_color = self.engine.CATEGORY_COLORS.get(source.category, "#808080")
            
            item.setText(f"  {source.name}\n  📁 {source.category.upper()}  |  ⏱️ {int(source.duration)}s")
            item.setData(Qt.ItemDataRole.UserRole, source_id)
            
            self.sources_list.addItem(item)
    
    def _update_status(self):
        """更新状态栏"""
        count = len(self.engine.sources)
        self.sources_count_label.setText(f"音频源: {count}")
    
    def _update_preset_list(self):
        """更新预设列表"""
        self.preset_combo.clear()
        self.preset_combo.addItem("-- 选择预设 --")
        for name in self.engine.presets:
            self.preset_combo.addItem(name)
    
    def _on_preset_changed(self, preset_name: str):
        """预设改变"""
        if preset_name and preset_name != "-- 选择预设 --":
            self.engine.apply_preset(preset_name)
            self._refresh_all_strips()
            self.status_label.setText(f"已应用预设: {preset_name}")
    
    def _refresh_all_strips(self):
        """刷新所有通道条"""
        self.master_strip.refresh()
        for strip in self.channel_strips.values():
            strip.refresh()
    
    def _on_source_selected(self, item):
        """音频源选中"""
        source_id = item.data(Qt.ItemDataRole.UserRole)
        if source_id and source_id in self.engine.sources:
            source = self.engine.sources[source_id]
            self.waveform_widget.set_waveform(source.waveform_data, source.name)
    
    def _on_level_update(self, levels: dict):
        """电平更新回调"""
        # 更新通道条的电平显示
        for source_id, level in levels.items():
            if source_id in self.channel_strips:
                self.channel_strips[source_id].set_level(level)
    
    def _on_state_change(self, source_id: str, state: str):
        """状态改变回调"""
        if source_id in self.channel_strips:
            self.channel_strips[source_id].set_state(state)
    
    def _update_ui(self):
        """定时更新UI"""
        # 更新电平表
        levels = self.engine.get_all_levels()
        for source_id, level in levels.items():
            if source_id in self.channel_strips:
                self.channel_strips[source_id].set_level(level)
    
    def _add_audio_file(self):
        """添加音频文件"""
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择音频文件", "",
            "音频文件 (*.mp3 *.wav *.ogg *.flac);;所有文件 (*.*)"
        )
        
        for file_path in files:
            source = self.engine.add_source(file_path)
            if source:
                self._add_source_strip(source)
        
        self._update_sources_list()
        self._update_status()
    
    def _play_all(self):
        """播放所有"""
        for source_id in self.engine.sources:
            self.engine.play(source_id)
        self.status_label.setText("全部播放")
    
    def _stop_all(self):
        """停止所有"""
        for source_id in self.engine.sources:
            self.engine.stop(source_id)
        self.status_label.setText("全部停止")
    
    def _pause_all(self):
        """暂停所有"""
        for source_id in self.engine.sources:
            self.engine.pause(source_id)
        self.status_label.setText("全部暂停")
    
    def _save_preset(self):
        """保存预设"""
        dialog = SavePresetDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            name, desc = dialog.get_values()
            if name:
                self.engine.save_preset(name, desc)
                self._update_preset_list()
                self.status_label.setText(f"预设已保存: {name}")
    
    def _import_preset(self):
        """导入预设"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入预设", "", "JSON文件 (*.json)"
        )
        if file_path:
            name = self.engine.import_preset(file_path)
            if name:
                self._update_preset_list()
                self.status_label.setText(f"预设已导入: {name}")
    
    def _export_preset(self):
        """导出预设"""
        current = self.preset_combo.currentText()
        if current and current != "-- 选择预设 --":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出预设", f"{current}.json", "JSON文件 (*.json)"
            )
            if file_path:
                if self.engine.export_preset(current, file_path):
                    self.status_label.setText(f"预设已导出: {file_path}")
    
    def _save_config(self):
        """保存配置"""
        self.engine.save_config()
        self.status_label.setText("配置已保存")
    
    def _reset_volumes(self):
        """重置所有音量"""
        self.engine.set_master_volume(1.0)
        for cat in self.engine.categories:
            self.engine.set_category_volume(cat, 1.0)
            self.engine.set_category_mute(cat, False)
        for source_id in self.engine.sources:
            self.engine.set_source_volume(source_id, 1.0)
            self.engine.set_source_mute(source_id, False)
        self._refresh_all_strips()
        self.status_label.setText("已重置所有音量")
    
    def _show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self, "关于 Game Audio Manager",
            """<h2>🎮 Game Audio Manager</h2>
            <p>版本 1.0.0</p>
            <p>参考 Sonar/Wwise/FMOD 混音器概念设计的游戏音频管理工具。</p>
            <p><b>功能特性:</b></p>
            <ul>
                <li>多声道分组管理</li>
                <li>音量淡入淡出</li>
                <li>优先级系统</li>
                <li>音频可视化（波形/电平表）</li>
                <li>预设配置导入导出</li>
            </ul>
            <p>© 2024 AudioLab</p>
            """
        )
    
    def closeEvent(self, event):
        """关闭事件"""
        self.update_timer.stop()
        self.engine.shutdown()
        event.accept()


class SavePresetDialog(QDialog):
    """保存预设对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("保存预设")
        self.setMinimumWidth(400)
        self.setStyleSheet("""
            QDialog { background-color: #2a2a2a; }
            QLabel { color: #cccccc; }
            QLineEdit, QTextEdit {
                background-color: #333333;
                color: #ffffff;
                border: 1px solid #444444;
                padding: 8px;
                border-radius: 4px;
            }
        """)
        
        layout = QVBoxLayout(self)
        
        # 名称
        layout.addWidget(QLabel("预设名称:"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("输入预设名称...")
        layout.addWidget(self.name_edit)
        
        # 描述
        layout.addWidget(QLabel("描述:"))
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("输入预设描述...")
        self.desc_edit.setMaximumHeight(100)
        layout.addWidget(self.desc_edit)
        
        # 按钮
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def get_values(self):
        return self.name_edit.text(), self.desc_edit.toPlainText()
