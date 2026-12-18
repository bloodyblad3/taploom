"""Taploom's PySide6 desktop window."""

from __future__ import annotations

import logging
import re

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from taploom.core.config import AppConfig, ConfigStore
from taploom.core.hotkeys import validate_hotkey_pair
from taploom.core.models import (
    ClickAction,
    ClickKind,
    ClickSettings,
    MouseButton,
    RunState,
    Scenario,
    ScreenRect,
)
from taploom.core.recorder import ClickRecorder
from taploom.core.runner import ExecutionEngine, InputBackend
from taploom.core.scenarios import ScenarioStore
from taploom.system.hotkey_manager import GlobalHotkeyManager
from taploom.system.input_backend import PynputInputBackend, PynputRecorderFactory, ScreenLayout
from taploom.ui.i18n import tr

logger = logging.getLogger(__name__)


class UiBridge(QObject):
    state_changed = Signal(object, object)
    progress_changed = Signal(int, object)
    toggle_requested = Signal()
    emergency_stop_requested = Signal()


class RunningPill(QWidget):
    """A small, click-through always-on-top indicator while automation is active."""

    def __init__(self) -> None:
        flags = (
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        super().__init__(None, flags)
        self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus, True)
        self.label = QLabel()
        self.label.setStyleSheet(
            "color: white; font-weight: 700; padding: 10px 16px; "
            "background: #b42336; border-radius: 12px;"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.label)
        self.hide()

    def show_message(self, message: str) -> None:
        self.label.setText(message)
        self.adjustSize()
        application = QGuiApplication.instance()
        screen = application.primaryScreen() if application is not None else None
        if screen is not None:
            geometry = screen.availableGeometry()
            self.move(geometry.right() - self.width() - 24, geometry.top() + 24)
        self.show()
        self.raise_()


