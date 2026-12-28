# Local credentials

This repository is public. No credential belongs in a tracked file.

## Meta AI Agent Bridge (`DevAgentSettings.asset`)

`unity-quest/Assets/Resources/DevAgentSettings.asset` is git-ignored. The Meta XR SDK creates the file
when the Editor opens the project and writes the access token of this computer into it, on every start. There is
nothing to fill in. In a fresh clone the AI Assistant panel of the Immersive Debugger is off; switch it on under
Project Settings > Meta XR > Immersive Debugger.

## Your own values

`secrets.local.*` is git-ignored and is the place for notes such as passwords of the lab machines. The scripts in
`robotstudio/` take the controller login from `GOFA_USER` and `GOFA_PASS`; without them they use the ABB default login
from the public manual.

## Check

`sh tools/check-secrets.sh --install` once per clone. Commits and pushes with a filled token field are then refused.
