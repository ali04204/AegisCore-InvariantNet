from setuptools import find_packages, setup
from glob import glob
import os

package_name = 'aegiscore_stage0'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name],
        ),
        (
            'share/' + package_name,
            ['package.xml'],
        ),
        (
            os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py'),
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='muhammadali',
    maintainer_email='muhammadali.shah@mail.utoronto.ca',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'controller_node = aegiscore_stage0.controller_node:main',
            'attacker_node = aegiscore_stage0.attacker_node:main',
            'aegis_gate_node = aegiscore_stage0.aegis_gate_node:main',
            'driver_proxy_node = aegiscore_stage0.driver_proxy_node:main',
            'logger_node = aegiscore_stage0.logger_node:main',
        ],
    },
)
