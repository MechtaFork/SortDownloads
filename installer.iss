#define Version "5.0.1"
; Проверка установки поверх (tools/check_update.py) собирает этот же файл с /DTestBuild: другой AppId,
; без записи в реестр, без ярлыков - настоящую установку на этом компьютере она не задевает.
#ifdef TestBuild
  #define Id "SortDownloads-update-test"
#else
  ; До 5.0 AppId не был назван и равнялся AppName. Менять его нельзя: обновление встанет рядом.
  #define Id "Сортировщик загрузок"
#endif

[Setup]
AppId={#Id}
AppName={cm:AppTitle}
AppVersion={#Version}
AppPublisher=MechtaFork
AppPublisherURL=https://github.com/MechtaFork/SortDownloads
DefaultDirName={autopf}\{cm:AppTitle}
DefaultGroupName={cm:AppTitle}
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Сортировщик.exe
OutputDir=release
; Латиницей: GitHub выкидывает кириллицу из имён файлов выпуска (у 4.1.0 остались
; «-Setup.exe» и «-portable.zip»).
#ifdef TestBuild
OutputBaseFilename=test-{#Version}-setup
Uninstallable=no
CreateUninstallRegKey=no
#else
OutputBaseFilename=SortProgramm-{#Version}-setup
#endif
SetupIconFile=icon.ico
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Если старая версия запущена, она держит Сортировщик.exe и обновление «поверх»
; падает с «DeleteFile код 5». Restart Manager сам находит процесс по файловому
; дескриптору (кириллица в имени не мешает) и force принудительно его завершает.
CloseApplications=force
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[CustomMessages]
en.AppTitle=Downloads Sorter
ru.AppTitle=Сортировщик загрузок
en.DesktopIcon=Create a desktop shortcut
ru.DesktopIcon=Создать ярлык на рабочем столе
en.More=Additional:
ru.More=Дополнительно:
en.Start=Start Downloads Sorter
ru.Start=Запустить Сортировщик загрузок

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:More}"

[Files]
Source: "dist\Сортировщик.exe"; DestDir: "{app}"; Flags: ignoreversion
; Правила раскладки поставляет программа, и новые должны доехать до уже установленной копии. Но старый
; rules.json не затираем: в нём бывает вписанное руками (исключение ClaudeMem*.zip пропадало так дважды).
; Новые ложатся рядом, программа при запуске забирает своё из старых и ставит новые сама (sorter/settings.py).
Source: "rules.json"; DestDir: "{app}"; DestName: "rules.update.json"; Flags: ignoreversion
; config.json, config.backup.json, overrides.json и my_rules.json принадлежат человеку, установщик их не
; поставляет и не трогает. Первый запуск без config.json - обычное дело (Config.load).
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion

#ifndef TestBuild
[Icons]
Name: "{group}\{cm:AppTitle}"; Filename: "{app}\Сортировщик.exe"; IconFilename: "{app}\icon.ico"
Name: "{userdesktop}\{cm:AppTitle}"; Filename: "{app}\Сортировщик.exe"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[UninstallDelete]
Type: files; Name: "{app}\rules.json"
Type: files; Name: "{app}\rules.previous.json"
Type: files; Name: "{app}\rules.update.json"
#endif

[Run]
Filename: "{app}\Сортировщик.exe"; Description: "{cm:Start}"; Flags: nowait postinstall skipifsilent
