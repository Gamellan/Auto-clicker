import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QWidget,
    QVBoxLayout,
    QListWidget,
    QLabel,
    QHBoxLayout,
    QSpinBox,
    QDoubleSpinBox,
    QComboBox,
    QCheckBox,
    QMessageBox,
    QInputDialog,
)
from PySide6.QtCore import Signal, QObject
from pynput import keyboard as _pyn_keyboard

from src.profiles import ProfilesManager
from src.recorder import Recorder
from src.player import Player
from src.config import Config
from src.logger import AppLogger


APP_NAME = "AutoClicker"


class MainWindow(QMainWindow):
    class HotkeyEmitter(QObject):
        stop_pressed = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)

        self.manager = ProfilesManager()
        self.recorder = Recorder()
        self.player = Player()
        self.config = Config()
        # initialize recorder flags from config
        try:
            self.recorder.capture_moves = bool(self.config.get('capture_moves', True))
            self.recorder.capture_clicks = bool(self.config.get('capture_clicks', True))
            self.recorder.capture_keys = bool(self.config.get('capture_keys', True))
        except Exception:
            pass
        self.logger = AppLogger()
        self.last_recording = None

        self._init_ui()
        # start global hotkey listener
        self._hotkey_emitter = MainWindow.HotkeyEmitter()
        self._hotkey_emitter.stop_pressed.connect(self.stop)
        self._start_hotkey_listener()

    def _init_ui(self):
        root = QWidget()
        layout = QVBoxLayout()

        # top status with dot
        top = QHBoxLayout()
        self.status = QLabel("Ready")
        self.status_dot = QLabel()
        self.status_dot.setFixedSize(16, 16)
        self._set_status_dot('gray')
        top.addWidget(self.status_dot)
        top.addWidget(self.status)
        top.addStretch()
        layout.addLayout(top)

        self.btn_record = QPushButton("Record")
        self.btn_record.clicked.connect(self.start_record)
        layout.addWidget(self.btn_record)

        self.btn_play = QPushButton("Play")
        self.btn_play.clicked.connect(self.start_play)
        layout.addWidget(self.btn_play)

        self.btn_stop = QPushButton("Stop")
        self.btn_stop.clicked.connect(self.stop)
        layout.addWidget(self.btn_stop)

        # Log panel
        layout.addWidget(QLabel('Logs'))
        self.log_list = QListWidget()
        layout.addWidget(self.log_list)
        self._refresh_logs()

        # Controls: repetitions and pause
        controls = QHBoxLayout()
        self.spin_reps = QSpinBox()
        self.spin_reps.setMinimum(0)
        self.spin_reps.setMaximum(1000000)
        self.spin_reps.setValue(1)
        controls.addWidget(QLabel('Repetitions (0 = infinite):'))
        controls.addWidget(self.spin_reps)

        self.spin_pause = QDoubleSpinBox()
        self.spin_pause.setMinimum(0)
        self.spin_pause.setMaximum(3600)
        self.spin_pause.setDecimals(3)
        self.spin_pause.setValue(0.0)
        controls.addWidget(QLabel('Pause:'))
        controls.addWidget(self.spin_pause)

        self.combo_unit = QComboBox()
        self.combo_unit.addItems(['s', 'ms'])
        controls.addWidget(self.combo_unit)

        layout.addLayout(controls)

        # Profile actions
        profile_actions = QHBoxLayout()
        self.btn_save = QPushButton('Save Profile')
        self.btn_save.clicked.connect(self.save_profile)
        profile_actions.addWidget(self.btn_save)
        self.btn_load = QPushButton('Load Profile')
        self.btn_load.clicked.connect(self.load_selected_profile)
        profile_actions.addWidget(self.btn_load)
        self.btn_delete = QPushButton('Delete Profile')
        self.btn_delete.clicked.connect(self.delete_selected_profile)
        profile_actions.addWidget(self.btn_delete)
        layout.addLayout(profile_actions)

        # Hotkey remap
        hk_layout = QHBoxLayout()
        self.btn_set_hotkey = QPushButton('Set Stop Hotkey')
        self.btn_set_hotkey.clicked.connect(self.set_hotkey_dialog)
        hk_layout.addWidget(self.btn_set_hotkey)
        layout.addLayout(hk_layout)

        self.profiles_list = QListWidget()
        self._refresh_profiles()
        layout.addWidget(self.profiles_list)

        root.setLayout(layout)
        self.setCentralWidget(root)

    def _refresh_profiles(self):
        self.profiles_list.clear()
        for p in self.manager.list_profiles():
            self.profiles_list.addItem(p)

    def _set_status_dot(self, color_name: str):
        color = {'red': '#d9534f', 'green': '#5cb85c', 'gray': '#777777'}.get(color_name, '#777777')
        self.status_dot.setStyleSheet(f'background-color: {color}; border-radius: 8px;')

    def _refresh_logs(self):
        self.log_list.clear()
        for ln in self.logger.tail(200):
            self.log_list.addItem(ln)

    def save_profile(self):
        events = self.last_recording or []
        if not events:
            QMessageBox.information(self, 'No events', 'No recording available to save')
            return
        name, ok = QInputDialog.getText(self, 'Save profile', 'Profile name:')
        if ok and name:
            try:
                self.manager.save_profile(name, {'events': events})
                QMessageBox.information(self, 'Saved', f'Profile "{name}" saved')
                self._refresh_profiles()
                self.logger.log(f'Profile saved: {name}')
                self._refresh_logs()
            except Exception as e:
                QMessageBox.warning(self, 'Save error', f'Failed to save: {e}')

    def load_selected_profile(self):
        current = self.profiles_list.currentItem()
        if not current:
            QMessageBox.information(self, 'Select', 'Please select a profile to load')
            return
        name = current.text()
        try:
            data = self.manager.load_profile(name)
            self.last_recording = data.get('events')
            QMessageBox.information(self, 'Loaded', f'Profile "{name}" loaded into memory')
            self.logger.log(f'Profile loaded: {name}')
            self._refresh_logs()
        except Exception as e:
            QMessageBox.warning(self, 'Load error', f'Failed to load profile: {e}')

    def delete_selected_profile(self):
        current = self.profiles_list.currentItem()
        if not current:
            QMessageBox.information(self, 'Select', 'Please select a profile to delete')
            return
        name = current.text()
        ok = QMessageBox.question(self, 'Delete', f'Are you sure you want to delete "{name}"?')
        if ok == QMessageBox.StandardButton.Yes:
            try:
                if self.manager.delete_profile(name):
                    QMessageBox.information(self, 'Deleted', f'Profile "{name}" deleted')
                    self._refresh_profiles()
                    self.logger.log(f'Profile deleted: {name}')
                    self._refresh_logs()
                else:
                    QMessageBox.warning(self, 'Not found', 'Profile file not found')
            except Exception as e:
                QMessageBox.warning(self, 'Delete error', f'Failed to delete profile: {e}')

    def _start_hotkey_listener(self):
        configured = self.config.get('stop_hotkey', 'f8')

        def on_press(key):
            try:
                name = None
                if isinstance(key, _pyn_keyboard.Key):
                    name = key.name if hasattr(key, 'name') else str(key)
                else:
                    name = getattr(key, 'char', str(key))
                if name and name.lower() == configured.lower():
                    self._hotkey_emitter.stop_pressed.emit()
            except Exception:
                pass

        listener = _pyn_keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()

    def set_hotkey_dialog(self):
        name, ok = QInputDialog.getText(self, 'Set hotkey', 'Enter stop hotkey name (e.g. f8, f9, a):')
        if ok and name:
            self.config.set('stop_hotkey', name)
            QMessageBox.information(self, 'Hotkey set', f'Stop hotkey set to {name}')
            self.logger.log(f'Hotkey set to: {name}')
            self._refresh_logs()

    def start_record(self):
        self.player.stop()
        self.status.setText("Recording...")
        self.recorder.start()
        self.btn_record.setEnabled(False)
        self.logger.log('Recording started')
        self._set_status_dot('red')
        self._refresh_logs()

    def start_play(self):
        self.recorder.stop()
        current = self.profiles_list.currentItem()
        events = None
        if current:
            name = current.text()
            try:
                data = self.manager.load_profile(name)
                events = data.get('events') if isinstance(data, dict) else None
            except Exception as e:
                QMessageBox.warning(self, 'Load error', f'Failed to load profile: {e}')
                return
        elif self.last_recording:
            events = self.last_recording

        if not events:
            QMessageBox.information(self, 'No events', 'No profile selected and no recording available')
            return

        reps = self.spin_reps.value()
        if reps == 0:
            self.player.repetitions = -1
        else:
            self.player.repetitions = reps

        pause = float(self.spin_pause.value())
        unit = self.combo_unit.currentText()
        if unit == 'ms':
            pause = pause / 1000.0
        self.player.pause_between = pause

        self.player.load_events(events)
        self.status.setText("Playing...")
        self.player.start()
        self.logger.log('Playback started')
        self._set_status_dot('green')
        self._refresh_logs()

    def stop(self):
        self.recorder.stop()
        self.player.stop()
        events = self.recorder.get_events()
        if events:
            self.last_recording = events
            name, ok = QInputDialog.getText(self, 'Save recording', 'Profile name (leave empty to skip):')
            if ok and name:
                try:
                    self.manager.save_profile(name, {'events': events})
                    QMessageBox.information(self, 'Saved', f'Profile "{name}" saved')
                    self._refresh_profiles()
                except Exception as e:
                    QMessageBox.warning(self, 'Save error', f'Failed to save: {e}')

        self.status.setText("Stopped")
        self.btn_record.setEnabled(True)
        self.logger.log('Stopped')
        self._set_status_dot('gray')
        self._refresh_logs()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QWidget,
    QVBoxLayout,
    QListWidget,
    QLabel,
    QHBoxLayout,
    QSpinBox,
    QDoubleSpinBox,
    QComboBox,
    QCheckBox,
    QMessageBox,
    QInputDialog,
)
from PySide6.QtCore import Signal, QObject
from pynput import keyboard as _pyn_keyboard

