#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from gazebo_msgs.srv import SpawnEntity
from geometry_msgs.msg import Pose
import math

class ObjectSpawner(Node):
    def __init__(self):
        super().__init__('object_spawner')
        
        # Gazebo Spawn Servisine Bağlan
        self.client = self.create_client(SpawnEntity, '/spawn_entity')
        
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('⏳ Gazebo Spawn servisi bekleniyor...')
            
        self.get_logger().info('✅ Gazebo servisi bulundu, objeler yerleştiriliyor...')
        
        # --- KOORDİNAT HESABI ---
        # Python kodundaki açıları buraya X,Y olarak çeviriyoruz.
        # Yarıçap (Distance): 0.7 metre
        
        self.objects = [
            # --- TOPLAR (ÖN TARAFTA) ---
            # Blue Ball (Açı: 0.0 -> Tam Karşı)
            {'name': 'blue_ball',  'type': 'sphere', 'color': 'Blue',   'x': 0.7,  'y': 0.0,   'size': 0.05},
            
            # Red Ball (Açı: 0.5 -> Sol Ön)
            # x = r*cos(0.5), y = r*sin(0.5)
            {'name': 'red_ball',   'type': 'sphere', 'color': 'Red',    'x': 0.61, 'y': 0.33,  'size': 0.05},
            
            # Green Ball (Açı: -0.5 -> Sağ Ön)
            {'name': 'green_ball', 'type': 'sphere', 'color': 'Green',  'x': 0.61, 'y': -0.33, 'size': 0.05},
            
            # --- KUTULAR (ARKA TARAFTA) ---
            # Red Box (Açı: 3.14 -> Tam Arka)
            {'name': 'red_box',    'type': 'box',    'color': 'Red',    'x': -0.7, 'y': 0.0,   'size': 0.15},
            
            # Blue Box (Açı: 2.5 -> Sol Arka)
            {'name': 'blue_box',   'type': 'box',    'color': 'Blue',   'x': -0.56, 'y': 0.41, 'size': 0.15},
            
            # Green Box (Açı: -2.5 -> Sağ Arka)
            {'name': 'green_box',  'type': 'box',    'color': 'Green',  'x': -0.56, 'y': -0.41, 'size': 0.15},
        ]

        self.spawn_all()

    def get_sdf(self, obj_type, color, size):
        """Basit SDF (Simülasyon Tanımı) oluşturur"""
        
        # Renk Kodları (Gazebo Material Script)
        color_script = f"Gazebo/{color}"
        
        if obj_type == 'sphere':
            geometry = f"<sphere><radius>{size}</radius></sphere>"
            z_pos = size # Yere gömülmemesi için yarıçap kadar yukarı
        else:
            geometry = f"<box><size>{size} {size} {size}</size></box>"
            z_pos = size / 2 # Yere gömülmemesi için yarısı kadar yukarı

        xml = f"""
        <?xml version='1.0'?>
        <sdf version='1.6'>
        <model name='my_model'>
            <pose>0 0 {z_pos} 0 0 0</pose>
            <link name='link'>
                <inertial>
                    <mass>0.1</mass>
                    <inertia>
                        <ixx>0.001</ixx><ixy>0</ixy><ixz>0</ixz>
                        <iyy>0.001</iyy><iyz>0</iyz>
                        <izz>0.001</izz>
                    </inertia>
                </inertial>
                <visual name='visual'>
                    <geometry>{geometry}</geometry>
                    <material>
                        <script>
                            <uri>file://media/materials/scripts/gazebo.material</uri>
                            <name>{color_script}</name>
                        </script>
                    </material>
                </visual>
                <collision name='collision'>
                    <geometry>{geometry}</geometry>
                </collision>
            </link>
        </model>
        </sdf>
        """
        return xml

    def spawn_all(self):
        for obj in self.objects:
            request = SpawnEntity.Request()
            request.name = obj['name']
            request.xml = self.get_sdf(obj['type'], obj['color'], obj['size'])
            request.initial_pose = Pose()
            request.initial_pose.position.x = float(obj['x'])
            request.initial_pose.position.y = float(obj['y'])
            request.initial_pose.position.z = 0.0 # SDF içinde Z ayarlı
            
            future = self.client.call_async(request)
            self.get_logger().info(f"📤 Spawn ediliyor: {obj['name']}")
            # Bloklamadan devam et
            
        self.get_logger().info("✨ Tüm objeler sahneye gönderildi!")

def main(args=None):
    rclpy.init(args=args)
    node = ObjectSpawner()
    # Servis çağrıları tamamlanana kadar kısa bekle ve çık
    try:
        rclpy.spin_once(node, timeout_sec=2.0)
    except Exception:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()