# Security

## Reporting

Please report problems that could move a robot unexpectedly or expose credentials privately, through
[Report a vulnerability](https://github.com/eliasbitsch/MetaMove/security/advisories/new), not as a public issue. You get
an answer within two weeks. Only the latest version is maintained.

## What to know before you use it

- **The network is trusted.** rosbridge (9090), the ROS-TCP endpoint (10000) and EGM (UDP) have no login and no
  encryption. Whoever reaches them can move the robot. Use a separate network and do not forward these ports.
- **No certified safety.** Distance scaling and command guard are software on an ordinary PC and a consumer headset. Keep
  SafeMove, enabling device and emergency stop in place.
- **Credentials** for the controller stay in the ignored file `secrets.local.env`. Change ABB's default password on your
  controller.
