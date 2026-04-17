#!/usr/bin/env python3
"""
生成测试音频文件
运行此脚本创建演示用的音频文件
"""
import numpy as np
import wave
import os

def create_audio(filename, freq_list, duration, volume=0.3, fade=True):
    """创建音频文件"""
    sample_rate = 44100
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    
    audio = np.zeros_like(t)
    for freq in freq_list:
        audio += np.sin(2 * np.pi * freq * t)
    audio = audio / len(freq_list) * volume
    
    if fade:
        fade_len = int(sample_rate * 0.1)
        audio[:fade_len] *= np.linspace(0, 1, fade_len)
        audio[-fade_len:] *= np.linspace(1, 0, fade_len)
    
    audio = (audio * 32767).astype(np.int16)
    
    with wave.open(filename, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(audio.tobytes())
    print(f"✅ {filename}")

def main():
    os.makedirs('demo', exist_ok=True)
    
    print("🎵 生成测试音频文件...\n")
    
    # BGM
    print("📁 BGM:")
    create_audio('demo/bgm_theme.wav', [262, 330, 392], 8, 0.25)
    create_audio('demo/bgm_battle.wav', [220, 277, 330], 6, 0.3)
    
    # SFX
    print("\n📁 SFX:")
    # 枪声
    t = np.linspace(0, 0.3, int(44100 * 0.3), False)
    gunshot = np.random.random(len(t)) * 0.5 * np.exp(-t * 15)
    gunshot = (gunshot * 32767).astype(np.int16)
    with wave.open('demo/sfx_gunshot.wav', 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(gunshot.tobytes())
    print("✅ demo/sfx_gunshot.wav")
    
    # 爆炸
    t = np.linspace(0, 1.5, int(44100 * 1.5), False)
    explosion = np.sin(2 * np.pi * 60 * t) * 0.4 * np.exp(-t * 3) + np.random.random(len(t)) * 0.2 * np.exp(-t * 5)
    explosion = (explosion * 32767).astype(np.int16)
    with wave.open('demo/sfx_explosion.wav', 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(explosion.tobytes())
    print("✅ demo/sfx_explosion.wav")
    
    create_audio('demo/sfx_footstep.wav', [150, 200], 0.2, 0.3)
    
    # Voice
    print("\n📁 Voice:")
    create_audio('demo/voice_npc.wav', [180, 220, 260], 2, 0.25)
    create_audio('demo/voice_player.wav', [150, 190, 230], 1.5, 0.25)
    
    # Ambient
    print("\n📁 Ambient:")
    t = np.linspace(0, 5, int(44100 * 5), False)
    ambient = np.sin(2 * np.pi * 100 * t) * 0.1 + np.sin(2 * np.pi * 150 * t) * 0.08
    ambient += np.random.random(len(t)) * 0.05
    ambient = (ambient * 32767).astype(np.int16)
    with wave.open('demo/ambient_forest.wav', 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(ambient.tobytes())
    print("✅ demo/ambient_forest.wav")
    
    create_audio('demo/ambient_city.wav', [80, 120, 160], 5, 0.15)
    
    # UI
    print("\n📁 UI:")
    create_audio('demo/ui_click.wav', [800, 1000], 0.1, 0.2)
    create_audio('demo/ui_notify.wav', [600, 800, 1000], 0.3, 0.2)
    
    print("\n🎉 所有测试音频创建完成!")
    print(f"📂 文件位置: {os.path.abspath('demo')}")

if __name__ == "__main__":
    main()
