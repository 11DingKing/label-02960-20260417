"""
音频引擎核心模块
处理音频加载、播放、混音
"""
import os
import json
import logging
import threading
import time
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Callable
from enum import Enum
import numpy as np

try:
    import pygame
    pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AudioCategory(Enum):
    """音频分类"""
    MASTER = "master"
    BGM = "bgm"
    SFX = "sfx"
    VOICE = "voice"
    AMBIENT = "ambient"
    UI = "ui"


class PlaybackState(Enum):
    """播放状态"""
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    FADING = "fading"


@dataclass
class AudioSource:
    """音频源"""
    id: str
    name: str
    file_path: str
    category: str = "sfx"
    volume: float = 1.0
    pan: float = 0.0  # -1.0 左 到 1.0 右
    muted: bool = False
    solo: bool = False
    priority: int = 5  # 1-10, 10最高
    loop: bool = False
    fade_in: float = 0.0  # 淡入时间(秒)
    fade_out: float = 0.0  # 淡出时间(秒)
    state: str = "stopped"
    current_volume: float = 1.0  # 当前实际音量(用于淡入淡出)
    channel: Optional[int] = None
    waveform_data: Optional[List[float]] = None
    duration: float = 0.0
    position: float = 0.0


@dataclass
class CategoryConfig:
    """分类配置"""
    name: str
    volume: float = 1.0
    muted: bool = False
    solo: bool = False
    color: str = "#4A90D9"


@dataclass
class Preset:
    """预设配置"""
    name: str
    description: str = ""
    master_volume: float = 1.0
    category_volumes: Dict[str, float] = field(default_factory=dict)
    category_mutes: Dict[str, bool] = field(default_factory=dict)
    source_configs: Dict[str, dict] = field(default_factory=dict)


