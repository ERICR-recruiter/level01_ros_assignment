cmake_minimum_required(VERSION 3.8)
project(testbed_navigation)

find_package(ament_cmake REQUIRED)

# Only launch/config/BT files - nothing to compile.
install(
  DIRECTORY launch config behavior_trees rviz
  DESTINATION share/${PROJECT_NAME}/
)

ament_package()
