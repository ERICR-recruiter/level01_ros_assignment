# ROS 2 Navigation Assignment

## Overview

This repository contains my implementation of the ROS 2 navigation assignment, based on the original project. The work involved debugging the existing packages, porting the simulation from Gazebo Classic to Ignition Gazebo 6.18.0, and setting up the navigation stack using ROS 2 Nav2.

The objective was to get the robot spawned in simulation, establish localisation, configure the navigation stack, and enable autonomous navigation using Nav2.

## Implementation

The work involved the following:

- **Initial Debugging:** Examined the existing packages, identified configuration issues and resolved errors that prevented the simulation and associated ROS 2 components from working as expected.
- **Gazebo Migration:** Ported the existing simulation packages from Gazebo Classic to Ignition Gazebo 6.18.0, replacing the relevant plugins and adapting the robot description and simulation configuration.
- **Localisation:** Configured the localisation pipeline using AMCL and the provided map.
- **Navigation:** Set up the individual Nav2 components, including the planner server, controller server, behaviour tree navigator, and associated lifecycle management.
- **Costmap Configuration:** Configured the global and local costmaps, including their layers, obstacle sources, inflation parameters, and robot footprint.
- **Navigation Tuning:** Tested navigation in simulation and adjusted parameters to improve path planning, obstacle avoidance, and overall navigation behaviour.

## Challenges and Learnings

One of the more time-consuming parts of the assignment was debugging the existing packages and getting the initial simulation environment working as expected.

Porting the packages from Gazebo Classic to Ignition Gazebo 6.18.0 was another time-consuming task. Although the migration itself was not particularly difficult conceptually, identifying the equivalent plugins, understanding their configurations, and making the necessary changes across the packages took a fair amount of time.

Another learning curve was understanding how to bring up the individual components of the Nav2 stack independently. Figuring out the correct startup sequence, required parameters, dependencies, lifecycle transitions, and how the different components interact required going through the ROS 2 and Nav2 documentation extensively.

A significant part of the debugging process also involved understanding what was actually causing navigation failures. Getting the robot to plan a path was one thing; getting it to follow that path reliably in simulation was another. Issues with obstacle clearance, costmap configuration, and the robot attempting to navigate too close to wall boundaries required repeated testing and parameter tuning.

In particular, tuning the global and local costmaps helped me better understand how inflation, obstacle marking, clearing, and robot footprint configuration influence the planner and controller. It also highlighted how seemingly small configuration changes can have a noticeable impact on navigation performance.

Overall, the assignment provided a good opportunity to understand Nav2 beyond simply launching the complete navigation stack, while also gaining practical experience with Gazebo migration, ROS 2 configuration, and debugging autonomous navigation.

## Acknowledgements

A big thank you to the original developers and contributors for putting together the assignment and providing the initial simulation environment and package structure.

The provided project served as a useful starting point, and working through the migration and navigation implementation was a valuable learning experience. I appreciate the effort that went into creating the assignment and making it available for others to learn from.