class AudioEngine:
    """音频引擎"""
    
    # 分类默认颜色
    CATEGORY_COLORS = {
        "master": "#FF6B6B",
        "bgm": "#4ECDC4",
        "sfx": "#45B7D1",
        "voice": "#96CEB4",
        "ambient": "#FFEAA7",
        "ui": "#DDA0DD"
    }
    
    def __init__(self, config_path: str = "audio_config.json"):
        self.config_path = config_path
        self.sources: Dict[str, AudioSource] = {}
        self.categories: Dict[str, CategoryConfig] = {}
        self.presets: Dict[str, Preset] = {}
        self.master_volume: float = 1.0
        self.master_muted: bool = False
        
        # 回调函数
        self.on_volume_change: Optional[Callable] = None
        self.on_state_change: Optional[Callable] = None
        self.on_position_update: Optional[Callable] = None
        self.on_level_update: Optional[Callable] = None
        
        # 音频电平数据
        self.level_data: Dict[str, float] = {}
        
        # 初始化分类
        self._init_categories()
        
        # 加载配置
        self._load_config()
        
        # 启动更新线程
        self._running = True
        self._update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self._update_thread.start()
        
        logger.info("音频引擎初始化完成")
    
    def _init_categories(self):
        """初始化默认分类"""
        for cat in AudioCategory:
            self.categories[cat.value] = CategoryConfig(
                name=cat.value,
                volume=1.0,
                color=self.CATEGORY_COLORS.get(cat.value, "#808080")
            )
    
    def _load_config(self):
        """加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.master_volume = data.get('master_volume', 1.0)
                    self.master_muted = data.get('master_muted', False)
                    
                    # 加载分类配置
                    for cat_name, cat_data in data.get('categories', {}).items():
                        if cat_name in self.categories:
                            self.categories[cat_name].volume = cat_data.get('volume', 1.0)
                            self.categories[cat_name].muted = cat_data.get('muted', False)
                    
                    # 加载预设
                    for preset_name, preset_data in data.get('presets', {}).items():
                        self.presets[preset_name] = Preset(
                            name=preset_name,
                            description=preset_data.get('description', ''),
                            master_volume=preset_data.get('master_volume', 1.0),
                            category_volumes=preset_data.get('category_volumes', {}),
                            category_mutes=preset_data.get('category_mutes', {})
                        )
                    
                    logger.info(f"已加载配置: {self.config_path}")
            except Exception as e:
                logger.error(f"加载配置失败: {e}")
        
        # 加载默认预设
        self._init_default_presets()
    
    def _init_default_presets(self):
        """初始化默认预设"""
        if "default" not in self.presets:
            self.presets["default"] = Preset(
                name="default",
                description="默认平衡配置",
                master_volume=1.0,
                category_volumes={cat.value: 1.0 for cat in AudioCategory}
            )
        
        if "competitive" not in self.presets:
            self.presets["competitive"] = Preset(
                name="competitive",
                description="竞技模式 - 强化脚步声和音效",
                master_volume=0.9,
                category_volumes={
                    "master": 1.0, "bgm": 0.0, "sfx": 1.0,
                    "voice": 1.0, "ambient": 0.2, "ui": 0.5
                },
                category_mutes={"bgm": True}
            )
        
        if "cinematic" not in self.presets:
            self.presets["cinematic"] = Preset(
                name="cinematic",
                description="影院模式 - 增强BGM和环境音",
                master_volume=1.0,
                category_volumes={
                    "master": 1.0, "bgm": 1.0, "sfx": 0.8,
                    "voice": 1.0, "ambient": 0.9, "ui": 0.3
                }
            )
        
        if "night" not in self.presets:
            self.presets["night"] = Preset(
                name="night",
                description="夜间模式 - 降低整体音量",
                master_volume=0.5,
                category_volumes={
                    "master": 1.0, "bgm": 0.6, "sfx": 0.5,
                    "voice": 0.8, "ambient": 0.4, "ui": 0.4
                }
            )
        
        if "streaming" not in self.presets:
            self.presets["streaming"] = Preset(
                name="streaming",
                description="直播模式 - 平衡各音源",
                master_volume=0.85,
                category_volumes={
                    "master": 1.0, "bgm": 0.5, "sfx": 0.7,
                    "voice": 1.0, "ambient": 0.5, "ui": 0.6
                }
            )
    
    def save_config(self):
        """保存配置"""
        try:
            # 获取项目根目录用于转换相对路径
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
            def to_relative_path(abs_path):
                """将绝对路径转换为相对路径"""
                try:
                    return os.path.relpath(abs_path, base_dir)
                except ValueError:
                    return abs_path
            
            data = {
                'master_volume': self.master_volume,
                'master_muted': self.master_muted,
                'categories': {
                    name: {'volume': cat.volume, 'muted': cat.muted}
                    for name, cat in self.categories.items()
                },
                'presets': {
                    name: asdict(preset) for name, preset in self.presets.items()
                },
                'sources': {
                    sid: {
                        'name': src.name, 
                        'file_path': to_relative_path(src.file_path),  # 使用相对路径
                        'category': src.category, 'volume': src.volume,
                        'pan': src.pan, 'priority': src.priority,
                        'loop': src.loop, 'fade_in': src.fade_in, 'fade_out': src.fade_out
                    }
                    for sid, src in self.sources.items()
                }
            }
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"配置已保存: {self.config_path}")
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
    
    def add_source(self, file_path: str, name: str = None, category: str = "sfx") -> Optional[AudioSource]:
        """添加音频源"""
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return None
        
        source_id = f"src_{len(self.sources)}_{int(time.time() * 1000) % 10000}"
        if name is None:
            name = os.path.splitext(os.path.basename(file_path))[0]
        
        # 生成波形数据
        waveform = self._generate_waveform(file_path)
        duration = self._get_audio_duration(file_path)
        
        source = AudioSource(
            id=source_id,
            name=name,
            file_path=file_path,
            category=category,
            waveform_data=waveform,
            duration=duration
        )
        
        self.sources[source_id] = source
        self.level_data[source_id] = 0.0
        
        logger.info(f"添加音频源: {name} ({category})")
        return source
    
    def remove_source(self, source_id: str):
        """移除音频源"""
        if source_id in self.sources:
            self.stop(source_id)
            del self.sources[source_id]
            if source_id in self.level_data:
                del self.level_data[source_id]
            logger.info(f"移除音频源: {source_id}")
    
    def _generate_waveform(self, file_path: str, num_samples: int = 200) -> List[float]:
        """生成波形数据用于可视化"""
        try:
            # 简化的波形生成 - 实际项目中应使用 librosa 或 pydub
            np.random.seed(hash(file_path) % 2**32)
            # 生成模拟波形数据
            t = np.linspace(0, 10, num_samples)
            waveform = np.sin(t * 2) * 0.3 + np.random.random(num_samples) * 0.4 + 0.3
            waveform = np.clip(waveform, 0, 1)
            return waveform.tolist()
        except Exception as e:
            logger.error(f"生成波形失败: {e}")
            return [0.5] * num_samples
    
    def _get_audio_duration(self, file_path: str) -> float:
        """获取音频时长"""
        try:
            if PYGAME_AVAILABLE:
                sound = pygame.mixer.Sound(file_path)
                return sound.get_length()
        except:
            pass
        return 60.0  # 默认时长
    
    def play(self, source_id: str):
        """播放音频"""
        if source_id not in self.sources:
            return
        
        source = self.sources[source_id]
        source.state = PlaybackState.PLAYING.value
        source.position = 0.0
        
        if source.fade_in > 0:
            source.current_volume = 0.0
            source.state = PlaybackState.FADING.value
        else:
            source.current_volume = source.volume
        
        if PYGAME_AVAILABLE:
            try:
                sound = pygame.mixer.Sound(source.file_path)
                channel = pygame.mixer.find_channel(True)  # 强制获取通道
                if channel:
                    final_vol = self._calculate_final_volume(source)
                    channel.set_volume(final_vol)
                    # loops=0 表示播放一次，不循环
                    channel.play(sound, loops=0)
                    source.channel = channel
                    source.sound = sound  # 保存sound引用
                    logger.info(f"音频播放成功: {source.name}, 音量: {final_vol}")
                else:
                    logger.error(f"无法获取音频通道: {source.name}")
            except Exception as e:
                logger.error(f"播放失败: {e}")
        
        if self.on_state_change:
            self.on_state_change(source_id, source.state)
        
        logger.info(f"播放: {source.name}")
    
    def pause(self, source_id: str):
        """暂停播放"""
        if source_id not in self.sources:
            return
        
        source = self.sources[source_id]
        source.state = PlaybackState.PAUSED.value
        
        if PYGAME_AVAILABLE and source.channel:
            try:
                source.channel.pause()
            except:
                pass
        
        if self.on_state_change:
            self.on_state_change(source_id, source.state)
        
        logger.info(f"暂停: {source.name}")
    
    def stop(self, source_id: str):
        """停止播放"""
        if source_id not in self.sources:
            return
        
        source = self.sources[source_id]
        
        if source.fade_out > 0 and source.state == PlaybackState.PLAYING.value:
            source.state = PlaybackState.FADING.value
            # 淡出逻辑在 _update_loop 中处理
        else:
            source.state = PlaybackState.STOPPED.value
            source.position = 0.0
            source.current_volume = source.volume
            
            if PYGAME_AVAILABLE and source.channel:
                try:
                    source.channel.stop()
                except:
                    pass
        
        if self.on_state_change:
            self.on_state_change(source_id, source.state)
        
        logger.info(f"停止: {source.name}")
    
    def set_source_volume(self, source_id: str, volume: float):
        """设置音频源音量"""
        if source_id not in self.sources:
            return
        
        volume = max(0.0, min(1.0, volume))
        self.sources[source_id].volume = volume
        self._update_source_volume(source_id)
        
        if self.on_volume_change:
            self.on_volume_change(source_id, volume)
    
    def set_source_pan(self, source_id: str, pan: float):
        """设置声道平衡"""
        if source_id not in self.sources:
            return
        
        pan = max(-1.0, min(1.0, pan))
        self.sources[source_id].pan = pan
    
    def set_source_mute(self, source_id: str, muted: bool):
        """设置静音"""
        if source_id not in self.sources:
            return
        
        self.sources[source_id].muted = muted
        self._update_source_volume(source_id)
    
    def set_source_solo(self, source_id: str, solo: bool):
        """设置独奏"""
        if source_id not in self.sources:
            return
        
        self.sources[source_id].solo = solo
        # 更新所有音源音量
        for sid in self.sources:
            self._update_source_volume(sid)
    
    def set_category_volume(self, category: str, volume: float):
        """设置分类音量"""
        if category not in self.categories:
            return
        
        volume = max(0.0, min(1.0, volume))
        self.categories[category].volume = volume
        
        # 更新该分类下所有音源
        for source in self.sources.values():
            if source.category == category:
                self._update_source_volume(source.id)
        
        logger.info(f"分类 [{category}] 音量: {int(volume * 100)}%")
    
    def set_category_mute(self, category: str, muted: bool):
        """设置分类静音"""
        if category not in self.categories:
            return
        
        self.categories[category].muted = muted
        
        for source in self.sources.values():
            if source.category == category:
                self._update_source_volume(source.id)
    
    def set_master_volume(self, volume: float):
        """设置主音量"""
        volume = max(0.0, min(1.0, volume))
        self.master_volume = volume
        
        for source_id in self.sources:
            self._update_source_volume(source_id)
        
        logger.info(f"主音量: {int(volume * 100)}%")
    
    def set_master_mute(self, muted: bool):
        """设置主静音"""
        self.master_muted = muted
        
        for source_id in self.sources:
            self._update_source_volume(source_id)
    
    def _calculate_final_volume(self, source: AudioSource) -> float:
        """计算最终音量"""
        if self.master_muted:
            return 0.0
        
        if source.muted:
            return 0.0
        
        category = self.categories.get(source.category)
        if category and category.muted:
            return 0.0
        
        # 检查是否有独奏
        has_solo = any(s.solo for s in self.sources.values())
        if has_solo and not source.solo:
            return 0.0
        
        cat_volume = category.volume if category else 1.0
        return self.master_volume * cat_volume * source.current_volume
    
    def _update_source_volume(self, source_id: str):
        """更新音频源音量"""
        if source_id not in self.sources:
            return
        
        source = self.sources[source_id]
        final_vol = self._calculate_final_volume(source)
        
        if PYGAME_AVAILABLE and source.channel:
            try:
                source.channel.set_volume(final_vol)
            except:
                pass
    
    def apply_preset(self, preset_name: str):
        """应用预设"""
        if preset_name not in self.presets:
            logger.warning(f"预设不存在: {preset_name}")
            return
        
        preset = self.presets[preset_name]
        self.master_volume = preset.master_volume
        
        for cat_name, volume in preset.category_volumes.items():
            if cat_name in self.categories:
                self.categories[cat_name].volume = volume
        
        for cat_name, muted in preset.category_mutes.items():
            if cat_name in self.categories:
                self.categories[cat_name].muted = muted
        
        # 更新所有音源
        for source_id in self.sources:
            self._update_source_volume(source_id)
        
        logger.info(f"已应用预设: {preset_name}")
    
    def save_preset(self, name: str, description: str = ""):
        """保存当前配置为预设"""
        preset = Preset(
            name=name,
            description=description,
            master_volume=self.master_volume,
            category_volumes={cat: cfg.volume for cat, cfg in self.categories.items()},
            category_mutes={cat: cfg.muted for cat, cfg in self.categories.items()}
        )
        self.presets[name] = preset
        self.save_config()
        logger.info(f"预设已保存: {name}")
    
    def export_preset(self, preset_name: str, file_path: str):
        """导出预设到文件"""
        if preset_name not in self.presets:
            return False
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(self.presets[preset_name]), f, indent=2, ensure_ascii=False)
            logger.info(f"预设已导出: {file_path}")
            return True
        except Exception as e:
            logger.error(f"导出预设失败: {e}")
            return False
    
    def import_preset(self, file_path: str) -> Optional[str]:
        """从文件导入预设"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            preset = Preset(
                name=data['name'],
                description=data.get('description', ''),
                master_volume=data.get('master_volume', 1.0),
                category_volumes=data.get('category_volumes', {}),
                category_mutes=data.get('category_mutes', {})
            )
            self.presets[preset.name] = preset
            self.save_config()
            logger.info(f"预设已导入: {preset.name}")
            return preset.name
        except Exception as e:
            logger.error(f"导入预设失败: {e}")
            return None
    
    def _update_loop(self):
        """更新循环 - 处理淡入淡出和电平更新"""
        while self._running:
            try:
                for source_id, source in list(self.sources.items()):
                    # 检查 pygame 通道是否播放完成
                    if PYGAME_AVAILABLE and source.channel:
                        if not source.channel.get_busy() and source.state == PlaybackState.PLAYING.value:
                            # 播放完成，自动停止
                            source.state = PlaybackState.STOPPED.value
                            source.position = 0.0
                            source.channel = None
                            source.sound = None
                            logger.info(f"播放完成: {source.name}")
                            if self.on_state_change:
                                self.on_state_change(source_id, source.state)
                    
                    # 更新播放位置
                    if source.state == PlaybackState.PLAYING.value:
                        source.position += 0.05
                        if source.position >= source.duration:
                            source.state = PlaybackState.STOPPED.value
                            source.position = 0.0
                    
                    # 处理淡入
                    if source.state == PlaybackState.FADING.value:
                        if source.current_volume < source.volume and source.fade_in > 0:
                            source.current_volume += (source.volume / source.fade_in) * 0.05
                            if source.current_volume >= source.volume:
                                source.current_volume = source.volume
                                source.state = PlaybackState.PLAYING.value
                            self._update_source_volume(source_id)
                    
                    # 更新电平数据 (模拟)
                    if source.state == PlaybackState.PLAYING.value:
                        base_level = self._calculate_final_volume(source)
                        noise = np.random.random() * 0.2
                        self.level_data[source_id] = min(1.0, base_level * (0.7 + noise))
                    else:
                        self.level_data[source_id] = max(0, self.level_data.get(source_id, 0) - 0.1)
                
                # 回调电平更新
                if self.on_level_update:
                    self.on_level_update(self.level_data.copy())
                
            except Exception as e:
                logger.error(f"更新循环错误: {e}")
            
            time.sleep(0.05)
    
    def get_all_levels(self) -> Dict[str, float]:
        """获取所有音频源的电平"""
        return self.level_data.copy()
    
    def shutdown(self):
        """关闭引擎"""
        self._running = False
        self.save_config()
        
        if PYGAME_AVAILABLE:
            pygame.mixer.quit()
        
        logger.info("音频引擎已关闭")
