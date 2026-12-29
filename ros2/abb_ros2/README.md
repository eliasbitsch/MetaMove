# abb_resources

Only `abb_resources` (shared xacro colours and materials) of
[PickNikRobotics/abb_ros2](https://github.com/PickNikRobotics/abb_ros2) is kept here, because the GoFa
description includes it. Licence: Apache-2.0, see [LICENSE](LICENSE).

The C++ driver stack (`abb_hardware_interface`, `abb_rws_client`, `abb_libegm`, `abb_librws`,
`abb_egm_rws_managers`) was never part of the running MetaMove chain - the EGM link is
[`bridge/egm-bridge`](../../bridge/egm-bridge) - and was removed. For a `ros2_control` driver use the upstream
repository.
