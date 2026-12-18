"""Small built-in Russian and English translation catalogue."""

TEXT = {
    "en": {
        "app_title": "Taploom · Mouse workflows",
        "tagline": "Small, repeatable actions. Clear control, always.",
        "status_ready": "Ready",
        "status_running": "Automation is running",
        "status_paused": "Paused",
        "status_completed": "Completed",
        "status_error": "Error",
        "click_setup": "Click setup",
        "mouse_button": "Mouse button",
        "left": "Left",
        "right": "Right",
        "middle": "Middle",
        "click_type": "Click type",
        "single": "Single click",
        "double": "Double click",
        "interval": "Interval (ms)",
        "repeats": "Number of repeats",
        "infinite": "Repeat until stopped",
        "infinite_warning": (
            "Continuous mode has no automatic end. "
            "Keep the emergency stop hotkey handy."
        ),
        "start": "Start",
        "stop": "Stop",
        "pause": "Pause",
        "resume": "Resume",
        "hotkeys": "Global hotkeys",
        "toggle_hotkey": "Start / stop",
        "emergency_hotkey": "Emergency stop",
        "hotkey_hint": (
            "Use combinations such as ctrl+alt+space. "
            "Changes are applied immediately when the new keys can be registered."
        ),
        "sequence": "Click sequence",
        "record": "Record clicks",
        "finish_record": "Finish recording",
        "sequence_name": "Sequence name",
        "save_sequence": "Save sequence",
        "saved_sequences": "Saved sequences",
        "load": "Load",
        "play": "Play once",
        "rename": "Rename",
        "delete": "Delete",
        "no_sequence": "No saved sequences",
        "record_hint": (
            "Recording captures mouse button and screen coordinates while you work. "
            "Start it deliberately, then finish to review and save."
        ),
        "recording": "Recording clicks — finish recording to stop",
        "recorded": "Recorded {count} clicks",
        "no_clicks": "No clicks were recorded.",
        "record_limit_reached": "Recording reached the safety limit of {count} clicks.",
        "save_name_prompt": "Name this sequence:",
        "rename_prompt": "New sequence name:",
        "delete_confirm": "Delete this saved sequence? This cannot be undone.",
        "infinite_confirm_title": "Start continuous automation?",
        "infinite_confirm": (
            "Taploom will keep clicking until you stop it. "
            "Continue only on a screen you are allowed to control."
        ),
        "hotkey_error": (
            "Could not register global hotkeys. "
            "Check accessibility permissions and key names."
        ),
        "recording_error": (
            "Could not start mouse recording. Check OS input permissions and try again."
        ),
        "scenario_error": "Could not load or save this sequence.",
        "runner_error": "Automation failed. Check system permissions and the log file.",
        "running_overlay": "TAPLOOM IS RUNNING · {hotkey} TO STOP",
        "progress": "{done} clicks",
        "progress_of": "{done} / {total} clicks",
        "screen_skip": (
            "Some recorded points are outside the current screen layout "
            "and were skipped safely."
        ),
        "log_notice": (
            "Only technical error categories are logged. "
            "Click coordinates and sequence contents are never written to logs."
        ),
        "tray_tip": "Taploom is active",
        "recording_title": "Recording",
        "cancel": "Cancel",
        "ok": "OK",
        "language": "Language",
        "ui_scale": "Interface scale",
        "settings_saved": "Settings are saved locally.",
    },
    "ru": {
        "app_title": "Taploom · Сценарии мыши",
        "tagline": "Повторяй действия. Сохраняй контроль.",
        "status_ready": "Готово",
        "status_running": "Автоматизация выполняется",
        "status_paused": "Приостановлено",
        "status_completed": "Завершено",
        "status_error": "Ошибка",
        "click_setup": "Настройка клика",
        "mouse_button": "Кнопка мыши",
        "left": "Левая",
        "right": "Правая",
        "middle": "Средняя",
        "click_type": "Тип клика",
        "single": "Одиночный",
        "double": "Двойной",
        "interval": "Интервал (мс)",
        "repeats": "Количество повторов",
        "infinite": "Повторять до остановки",
        "infinite_warning": (
            "В непрерывном режиме нет автоматического завершения. "
            "Держи горячую клавишу аварийной остановки под рукой."
        ),
        "start": "Запустить",
        "stop": "Остановить",
        "pause": "Пауза",
        "resume": "Продолжить",
        "hotkeys": "Глобальные клавиши",
        "toggle_hotkey": "Запуск / остановка",
        "emergency_hotkey": "Аварийная остановка",
        "hotkey_hint": (
            "Используй сочетания, например ctrl+alt+space. "
            "Новые сочетания применяются сразу после успешной регистрации."
        ),
        "sequence": "Последовательность кликов",
        "record": "Записать клики",
        "finish_record": "Завершить запись",
        "sequence_name": "Название сценария",
        "save_sequence": "Сохранить сценарий",
        "saved_sequences": "Сохранённые сценарии",
        "load": "Загрузить",
        "play": "Воспроизвести",
        "rename": "Переименовать",
        "delete": "Удалить",
        "no_sequence": "Нет сохранённых сценариев",
        "record_hint": (
            "Запись сохраняет кнопки мыши и координаты экрана. "
            "Запусти её вручную, затем заверши, чтобы проверить и сохранить результат."
        ),
        "recording": "Идёт запись кликов — нажми «Завершить запись»",
        "recorded": "Записано кликов: {count}",
        "no_clicks": "Клики не были записаны.",
        "record_limit_reached": "Достигнут безопасный лимит записи: {count} кликов.",
        "save_name_prompt": "Название последовательности:",
        "rename_prompt": "Новое название:",
        "delete_confirm": "Удалить сохранённый сценарий? Это действие нельзя отменить.",
        "infinite_confirm_title": "Запустить непрерывную автоматизацию?",
        "infinite_confirm": (
            "Taploom будет выполнять клики, пока ты не остановишь процесс. "
            "Продолжай только на экране, которым имеешь право управлять."
        ),
        "hotkey_error": (
            "Не удалось зарегистрировать глобальные клавиши. "
            "Проверь разрешения и названия клавиш."
        ),
        "recording_error": (
            "Не удалось начать запись мыши. Проверь системные разрешения и попробуй снова."
        ),
        "scenario_error": "Не удалось загрузить или сохранить сценарий.",
        "runner_error": "Ошибка автоматизации. Проверь системные разрешения и журнал.",
        "running_overlay": "TAPLOOM РАБОТАЕТ · {hotkey} — СТОП",
        "progress": "Кликов: {done}",
        "progress_of": "Кликов: {done} / {total}",
        "screen_skip": (
            "Некоторые записанные точки оказались за пределами текущих экранов "
            "и были безопасно пропущены."
        ),
        "log_notice": (
            "В журнал попадают только технические категории ошибок. "
            "Координаты и содержимое сценариев не записываются."
        ),
        "tray_tip": "Taploom выполняет автоматизацию",
        "recording_title": "Запись",
        "cancel": "Отмена",
        "ok": "ОК",
        "language": "Язык",
        "ui_scale": "Масштаб интерфейса",
        "settings_saved": "Настройки сохранены локально.",
    },
}


def tr(language: str, key: str, **values: object) -> str:
    catalogue = TEXT.get(language, TEXT["en"])
    template = catalogue.get(key, TEXT["en"].get(key, key))
    return template.format(**values)
