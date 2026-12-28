# Local credentials

This repository is public. No credential belongs in a tracked file.

## Meta AI Agent Bridge (`DevAgentSettings.asset`)

`accessToken` in `unity-quest/Assets/Resources/DevAgentSettings.asset` stays empty. There is nothing to
fill in: the Meta XR SDK creates the token itself on first use, keeps it in the EditorPrefs of your user and
only inserts it while building. If a build is interrupted, the value can remain in the file; discard it with
`git checkout -- unity-quest/Assets/Resources/DevAgentSettings.asset`.

## Your own values

`secrets.local.*` is git-ignored and is the place for notes such as passwords of the lab machines. The scripts in
`robotstudio/` take the controller login from `GOFA_USER` and `GOFA_PASS`; without them they use the ABB default login
from the public manual.

## Check

`sh tools/check-secrets.sh --install` once per clone. Commits and pushes with a filled token field are then refused.
