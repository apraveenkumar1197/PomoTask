# Pomotask My Day for Windows

Open the **Pomotask My Day** desktop shortcut or run `wscript.exe //B //NoLogo "windows-widget\Launch My Day.js"` from the repository root. Sign in with your Pomotask username and password the first time. The widget reads its API URL from `EXPO_PUBLIC_API_BASE_URL_MS1` in `react-native/.env` when it opens and when you sign in.

The panel shows the same open items as Pomotask's **My Day**, including tasks from Points. It refreshes every 15 seconds while signed in.

Drag the **My Day** header to move the panel. Press **Alt+F4** while the panel is focused to close it.

The **Pomotask My Day** shortcut in the Windows Startup folder uses `wscript.exe` and **Launch My Day.js** to open the panel without console windows when you sign in to Windows. You can disable automatic startup by removing that shortcut.

The widget saves its position and uses Windows data protection to encrypt its access and refresh tokens in `%LOCALAPPDATA%\Pomotask\MyDayWidget.session`. It restores the session for the same Windows account and API URL when opened from a shortcut, command, or Windows Startup. Your password is only used during sign-in.

The refresh token expires 30 days after sign-in. Automatic renewal requires a Pomotask server with the `auth/refresh` endpoint. Close the widget and delete the session file to forget a saved sign-in.

The widget uses Windows PowerShell 5.1 and WPF. For a console with startup errors visible, run the following from the repository root.

```powershell
powershell.exe -NoProfile -STA -ExecutionPolicy RemoteSigned -File .\windows-widget\MyDay.ps1
```
