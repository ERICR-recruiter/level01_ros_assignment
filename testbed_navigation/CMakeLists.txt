cmake_minimum_required(VERSION 3.8)
project(testbed_navigation)

# Pure data + Python package: this project installs launch files, parameter
# files, a behavior tree, an RViz configuration and one helper script. There is
# no compiled code, so ament_cmake is only used for the install rules and the
# ament index that makes `ros2 launch testbed_navigation ...` work.
find_package(ament_cmake REQUIRED)

# Everything resolved at runtime through FindPackageShare() /
# get_package_share_directory() has to be installed below share/<package>,
# otherwise it only exists inside the source tree and `ros2 launch` fails after
# a clean build.
install(
  DIRECTORY
    launch
    config
    behavior_trees
    rviz
  DESTINATION share/${PROJECT_NAME}
)

# `ros2 run testbed_navigation send_goals` installs into lib/<package>.
install(
  PROGRAMS
    scripts/send_goals.py
  DESTINATION lib/${PROJECT_NAME}
)

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  find_package(launch_testing_ament_cmake REQUIRED)

  # Static checks: install rules, package manifests, parameter files, geometry.
  # They need no simulator and finish in well under a second.
  ament_add_pytest_test(static test/static)

  # Runtime check: brings up map_server and the navigation servers, replaces
  # AMCL/Gazebo with two static transforms, then asks the planner for a path.
  # No Gazebo required.
  add_launch_test(
    test/runtime/test_navigation_stack.py
    TIMEOUT 180
  )
endif()

ament_package()
