Unicode true
Name "Bose Control"
OutFile "${OUTPUT}"
Icon "${ICON}"
RequestExecutionLevel user
SilentInstall silent
AutoCloseWindow true
SetCompressor /SOLID lzma
ManifestDPIAware true
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Bose Control"
VIAddVersionKey "FileDescription" "Bose Control portable desktop app"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Bose Control contributors (MIT)"
!include "FileFunc.nsh"

Section
    InitPluginsDir
    SetOutPath "$PLUGINSDIR"
    File /r "${PAYLOAD}/*"
    ${GetParameters} $0
    StrCmp $0 "--parallels" relay
    StrCmp $0 "--smoke-test" launch
    StrCpy $0 ""
    Goto launch
    relay:
        StrCpy $0 '--parallels "$EXEDIR"'
    launch:
    ClearErrors
    ExecWait '"$PLUGINSDIR\runtime\pythonw.exe" -I -B "$PLUGINSDIR\desktop\app.py" $0' $1
    IfErrors failed
    StrCmp $1 0 done
    failed:
        StrCmp $0 "--smoke-test" +2
        MessageBox MB_ICONSTOP "Bose Control could not start. Check that you are using 64-bit Windows."
        SetErrorLevel 1
    done:
    SetOutPath "$TEMP"
SectionEnd
