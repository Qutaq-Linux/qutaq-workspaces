#!/usr/bin/env python3

import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PyQt6.QtCore import (
    QLibraryInfo,
    QLocale,
    Qt,
    QTranslator,
)
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialogButtonBox,
    QFormLayout,
    QMessageBox,
    QSpinBox,
    QStyle,
    QVBoxLayout,
    QWidget,
)


LAUNCHER_CONF_PATH = (
    Path.home() / ".config" / "qutaq-launcher" / "launcher.conf"
)

LABWC_RC_PATH = (
    Path.home() / ".config" / "qutaq" / "labwc" / "rc.xml"
)


def install_translations(app: QApplication):
    locale = QLocale.system()
    translators = []

    # Standard Qt translations
    qt_translator = QTranslator(app)

    qt_translations_path = QLibraryInfo.path(
        QLibraryInfo.LibraryPath.TranslationsPath
    )

    if qt_translator.load(
        locale,
        "qtbase",
        "_",
        qt_translations_path
    ):
        app.installTranslator(qt_translator)
        translators.append(qt_translator)

    # Qutaq Workspaces translations
    translator = QTranslator(app)

    translation_dirs = [
        Path(__file__).resolve().parent / "translations",
        Path(sys.prefix) / "share/qutaq-workspaces/translations",
        Path("/usr/local/share/qutaq-workspaces/translations"),
        Path("/usr/share/qutaq-workspaces/translations"),
    ]

    for directory in translation_dirs:
        if translator.load(
            locale,
            "workspaces",
            "_",
            str(directory)
        ):
            app.installTranslator(translator)
            translators.append(translator)
            break

    return translators


def get_workspace_icon(app: QApplication) -> QIcon:
    icon_names = [
        "preferences-desktop-virtual-desktops",
        "workspace-switcher",
        "preferences-system-windows",
        "view-grid",
        "user-desktop",
    ]

    for name in icon_names:
        icon = QIcon.fromTheme(name)

        if not icon.isNull():
            return icon

    return app.style().standardIcon(
        QStyle.StandardPixmap.SP_DesktopIcon
    )


class WorkspaceSettingsWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.init_ui()
        self.load_settings()

    def init_ui(self):
        self.setWindowTitle(
            self.tr("Workspace Settings")
        )

        # Disable minimize and maximize buttons
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        self.setWindowFlag(
            Qt.WindowType.WindowMinimizeButtonHint,
            False
        )

        self.setWindowFlag(
            Qt.WindowType.WindowMaximizeButtonHint,
            False
        )

        self.setMinimumWidth(340)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 18, 20, 16)
        main_layout.setSpacing(16)

        form_layout = QFormLayout()
        form_layout.setContentsMargins(8, 0, 0, 0)
        form_layout.setSpacing(12)

        form_layout.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.switcher = QCheckBox()

        self.workspaces_spin = QSpinBox()
        self.workspaces_spin.setRange(1, 20)
        self.workspaces_spin.setValue(4)
        self.workspaces_spin.setFixedWidth(75)

        form_layout.addRow(
            self.tr("Workspace switcher:"),
            self.switcher
        )

        form_layout.addRow(
            self.tr("Workspaces:"),
            self.workspaces_spin
        )

        main_layout.addLayout(form_layout)

        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Apply
            | QDialogButtonBox.StandardButton.Cancel
        )

        apply_button = self.button_box.button(
            QDialogButtonBox.StandardButton.Apply
        )

        cancel_button = self.button_box.button(
            QDialogButtonBox.StandardButton.Cancel
        )

        apply_button.setText(self.tr("Apply"))
        cancel_button.setText(self.tr("Cancel"))

        apply_button.clicked.connect(
            self.apply_settings
        )

        self.button_box.rejected.connect(self.close)

        main_layout.addWidget(self.button_box)

        self.adjustSize()
        self.setFixedSize(self.sizeHint())

    def load_settings(self):
        """Load workspace and switcher settings."""

        switcher_enabled = True

        if LAUNCHER_CONF_PATH.exists():
            try:
                content = LAUNCHER_CONF_PATH.read_text(
                    encoding="utf-8"
                )

                match = re.search(
                    r"^\s*workspaces\s*=\s*"
                    r"(yes|no|true|false|1|0)\s*$",
                    content,
                    re.IGNORECASE | re.MULTILINE,
                )

                if match:
                    val = match.group(1).lower()

                    switcher_enabled = val in (
                        "yes",
                        "true",
                        "1"
                    )

            except Exception as e:
                print(f"Error reading launcher.conf: {e}")

        self.switcher.setChecked(switcher_enabled)

        desktops_count = 4

        if LABWC_RC_PATH.exists():
            try:
                tree = ET.parse(LABWC_RC_PATH)
                root = tree.getroot()

                desktops_el = root.find("desktops")

                if desktops_el is not None:
                    num_attr = desktops_el.get("number")

                    if num_attr and num_attr.isdigit():
                        desktops_count = int(num_attr)
                    else:
                        names = desktops_el.findall(
                            "./names/name"
                        )

                        if names:
                            desktops_count = len(names)

            except Exception as e:
                print(f"Error reading rc.xml: {e}")

        self.workspaces_spin.setValue(desktops_count)

    def save_launcher_conf(self, enabled: bool):
        """Save workspace switcher settings."""

        LAUNCHER_CONF_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        new_line = (
            f"workspaces={'yes' if enabled else 'no'}"
        )

        if LAUNCHER_CONF_PATH.exists():
            content = LAUNCHER_CONF_PATH.read_text(
                encoding="utf-8"
            )

            pattern = re.compile(
                r"^\s*workspaces\s*=.*$",
                re.MULTILINE
            )

            if pattern.search(content):
                content = pattern.sub(
                    new_line,
                    content
                )
            else:
                if content and not content.endswith("\n"):
                    content += "\n"

                content += new_line + "\n"
        else:
            content = new_line + "\n"

        LAUNCHER_CONF_PATH.write_text(
            content,
            encoding="utf-8"
        )

    def save_labwc_rc(self, count: int):
        """Save the number of LabWC workspaces."""

        LABWC_RC_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        if LABWC_RC_PATH.exists():
            tree = ET.parse(LABWC_RC_PATH)
            root = tree.getroot()
        else:
            root = ET.Element("labwc_config")
            tree = ET.ElementTree(root)

        desktops_el = root.find("desktops")

        if desktops_el is None:
            desktops_el = ET.SubElement(
                root,
                "desktops"
            )

        desktops_el.set("number", str(count))

        names_el = desktops_el.find("names")

        if names_el is not None:
            desktops_el.remove(names_el)

        ET.indent(tree, space="  ")

        tree.write(
            LABWC_RC_PATH,
            encoding="utf-8",
            xml_declaration=True
        )

    def apply_settings(self):
        """Save settings and reconfigure LabWC."""

        try:
            self.save_launcher_conf(
                self.switcher.isChecked()
            )

            self.save_labwc_rc(
                self.workspaces_spin.value()
            )

            subprocess.run(
                ["labwc", "--reconfigure"],
                check=True
            )

            self.close()

        except Exception as e:
            QMessageBox.critical(
                self,
                self.tr("Save Error"),
                self.tr(
                    "Failed to save configuration:\n{error}"
                ).format(error=str(e))
            )


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("Qutaq Workspaces")
    app.setDesktopFileName("qutaq-workspaces")

    translators = install_translations(app)

    app_icon = get_workspace_icon(app)
    app.setWindowIcon(app_icon)

    window = WorkspaceSettingsWindow()
    window.setWindowIcon(app_icon)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
