# Local credentials

The repository is public. No credential belongs in a tracked file.

**Robot controller.** Copy `secrets.example.env` to `secrets.local.env` and enter user and password of your controller.
The tools read them from there or from the environment (`GOFA_USER`, `GOFA_PASS`). There is no built-in default.

**Meta XR SDK.** On every start of the editor the SDK creates `unity-quest/Assets/Resources/DevAgentSettings.asset`, which
is ignored by git. For a player build it writes an access token and the network address of your PC into it.
`Assets/MetaMove/Editor/StripDevAgentToken.cs` removes both before they reach the APK. Keep it when you copy the build
script.

**Check.** `sh tools/check-secrets.sh --install` once per clone adds a git hook that refuses commits with known kinds of
credentials. The CI scans every push with gitleaks.