class MainWindow(QMainWindow):
    def __init__(
        self,
        config_store: ConfigStore | None = None,
        scenario_store: ScenarioStore | None = None,
        input_backend: InputBackend | None = None,
        hotkey_manager: GlobalHotkeyManager | None = None,
        recorder_listener_factory: object | None = None,
    ) -> None:
        super().__init__()
        self.config_store = config_store or ConfigStore()
        self.config = self.config_store.load()
        self.scenario_store = scenario_store or ScenarioStore()
        self.screen_layout = ScreenLayout()
        self._connected_screen_ids: set[int] = set()
        self._window_bounds = ScreenRect(0, 0, 0, 0)
        self._update_screen_layout()
        self.bridge = UiBridge()
        self.bridge.state_changed.connect(self._on_state_changed)
        self.bridge.progress_changed.connect(self._on_progress_changed)
        self.bridge.toggle_requested.connect(self._toggle_automation)
        self.bridge.emergency_stop_requested.connect(self._emergency_stop)
        self._loaded_scenario: Scenario | None = None
        self._recorded_actions: tuple[ClickAction, ...] = ()
        self._recorder: ClickRecorder | None = None
        self._hotkey_manager = hotkey_manager or GlobalHotkeyManager()
        self._pill = RunningPill()

        backend = input_backend
        if backend is None:
            try:
                backend = PynputInputBackend(self.screen_layout)
            except RuntimeError:
                backend = _UnavailableBackend()
        self.engine = ExecutionEngine(
            backend,
            on_state=lambda state, message: self.bridge.state_changed.emit(state, message),
            on_progress=lambda done, total: self.bridge.progress_changed.emit(done, total),
        )
        try:
            self._recorder = ClickRecorder(
                recorder_listener_factory or PynputRecorderFactory(),
                ignore_point=self._point_inside_window,
            )
        except Exception as exc:
            logger.error("Recorder initialization failed (%s)", type(exc).__name__)

        self._build_ui()
        self._update_screen_layout()
        self._load_config_into_controls()
        self._refresh_scenarios()
        self._refresh_hotkeys(show_error=False)
        self._refresh_screen_timer = QTimer(self)
        self._refresh_screen_timer.timeout.connect(self._update_screen_layout)
        self._refresh_screen_timer.start(1500)
        application = QGuiApplication.instance()
        if application is not None:
            application.screenAdded.connect(self._update_screen_layout)
            application.screenRemoved.connect(self._update_screen_layout)
        self._apply_status(RunState.READY, None)

    def _build_ui(self) -> None:
        self.setWindowTitle(tr(self.config.language, "app_title"))
        self.setMinimumSize(820, 760)
        self.resize(960, 820)
        self._base_style_sheet = (
            """
            QMainWindow, QWidget#root {
                background: #101522; color: #e9edf5; font-family: 'Segoe UI', sans-serif;
            }
            QFrame#card { background: #192235; border: 1px solid #293750; border-radius: 16px; }
            QLabel#brand { color: #f7f9fc; font-size: 25px; font-weight: 800; letter-spacing: 1px; }
            QLabel#subtitle { color: #aab6ca; font-size: 12px; }
            QLabel#section { color: #dfe7f4; font-size: 14px; font-weight: 700; }
            QLabel#muted { color: #9eabc0; }
            QLabel#status { color: #c7f0d3; font-size: 16px; font-weight: 700; }
            QLineEdit, QSpinBox, QComboBox {
                background: #111a2a; color: #f2f5fa; border: 1px solid #3a4a66;
                border-radius: 8px; padding: 8px; min-height: 20px;
            }
            QComboBox::drop-down { border: 0; width: 24px; }
            QSpinBox::up-button, QSpinBox::down-button { width: 18px; }
            QCheckBox { spacing: 9px; color: #e6ecf5; }
            QCheckBox::indicator { width: 17px; height: 17px; }
            QPushButton {
                background: #283750; color: #eff4fb; border: 1px solid #425574;
                border-radius: 9px; padding: 9px 14px; font-weight: 600;
            }
            QPushButton:hover { background: #334664; }
            QPushButton:disabled { background: #202a3a; color: #71809a; border-color: #2c394d; }
            QPushButton#primary { background: #5d70e8; border-color: #7183f0; color: white; }
            QPushButton#primary:hover { background: #6d7df0; }
            QPushButton#danger { background: #8f2b3c; border-color: #b44457; color: white; }
            QPushButton#danger:hover { background: #a73347; }
            QProgressBar {
                border: 0; border-radius: 4px; background: #101827; height: 7px;
                text-align: center;
            }
            QProgressBar::chunk { background: #7183f0; border-radius: 4px; }
            QToolTip { color: #f7f9fc; background: #202c40; border: 1px solid #52637f; }
            """
        )
        self.setStyleSheet(self._base_style_sheet)
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main = QVBoxLayout(root)
        main.setContentsMargins(24, 20, 24, 22)
        main.setSpacing(14)

        header = QHBoxLayout()
        brand_col = QVBoxLayout()
        self.brand_label = QLabel("TAPLOOM")
        self.brand_label.setObjectName("brand")
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("subtitle")
        brand_col.addWidget(self.brand_label)
        brand_col.addWidget(self.subtitle_label)
        header.addLayout(brand_col)
        header.addStretch(1)
        self.language_combo = QComboBox()
        self.language_combo.addItem("English", "en")
        self.language_combo.addItem("Русский", "ru")
        self.language_combo.setAccessibleName("Language")
        self.language_combo.currentIndexChanged.connect(self._change_language)
        header.addWidget(self.language_combo)
        self.zoom_label = QLabel()
        self.zoom_label.setObjectName("muted")
        header.addWidget(self.zoom_label)
        self.zoom_combo = QComboBox()
        for percent in (80, 90, 100, 110, 125, 150):
            self.zoom_combo.addItem(f"{percent}%", percent)
        self.zoom_combo.currentIndexChanged.connect(self._on_zoom_changed)
        header.addWidget(self.zoom_combo)
        main.addLayout(header)

        status_card, status_layout = self._card()
        status_top = QHBoxLayout()
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #46c17b; font-size: 20px;")
        self.status_label = QLabel()
        self.status_label.setObjectName("status")
        self.progress_label = QLabel()
        self.progress_label.setObjectName("muted")
        status_top.addWidget(self.status_dot)
        status_top.addWidget(self.status_label)
        status_top.addStretch(1)
        status_top.addWidget(self.progress_label)
        status_layout.addLayout(status_top)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        status_layout.addWidget(self.progress_bar)
        controls = QHBoxLayout()
        self.start_button = QPushButton()
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self._toggle_automation)
        self.pause_button = QPushButton()
        self.pause_button.clicked.connect(self._toggle_pause)
        self.stop_button = QPushButton()
        self.stop_button.setObjectName("danger")
        self.stop_button.clicked.connect(self.engine.stop)
        controls.addWidget(self.start_button)
        controls.addWidget(self.pause_button)
        controls.addWidget(self.stop_button)
        status_layout.addLayout(controls)
        main.addWidget(status_card)

        panels = QHBoxLayout()
        panels.setSpacing(14)

        click_card, click_layout = self._card()
        self.click_heading = QLabel()
        self.click_heading.setObjectName("section")
        click_layout.addWidget(self.click_heading)
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)
        self.button_combo = QComboBox()
        self.button_combo.addItem("Left", "left")
        self.button_combo.addItem("Right", "right")
        self.button_combo.addItem("Middle", "middle")
        self.kind_combo = QComboBox()
        self.kind_combo.addItem("Single click", "single")
        self.kind_combo.addItem("Double click", "double")
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(25, 60_000)
        self.interval_spin.setSingleStep(25)
        self.interval_spin.setSuffix(" ms")
        self.repeats_spin = QSpinBox()
        self.repeats_spin.setRange(1, 1_000_000)
        form.addRow(self._field_label("mouse_button"), self.button_combo)
        form.addRow(self._field_label("click_type"), self.kind_combo)
        form.addRow(self._field_label("interval"), self.interval_spin)
        form.addRow(self._field_label("repeats"), self.repeats_spin)
        click_layout.addLayout(form)
        self.infinite_check = QCheckBox()
        self.infinite_check.toggled.connect(self._on_infinite_toggled)
        click_layout.addWidget(self.infinite_check)
        self.infinite_warning = QLabel()
        self.infinite_warning.setWordWrap(True)
        self.infinite_warning.setStyleSheet("color: #f3bf70; font-size: 11px;")
        click_layout.addWidget(self.infinite_warning)
        panels.addWidget(click_card, 3)

        hotkey_card, hotkey_layout = self._card()
        self.hotkey_heading = QLabel()
        self.hotkey_heading.setObjectName("section")
        hotkey_layout.addWidget(self.hotkey_heading)
        hotkey_form = QFormLayout()
        self.toggle_hotkey_edit = QLineEdit()
        self.emergency_hotkey_edit = QLineEdit()
        hotkey_form.addRow(self._field_label("toggle_hotkey"), self.toggle_hotkey_edit)
        hotkey_form.addRow(self._field_label("emergency_hotkey"), self.emergency_hotkey_edit)
        hotkey_layout.addLayout(hotkey_form)
        self.hotkey_hint_label = QLabel()
        self.hotkey_hint_label.setObjectName("muted")
        self.hotkey_hint_label.setWordWrap(True)
        hotkey_layout.addWidget(self.hotkey_hint_label)
        hotkey_layout.addStretch(1)
        panels.addWidget(hotkey_card, 2)
        main.addLayout(panels)

        sequence_card, sequence_layout = self._card()
        self.sequence_heading = QLabel()
        self.sequence_heading.setObjectName("section")
        sequence_layout.addWidget(self.sequence_heading)
        self.record_hint_label = QLabel()
        self.record_hint_label.setObjectName("muted")
        self.record_hint_label.setWordWrap(True)
        sequence_layout.addWidget(self.record_hint_label)
        sequence_actions = QHBoxLayout()
        self.record_button = QPushButton()
        self.record_button.clicked.connect(self._toggle_recording)
        self.save_sequence_button = QPushButton()
        self.save_sequence_button.clicked.connect(self._save_recording)
        sequence_actions.addWidget(self.record_button)
        sequence_actions.addWidget(self.save_sequence_button)
        sequence_actions.addStretch(1)
        sequence_layout.addLayout(sequence_actions)
        saved_row = QHBoxLayout()
        self.scenario_combo = QComboBox()
        self.scenario_combo.setMinimumWidth(160)
        self.scenario_combo.currentIndexChanged.connect(self._on_scenario_selection_changed)
        self.load_button = QPushButton()
        self.load_button.clicked.connect(self._load_selected_scenario)
        self.play_button = QPushButton()
        self.play_button.setObjectName("primary")
        self.play_button.clicked.connect(self._play_selected_scenario)
        self.rename_button = QPushButton()
        self.rename_button.clicked.connect(self._rename_selected_scenario)
        self.delete_button = QPushButton()
        self.delete_button.setObjectName("danger")
        self.delete_button.clicked.connect(self._delete_selected_scenario)
        saved_row.addWidget(self.scenario_combo, 2)
        saved_row.addWidget(self.load_button)
        saved_row.addWidget(self.play_button)
        saved_row.addWidget(self.rename_button)
        saved_row.addWidget(self.delete_button)
        sequence_layout.addLayout(saved_row)
        main.addWidget(sequence_card)

        self.footer_label = QLabel()
        self.footer_label.setObjectName("muted")
        self.footer_label.setWordWrap(True)
        main.addWidget(self.footer_label)

        for widget in (
            self.button_combo,
            self.kind_combo,
            self.interval_spin,
            self.repeats_spin,
            self.infinite_check,
            self.start_button,
            self.pause_button,
            self.stop_button,
            self.toggle_hotkey_edit,
            self.emergency_hotkey_edit,
            self.record_button,
            self.save_sequence_button,
            self.scenario_combo,
            self.load_button,
            self.play_button,
            self.rename_button,
            self.delete_button,
        ):
            widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.toggle_hotkey_edit.editingFinished.connect(self._refresh_hotkeys)
        self.emergency_hotkey_edit.editingFinished.connect(self._refresh_hotkeys)
        self._translate_widgets()

    def _card(self) -> tuple[QFrame, QVBoxLayout]:
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        return frame, layout

    def _field_label(self, key: str) -> QLabel:
        label = QLabel()
        label.setObjectName("muted")
        label.setProperty("translation_key", key)
        return label

    def _translate_widgets(self) -> None:
        lang = self.config.language
        self.button_combo.setProperty("language", lang)
        self.kind_combo.setProperty("language", lang)
        self.setWindowTitle(tr(lang, "app_title"))
        self.subtitle_label.setText(tr(lang, "tagline"))
        self.click_heading.setText(tr(lang, "click_setup"))
        self.hotkey_heading.setText(tr(lang, "hotkeys"))
        self.sequence_heading.setText(tr(lang, "sequence"))
        self.infinite_check.setText(tr(lang, "infinite"))
        self.infinite_warning.setText(tr(lang, "infinite_warning"))
        self.start_button.setText(tr(lang, "start"))
        self.stop_button.setText(tr(lang, "stop"))
        self.pause_button.setText(tr(lang, "pause"))
        self.hotkey_hint_label.setText(tr(lang, "hotkey_hint"))
        self.record_hint_label.setText(tr(lang, "record_hint"))
        if self._recorder is not None and self._recorder.is_recording:
            self.record_button.setText(tr(lang, "finish_record"))
        else:
            self.record_button.setText(tr(lang, "record"))
        self.save_sequence_button.setText(tr(lang, "save_sequence"))
        self.load_button.setText(tr(lang, "load"))
        self.play_button.setText(tr(lang, "play"))
        self.rename_button.setText(tr(lang, "rename"))
        self.delete_button.setText(tr(lang, "delete"))
        self.zoom_label.setText(tr(lang, "ui_scale"))
        self.zoom_combo.setAccessibleName(tr(lang, "ui_scale"))
        self.language_combo.setAccessibleName(tr(lang, "language"))
        self.button_combo.setAccessibleName(tr(lang, "mouse_button"))
        self.kind_combo.setAccessibleName(tr(lang, "click_type"))
        self.interval_spin.setAccessibleName(tr(lang, "interval"))
        self.repeats_spin.setAccessibleName(tr(lang, "repeats"))
        self.toggle_hotkey_edit.setAccessibleName(tr(lang, "toggle_hotkey"))
        self.emergency_hotkey_edit.setAccessibleName(tr(lang, "emergency_hotkey"))
        self.scenario_combo.setAccessibleName(tr(lang, "saved_sequences"))
        self.footer_label.setText(tr(lang, "log_notice"))
        self.start_button.setAccessibleName(tr(lang, "start"))
        self.pause_button.setAccessibleName(tr(lang, "pause"))
        self.stop_button.setAccessibleName(tr(lang, "stop"))
        self.record_button.setAccessibleName(tr(lang, "record"))
        self.save_sequence_button.setAccessibleName(tr(lang, "save_sequence"))
        self.load_button.setAccessibleName(tr(lang, "load"))
        self.play_button.setAccessibleName(tr(lang, "play"))
        self.rename_button.setAccessibleName(tr(lang, "rename"))
        self.delete_button.setAccessibleName(tr(lang, "delete"))
        for label in self.findChildren(QLabel):
            key = label.property("translation_key")
            if key:
                label.setText(tr(lang, str(key)))
        self._translate_combo_items(
            self.button_combo,
            [("left", "left"), ("right", "right"), ("middle", "middle")],
            lang,
        )
        self._translate_combo_items(
            self.kind_combo, [("single", "single"), ("double", "double")], lang
        )
        self._refresh_scenarios()
        self._apply_status(self.engine.state, None)

    @staticmethod
    def _translate_combo_items(
        combo: QComboBox,
        entries: list[tuple[str, str]],
        language: str,
    ) -> None:
        current = combo.currentData()
        for index, (_value, key) in enumerate(entries):
            combo.setItemText(index, tr(language, key))
        if current is not None:
            combo.setCurrentIndex(max(0, combo.findData(current)))

    def _load_config_into_controls(self) -> None:
        self.language_combo.blockSignals(True)
        self.zoom_combo.blockSignals(True)
        self.button_combo.blockSignals(True)
        self.kind_combo.blockSignals(True)
        self.infinite_check.blockSignals(True)
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.config.language))
        self.zoom_combo.setCurrentIndex(self.zoom_combo.findData(self.config.zoom_percent))
        self.button_combo.setCurrentIndex(self.button_combo.findData(self.config.button))
        self.kind_combo.setCurrentIndex(self.kind_combo.findData(self.config.click_kind))
        self.interval_spin.setValue(self.config.interval_ms)
        self.repeats_spin.setValue(self.config.repeats)
        self.infinite_check.setChecked(self.config.infinite)
        self.toggle_hotkey_edit.setText(self.config.start_stop_hotkey)
        self.emergency_hotkey_edit.setText(self.config.emergency_stop_hotkey)
        self.language_combo.blockSignals(False)
        self.zoom_combo.blockSignals(False)
        self.button_combo.blockSignals(False)
        self.kind_combo.blockSignals(False)
        self.infinite_check.blockSignals(False)
        self.save_sequence_button.setEnabled(False)
        self._on_infinite_toggled(self.config.infinite)
        self._apply_zoom(save=False)
        self._translate_widgets()

    def _change_language(self, _index: int) -> None:
        language = self.language_combo.currentData()
        if language not in ("en", "ru"):
            return
        self.config = self._config_from_controls(language=language)
        self._save_config()
        self._translate_widgets()

    def _config_from_controls(self, language: str | None = None) -> AppConfig:
        return AppConfig(
            language=language or self.config.language,
            zoom_percent=int(self.zoom_combo.currentData()),
            interval_ms=self.interval_spin.value(),
            repeats=self.repeats_spin.value(),
            infinite=self.infinite_check.isChecked(),
            button=str(self.button_combo.currentData()),
            click_kind=str(self.kind_combo.currentData()),
            start_stop_hotkey=self.toggle_hotkey_edit.text().strip(),
            emergency_stop_hotkey=self.emergency_hotkey_edit.text().strip(),
        )

    def _on_zoom_changed(self, _index: int) -> None:
        self._apply_zoom(save=True)

    def _apply_zoom(self, save: bool) -> None:
        if not hasattr(self, "zoom_combo"):
            return
        percent = int(self.zoom_combo.currentData() or 100)
        factor = percent / 100
        scaled = re.sub(
            r"([0-9]+(?:\.[0-9]+)?)px",
            lambda match: f"{float(match.group(1)) * factor:g}px",
            self._base_style_sheet,
        )
        self.setStyleSheet(scaled)
        application = QApplication.instance()
        if application is not None:
            font = application.font()
            font.setPointSizeF(10.0 * factor)
            application.setFont(font)
        self.setMinimumSize(round(820 * factor), round(760 * factor))
        if save:
            self._save_config()

    def _save_config(self) -> None:
        try:
            config = self._config_from_controls()
            config.validate()
            self.config_store.save(config)
            self.config = config
        except (ValueError, OSError) as exc:
            logger.warning("Preferences were not saved (%s)", type(exc).__name__)

    def _on_infinite_toggled(self, checked: bool) -> None:
        self.repeats_spin.setEnabled(not checked)
        self.infinite_warning.setVisible(checked)

    def _refresh_hotkeys(self, show_error: bool = True) -> None:
        try:
            start, emergency = validate_hotkey_pair(
                self.toggle_hotkey_edit.text().strip(),
                self.emergency_hotkey_edit.text().strip(),
            )
            self._hotkey_manager.start(
                start,
                emergency,
                on_toggle=lambda: self.bridge.toggle_requested.emit(),
                on_emergency=lambda: self.bridge.emergency_stop_requested.emit(),
            )
            self._save_config()
            self.footer_label.setText(tr(self.config.language, "log_notice"))
        except (ValueError, RuntimeError) as exc:
            logger.warning("Hotkey registration failed (%s)", type(exc).__name__)
            self.footer_label.setText(tr(self.config.language, "hotkey_error"))
            if show_error:
                QMessageBox.warning(
                    self,
                    tr(self.config.language, "hotkeys"),
                    tr(self.config.language, "hotkey_error"),
                )

    def _toggle_automation(self) -> None:
        if self.engine.is_active:
            self.engine.stop()
            return
        settings = ClickSettings(
            interval_ms=self.interval_spin.value(),
            repeats=self.repeats_spin.value(),
            infinite=self.infinite_check.isChecked(),
            button=MouseButton(str(self.button_combo.currentData())),
            click_kind=ClickKind(str(self.kind_combo.currentData())),
        )
        try:
            settings.validate()
        except ValueError as exc:
            QMessageBox.warning(self, tr(self.config.language, "click_setup"), str(exc))
            return
        if settings.infinite:
            answer = QMessageBox.warning(
                self,
                tr(self.config.language, "infinite_confirm_title"),
                tr(self.config.language, "infinite_confirm"),
                QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Yes,
                QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._save_config()
        try:
            self.engine.start_clicking(settings)
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, tr(self.config.language, "status_error"), str(exc))

    def _toggle_pause(self) -> None:
        if self.engine.state == RunState.PAUSED:
            self.engine.resume()
        elif self.engine.state == RunState.RUNNING:
            self.engine.pause()

    def _emergency_stop(self) -> None:
        self.engine.stop()

    def _on_state_changed(self, state: RunState, message: object) -> None:
        self._apply_status(state, str(message) if message else None)

    def _apply_status(self, state: RunState, message: str | None) -> None:
        labels = {
            RunState.READY: ("status_ready", "#46c17b"),
            RunState.RUNNING: ("status_running", "#ef6a7b"),
            RunState.PAUSED: ("status_paused", "#e4b65c"),
            RunState.COMPLETED: ("status_completed", "#70a8ff"),
            RunState.ERROR: ("status_error", "#ff6878"),
        }
        key, color = labels[state]
        self.status_label.setText(tr(self.config.language, key))
        self.status_dot.setStyleSheet(f"color: {color}; font-size: 20px;")
        run_label = "stop" if state in (RunState.RUNNING, RunState.PAUSED) else "start"
        self.start_button.setText(tr(self.config.language, run_label))
        self.start_button.setAccessibleName(tr(self.config.language, run_label))
        pause_label = "resume" if state == RunState.PAUSED else "pause"
        self.pause_button.setText(tr(self.config.language, pause_label))
        self.pause_button.setAccessibleName(tr(self.config.language, pause_label))
        self.pause_button.setEnabled(state in (RunState.RUNNING, RunState.PAUSED))
        active = state in (RunState.RUNNING, RunState.PAUSED)
        self.stop_button.setEnabled(active)
        for widget in (
            self.button_combo,
            self.kind_combo,
            self.interval_spin,
            self.repeats_spin,
            self.infinite_check,
            self.toggle_hotkey_edit,
            self.emergency_hotkey_edit,
            self.record_button,
            self.save_sequence_button,
            self.scenario_combo,
            self.load_button,
            self.play_button,
            self.rename_button,
            self.delete_button,
        ):
            widget.setEnabled(not active)
        self.repeats_spin.setEnabled(not active and not self.infinite_check.isChecked())
        if active:
            hotkey = self.toggle_hotkey_edit.text().strip()
            self._pill.show_message(tr(self.config.language, "running_overlay", hotkey=hotkey))
        else:
            self._pill.hide()
            self._on_scenario_selection_changed(self.scenario_combo.currentIndex())
            self.save_sequence_button.setEnabled(bool(self._recorded_actions))
        if message:
            self.progress_label.setText(tr(self.config.language, "runner_error"))
        elif state == RunState.COMPLETED and self.engine.skipped_count:
            self.progress_label.setText(tr(self.config.language, "screen_skip"))
        elif state in (RunState.READY, RunState.COMPLETED):
            self.progress_label.setText("")
        if state in (RunState.READY, RunState.COMPLETED, RunState.ERROR):
            done, total = self.engine.progress
            if total:
                self.progress_bar.setRange(0, total)
                value = total if state == RunState.COMPLETED else min(total, done)
                self.progress_bar.setValue(value)
            else:
                self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(0)

    def _on_progress_changed(self, done: int, total: object) -> None:
        if total is None:
            self.progress_label.setText(tr(self.config.language, "progress", done=done))
            self.progress_bar.setRange(0, 0)
        else:
            total_int = int(total)
            self.progress_label.setText(
                tr(self.config.language, "progress_of", done=done, total=total_int)
            )
            self.progress_bar.setRange(0, max(1, total_int))
            self.progress_bar.setValue(done)

    def _toggle_recording(self) -> None:
        if self._recorder is None:
            self._recorder = ClickRecorder(
                PynputRecorderFactory(),
                ignore_point=self._point_inside_window,
            )
        if self._recorder.is_recording:
            actions = self._recorder.stop()
            self._recorded_actions = actions
            self.record_button.setText(tr(self.config.language, "record"))
            self.save_sequence_button.setEnabled(bool(actions))
            if self._recorder.limit_reached:
                message = tr(
                    self.config.language,
                    "record_limit_reached",
                    count=len(actions),
                )
            else:
                message_key = "recorded" if actions else "no_clicks"
                message = tr(self.config.language, message_key, count=len(actions))
            self.record_hint_label.setText(message)
            return
        if self.engine.is_active:
            QMessageBox.information(
                self,
                tr(self.config.language, "recording_title"),
                tr(self.config.language, "status_running"),
            )
            return
        try:
            self._recorder.start()
            self.record_button.setText(tr(self.config.language, "finish_record"))
            self.save_sequence_button.setEnabled(False)
            self.record_hint_label.setText(tr(self.config.language, "recording"))
        except Exception as exc:
            logger.error("Recording could not start (%s)", type(exc).__name__)
            QMessageBox.warning(
                self,
                tr(self.config.language, "recording_title"),
                tr(self.config.language, "recording_error"),
            )

    def _save_recording(self) -> None:
        if not self._recorded_actions:
            return
        name, accepted = QInputDialog.getText(
            self,
            tr(self.config.language, "save_sequence"),
            tr(self.config.language, "save_name_prompt"),
        )
        if not accepted:
            return
        try:
            scenario = Scenario(name=name.strip(), actions=self._recorded_actions)
            identifier = self.scenario_store.save(scenario)
            self._refresh_scenarios(select_id=identifier)
            self._loaded_scenario = scenario
            self.save_sequence_button.setEnabled(False)
        except (ValueError, OSError) as exc:
            logger.warning("Scenario save failed (%s)", type(exc).__name__)
            QMessageBox.warning(
                self,
                tr(self.config.language, "sequence"),
                tr(self.config.language, "scenario_error"),
            )

    def _refresh_scenarios(self, select_id: str | None = None) -> None:
        if not hasattr(self, "scenario_combo"):
            return
        current = select_id or self.scenario_combo.currentData()
        self.scenario_combo.blockSignals(True)
        self.scenario_combo.clear()
        self.scenario_combo.addItem(tr(self.config.language, "no_sequence"), None)
        for identifier, name in self.scenario_store.list():
            self.scenario_combo.addItem(name, identifier)
        selected = self.scenario_combo.findData(current)
        self.scenario_combo.setCurrentIndex(max(0, selected))
        self.scenario_combo.blockSignals(False)
        self._on_scenario_selection_changed(self.scenario_combo.currentIndex())

    def _selected_scenario_id(self) -> str | None:
        value = self.scenario_combo.currentData()
        return str(value) if value else None

    def _on_scenario_selection_changed(self, _index: int) -> None:
        available = self._selected_scenario_id() is not None and not self.engine.is_active
        for widget in (self.load_button, self.play_button, self.rename_button, self.delete_button):
            widget.setEnabled(available)

    def _load_selected_scenario(self) -> None:
        self._loaded_scenario = None
        identifier = self._selected_scenario_id()
        if identifier is None:
            return
        try:
            self._loaded_scenario = self.scenario_store.load(identifier)
            self.record_hint_label.setText(
                tr(
                    self.config.language,
                    "recorded",
                    count=len(self._loaded_scenario.actions),
                )
            )
        except (ValueError, OSError) as exc:
            logger.warning("Scenario load failed (%s)", type(exc).__name__)
            QMessageBox.warning(
                self,
                tr(self.config.language, "sequence"),
                tr(self.config.language, "scenario_error"),
            )

    def _play_selected_scenario(self) -> None:
        self._load_selected_scenario()
        if self._loaded_scenario is None:
            return
        if self.engine.is_active:
            QMessageBox.information(
                self,
                tr(self.config.language, "sequence"),
                tr(self.config.language, "status_running"),
            )
            return
        try:
            self.engine.start_scenario(self._loaded_scenario.actions)
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, tr(self.config.language, "status_error"), str(exc))

    def _rename_selected_scenario(self) -> None:
        identifier = self._selected_scenario_id()
        if identifier is None:
            return
        current = self.scenario_combo.currentText()
        name, accepted = QInputDialog.getText(
            self,
            tr(self.config.language, "rename"),
            tr(self.config.language, "rename_prompt"),
            text=current,
        )
        if accepted:
            try:
                self.scenario_store.rename(identifier, name)
                self._refresh_scenarios(select_id=identifier)
            except (ValueError, OSError) as exc:
                logger.warning("Scenario rename failed (%s)", type(exc).__name__)
                QMessageBox.warning(
                    self,
                    tr(self.config.language, "sequence"),
                    tr(self.config.language, "scenario_error"),
                )

    def _delete_selected_scenario(self) -> None:
        identifier = self._selected_scenario_id()
        if identifier is None:
            return
        answer = QMessageBox.question(
            self,
            tr(self.config.language, "delete"),
            tr(self.config.language, "delete_confirm"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Yes:
            try:
                self.scenario_store.delete(identifier)
                self._loaded_scenario = None
                self._refresh_scenarios()
            except (ValueError, OSError) as exc:
                logger.warning("Scenario deletion failed (%s)", type(exc).__name__)
                QMessageBox.warning(
                    self,
                    tr(self.config.language, "sequence"),
                    tr(self.config.language, "scenario_error"),
                )

    def _point_inside_window(self, x: int, y: int) -> bool:
        return self._window_bounds.contains(x, y)

    def _update_screen_layout(self) -> None:
        application = QGuiApplication.instance()
        screen_objects = application.screens() if application is not None else []
        for screen in screen_objects:
            screen_id = id(screen)
            if screen_id not in self._connected_screen_ids:
                screen.geometryChanged.connect(self._update_screen_layout)
                self._connected_screen_ids.add(screen_id)
        screens = tuple(
            ScreenRect(
                x=screen.geometry().x(),
                y=screen.geometry().y(),
                width=screen.geometry().width(),
                height=screen.geometry().height(),
            )
            for screen in screen_objects
        )
        self.screen_layout.update(screens)
        self._update_window_bounds()

    def _update_window_bounds(self) -> None:
        frame = self.frameGeometry()
        self._window_bounds = ScreenRect(frame.x(), frame.y(), frame.width(), frame.height())

    def moveEvent(self, event) -> None:
        self._update_window_bounds()
        super().moveEvent(event)

    def resizeEvent(self, event) -> None:
        self._update_window_bounds()
        super().resizeEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._recorder is not None and self._recorder.is_recording:
            self._recorder.stop()
        self._hotkey_manager.stop()
        self.engine.shutdown(timeout=2.0)
        self._refresh_screen_timer.stop()
        self._pill.close()
        self._save_config()
        event.accept()


class _UnavailableBackend:
    def click(self, button: str, click_kind: str) -> None:
        raise RuntimeError("System mouse input backend is unavailable")

    def click_at(self, action: ClickAction) -> bool:
        raise RuntimeError("System mouse input backend is unavailable")
