#!/usr/bin/env python3  
import rclpy  
from rclpy.node import Node  
import numpy as np  
from sensor_msgs.msg import LaserScan  
from geometry_msgs.msg import Point, PoseStamped  
from visualization_msgs.msg import Marker  
import math  
  
class SimpleScanVisualizer(Node):  
    def __init__(self):  
        super().__init__('simple_scan_visualizer')  
          
        # 스캔 데이터 구독  
        self.scan_sub = self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)  
          
        # 시각화 퍼블리셔  
        self.marker_pub = self.create_publisher(Marker, '/scan_convergence', 1)  
        self.pose_pub = self.create_publisher(PoseStamped, '/simple_pose', 1)  
          
        # 상태 변수  
        self.scan_count = 0  
        self.last_scan = None  
        self.convergence_score = 0.0  
          
    def scan_callback(self, msg):  
        self.scan_count += 1  
        self.last_scan = msg  
          
        # 간단한 수렴 점수 계산 (스캔 데이터의 안정성)  
        if self.scan_count > 1:  
            self.convergence_score = self.calculate_convergence(msg)  
          
        # 시각화 업데이트  
        self.visualize_convergence()  
        self.publish_simple_pose()  
          
    def calculate_convergence(self, current_scan):  
        """스캔 데이터의 안정성을 계산하여 수렴/발산 판단"""  
        if self.last_scan is None:  
            return 0.0  
              
        # 이전 스캔과 현재 스캔의 차이 계산  
        diff = 0.0  
        valid_points = 0  
          
        for i, (r1, r2) in enumerate(zip(current_scan.ranges, self.last_scan.ranges)):  
            if r1 < current_scan.range_max and r2 < self.last_scan.range_max:  
                diff += abs(r1 - r2)  
                valid_points += 1  
          
        if valid_points > 0:  
            avg_diff = diff / valid_points  
            # 차이가 작을수록 수렴 (0에 가까움), 클수록 발산 (1에 가까움)  
            return min(avg_diff / 2.0, 1.0)  
          
        return 0.0  
      
    def visualize_convergence(self):  
        """수렴 상태를 시각화"""  
        marker = Marker()  
        marker.header.frame_id = "laser"  
        marker.header.stamp = self.get_clock().now().to_msg()  
        marker.ns = "convergence"  
        marker.id = 0  
        marker.type = Marker.SPHERE  
        marker.action = Marker.ADD  
          
        # 수렴 상태에 따른 색상과 위치  
        marker.pose.position.x = 2.0  
        marker.pose.position.y = 0.0  
        marker.pose.position.z = 0.0  
          
        # 수렴(녹색) -> 발산(빨간색)  
        marker.color.r = self.convergence_score  
        marker.color.g = 1.0 - self.convergence_score  
        marker.color.b = 0.0  
        marker.color.a = 1.0  
          
        marker.scale.x = 0.5  
        marker.scale.y = 0.5  
        marker.scale.z = 0.5  
          
        self.marker_pub.publish(marker)  
          
        # 로그 출력  
        if self.scan_count % 10 == 0:  
            status = "수렴" if self.convergence_score < 0.3 else "발산" if self.convergence_score > 0.7 else "불안정"  
            self.get_logger().info(f'스캔 #{self.scan_count}: {status} (점수: {self.convergence_score:.3f})')  
      
    def publish_simple_pose(self):  
        """간단한 위치 추정 (스캔 중심점 기반)"""  
        if self.last_scan is None:  
            return  
              
        pose = PoseStamped()  
        pose.header.frame_id = "map"  
        pose.header.stamp = self.get_clock().now().to_msg()  
          
        # 스캔 데이터에서 가장 가까운 점을 기반으로 간단한 위치 추정  
        min_dist = min(self.last_scan.ranges)  
        min_idx = self.last_scan.ranges.index(min_dist)  
          
        # 각도 계산  
        angle = self.last_scan.angle_min + min_idx * self.last_scan.angle_increment  
          
        # 위치 계산 (라이다 좌표계)  
        pose.pose.position.x = min_dist * math.cos(angle)  
        pose.pose.position.y = min_dist * math.sin(angle)  
        pose.pose.position.z = 0.0  
          
        self.pose_pub.publish(pose)  
  
def main(args=None):  
    rclpy.init(args=args)  
    node = SimpleScanVisualizer()  
      
    try:  
        rclpy.spin(node)  
    except KeyboardInterrupt:  
        pass  
    finally:  
        node.destroy_node()  
        rclpy.shutdown()  
  
if __name__ == '__main__':  
    main()