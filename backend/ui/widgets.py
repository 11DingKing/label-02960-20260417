"""
自定义UI组件
通道条、电平表、波形显示等
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QFrame, QSizePolicy, QGridLayout, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QLinearGradient, QPen, QBrush, QFont,
    QPainterPath
)
import math


class LevelMeter(QWidget):
    """电平表组件"""
    
    def __init__(self, orientation=Qt.Orientation.Vertical, parent=None):
        super().__init__(parent)
        self.orientation = orientation
        self.level = 0.0
        self.peak = 0.0
        self.peak_hold_time = 0
        
        if orientation == Qt.Orientation.Vertical:
            self.setMinimumSize(14, 100)
            self.setMaximumWidth(18)
        else:
            self.setMinimumSize(100, 14)
            self.setMaximumHeight(18)
        
        # 颜色渐变 - 更现代的配色
        self.colors = [
            (0.0, QColor("#22c55e")),   # 绿色
            (0.5, QColor("#84cc16")),   # 黄绿
            (0.7, QColor("#eab308")),   # 黄色
            (0.85, QColor("#f97316")),  # 橙色
            (0.95, QColor("#ef4444")),  # 红色
        ]
    
    def set_level(self, level: float):
        """设置电平值 (0.0 - 1.0)"""
        self.level = max(0.0, min(1.0, level))
        
        # 更新峰值
        if self.level > self.peak:
            self.peak = self.level
            self.peak_hold_time = 30  # 保持30帧
        elif self.peak_hold_time > 0:
            self.peak_hold_time -= 1
        else:
            self.peak = max(0, self.peak - 0.02)
        
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        
        # 背景
        painter.fillRect(rect, QColor("#1a1a1a"))
        
        # 边框
        painter.setPen(QPen(QColor("#333"), 1))
        painter.drawRect(rect.adjusted(0, 0, -1, -1))
        
        if self.orientation == Qt.Orientation.Vertical:
            self._draw_vertical(painter, rect)
        else:
            self._draw_horizontal(painter, rect)
    
    def _draw_vertical(self, painter, rect):
        """绘制垂直电平表"""
        w = rect.width() - 4
        h = rect.height() - 4
        x = 2
        y = 2
        
        # 电平高度
        level_h = int(h * self.level)
        
        if level_h > 0:
            # 创建渐变
            gradient = QLinearGradient(0, y + h, 0, y)
            for pos, color in self.colors:
                gradient.setColorAt(pos, color)
            
            painter.fillRect(x, y + h - level_h, w, level_h, gradient)
        
        # 峰值指示器
        if self.peak > 0.01:
            peak_y = y + h - int(h * self.peak)
            peak_color = QColor("#ef4444") if self.peak > 0.9 else QColor("#ffffff")
            painter.fillRect(x, peak_y, w, 2, peak_color)
    
    def _draw_horizontal(self, painter, rect):
        """绘制水平电平表"""
        w = rect.width() - 4
        h = rect.height() - 4
        x = 2
        y = 2
        
        level_w = int(w * self.level)
        
        if level_w > 0:
            gradient = QLinearGradient(x, 0, x + w, 0)
            for pos, color in self.colors:
                gradient.setColorAt(pos, color)
            
            painter.fillRect(x, y, level_w, h, gradient)


class ChannelStrip(QFrame):
    """通道条组件"""
    
    volume_changed = pyqtSignal(str, float)
    
    def __init__(self, channel_id: str, engine, is_category: bool = False, source=None, parent=None):
        super().__init__(parent)
        self.channel_id = channel_id
        self.engine = engine
        self.is_category = is_category
        self.source = source
        
        self.setObjectName("channelStrip")
        self.setMinimumWidth(80)
        self.setMaximumWidth(100)
        self.setMinimumHeight(350)
        
        self._init_ui()
        self._apply_style()
        self.refresh()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 10, 5, 10)
        layout.setSpacing(8)
        
        # 名称标签
        if self.is_category:
            name = self.channel_id.upper()
            color = self.engine.CATEGORY_COLORS.get(self.channel_id, "#808080")
        else:
            name = self.source.name[:10] if self.source else self.channel_id[:10]
            color = self.engine.CATEGORY_COLORS.get(self.source.category if self.source else "sfx", "#808080")
        
        self.name_label = QLabel(name)
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setStyleSheet(f"""
            font-size: 11px;
            font-weight: bold;
            color: {color};
            padding: 6px 4px;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(0,0,0,0.3), stop:1 rgba(0,0,0,0.5));
            border-radius: 6px;
            border: 1px solid rgba(255,255,255,0.1);
        """)
        self.name_label.setWordWrap(True)
        self.name_label.setMaximumHeight(40)
        layout.addWidget(self.name_label)
        
        # 电平表和推子区域
        meter_fader = QHBoxLayout()
        
        # 电平表
        self.level_meter = LevelMeter(Qt.Orientation.Vertical)
        meter_fader.addWidget(self.level_meter)
        
        # 推子
        self.fader = QSlider(Qt.Orientation.Vertical)
        self.fader.setMinimum(0)
        self.fader.setMaximum(100)
        self.fader.setValue(100)
        self.fader.setMinimumHeight(150)
        self.fader.valueChanged.connect(self._on_fader_changed)
        self.fader.setStyleSheet("""
            QSlider::groove:vertical {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(30,30,50,0.8), stop:0.5 rgba(40,40,60,0.9), stop:1 rgba(30,30,50,0.8));
                width: 10px;
                border-radius: 5px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QSlider::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #a78bfa, stop:0.5 #8b5cf6, stop:1 #7c3aed);
                height: 24px;
                margin: 0 -6px;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.2);
            }
            QSlider::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #c4b5fd, stop:0.5 #a78bfa, stop:1 #8b5cf6);
            }
            QSlider::sub-page:vertical {
                background: rgba(20,20,40,0.5);
                border-radius: 5px;
            }
            QSlider::add-page:vertical {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #6366f1, stop:0.5 #8b5cf6, stop:1 #6366f1);
                border-radius: 5px;
            }
        """)
        meter_fader.addWidget(self.fader)
        
        layout.addLayout(meter_fader)
        
        # 音量值显示
        self.volume_label = QLabel("100%")
        self.volume_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.volume_label.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(self.volume_label)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(2)
        
        # 静音按钮
        self.mute_btn = QPushButton("M")
        self.mute_btn.setCheckable(True)
        self.mute_btn.setMaximumSize(30, 24)
        self.mute_btn.clicked.connect(self._on_mute_clicked)
        self.mute_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,60,80,0.8), stop:1 rgba(40,40,60,0.9));
                color: #888;
                font-size: 11px;
                font-weight: bold;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QPushButton:checked {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f87171, stop:1 #dc2626);
                color: white;
                border: 1px solid rgba(255,255,255,0.2);
            }
            QPushButton:hover {
                background: rgba(80,80,100,0.9);
                border: 1px solid rgba(255,255,255,0.2);
            }
        """)
        btn_layout.addWidget(self.mute_btn)
        
        # 独奏按钮
        self.solo_btn = QPushButton("S")
        self.solo_btn.setCheckable(True)
        self.solo_btn.setMaximumSize(30, 24)
        self.solo_btn.clicked.connect(self._on_solo_clicked)
        self.solo_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,60,80,0.8), stop:1 rgba(40,40,60,0.9));
                color: #888;
                font-size: 11px;
                font-weight: bold;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QPushButton:checked {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #fbbf24, stop:1 #d97706);
                color: #1a1a2e;
                border: 1px solid rgba(255,255,255,0.2);
            }
            QPushButton:hover {
                background: rgba(80,80,100,0.9);
                border: 1px solid rgba(255,255,255,0.2);
            }
        """)
        btn_layout.addWidget(self.solo_btn)
        
        layout.addLayout(btn_layout)
        
        # 播放控制（仅音频源）
        if not self.is_category and self.source:
            play_layout = QHBoxLayout()
            play_layout.setSpacing(2)
            
            self.play_btn = QPushButton("▶")
            self.play_btn.setMaximumSize(30, 24)
            self.play_btn.clicked.connect(self._on_play_clicked)
            self.play_btn.setStyleSheet("""
                QPushButton {
                    background: #333;
                    color: #22c55e;
                    font-size: 10px;
                    border-radius: 3px;
                }
                QPushButton:hover { background: #444; }
            """)
            play_layout.addWidget(self.play_btn)
            
            self.stop_btn = QPushButton("⏹")
            self.stop_btn.setMaximumSize(30, 24)
            self.stop_btn.clicked.connect(self._on_stop_clicked)
            self.stop_btn.setStyleSheet("""
                QPushButton {
                    background: #333;
                    color: #ef4444;
                    font-size: 10px;
                    border-radius: 3px;
                }
                QPushButton:hover { background: #444; }
            """)
            play_layout.addWidget(self.stop_btn)
            
            layout.addLayout(play_layout)
    
    def _apply_style(self):
        self.setStyleSheet("""
            QFrame#channelStrip {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,60,90,0.6), stop:1 rgba(40,40,70,0.8));
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QFrame#channelStrip:hover {
                border: 1px solid rgba(99,102,241,0.5);
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(70,70,100,0.7), stop:1 rgba(50,50,80,0.9));
            }
        """)
    
    def refresh(self):
        """刷新显示"""
        if self.is_category:
            cat = self.engine.categories.get(self.channel_id)
            if cat:
                self.fader.blockSignals(True)
                self.fader.setValue(int(cat.volume * 100))
                self.fader.blockSignals(False)
                self.volume_label.setText(f"{int(cat.volume * 100)}%")
                self.mute_btn.setChecked(cat.muted)
                self.solo_btn.setChecked(cat.solo)
        elif self.source:
            self.fader.blockSignals(True)
            self.fader.setValue(int(self.source.volume * 100))
            self.fader.blockSignals(False)
            self.volume_label.setText(f"{int(self.source.volume * 100)}%")
            self.mute_btn.setChecked(self.source.muted)
            self.solo_btn.setChecked(self.source.solo)
    
    def set_level(self, level: float):
        """设置电平"""
        self.level_meter.set_level(level)
    
    def set_state(self, state: str):
        """设置播放状态"""
        if hasattr(self, 'play_btn'):
            if state == "playing":
                self.play_btn.setText("⏸")
            else:
                self.play_btn.setText("▶")
    
    def _on_fader_changed(self, value):
        volume = value / 100.0
        self.volume_label.setText(f"{value}%")
        
        if self.is_category:
            self.engine.set_category_volume(self.channel_id, volume)
        elif self.source:
            self.engine.set_source_volume(self.source.id, volume)
            self.source.volume = volume
    
    def _on_mute_clicked(self, checked):
        if self.is_category:
            self.engine.set_category_mute(self.channel_id, checked)
        elif self.source:
            self.engine.set_source_mute(self.source.id, checked)
            self.source.muted = checked
    
    def _on_solo_clicked(self, checked):
        if self.is_category:
            self.engine.categories[self.channel_id].solo = checked
        elif self.source:
            self.engine.set_source_solo(self.source.id, checked)
            self.source.solo = checked
    
    def _on_play_clicked(self):
        if self.source:
            if self.source.state == "playing":
                self.engine.pause(self.source.id)
            else:
                self.engine.play(self.source.id)
    
    def _on_stop_clicked(self):
        if self.source:
            self.engine.stop(self.source.id)


class MasterStrip(QFrame):
    """主音量通道条"""
    
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        
        self.setObjectName("masterStrip")
        self.setMinimumWidth(90)
        self.setMaximumWidth(110)
        self.setMinimumHeight(350)
        
        self._init_ui()
        self._apply_style()
        self.refresh()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(8)
        
        # 名称标签
        self.name_label = QLabel("MASTER")
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setStyleSheet("""
            font-size: 11px;
            font-weight: bold;
            color: #FF6B6B;
            padding: 6px;
            background: #2a2a2a;
            border-radius: 4px;
        """)
        layout.addWidget(self.name_label)
        
        # 电平表和推子
        meter_fader = QHBoxLayout()
        
        # 左电平表
        self.level_meter_l = LevelMeter(Qt.Orientation.Vertical)
        meter_fader.addWidget(self.level_meter_l)
        
        # 推子
        self.fader = QSlider(Qt.Orientation.Vertical)
        self.fader.setMinimum(0)
        self.fader.setMaximum(100)
        self.fader.setValue(100)
        self.fader.setMinimumHeight(150)
        self.fader.valueChanged.connect(self._on_fader_changed)
        self.fader.setStyleSheet("""
            QSlider::groove:vertical {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(40,20,30,0.8), stop:0.5 rgba(50,30,40,0.9), stop:1 rgba(40,20,30,0.8));
                width: 12px;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QSlider::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #fb7185, stop:0.5 #f43f5e, stop:1 #e11d48);
                height: 28px;
                margin: 0 -6px;
                border-radius: 7px;
                border: 2px solid rgba(255,255,255,0.3);
            }
            QSlider::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #fda4af, stop:0.5 #fb7185, stop:1 #f43f5e);
            }
            QSlider::sub-page:vertical {
                background: rgba(30,15,25,0.5);
                border-radius: 6px;
            }
            QSlider::add-page:vertical {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f43f5e, stop:0.5 #ec4899, stop:1 #f43f5e);
                border-radius: 6px;
            }
        """)
        meter_fader.addWidget(self.fader)
        
        # 右电平表
        self.level_meter_r = LevelMeter(Qt.Orientation.Vertical)
        meter_fader.addWidget(self.level_meter_r)
        
        layout.addLayout(meter_fader)
        
        # 音量值
        self.volume_label = QLabel("100%")
        self.volume_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.volume_label.setStyleSheet("color: #FF6B6B; font-size: 12px; font-weight: bold;")
        layout.addWidget(self.volume_label)
        
        # 静音按钮
        self.mute_btn = QPushButton("MUTE")
        self.mute_btn.setCheckable(True)
        self.mute_btn.clicked.connect(self._on_mute_clicked)
        self.mute_btn.setStyleSheet("""
            QPushButton {
                background: #333;
                color: #888;
                font-size: 10px;
                font-weight: bold;
                padding: 6px;
                border-radius: 4px;
            }
            QPushButton:checked {
                background: #ef4444;
                color: white;
            }
            QPushButton:hover {
                background: #444;
            }
        """)
        layout.addWidget(self.mute_btn)
    
    def _apply_style(self):
        self.setStyleSheet("""
            QFrame#masterStrip {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(80,40,60,0.7), stop:1 rgba(60,30,50,0.9));
                border-radius: 14px;
                border: 2px solid qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #f87171, stop:1 #ec4899);
            }
        """)
    
    def refresh(self):
        """刷新显示"""
        self.fader.blockSignals(True)
        self.fader.setValue(int(self.engine.master_volume * 100))
        self.fader.blockSignals(False)
        self.volume_label.setText(f"{int(self.engine.master_volume * 100)}%")
        self.mute_btn.setChecked(self.engine.master_muted)
    
    def set_level(self, level_l: float, level_r: float = None):
        """设置电平"""
        self.level_meter_l.set_level(level_l)
        self.level_meter_r.set_level(level_r if level_r is not None else level_l)
    
    def _on_fader_changed(self, value):
        volume = value / 100.0
        self.volume_label.setText(f"{value}%")
        self.engine.set_master_volume(volume)
    
    def _on_mute_clicked(self, checked):
        self.engine.set_master_mute(checked)


class WaveformWidget(QWidget):
    """波形显示组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.waveform_data = []
        self.name = ""
        self.position = 0.0
        
        self.setMinimumHeight(150)
        self.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 rgba(20,20,40,0.8), stop:1 rgba(15,15,30,0.9));
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.08);
        """)
    
    def set_waveform(self, data: list, name: str = ""):
        """设置波形数据"""
        self.waveform_data = data or []
        self.name = name
        self.update()
    
    def set_position(self, position: float):
        """设置播放位置 (0.0 - 1.0)"""
        self.position = max(0.0, min(1.0, position))
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        w = rect.width()
        h = rect.height()
        
        # 背景
        painter.fillRect(rect, QColor("#1a1a1a"))
        
        # 边框
        painter.setPen(QPen(QColor("#333"), 1))
        painter.drawRoundedRect(rect.adjusted(0, 0, -1, -1), 8, 8)
        
        if not self.waveform_data:
            # 无数据提示
            painter.setPen(QColor("#555"))
            painter.setFont(QFont("SF Pro Display", 12))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "选择音频源查看波形")
            return
        
        # 绘制名称
        painter.setPen(QColor("#888"))
        painter.setFont(QFont("SF Pro Display", 10))
        painter.drawText(10, 20, self.name)
        
        # 绘制中线
        center_y = h // 2
        painter.setPen(QPen(QColor("#333"), 1))
        painter.drawLine(0, center_y, w, center_y)
        
        # 绘制波形
        if len(self.waveform_data) > 1:
            # 创建渐变 - 使用更现代的紫色渐变
            gradient = QLinearGradient(0, 0, 0, h)
            gradient.setColorAt(0, QColor("#818cf8"))
            gradient.setColorAt(0.3, QColor("#6366f1"))
            gradient.setColorAt(0.5, QColor("#4f46e5"))
            gradient.setColorAt(0.7, QColor("#6366f1"))
            gradient.setColorAt(1, QColor("#818cf8"))
            
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(gradient))
            
            # 绘制波形路径
            path = QPainterPath()
            step = w / len(self.waveform_data)
            
            # 上半部分
            path.moveTo(0, center_y)
            for i, val in enumerate(self.waveform_data):
                x = i * step
                y = center_y - val * (h * 0.4)
                path.lineTo(x, y)
            path.lineTo(w, center_y)
            
            # 下半部分
            for i in range(len(self.waveform_data) - 1, -1, -1):
                x = i * step
                y = center_y + self.waveform_data[i] * (h * 0.4)
                path.lineTo(x, y)
            path.lineTo(0, center_y)
            
            painter.drawPath(path)
        
        # 绘制播放位置
        if self.position > 0:
            pos_x = int(w * self.position)
            painter.setPen(QPen(QColor("#FF6B6B"), 2))
            painter.drawLine(pos_x, 0, pos_x, h)


class TransportControls(QFrame):
    """传输控制组件"""
    
    play_all = pyqtSignal()
    stop_all = pyqtSignal()
    pause_all = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        btn_style = """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(80,80,120,0.9), stop:1 rgba(60,60,100,0.95));
                color: #fff;
                font-size: 14px;
                padding: 14px 28px;
                border-radius: 12px;
                min-width: 100px;
                border: 2px solid rgba(255,255,255,0.15);
                font-weight: bold;
                letter-spacing: 1px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(100,100,140,0.95), stop:1 rgba(80,80,120,0.98));
                border: 2px solid rgba(255,255,255,0.3);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,60,100,0.95), stop:1 rgba(50,50,90,0.98));
            }
        """
        
        # 播放按钮 - 绿色醒目
        self.play_btn = QPushButton("▶ 播放")
        self.play_btn.setStyleSheet(btn_style + """
            QPushButton { 
                color: #4ade80;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(34,197,94,0.4), stop:1 rgba(22,163,74,0.5));
                border: 2px solid rgba(34,197,94,0.6);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(34,197,94,0.5), stop:1 rgba(22,163,74,0.6));
                border: 2px solid rgba(34,197,94,0.8);
            }
        """)
        self.play_btn.clicked.connect(self.play_all.emit)
        layout.addWidget(self.play_btn)
        
        # 暂停按钮 - 黄色醒目
        self.pause_btn = QPushButton("⏸ 暂停")
        self.pause_btn.setStyleSheet(btn_style + """
            QPushButton { 
                color: #fbbf24;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(251,191,36,0.4), stop:1 rgba(217,119,6,0.5));
                border: 2px solid rgba(251,191,36,0.6);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(251,191,36,0.5), stop:1 rgba(217,119,6,0.6));
                border: 2px solid rgba(251,191,36,0.8);
            }
        """)
        self.pause_btn.clicked.connect(self.pause_all.emit)
        layout.addWidget(self.pause_btn)
        
        # 停止按钮 - 红色醒目
        self.stop_btn = QPushButton("⏹ 停止")
        self.stop_btn.setStyleSheet(btn_style + """
            QPushButton { 
                color: #f87171;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(248,113,113,0.4), stop:1 rgba(220,38,38,0.5));
                border: 2px solid rgba(248,113,113,0.6);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(248,113,113,0.5), stop:1 rgba(220,38,38,0.6));
                border: 2px solid rgba(248,113,113,0.8);
            }
        """)
        self.stop_btn.clicked.connect(self.stop_all.emit)
        layout.addWidget(self.stop_btn)


class PresetPanel(QFrame):
    """预设面板"""
    
    preset_selected = pyqtSignal(str)
    
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout(self)
        
        label = QLabel("预设")
        label.setStyleSheet("font-weight: bold; color: #888;")
        layout.addWidget(label)
        
        self.preset_list = QListWidget()
        self.preset_list.setStyleSheet("""
            QListWidget {
                background: #252525;
                border: 1px solid #333;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 8px;
                color: #ccc;
            }
            QListWidget::item:selected {
                background: #4a90d9;
            }
            QListWidget::item:hover {
                background: #333;
            }
        """)
        self.preset_list.itemClicked.connect(self._on_preset_clicked)
        layout.addWidget(self.preset_list)
        
        self.refresh()
    
    def refresh(self):
        """刷新预设列表"""
        self.preset_list.clear()
        for name, preset in self.engine.presets.items():
            item = QListWidgetItem(f"{name}\n{preset.description}")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.preset_list.addItem(item)
    
    def _on_preset_clicked(self, item):
        name = item.data(Qt.ItemDataRole.UserRole)
        if name:
            self.preset_selected.emit(name)
