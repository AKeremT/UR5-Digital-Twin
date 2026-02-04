#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from llm_robot_control.msg import RobotCommand

# MoveIt
from moveit_msgs.action import MoveGroup, ExecuteTrajectory
from moveit_msgs.msg import Constraints, JointConstraint
import threading
import time

class MotionExecutorNode(Node):
    def __init__(self):
        super().__init__('motion_executor')
        
        self.safe_command_sub = self.create_subscription(
            RobotCommand,
            '/safe_robot_command',
            self.execute_command,
            10
        )
        
        self._move_group_client = ActionClient(self, MoveGroup, 'move_action')
        self._execute_client = ActionClient(self, ExecuteTrajectory, 'execute_trajectory')
        
        self.group_name = "ur_manipulator"
        self.joint_names = [
            'shoulder_pan_joint', 'shoulder_lift_joint', 'elbow_joint',
            'wrist_1_joint', 'wrist_2_joint', 'wrist_3_joint'
        ]
        
        self.get_logger().info('🎯 Motion Executor: Dinamik Hız Modu Aktif!')
        threading.Thread(target=self._wait_for_servers, daemon=True).start()
    
    def _wait_for_servers(self):
        self._move_group_client.wait_for_server()
        self._execute_client.wait_for_server()
        self.get_logger().info('✅ MoveIt Bağlantısı Hazır.')
    
    def execute_command(self, command: RobotCommand):
        thread = threading.Thread(target=self._plan_and_execute, args=(command,), daemon=True)
        thread.start()

    def _plan_and_execute(self, command):
        goal_msg = MoveGroup.Goal()
        goal_msg.request.group_name = self.group_name
        goal_msg.request.num_planning_attempts = 10
        goal_msg.request.allowed_planning_time = 5.0
        
        # --- DİNAMİK HIZ AYARI (ÇÖZÜM BURADA) ---
        # Eğer duration 10 saniyeden fazlaysa "Ağır Çekim" uygula
        if command.duration > 10.0:
            self.get_logger().info(f'🐢 YAVAŞ MOD AKTİF (Süre: {command.duration}s)')
            goal_msg.request.max_velocity_scaling_factor = 0.05      # %5 Hız (Çok Yavaş)
            goal_msg.request.max_acceleration_scaling_factor = 0.05
        else:
            self.get_logger().info('🐇 NORMAL MOD')
            goal_msg.request.max_velocity_scaling_factor = 0.3       # %30 Hız (Normal)
            goal_msg.request.max_acceleration_scaling_factor = 0.3
        
        goal_msg.planning_options.plan_only = True 
        goal_msg.planning_options.replan = True

        # Constraint Oluşturma (Sadece Joint Move kullanıyoruz şu an)
        if command.command_type == 'joint_move':
            c = Constraints()
            c.name = "joint_goal"
            for i, pos in enumerate(command.joint_positions):
                jc = JointConstraint()
                jc.joint_name = self.joint_names[i]
                jc.position = float(pos)
                jc.tolerance_above = 0.01
                jc.tolerance_below = 0.01
                jc.weight = 1.0
                c.joint_constraints.append(jc)
            goal_msg.request.goal_constraints.append(c)

        # Planlama
        future = self._move_group_client.send_goal_async(goal_msg)
        while not future.done(): time.sleep(0.01)
        plan_handle = future.result()
        
        if not plan_handle.accepted:
            self.get_logger().error('❌ Planlama Reddedildi!')
            return
            
        res_future = plan_handle.get_result_async()
        while not res_future.done(): time.sleep(0.01)
        plan_result = res_future.result().result
        
        if plan_result.error_code.val != 1:
            self.get_logger().error(f'❌ Planlama Hatası: {plan_result.error_code.val}')
            return
            
        trajectory = plan_result.planned_trajectory
        
        # Yürütme
        exec_goal = ExecuteTrajectory.Goal()
        exec_goal.trajectory = trajectory
        ex_future = self._execute_client.send_goal_async(exec_goal)
        while not ex_future.done(): time.sleep(0.01)
        ex_handle = ex_future.result()
        ex_res_future = ex_handle.get_result_async()
        while not ex_res_future.done(): time.sleep(0.01)
        
        final_res = ex_res_future.result().result
        if final_res.error_code.val == 1:
            self.get_logger().info('✅ Hareket Tamamlandı.')
        else:
            self.get_logger().error('❌ Hareket Başarısız.')

def main(args=None):
    rclpy.init(args=args)
    node = MotionExecutorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()