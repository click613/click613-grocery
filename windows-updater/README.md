# Click613 Grocery Prices — Windows Daily Updater ($0/month)

Runs on your own Windows 10/11 computer using your already-installed Google Chrome or Microsoft Edge browser and your home/office internet connection, pushing fresh prices for all **22 Self Point kosher grocery stores** straight into `click613/click613-grocery` (`state` branch).

GitHub Actions continues to refresh all the other 40+ stores, rebuild all 11 area pages + the Click613 WhatsApp bot data, and deploy live every morning at 3:37 AM ET — completely on its own at **$0/month**, with no Tab usage needed.

## Easiest 1-Line Install (Windows PowerShell)

1. Press **Windows key**, type **PowerShell**, and open **Windows PowerShell**.
2. Paste this single line and press **Enter**:

```powershell
irm https://raw.githubusercontent.com/click613/click613-grocery/main/windows-updater/bootstrap.ps1 | iex
```

*(Or download the repo ZIP from GitHub, unzip it, open the `windows-updater` folder, and double-click **`Install.bat`**.)*

## What Setup Does (Takes ~60 Seconds)

1. Installs **Node.js LTS** automatically if you don't already have it.
2. Installs the tiny browser connector (`playwright-core`) — uses your existing Chrome or Edge (no big download).
3. Opens GitHub's token page so you can create one fine-grained token limited only to `click613/click613-grocery` (`Contents: Read and write` + `Actions: Read and write`), verifies it live, and saves it locally on your PC in `%LOCALAPPDATA%\Click613Grocery\token.txt`.
4. Adds a **Windows Scheduled Task** (`Click613GroceryUpdater`) for **Sunday–Friday at 2:45 AM** (never Shabbos):
   - If your PC is awake at 2:45 AM, it pushes fresh files right before GitHub's 3:37 AM ET full rebuild.
   - If your laptop was asleep at 2:45 AM, Windows automatically runs it quietly in the background when you wake it in the morning, pushes all 22 stores, and triggers GitHub to rebuild all 11 live sites within ~5 minutes.
   - Built-in Shabbos guard skips Saturday and Friday afternoon (after 3:00 PM ET) automatically.

## Handy Files (`%LOCALAPPDATA%\Click613Grocery\app\`)

- **`Run-Now.bat`** — Double-click anytime to refresh all 22 stores and rebuild live immediately.
- **`Uninstall.bat`** — Double-click anytime to remove the scheduled task and local saved token cleanly.
- **Log file** — `%LOCALAPPDATA%\Click613Grocery\sync.log`
