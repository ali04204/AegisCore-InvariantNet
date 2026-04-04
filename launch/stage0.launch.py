from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='aegiscore_stage0',
            executable='controller_node',
            name='controller_node',
            output='screen'
        ),
        Node(
            package='aegiscore_stage0',
            executable='attacker_node',
            name='attacker_node',
            output='screen',
            parameters=[{'mode': 'spike'}]
        ),
        Node(
            package='aegiscore_stage0',
            executable='aegis_gate_node',
            name='aegis_gate_node',
            output='screen'
        ),
        Node(
            package='aegiscore_stage0',
            executable='driver_proxy_node',
            name='driver_proxy_node',
            output='screen'
        ),
        Node(
            package='aegiscore_stage0',
            executable='logger_node',
            name='logger_node',
            output='screen'
        ),
    ])
