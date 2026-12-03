# agent-optimizer-walkthrough
Tech SHOT: Agent Optimizer in Microsoft Foundry - live HTML presentation + demo

## Start everything (one click)

Double-click **`Start-Demo.cmd`**. It checks your Azure sign-in (and opens a browser login if needed), starts the live-status backend in a minimized window, and opens the deck. Close the "Agent Optimizer demo backend" window when you're done.

## Open the deck only

```powershell
Start-Process .\deck\index.html
```

`←` back, `→` forward, or use the ‹ › buttons bottom right.

The deck is generated from the reusable skill in `.github/skills/html-synthwave-deck`.
