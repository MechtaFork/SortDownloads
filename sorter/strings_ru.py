"""Русский словарь: английский текст из кода -> русский. Места `{0}` - те же."""

RU = {
    "Folder not found: {0}":
        "Папка не найдена: {0}",
    "Folder: {0}":
        "Папка: {0}",
    "Files to move: {0}\n":
        "Найдено к перемещению: {0}\n",
    "Undo log: {0}":
        "Лог отмены: {0}",
    "\n(preview only - nothing was moved; add --apply to move the files)":
        "\n(режим показа - ничего не перемещено; добавь --apply чтобы применить)",
    "Downloads Sorter":
        "Сортировщик загрузок",
    "folder to sort (taken from config.json by default)":
        "папка для сортировки (по умолчанию из config.json)",
    "really move the files":
        "реально перемещать файлы",
    "command line mode, no window":
        "режим командной строки без окна",
    "3D model files (3mf/obj/stl/gcode) go to a separate folder (by default - as set in the window)":
        "файлы 3D-моделей (3mf/obj/stl/gcode) -> внешняя папка All_3d (по умолчанию - как настроено в окне)",
    "re-sort: also check what is already sorted into the program's folders (other folders are never touched)":
        "переразложить: проверить заново и то, что уже разложено по папкам программы (чужие папки не трогаются)",
    "config.json: the Downloads folder is not set.":
        "config.json: папка загрузок не указана.",
    "the folder path is not set":
        "путь к папке не указан",
    'the path contains the character "{0}", which the file system does not allow in names, so no folder can be created there':
        "в пути есть символ «{0}», которого файловая система в имени не разрешает - по такому пути не создать ни папки",
    'the path "{0}" is incomplete: it names neither a drive nor a folder':
        "путь «{0}» неполный - по нему не видно ни диска, ни папки",
    "folder name":
        "имя папки",
    "this is a path, not a {0}":
        "это путь, а не {0}",
    'this is not a {0}: the file system does not allow the character "{1}" in names, so the folder cannot be created':
        "это не {0}: символ «{1}» файловая система в имени не разрешает, папка не создастся",
    "this is not a {0}: the file system cuts off trailing spaces and dots, so the folder would get a different name":
        "это не {0}: хвостовые пробелы и точки файловая система отрезает, и папка получится другая",
    "this is not a {0}: the file system keeps a space at the edge of a name, so there would be a second folder that looks the same":
        "это не {0}: пробел по краю имени файловая система сохранит, и папка получится отдельная, а на вид та же самая",
    "{0}: cannot be read ({1}). The file was skipped.":
        "{0}: не читается ({1}). Файл пропущен.",
    "{0}: a JSON object was expected. The file was skipped.":
        "{0}: ожидался объект JSON. Файл пропущен.",
    "config.json: external_3d is not an object. The 3D setting was reset.":
        "config.json: external_3d - не объект. Настройка 3D сброшена.",
    "config.json: external_3d.extensions is not a list. The default list is used: ":
        "config.json: external_3d.extensions - не список. Взят список по умолчанию: ",
    "config.json: external_3d.extensions has no usable extension. The default list is used: ":
        "config.json: external_3d.extensions - ни одного пригодного расширения. Взят список по умолчанию: ",
    "config.json: external_3d.path is not a string. The 3D folder path was reset.":
        "config.json: external_3d.path - не строка. Путь к папке 3D сброшен.",
    'config.json: external_3d.enabled is not true or false but "{0}". The separate 3D folder is off.':
        "config.json: external_3d.enabled - не «да/нет», а «{0}». Вынос 3D выключен.",
    "config.json: the separate 3D folder is on, but {0}. Models will go to the usual categories.":
        "config.json: вынос 3D включён, но {0}. Модели поедут в обычные категории.",
    "{0}: {1} is not an object. The section was skipped.":
        "{0}: {1} - не объект. Раздел пропущен.",
    '{0}: {1} → "{2}" - {3}. Skipped.':
        "{0}: {1} → «{2}» - {3}. Пропущено.",
    '{0}: {1} → "{2}" is not a list. Skipped.':
        "{0}: {1} → «{2}» - не список. Пропущено.",
    '{0}: {1} → "{2}": an empty string instead of a keyword. It matches every file, so it was skipped.':
        "{0}: {1} → «{2}»: пустая строка вместо слова. Она подходит к любому файлу - пропущена.",
    '{0}: {1} → "{2}": the expression "{3}" cannot be parsed ({4}). Skipped.':
        "{0}: {1} → «{2}»: выражение «{3}» не разбирается ({4}). Пропущено.",
    '{0}: the entry "{1}" is not a string. Skipped.':
        "{0}: запись «{1}» - не строка. Пропущена.",
    '{0}: "{1}" → no category is given. Such an entry decides nothing. Skipped.':
        "{0}: «{1}» → категория не названа. Такая запись ничего не решает. Пропущена.",
    "category":
        "категория",
    '{0}: "{1}" → "{2}" - {3}. Skipped.':
        "{0}: «{1}» → «{2}» - {3}. Пропущено.",
    "{0}: {1} is not a list. The section was skipped.":
        "{0}: {1} - не список. Раздел пропущен.",
    '{0}: managed_folders → "{1}" has a space at the edge. Such a name never matches a real folder':
        "{0}: managed_folders → «{1}» написана с пробелом по краю. С настоящей папкой такое имя не совпадёт никогда",
    ' - "{0}" is used.':
        " - взято «{0}».",
    ", and nothing is left without it. Skipped.":
        ", и срезать нечего. Пропущено.",
    '{0}: {1} is not a string. "{2}" is used.':
        "{0}: {1} - не строка. Взято «{2}».",
    '{0}: {1} - {2}. "{3}" is used.':
        "{0}: {1} - {2}. Взято «{3}».",
    " and {0} more":
        " и ещё {0}",
    '{0}: rules that lead to the fallback category "{1}" were skipped ({2}: {3}{4}). Such a rule decides nothing: without it the file goes to "{1}" anyway, and with it the file never reaches a new category. Remove them from the file to stop seeing this message.':
        "{0}: правила в запасную категорию «{1}» пропущены ({2} шт.: {3}{4}). Такое правило ничего не решает - без него файл уедет в «{1}» сам, - а в новую категорию не пускает никогда. Убери их из файла, чтобы сообщение больше не появлялось.",
    "{0}: a rule for an exact name disagrees with a pattern ({1}): {2}{3}. The pattern recognises such a file by its name, but the rule is stronger and sends it to another category. If you meant it, all is well; if not, remove the rule and the pattern will decide.":
        "{0}: ручное правило спорит с шаблоном ({1} шт.): {2}{3}. Шаблон узнаёт такой файл по имени наверняка, а правило стоит выше и уводит его в другую категорию. Если так и задумано - всё в порядке; если нет, убери правило, и файл поедет по шаблону.",
    '{0}: managed_folders is empty, so the program considers no folder its own. "Re-sort old files" will not go beyond the top of Downloads, and emptied folders will stay.':
        "{0}: managed_folders пуст - своей программа не считает ни одну папку. «Переразложить старое» дальше корня загрузок не пойдёт, и опустевшие папки останутся лежать.",
    "listed":
        "указан",
    "type":
        "тип",
    '{0}: {1} "{2}" is not {3} in managed_folders. Files will be sorted into it, but "Re-sort old files" will not enter this folder again and will not remove it when it is empty.':
        "{0}: {1} «{2}» не {3} в managed_folders. Файлы в неё разложатся, но «Переразложить старое» в эту папку больше не зайдёт и пустой её не уберёт.",
    '{0}: the extension "{1}" is listed both in the type "{2}" and in "{3}". Only the first one works: "{2}".':
        "{0}: расширение «{1}» названо и в типе «{2}», и в «{3}». Работает только первый - «{2}».",
    "{0}: until the file is repaired, the window will not write settings into it, so that its contents are not replaced with nothing. Fix it in an editor or delete it, and the program will create a new one.":
        "{0}: пока файл не починят, окно не будет писать в него настройки - иначе то, что в нём лежит, заменится на пустое. Поправь его в редакторе или удали, и программа создаст новый.",
    "{0} The default folder is used: {1}":
        "{0} Взята папка по умолчанию: {1}",
    "{0}: the rules inside it no longer work, they are read from {1} ({2}). The lines were left as they are: move your changes to {1}, otherwise they will not apply.":
        "{0}: правила внутри него больше не действуют - они читаются из {1} ({2}). Строки оставлены как есть: свои правки перенеси в {1}, иначе они не применятся.",
    "rules":
        "правила",
    " There is no {0} next to the settings.":
        " Файла {0} рядом с настройками нет.",
    'There is not a single sorting rule: no categories, no patterns, no rules for exact names. Every file will go to "{0}".':
        "Правил раскладки нет ни одного: ни категорий, ни шаблонов, ни ручных правил. Все файлы уедут в «{0}».",
    '{0}: type_map is empty, so file types cannot be told apart. Every file will go to "Category/{1}".':
        "{0}: type_map пуст - тип файла определять нечем. Все файлы лягут в «Категория/{1}», без разбора по типам.",
    'the folder "{0}" cannot be created: a file is in its place: {1}. Rename or remove it, and the file will move.':
        "папку «{0}» не создать - этот путь занят файлом: {1}. Переименуй или убери его, и файл переедет.",
    "no such file: {0}":
        "нет файла: {0}",
    '"{0}" already exists there, saved as "{1}"':
        "в цели уже есть «{0}», положили как «{1}»",
    "the undo log cannot be read: {0}":
        "журнал отмены не читается: {0}",
    "nothing to return: the file is no longer here":
        "возвращать нечего: файла тут больше нет",
    'the folder "{0}" is in its place, a later sort created it. Undo that sort first, and the file will return.':
        "путь занят папкой «{0}» - её создала сортировка, сделанная позже. Отмени сначала её, и файл вернётся на место.",
    'the place is taken, returned as "{0}"':
        "путь занят, вернули как «{0}»",
    "{0}: the undo log cannot be read ({1}). This sort is not in the history and cannot be undone from here.":
        "{0}: журнал отмены не читается ({1}). Эта сортировка в историю не попала, и отменить её отсюда нельзя.",
    "a list of moves was expected":
        "ожидался список перемещений",
    "the undo log could not be updated ({0}). The files are back, but this sort will stay in the history as if it was not undone. Do not undo it again.":
        "журнал отмены не переписан ({0}). Файлы вернулись, но эта сортировка останется в истории как неоткатанная - отменять её второй раз не надо.",
    "Some settings could not be read":
        "Настройки прочитаны не полностью",
    "The rules were read, a few things to know":
        "Правила прочитаны, кое-что стоит знать",
    "\n…and {0} more":
        "\n…и ещё {0}",
    "Also worth knowing:\n":
        "Заодно вот что стоит знать:\n",
    "The program has started, but files may be sorted wrongly.":
        "Программа запустилась, но раскладка может быть неверной.",
    "Sorting is not affected, the program has already taken it into account.":
        "Раскладку это не ломает - программа уже всё учла.",
    "Find files":
        "Найти файлы",
    "not built":
        "не строили",
    "no folder":
        "нет папки",
    "empty":
        "пусто",
    "Folder not found":
        "Папка не найдена",
    "The folder shown in the window does not exist, so there is nothing to move.\n\nCheck the path: the drive may be disconnected, or the folder was renamed or deleted.":
        "Папки, которую показывает окно, на диске нет - двигать нечего.\n\nПроверь путь: диск мог отключиться, флешку вынуть, а папку переименовать или удалить.",
    "Nothing to move":
        "Двигать нечего",
    'Everything is already in its place.\n\nIf you expected something else, turn on "Re-sort old files": it also checks the files sorted earlier.':
        "Всё уже лежит на своих местах.\n\nЕсли ждал другого - включи «Переразложить старое». Тогда проверятся заново и файлы, разложенные раньше.",
    "No plan yet":
        "Нет плана",
    'Press "{0}" first.':
        "Сначала нажми «{0}».",
    "Done, with remarks":
        "Готово с оговорками",
    "Done":
        "Готово",
    "Moved: {0}, errors: {1}":
        "Перемещено: {0}, ошибок: {1}",
    "Did not move:\n":
        "Не переехали:\n",
    "Saved under another name:\n":
        "Легли под другим именем:\n",
    "This sort cannot be undone: the undo log was not written ({0}).":
        "Отменить эту сортировку не выйдет: журнал отмены не записан ({0}).",
    "Changes made in the window are not applied. Until the file is repaired or deleted, the window will not write into it, so that they are not replaced with nothing.":
        "Правки из окна не применены; пока файл не починят или не удалят, окно не будет в него писать - иначе они заменились бы пустыми.",
    '{0}: the category "{1}" was removed, and with it {2} patterns and {3} rules from overrides.json.':
        "{0}: категория «{1}» удалена - вместе с ней сняты шаблоны ({2}) и ручные правила из overrides.json ({3}).",
    "{0}: rules for files were skipped, their categories no longer exist ({1}: {2}).":
        "{0}: правила для файлов пропущены - их категории больше нет ({1} шт.: {2}).",
    "{0}: cannot be read ({1}). {2}":
        "{0}: не читается ({1}). {2}",
    "{0}: a JSON object was expected. {1}":
        "{0}: ожидался объект JSON. {1}",
    "{0}: unknown version {1}, the file was written by a newer program. {2}":
        "{0}: версия {1} незнакома - файл записан более новой программой. {2}",
    "{0}: unusable entries were skipped ({1}).":
        "{0}: негодные записи пропущены ({1}).",
    'There is no category "{0}".':
        "Категории «{0}» нет.",
    "The category name is empty.":
        "Имя категории пустое.",
    "category name":
        "имя категории",
    '"{0}" is the fallback category: everything unrecognised goes there anyway.':
        "«{0}» - запасная категория: туда и так попадает всё неопознанное.",
    'The category "{0}" already exists.':
        "Категория «{0}» уже есть.",
    "The new name is the same as the old one.":
        "Новое имя совпадает со старым.",
    '"{0}" is the last category. Without it every file would go to "{1}".':
        "«{0}» - последняя категория. Без неё все файлы уедут в «{1}».",
    "A keyword shorter than {0} characters would match almost any name.":
        "Слово короче {0} знаков: подстрокой оно зацепит почти любое имя.",
    'The keyword "{0}" is already in "{1}".':
        "Слово «{0}» уже есть в «{1}».",
    'The keyword "{0}" is already in the category "{1}". Remove it from there first.':
        "Слово «{0}» уже есть в категории «{1}». Сначала убери его оттуда.",
    'There is no keyword "{1}" in "{0}".':
        "В «{0}» нет слова «{1}».",
    '"{0}" is the fallback category. A rule leading there decides nothing: the file goes to "{0}" anyway, and it would never reach a new category.':
        "«{0}» - запасная категория. Правило туда ничего не решает: без него файл уедет в «{0}» сам, а в новую категорию уже не попадёт никогда.",
    "The file name is empty.":
        "Имя файла пустое.",
    'There is no rule of yours for "{0}".':
        "Для «{0}» нет правила из окна.",
    "{0}: the folder could not be read ({1}). Its files are not in the plan.":
        "{0}: папку не удалось прочитать ({1}). Её файлы в план не попали - в этом прогоне программа про них не знает.",
    "by extension":
        "по расширению",
    "Models will go to the usual categories.":
        "Модели поедут в обычные категории.",
    "The 3D folder is not sorted.":
        "Папка 3D не разбирается.",
    "Separate 3D folder: {0}. {1}":
        "Вынос 3D: {0}. {1}",
    '"{0}"':
        "«{0}»",
    "your rule":
        "правило",
    "name pattern":
        "шаблон",
    "keyword":
        "слово",
    "keyword in the text":
        "слово в файле",
    "not recognised":
        "не опознан",
    "Type a name, a mask or a folder.":
        "Впиши имя, маску или папку.",
    'File names cannot contain the character "{0}".':
        "В именах файлов не бывает знака «{0}».",
    "This path leads nowhere. Write the full path to the folder.":
        "Этот путь никуда не ведёт. Впиши полный путь к папке.",
    '"{0}" is already in the list.':
        "«{0}» уже есть в списке.",
    "This is the folder being sorted. With it in the list nothing would ever be moved.":
        "Это сама папка, которую разбирает программа. С ней в списке не переехало бы ничего.",
    "this is not text":
        "это не текст",
    '{0}: the exclusion "{1}" does not work. {2}':
        "{0}: исключение «{1}» не работает. {2}",
    "There were no exclusions in {0}, so they were taken from its copy, {1}.":
        "В {0} исключений не было, взяты из его копии {1}.",
    "{0}: your exclusions could not be read and there is no copy of them. Moving files is off until the file is repaired or deleted, so that nothing you excluded is moved.":
        "{0}: твои исключения прочитать не вышло, и копии нет. Перенос файлов выключен, пока файл не починят или не удалят: иначе могло бы уехать то, что ты исключил.",
    "Your own exclusions were found in the rules and moved to the settings: {0}. Updates no longer erase them.":
        "В правилах нашлись твои исключения, они перенесены в настройки: {0}. Обновления их больше не сотрут.",
    "Until then the settings and your exclusions come from {0}, the copy of the last successful save.":
        "Пока настройки и исключения берутся из {0} - это копия последней удачной записи.",
    "Nothing was moved: the list of your exclusions could not be read, so the program does not know what must stay in place. Repair or delete config.json.":
        "Ничего не переехало: список твоих исключений не прочитался, и программа не знает, что трогать нельзя. Почини или удали config.json.",
    'stays here: it is under your exclusion "{0}"':
        "остался здесь: он под твоим исключением «{0}»",
    "Stayed in place, they are under your exclusions:\n":
        "Остались на месте, они под исключениями:\n",
    "Stay in place under your exclusions: {0}":
        "Остаются на месте под исключениями: {0}",
    "Sorting":
        "Разбор",
    "Exclusions":
        "Исключения",
    "Rules":
        "Правила",
    "History":
        "История",
    "Settings":
        "Настройки",
    "Help":
        "Справка",
    "Downloads\nSorter":
        "Сортировщик\nзагрузок",
    "Close the message":
        "Закрыть сообщение",
    "Folder to sort":
        "Папка для разбора",
    "Choose…":
        "Выбрать…",
    "Open the folder":
        "Открыть папку",
    "Re-sort old files":
        "Переразложить старое",
    "Also check what the program has already sorted, so that new rules\napply to old downloads. Other folders (unpacked archives, games,\nprojects) are never touched.":
        "Проверить и то, что программа уже разложила, чтобы новые правила\nподействовали на старые загрузки. Чужие папки (распакованные архивы,\nигры, проекты) не трогаются никогда.",
    "Open the list of exclusions":
        "Открыть список исключений",
    "What will move":
        "Что переедет",
    "File":
        "Файл",
    "Goes to":
        "Куда",
    "Why":
        "Почему",
    "Shows what would move and where. Moves nothing.":
        "Покажет, что и куда переедет. Ничего не двигает.",
    "Move":
        "Переместить",
    "Move {0} file|Move {0} files":
        "Переместить {0} файл|Переместить {0} файла|Переместить {0} файлов",
    "{0} file moved|{0} files moved":
        "Перемещён {0} файл|Перемещено {0} файла|Перемещено {0} файлов",
    "{0} file left out of this sort|{0} files left out of this sort":
        "Из разбора исключён {0} файл|Из разбора исключены {0} файла|Из разбора исключены {0} файлов",
    "{0} folder could not be read, its files are not in the list.|{0} folders could not be read, their files are not in the list.":
        "Не прочиталась {0} папка, её файлов в списке нет.|Не прочитались {0} папки, их файлов в списке нет.|Не прочитались {0} папок, их файлов в списке нет.",
    "Right-click a file to change where it goes or to leave it alone.":
        "Правая кнопка по файлу: выбрать другое место или не трогать его.",
    "{0} as {1}":
        "{0} под именем {1}",
    "Always put into":
        "Всегда класть в",
    "Remove my rule":
        "Убрать моё правило",
    "Never touch this file":
        "Не трогать этот файл",
    "Open its folder":
        "Открыть его папку",
    "Return the files":
        "Вернуть файлы",
    "Nothing moves without you":
        "Без тебя ничего не двигается",
    "Press \"Find files\" and look at the list. Files move only when you press \"Move\", and every move can be undone.":
        "Нажми «Найти файлы» и посмотри список. Файлы переедут, только когда нажмёшь «Переместить», и любой перенос можно вернуть.",
    "Start with new settings":
        "Начать с новых настроек",
    "New settings are saved":
        "Новые настройки записаны",
    "The damaged file is kept next to them as config.broken.json.":
        "Испорченный файл лежит рядом под именем config.broken.json.",
    "The settings were not saved":
        "Настройки не записались",
    "The folder did not open":
        "Папка не открылась",
    "The rule was not set":
        "Правило не поставлено",
    "The rules were not saved":
        "Правила не записались",
    "The exclusion list was not saved":
        "Список исключений не записался",
    "{0} cannot be read, and the window does not write over it so as not to erase your rules. Fix it in an editor or delete it and try again.":
        "{0} не читается, и окно не пишет поверх, чтобы не стереть твои правила. Поправь его в редакторе или удали и попробуй ещё раз.",
    "\"{0}\" is off the list":
        "«{0}» больше не в списке",
    "The next sort may move such files.":
        "Следующий разбор может переложить такие файлы.",
    "Put it back":
        "Вернуть в список",
    "\"{0}\" will stay in place":
        "«{0}» останется на месте",
    "Open the list":
        "Открыть список",
    "Files and folders from this list always stay where they are. Program updates never change the list.":
        "Файлы и папки из этого списка всегда остаются на своих местах. Обновления программы список не меняют.",
    "Name, mask or folder: report.pdf, *.iso, D:\\Projects\\":
        "Имя, маска или папка: отчёт.pdf, *.iso, D:\\Проекты\\",
    "New exclusion":
        "Новое исключение",
    "Add":
        "Добавить",
    "Choose files…":
        "Выбрать файлы…",
    "Choose a folder…":
        "Выбрать папку…",
    "Never touch":
        "Не трогать",
    "Remove from the list":
        "Убрать из списка",
    "Where it is":
        "Где лежит",
    "Files that stay in place":
        "Файлы, которые останутся на месте",
    "The list is empty":
        "Список пуст",
    "Type a name above, choose a file, or drop files and folders here.":
        "Впиши имя выше, выбери файл или перетащи сюда файлы и папки.",
    "Unfinished downloads and service files are skipped without any list: {0}.":
        "Недокачанное и служебные файлы пропускаются и без списка: {0}.",
    "No files match yet":
        "Пока ничего не подходит",
    "Covers {0} file right now|Covers {0} files right now":
        "Сейчас накрывает {0} файл|Сейчас накрывает {0} файла|Сейчас накрывает {0} файлов",
    "No such files now. The entry will work for the ones that appear later.":
        "Сейчас таких файлов нет. Запись сработает для тех, что появятся потом.",
    "Will stay in place with \"{0}\"":
        "Останутся на месте с «{0}»",
    "Stay in place because of \"{0}\"":
        "Остаются на месте из-за «{0}»",
    "top of the folder":
        "прямо в папке",
    "No such files right now.":
        "Сейчас таких файлов нет.",
    "Files to leave in place":
        "Файлы, которые не трогать",
    "Folder to leave in place":
        "Папка, которую не трогать",
    "Every sort is remembered. Choose one to see what moved, and return the files if you need to.":
        "Каждый разбор запоминается. Выбери нужный, посмотри, что переехало, и верни файлы, если надо.",
    "Earlier sorts":
        "Прошлые разборы",
    "Files of the chosen sort":
        "Файлы выбранного разбора",
    "When":
        "Когда",
    "Files":
        "Файлов",
    "Moved to":
        "Куда переехал",
    "Puts the files of the chosen sort back where they were":
        "Возвращает файлы выбранного разбора туда, где они лежали",
    "Nothing here yet":
        "Пока пусто",
    "Sorts of this folder will appear here.":
        "Здесь появятся разборы этой папки.",
    "Unreadable logs: {0}. That sort cannot be undone from here.|Unreadable logs: {0}. Those sorts cannot be undone from here.":
        "Не читается журналов: {0}. Этот разбор отсюда не вернуть.|Не читается журналов: {0}. Эти разборы отсюда не вернуть.|Не читается журналов: {0}. Эти разборы отсюда не вернуть.",
    "Not everything returned to its place":
        "Вернулось не всё",
    "{0} file is back in its place|{0} files are back in their places":
        "{0} файл снова на своём месте|{0} файла снова на своих местах|{0} файлов снова на своих местах",
    "The files could not be returned":
        "Вернуть файлы не вышло",
    "A file goes to the first category whose keyword is in its name. Higher in the list - stronger.":
        "Файл едет в первую категорию, чьё слово есть в его имени. Чем выше в списке, тем сильнее.",
    "Categories":
        "Категории",
    "Keywords":
        "Ключевые слова",
    "Keywords of \"{0}\"":
        "Слова категории «{0}»",
    "New keyword":
        "Новое слово",
    "Add keyword":
        "Добавить слово",
    "Remove keyword":
        "Убрать слово",
    "Undo the change":
        "Отменить правку",
    "New":
        "Новая",
    "New category":
        "Новая категория",
    "Category name:":
        "Имя категории:",
    "Rename the category":
        "Переименовать категорию",
    "New name:":
        "Новое имя:",
    "Remove the category":
        "Удалить категорию",
    "added by you, not shipped with the program":
        "добавлено тобой, а не пришло с программой",
    "Added by you, not shipped with the program":
        "Добавлено тобой, а не пришло с программой",
    "Will take from the plan: {0} ({1}).":
        "Заберёт из плана: {0} ({1}).",
    "The plan has {0} file with this keyword, but it already goes there|The plan has {0} files with this keyword, but they already go there":
        "В плане {0} файл с этим словом, но едет он туда же|В плане {0} файла с этим словом, но куда они едут, не изменится|В плане {0} файлов с этим словом, но куда они едут, не изменится",
    "There are no such files in the current plan.":
        "В текущем плане таких файлов нет.",
    "3D models":
        "3D-модели",
    "Keep 3D models in a separate folder":
        "Держать 3D-модели в отдельной папке",
    "Folder for 3D models":
        "Папка для 3D-моделей",
    "Files {0} go there, each type into its own folder. While a folder is set, it is kept in order even with the box off; clear the field to stop that.":
        "Туда едут файлы {0}, каждый тип в свою папку. Пока папка указана, порядок в ней поддерживается и без галочки; чтобы это прекратить, очисти поле.",
    "Theme":
        "Вид",
    "As in Windows":
        "Как в Windows",
    "Light":
        "Светлый",
    "Dark":
        "Тёмный",
    "Language":
        "Язык",
    "Your files":
        "Твои файлы",
    "Settings, exclusions and your rules are kept here. Updates do not touch them.":
        "Здесь лежат настройки, исключения и твои правила. Обновления их не трогают.",
    "Downloads Sorter {0}":
        "Сортировщик загрузок {0}",
    "Free and open source. By MechtaFork.":
        "Бесплатно, код открыт. Автор - MechtaFork.",
    "Page on GitHub":
        "Страница на GitHub",
    "How to use":
        "Как пользоваться",
    "The program looks through your downloads and moves each file into a folder like Study \\ Documents: first the category, then the type of file.":
        "Программа просматривает загрузки и раскладывает файлы по папкам вида Study \\ Documents: сначала категория, потом тип файла.",
    "1. Check the folder at the top. Usually it is Downloads and there is nothing to change.":
        "1. Проверь папку сверху. Обычно это Загрузки, и менять ничего не надо.",
    "2. Press \"Find files\". You will see a list: what will move, where to, and why. Nothing has moved yet.":
        "2. Нажми «Найти файлы». Появится список: что переедет, куда и почему. Пока ничего не сдвинулось.",
    "3. If the list looks right, press \"Move\". If you change your mind, press \"Return the files\" in the message at the top, or do it later in History.":
        "3. Если список верный, нажми «Переместить». Передумаешь - нажми «Вернуть файлы» в сообщении сверху или сделай это позже в Истории.",
    "Right-click a file in the list to always put it into a category or to never touch it.":
        "Правой кнопкой по файлу в списке можно всегда класть его в нужную категорию или не трогать совсем.",
    "\"Re-sort old files\" also checks the files sorted earlier. Use it after changing the rules.":
        "«Переразложить старое» проверяет и то, что разложено раньше. Пригодится после правки правил.",
    "The program enters only its own category folders. Unpacked archives, games and projects in Downloads are never taken apart.":
        "Программа заходит только в свои папки категорий. Распакованные архивы, игры и проекты в Загрузках она не разбирает никогда.",
    "Everything on this list stays where it is: an ordinary sort, a re-sort of old files and returning files all skip it.":
        "Всё из этого списка остаётся на месте: его обходят и обычный разбор, и переразбор старого, и возврат файлов.",
    "report.pdf - a file or a folder with exactly this name. *.iso - every file with this ending. Backup*.zip - names that begin with Backup and end with .zip. The star stands for any characters, the question mark for one.":
        "отчёт.pdf - файл или папка ровно с таким именем. *.iso - все файлы с таким окончанием. Backup*.zip - имена, которые начинаются на Backup и кончаются на .zip. Звёздочка - любые знаки, вопросительный знак - один.",
    "Projects\\ - a folder with everything inside. The slash at the end means a folder. You can also write the full path: D:\\Projects\\.":
        "Проекты\\ - папка со всем, что внутри. Косая черта в конце означает папку. Можно вписать и полный путь: D:\\Проекты\\.",
    "While you type, the files the entry covers right now are shown on the right. You can also choose files, choose a folder, or drop them onto the page.":
        "Пока пишешь, рядом видно, какие файлы накрывает запись прямо сейчас. Ещё можно выбрать файлы, выбрать папку или перетащить их на страницу.",
    "New files are not put into an excluded folder either.":
        "Новые файлы в исключённую папку тоже не кладутся.",
    "The list is kept in your settings (config.json), and there is a copy next to it. Program updates do not touch it.":
        "Список хранится в твоих настройках (config.json), рядом лежит копия. Обновления программы его не трогают.",
    "A category is a folder and a list of keywords. If a keyword is part of the file name, the file goes to that category. The category higher in the list wins.":
        "Категория - это папка и список слов. Если слово есть в имени файла, файл едет в эту категорию. Побеждает та, что выше в списке.",
    "While you type a new keyword, the page shows how many files of the current list it will take.":
        "Пока пишешь новое слово, видно, сколько файлов из текущего списка оно заберёт.",
    "Changes are saved at once. \"Undo the change\" goes one step back.":
        "Правки записываются сразу. «Отменить правку» возвращает на шаг назад.",
    "Files the program could not recognise go to Others.":
        "Файлы, которые программа не узнала, едут в Others.",
    "Every sort is kept here with the list of its files. \"Return the files\" puts them back where they were.":
        "Здесь хранится каждый разбор со списком файлов. «Вернуть файлы» кладёт их туда, где они лежали.",
    "If you sorted several times, return the latest sort first.":
        "Если разборов было несколько, возвращай сначала последний.",
    "A file that is under an exclusion now stays in place even when you return the rest.":
        "Файл, который сейчас под исключением, останется на месте, даже если вернуть остальные.",
    "3D models can go to a separate folder, each type into its own subfolder.":
        "3D-модели можно складывать в отдельную папку, каждый тип в свою.",
    "The window can be light, dark, or the same as Windows. The language changes at once, without a restart.":
        "Окно бывает светлым, тёмным или как в Windows. Язык меняется сразу, без перезапуска.",
    "Keyboard":
        "Клавиши",
    "Command line":
        "Командная строка",
    "Сортировщик.exe --cli shows the plan without the window. --apply moves the files, --deep also checks the files sorted earlier, --path D:\\Folder sorts another folder. Exclusions work there as well.":
        "Сортировщик.exe --cli показывает план без окна. --apply переносит файлы, --deep проверяет и разложенное раньше, --path D:\\Папка разбирает другую папку. Исключения действуют и там.",
    "Common questions":
        "Частые вопросы",
    "A file goes to the wrong place. Right-click it in the list and choose the category, or add a keyword in Rules.":
        "Файл едет не туда. Нажми на него правой кнопкой в списке и выбери категорию или добавь слово в Правилах.",
    "A file must not move. Right-click it and choose \"Never touch this file\", or add it in Exclusions.":
        "Файл нельзя двигать. Нажми на него правой кнопкой и выбери «Не трогать этот файл» или добавь его в Исключениях.",
    "\"Move\" is off. Press \"Find files\" first; if the list is empty, everything is already in its place.":
        "«Переместить» не нажимается. Сначала нажми «Найти файлы»; если список пуст, всё уже на своих местах.",
    "Can files be lost? No: the program only moves files and never overwrites. If the name is taken, the file is saved as \"name (1)\".":
        "Могут ли файлы пропасть? Нет: программа только переносит и ничего не затирает. Если имя занято, файл ляжет как «имя (1)».",
    "The settings file is damaged. The program takes your settings and exclusions from the copy and says so. If there is no copy either, it moves nothing until you decide what to do.":
        "Файл настроек испорчен. Программа возьмёт настройки и исключения из копии и скажет об этом. Если нет и копии, она ничего не двигает, пока ты не решишь, что делать.",
    "Move the files from the list":
        "Перенести файлы из списка",
    "Return the files of the sort just made":
        "Вернуть файлы последнего разбора",
    "Choose the folder to sort":
        "Выбрать папку для разбора",
    "Help for the open page":
        "Справка по открытой странице",
    "Remove the chosen exclusion":
        "Убрать выбранное исключение",
    "Nothing to return":
        "Возвращать нечего",
    "This sort is no longer in History.":
        "Этого разбора уже нет в Истории.",
}
