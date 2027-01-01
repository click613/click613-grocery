Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
appDir = fso.GetParentFolderName(WScript.ScriptFullName)
dataDir = fso.GetParentFolderName(appDir)
caFile = dataDir & "\windows-roots.pem"
If fso.FileExists(caFile) Then WshShell.Environment("Process")("NODE_EXTRA_CA_CERTS") = caFile
WshShell.CurrentDirectory = appDir
nodeExe = "node.exe"
If fso.FileExists("C:\Program Files\nodejs\node.exe") Then nodeExe = "C:\Program Files\nodejs\node.exe"
WshShell.Run """" & nodeExe & """ """ & appDir & "\sync.mjs""", 0, False