from src.profiles import ProfilesManager
from src.recorder import Recorder
from src.player import Player
from src.config import Config
from src.logger import AppLogger


APP_NAME = "AutoClicker"


class MainWindow(QMainWindow):
    class HotkeyEmitter(QObject):
        stop_pressed = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)

        self.manager = ProfilesManager()
        self.recorder = Recorder()
        self.player = Player()
        self.config = Config()
        self.last_recording = None
        self.logger = AppLogger()

        self._init_ui()
        # start global hotkey listener
        self._hotkey_emitter = MainWindow.HotkeyEmitter()
        self._hotkey_emitter.stop_pressed.connect(self.stop)
        self._start_hotkey_listener()

    def _init_ui(self):
        root = QWidget()
        layout = QVBoxLayout()

        # capture moves checkbox (defaults read from config)
        self.chk_capture_moves = QCheckBox('Capture mouse movement')
        capture_default = self.config.get('capture_moves', True)
        self.chk_capture_moves.setChecked(bool(capture_default))
        self.chk_capture_moves.toggled.connect(self._on_capture_moves_toggled)

        # Visual status indicator (colored dot)
        top = QHBoxLayout()
        self.status = QLabel("Ready")
        self.status_dot = QLabel()
        self.status_dot.setFixedSize(16, 16)
        self._set_status_dot('gray')
        top.addWidget(self.status_dot)
        top.addWidget(self.status)
        top.addWidget(self.chk_capture_moves)
        top.addStretch()
        layout.addLayout(top)

        # Capture checkboxes (clicks and keyboard)
        self.chk_capture_clicks = QCheckBox('Capture mouse clicks')
        capture_clicks_default = self.config.get('capture_clicks', True)
        self.chk_capture_clicks.setChecked(bool(capture_clicks_default))
        self.chk_capture_clicks.toggled.connect(self._on_capture_clicks_toggled)

        self.chk_capture_keys = QCheckBox('Capture keyboard')
        capture_keys_default = self.config.get('capture_keys', True)
        self.chk_capture_keys.setChecked(bool(capture_keys_default))
        self.chk_capture_keys.toggled.connect(self._on_capture_keys_toggled)

        c2 = QHBoxLayout()
        c2.addWidget(self.chk_capture_clicks)
        c2.addWidget(self.chk_capture_keys)
        layout.addLayout(c2)

        self.btn_record = QPushButton("Record")
        self.btn_record.clicked.connect(self.start_record)
        layout.addWidget(self.btn_record)

        self.btn_play = QPushButton("Play")
        self.btn_play.clicked.connect(self.start_play)
        layout.addWidget(self.btn_play)

        self.btn_stop = QPushButton("Stop")
        self.btn_stop.clicked.connect(self.stop)
        layout.addWidget(self.btn_stop)

        # Log panel
        layout.addWidget(QLabel('Logs'))
        self.log_list = QListWidget()
        layout.addWidget(self.log_list)
        self._refresh_logs()

        # Controls: repetitions and pause
        controls = QHBoxLayout()
        self.spin_reps = QSpinBox()
        self.spin_reps.setMinimum(0)
        self.spin_reps.setMaximum(1000000)
        self.spin_reps.setValue(1)
        controls.addWidget(QLabel('Repetitions (0 = infinite):'))
        controls.addWidget(self.spin_reps)

        self.spin_pause = QDoubleSpinBox()
        self.spin_pause.setMinimum(0)
        self.spin_pause.setMaximum(3600)
        self.spin_pause.setDecimals(3)
        self.spin_pause.setValue(0.0)
        controls.addWidget(QLabel('Pause:'))
        controls.addWidget(self.spin_pause)

        self.combo_unit = QComboBox()
        self.combo_unit.addItems(['s', 'ms'])
        controls.addWidget(self.combo_unit)

        layout.addLayout(controls)

        # Profile actions
        profile_actions = QHBoxLayout()
        self.btn_save = QPushButton('Save Profile')
        self.btn_save.clicked.connect(self.save_profile)
        profile_actions.addWidget(self.btn_save)
        self.btn_load = QPushButton('Load Profile')
        self.btn_load.clicked.connect(self.load_selected_profile)
        profile_actions.addWidget(self.btn_load)
        self.btn_delete = QPushButton('Delete Profile')
        self.btn_delete.clicked.connect(self.delete_selected_profile)
        profile_actions.addWidget(self.btn_delete)
        layout.addLayout(profile_actions)

        # Hotkey remap
        hk_layout = QHBoxLayout()
        self.btn_set_hotkey = QPushButton('Set Stop Hotkey')
        self.btn_set_hotkey.clicked.connect(self.set_hotkey_dialog)
        hk_layout.addWidget(self.btn_set_hotkey)
        layout.addLayout(hk_layout)

        self.profiles_list = QListWidget()
        self._refresh_profiles()
        layout.addWidget(self.profiles_list)

        root.setLayout(layout)
        self.setCentralWidget(root)

    def _refresh_profiles(self):
        self.profiles_list.clear()
        for p in self.manager.list_profiles():
            self.profiles_list.addItem(p)

    def _set_status_dot(self, color_name: str):
        # color_name: 'red', 'green', 'gray'
        color = {'red': '#d9534f', 'green': '#5cb85c', 'gray': '#777777'}.get(color_name, '#777777')
        self.status_dot.setStyleSheet(f'background-color: {color}; border-radius: 8px;')

    def _refresh_logs(self):
        self.log_list.clear()
        for ln in self.logger.tail(200):
            self.log_list.addItem(ln)

    def save_profile(self):
        # If there's a last recording, offer to save; otherwise prompt to create a profile from scratch
        events = self.last_recording or []
        if not events:
            QMessageBox.information(self, 'No events', 'No recording available to save')
            return
        name, ok = QInputDialog.getText(self, 'Save profile', 'Profile name:')
        if ok and name:
            try:
                self.manager.save_profile(name, {'events': events})
                QMessageBox.information(self, 'Saved', f'Profile "{name}" saved')
                self._refresh_profiles()
                self.logger.log(f'Profile saved: {name}')
                self._refresh_logs()
            except Exception as e:
                QMessageBox.warning(self, 'Save error', f'Failed to save: {e}')

    def load_selected_profile(self):
        current = self.profiles_list.currentItem()
        if not current:
            QMessageBox.information(self, 'Select', 'Please select a profile to load')
            return
        name = current.text()
        try:
            data = self.manager.load_profile(name)
            self.last_recording = data.get('events')
            QMessageBox.information(self, 'Loaded', f'Profile "{name}" loaded into memory')
            self.logger.log(f'Profile loaded: {name}')
            self._refresh_logs()
        except Exception as e:
            QMessageBox.warning(self, 'Load error', f'Failed to load profile: {e}')

    def delete_selected_profile(self):
        current = self.profiles_list.currentItem()
        if not current:
            QMessageBox.information(self, 'Select', 'Please select a profile to delete')
            return
        name = current.text()
        ok = QMessageBox.question(self, 'Delete', f'Are you sure you want to delete "{name}"?')
        if ok == QMessageBox.StandardButton.Yes:
            try:
                if self.manager.delete_profile(name):
                    QMessageBox.information(self, 'Deleted', f'Profile "{name}" deleted')
                    self._refresh_profiles()
                    self.logger.log(f'Profile deleted: {name}')
                    self._refresh_logs()
                else:
                    QMessageBox.warning(self, 'Not found', 'Profile file not found')
            except Exception as e:
                QMessageBox.warning(self, 'Delete error', f'Failed to delete profile: {e}')

    def _start_hotkey_listener(self):
        # Listen for configured stop key to stop recording/playing
        configured = self.config.get('stop_hotkey', 'f8')

        def on_press(key):
            try:
                name = None
                if isinstance(key, _pyn_keyboard.Key):
                    name = key.name if hasattr(key, 'name') else str(key)
                else:
                    # char key
                    name = getattr(key, 'char', str(key))
                # compare lowercased
                if name and name.lower() == configured.lower():
                    self._hotkey_emitter.stop_pressed.emit()
            except Exception:
                pass

        listener = _pyn_keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()

    def set_hotkey_dialog(self):
        # Ask user for a key name (simple approach)
        name, ok = QInputDialog.getText(self, 'Set hotkey', 'Enter stop hotkey name (e.g. f8, f9, a):')
        if ok and name:
            self.config.set('stop_hotkey', name)
            QMessageBox.information(self, 'Hotkey set', f'Stop hotkey set to {name}')
            self.logger.log(f'Hotkey set to: {name}')
            self._refresh_logs()

    def start_record(self):
        # stop player if running
        self.player.stop()
        # set recorder option from checkbox
        try:
            self.recorder.capture_moves = bool(self.chk_capture_moves.isChecked())
        except Exception:
            pass
        # disable checkbox while recording to avoid race conditions
        try:
            self.chk_capture_moves.setEnabled(False)
        except Exception:
            pass
        self.status.setText("Recording...")
        self.recorder.start()
        self.logger.log(f"Recording started (capture_moves={self.recorder.capture_moves})")
        self._set_status_dot('red')
        self._refresh_logs()
        self.btn_record.setEnabled(False)

    def start_play(self):
        # stop recorder if running
        self.recorder.stop()

        # decide events source: selected profile or last recording
        current = self.profiles_list.currentItem()
        events = None
        if current:
            name = current.text()
            try:
                data = self.manager.load_profile(name)
                events = data.get('events') if isinstance(data, dict) else None
            except Exception as e:
                QMessageBox.warning(self, 'Load error', f'Failed to load profile: {e}')
                return
        elif self.last_recording:
            events = self.last_recording

        if not events:
            QMessageBox.information(self, 'No events', 'No profile selected and no recording available')
            return

        # configure player
        reps = self.spin_reps.value()
        if reps == 0:
            self.player.repetitions = -1
        else:
            self.player.repetitions = reps

        pause = float(self.spin_pause.value())
        unit = self.combo_unit.currentText()
        if unit == 'ms':
            pause = pause / 1000.0
        self.player.pause_between = pause

        self.player.load_events(events)
        self.status.setText("Playing...")
        self.player.start()
        self.logger.log('Playback started')
        self._set_status_dot('green')
        self._refresh_logs()

    def stop(self):
        # Stop both recorder and player
        self.recorder.stop()
        self.player.stop()
        # If we just stopped a recording, trim trailing stop events and prompt to save
        events = self.recorder.get_events()
        if events:
            # trim trailing click/key events within threshold to remove Stop press
            stop_key_name = self.config.get('stop_hotkey', 'f8')
            removed = self.recorder.trim_trailing_events(threshold_seconds=0.8, stop_key_name=stop_key_name)
            if removed:
                self.logger.log(f'Trimmed {removed} trailing stop events from recording')
                self._refresh_logs()

            self.last_recording = events
            # ask to save
            name, ok = QInputDialog.getText(self, 'Save recording', 'Profile name (leave empty to skip):')
            if ok and name:
                try:
                    self.manager.save_profile(name, {'events': events})
                    QMessageBox.information(self, 'Saved', f'Profile "{name}" saved')
                    self._refresh_profiles()
                except Exception as e:
                    QMessageBox.warning(self, 'Save error', f'Failed to save: {e}')

        # Re-enable capture moves checkbox after stopping
        try:
            self.chk_capture_moves.setEnabled(True)
        except Exception:
            pass

        # log and set status
        self.logger.log('Stopped')
        self._set_status_dot('gray')
        self._refresh_logs()

        self.status.setText("Stopped")
        self.btn_record.setEnabled(True)

    def _on_capture_moves_toggled(self, checked: bool):
        # persist config and set current recorder behavior
        self.config.set('capture_moves', bool(checked))
        try:
            self.recorder.capture_moves = bool(checked)
        except Exception:
            pass
        self.logger.log(f'Capture mouse movement set to: {checked}')
        self._refresh_logs()

    def _on_capture_clicks_toggled(self, checked: bool):
        self.config.set('capture_clicks', bool(checked))
        try:
            self.recorder.capture_clicks = bool(checked)
        except Exception:
            pass
        self.logger.log(f'Capture mouse clicks set to: {checked}')
        self._refresh_logs()

    def _on_capture_keys_toggled(self, checked: bool):
        self.config.set('capture_keys', bool(checked))
        try:
            self.recorder.capture_keys = bool(checked)
        except Exception:
            pass
        self.logger.log(f'Capture keyboard set to: {checked}')
        self._refresh_logs()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
