# Demonstration evidence

No live screenshots, video, or successful navigation result have been captured.
The Windows checkout passed the static checks listed in the [run guide](../testbed_navigation/README.md#verification-record).
Capture the following on the same Ubuntu/Humble run, with the checked-out commit
(`git rev-parse HEAD`), ROS distribution, and goal coordinates recorded alongside the images.

| Capture | What should be visible |
| --- | --- |
| 01-gazebo.png | The Testbed robot in the supplied playground, simulation unpaused |
| 02-map.png | RViz fixed frame map; Testbed Map display reports OK |
| 03-localization.png | Robot and scan aligned with map walls after 2D Pose Estimate. Add a PoseWithCovariance display on /amcl_pose if desired |
| 04-goal.png | Goal set in free space, global path from the localized robot |
| 05-navigation.png | Robot at a later position and final action result from the same goal |

Record a short clip if available. Show the initial pose, the submitted goal,
the robot following its plan, and the terminal result. Include a route past an
obstacle for collision avoidance. Retain an abort message if a run fails.
Use the CLI goal in the run guide when you need a feedback/result transcript.
Update this page with relative links to the actual files and the observed result
before submitting.
