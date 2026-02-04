#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from llm_robot_control.msg import RobotCommand
import requests
import json
import time

class LLMRobotInterface(Node):
    def __init__(self):
        super().__init__('llm_robot_interface')
        
        self.command_pub = self.create_publisher(
            RobotCommand,
            '/robot_command',
            10
        )
        
        # IP ADRESİNİ KONTROL ET
        self.lm_studio_url = "http://localhost:1234/v1/chat/completions"
        
        # --- PRESET POZİSYONLAR ---
        # Temel komutların karşılıkları
        self.PRESETS = {
            "home":  [0.0, -1.57, 1.57, -1.57, -1.57, 0.0],
            "front": [0.0, -1.57, 1.57, -1.57, -1.57, 0.0],
            "left":  [-1.57, -1.57, 1.57, -1.57, -1.57, 0.0],
            "right": [1.57, -1.57, 1.57, -1.57, -1.57, 0.0],
            "rear":  [3.14, -1.57, 1.57, -1.57, -1.57, 0.0],
            "back":  [3.14, -1.57, 1.57, -1.57, -1.57, 0.0]
        }
        
        # Pick & Place Yardımcı Pozlar
        self.ARM_POSE_UP = self.PRESETS["home"][1:] 
        self.ARM_POSE_DOWN = [-0.5, 2.0, -1.57, -1.57, 0.0]
        
        # Nesne Açıları (3 Top x 3 Kutu = 9 Kombinasyon)
        self.object_angles = {
            "blue_ball": 0.0, "red_ball": 0.5, "green_ball": -0.5,
            "red_box": 3.14, "blue_box": 2.5, "green_box": -2.5
        }
        
        self.get_logger().info('🤖 Interface Hazır: 9 Senaryo + Temel Komutlar Aktif')
        
    def create_system_prompt(self):
        # BURASI DÜZELTİLDİ: Temel komutların listesi açıkça verildi.
        return f"""You are a robot control assistant.
Your goal is to output JSON commands based on user input.

COMMAND 1: BASIC MOVES (Output "preset")
- Valid targets: "home", "front", "rear", "back", "left", "right".
- Example User: "Go Home" -> Response: {{"type": "preset", "target": "home"}}
- Example User: "Turn Right" -> Response: {{"type": "preset", "target": "right"}}

COMMAND 2: PICK AND PLACE (Output "pick_place")
- Sources: "blue_ball", "red_ball", "green_ball"
- Targets: "blue_box", "red_box", "green_box"
- Example User: "Put blue ball in red box" -> Response: {{"type": "pick_place", "source": "blue_ball", "target": "red_box"}}

RULES:
1. Output ONLY JSON. No explanation.
2. Use exact keys provided above.
"""

    def query_llm(self, user_command):
        payload = {
            "model": "llama-3.2-3b-instruct",
            "messages": [
                {"role": "system", "content": self.create_system_prompt()},
                {"role": "user", "content": user_command}
            ],
            "temperature": 0.1,
            "max_tokens": 150
        }
        try:
            print(f"📡 Komut: '{user_command}'")
            response = requests.post(self.lm_studio_url, json=payload, timeout=10)
            if response.status_code == 200:
                content = response.json()['choices'][0]['message']['content'].strip()
                content = content.replace('```json', '').replace('```', '').strip()
                print(f"📩 JSON: {content}")
                return json.loads(content)
            return None
        except Exception as e:
            print(f"❌ Hata: {e}")
            return None
    
    def send_joint_command(self, positions, duration, custom_sleep=None):
        cmd = RobotCommand()
        cmd.command_type = 'joint_move'
        cmd.joint_positions = positions
        cmd.duration = float(duration)
        self.command_pub.publish(cmd)
        
        # Eğer özel bekleme süresi varsa onu kullan, yoksa duration kadar bekle
        if custom_sleep is not None:
            wait_time = custom_sleep
        else:
            wait_time = duration + 1.0 # Güvenlik payı
            
        print(f"⏳ Bekleniyor... ({wait_time:.1f} sn)")
        time.sleep(wait_time) 

    def execute_step_by_step(self, source_name, target_name):
        # Gelen isimleri küçük harfe çevirip boşlukları düzeltelim (Güvenlik)
        source_name = source_name.lower().replace(" ", "_")
        target_name = target_name.lower().replace(" ", "_")

        if source_name not in self.object_angles or target_name not in self.object_angles:
            print(f"❌ HATA: '{source_name}' veya '{target_name}' veritabanında yok!")
            print(f"   Mevcut Nesneler: {list(self.object_angles.keys())}")
            return

        angle_source = self.object_angles[source_name]
        angle_target = self.object_angles[target_name]
        
        # --- ZAMANLAMA AYARLARI ---
        SPEED_FAST = 4.0      # Dönüşler hızlı (4 saniye komut, ~5 saniye bekleme)
        
        # MOTION EXECUTOR TETİKLEYİCİSİ:
        # 10.0 sn üzerindeki süreler "Ağır Çekim" (%5 hız) modunu açar.
        SLOW_MODE_CMD = 12.0 
        
        # PYTHON BEKLEME SÜRESİ:
        # Robot ağır çekimde işini 7-8 saniyede bitirir. Biz 7.5 sn bekleyip devam ederiz.
        FAST_WAIT_TIME = 7.5     
        
        print(f"🎬 Senaryo Başlıyor: {source_name} -> {target_name}")
        
        # 1. Kaynağa Dön (Hızlı)
        self.send_joint_command([angle_source] + self.ARM_POSE_UP, SPEED_FAST)
        
        # 2. Yavaşça Eğil (Süzülerek)
        print("⬇️ [Ağır Çekim] Eğiliniyor...")
        self.send_joint_command(
            [angle_source] + self.ARM_POSE_DOWN, 
            duration=SLOW_MODE_CMD, 
            custom_sleep=FAST_WAIT_TIME
        )
        
        # 3. Yavaşça Kalk (Süzülerek)
        print("⬆️ [Ağır Çekim] Kalkılıyor...")
        self.send_joint_command(
            [angle_source] + self.ARM_POSE_UP, 
            duration=SLOW_MODE_CMD, 
            custom_sleep=FAST_WAIT_TIME
        )
        
        # 4. Arkaya Dön (Hızlı)
        print("🔄 Hedefe Dönülüyor...")
        self.send_joint_command([angle_target] + self.ARM_POSE_UP, SPEED_FAST)
        
        # 5. Yavaşça Bırak (Süzülerek)
        print("⬇️ [Ağır Çekim] Bırakılıyor...")
        self.send_joint_command(
            [angle_target] + self.ARM_POSE_DOWN, 
            duration=SLOW_MODE_CMD, 
            custom_sleep=FAST_WAIT_TIME
        )
        
        # 6. Yavaşça Kalk ve Bitir (Süzülerek)
        print("⬆️ [Ağır Çekim] Bitiş...")
        self.send_joint_command(
            [angle_target] + self.ARM_POSE_UP, 
            duration=SLOW_MODE_CMD, 
            custom_sleep=FAST_WAIT_TIME
        )
        print("✅ GÖREV TAMAMLANDI.")

    def process_command(self, user_input):
        if not user_input: return
        data = self.query_llm(user_input)
        if not data: return

        cmd_type = data.get('type')
        
        if cmd_type == 'preset':
            target = data.get('target', '').lower()
            if target in self.PRESETS:
                print(f"🦾 Temel Hareket: {target.upper()}")
                # Temel hareketler hızlı (4.0 sn) yapılır
                self.send_joint_command(self.PRESETS[target], 4.0)
            else:
                print(f"⚠️ Bilinmeyen Pozisyon: {target}")

        elif cmd_type == 'pick_place':
            self.execute_step_by_step(data.get('source'), data.get('target'))
        
        else:
            print(f"⚠️ Anlaşılamayan Komut Tipi: {cmd_type}")

def main(args=None):
    rclpy.init(args=args)
    node = LLMRobotInterface()
    print("🤖 SİSTEM HAZIR: 9 Pick&Place Senaryosu + Temel Hareketler")
    try:
        while rclpy.ok():
            cmd = input("\n👤 Komut: ").strip()
            if cmd.lower() in ['q', 'exit']: break
            node.process_command(cmd)
    except KeyboardInterrupt: pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()