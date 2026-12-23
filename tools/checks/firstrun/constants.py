from __future__ import annotations

APP_NAME = "Airflow"
APP_PATH = "/Applications/Airflow.app"
BUNDLE_IDENTIFIER = "app.airflow.mac"
QUESTION_PROCESS = "UserNotificationCenter"
SETTINGS_PROCESS = "System Settings"
SETTINGS_QUESTION_PROCESS = "universalAccessAuthWarn"
SETTINGS_QUESTION_BUTTONS = ("Open System Settings",)
SETTINGS_SWITCH = "Airflow_Toggle"
SIGN_BUTTONS = ("Modify Settings",)
REOPEN_BUTTONS = ("Quit & Reopen",)
ALLOW_BUTTONS = ("Allow", "OK")
CORE_COMMAND = "runtime.server"

POLL_IN_SECONDS = 1.0
CRASH_WATCH_IN_SECONDS = 8.0
QUESTION_WAIT_IN_SECONDS = 15.0
ANSWER_WAIT_IN_SECONDS = 20.0
WINDOW_WAIT_IN_SECONDS = 15.0
OPENING_WAIT_IN_SECONDS = 60.0
INSTALL_WAIT_IN_SECONDS = 600.0
CRASH_REPORT_WAIT_IN_SECONDS = 90.0
