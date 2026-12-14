' Desktop Monster launcher: starts monster_main.py with pythonw (no console window).
' Python lookup order: .venv in this folder -> miniconda3 -> anaconda3 -> py launcher (pyw) -> pythonw on PATH
Dim shell, fso, scriptDir, home, candidates, c, pythonPath
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = scriptDir
home = shell.ExpandEnvironmentStrings("%USERPROFILE%")

candidates = Array( _
    scriptDir & "\.venv\Scripts\pythonw.exe", _
    home & "\miniconda3\pythonw.exe", _
    home & "\anaconda3\pythonw.exe", _
    shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Launcher\pyw.exe", _
    shell.ExpandEnvironmentStrings("%WINDIR%") & "\pyw.exe")

pythonPath = "pythonw.exe"
For Each c In candidates
    If fso.FileExists(c) Then
        pythonPath = c
        Exit For
    End If
Next

shell.Run Chr(34) & pythonPath & Chr(34) & " " & Chr(34) & scriptDir & "\monster_main.py" & Chr(34), 0, False
