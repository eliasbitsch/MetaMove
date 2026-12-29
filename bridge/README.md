# EGM bridge

The process between ROS and the OmniCore controller. It runs next to the ROS container, not inside it: WSL2 does not
deliver incoming UDP reliably to Linux programs.

| Path | Contents |
|---|---|
| [`egm-bridge/`](egm-bridge/) | The bridge, its command guard and operator tools |
| [`egm-mock/`](egm-mock/) | `egm.proto`, the generated Python module, and an EGM echo server for tests without a robot |
