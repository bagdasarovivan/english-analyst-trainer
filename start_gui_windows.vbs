Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)

' Prefer pythonw from venv if it exists, else system pythonw
Dim venvPythonw
venvPythonw = ".venv\Scripts\pythonw.exe"

If CreateObject("Scripting.FileSystemObject").FileExists(venvPythonw) Then
  WshShell.Run """" & venvPythonw & """ launcher_gui.py", 0
Else
  ' Fallback: system pythonw
  WshShell.Run "pythonw launcher_gui.py", 0
End If
