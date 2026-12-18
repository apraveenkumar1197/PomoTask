var shell = new ActiveXObject("WScript.Shell");
var files = new ActiveXObject("Scripting.FileSystemObject");
var folder = files.GetParentFolderName(WScript.ScriptFullName);
var script = files.BuildPath(folder, "MyDay.ps1");
var powershell = shell.ExpandEnvironmentStrings("%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe");

shell.Run('"' + powershell + '" -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "' +
    script + '"', 0, false);
