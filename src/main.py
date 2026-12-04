import json
import os
import sys
import traceback

from webview2 import *
from winapp.mainwin_themed import *
from winapp.dialogs import *
from resources import *

APP_NAME = 'OpenTopoOffline'
APP_VERSION = '0.2'
APP_DIR = os.path.dirname(__file__)
IS_FROZEN = getattr(sys, "frozen", False)

if IS_FROZEN:
    HMOD_RESOURCES = kernel32.GetModuleHandleW(None)
else:
    HMOD_RESOURCES = kernel32.LoadLibraryW(os.path.join(APP_DIR, 'resources.dll'))

WEB_ROOT = os.path.join(APP_DIR, 'webroot')
START_URL = 'file:///' + os.path.join(WEB_ROOT, 'index.htm')

DROP_INIT_JS = """
window.addEventListener('DOMContentLoaded', () => {
    const drop_target = document.querySelector('html');
    drop_target.addEventListener('dragover', (evt) => {
        if (evt.dataTransfer.files) {
            evt.stopPropagation();
            evt.preventDefault();
        }
    });
    drop_target.addEventListener('drop', (evt) => {
        if (evt.dataTransfer.files.length) {
            evt.stopPropagation();
            evt.preventDefault();
            chrome.webview.postMessageWithAdditionalObjects('files_dropped', evt.dataTransfer.files);
        }
    });
});
"""

########################################
#
########################################
def exec_wait(exe: str, params: str = None, cwd: str = None, show: int = 0) -> bool | int:
    exec_info = SHELLEXECUTEINFOW()
    exec_info.nShow = show
    exec_info.fMask = SEE_MASK_NOCLOSEPROCESS
    exec_info.lpFile = exe
    exec_info.lpParameters = params
    exec_info.lpDirectory = cwd
    if not shell32.ShellExecuteExW(byref(exec_info)):
        return False
    kernel32.WaitForSingleObject(exec_info.hProcess, 0xFFFFFFFF)  # INFINITE
    exit_code = DWORD()
    kernel32.GetExitCodeProcess(exec_info.hProcess, byref(exit_code))
    return exit_code.value


class App(MainWin):

    ########################################
    #
    ########################################
    def __init__(self, args=[]):

        self.is_fullscreen = False

        self.COMMAND_MESSAGE_MAP = {
            IDM_OPEN:               self.open_file,
            IDM_PRINT_TO_PDF:       self.save_as_pdf,
            IDM_SAVE_AS_IMAGE:      self.save_as_image,
            IDM_PRINT:              self.print,
            IDM_EXIT:               self.quit,
            IDM_TOGGLE_FULLSCREEN:  self.toggle_fullscreen,
            IDM_ESCAPE_FULLSCREEN:  self.escape_fullscreen,
            IDM_ABOUT:              self.about,
            IDM_CHECK_UPDATE:       self.check_update,
            IDM_DEV_TOOLS:          self.open_dev_tools,
        }

        super().__init__(
            window_title = APP_NAME,
            h_accel = user32.LoadAcceleratorsW(HMOD_RESOURCES, MAKEINTRESOURCEW(1)),
            h_icon = user32.LoadIconW(HMOD_RESOURCES, MAKEINTRESOURCEW(1)),
            h_menu = user32.LoadMenuW(HMOD_RESOURCES, MAKEINTRESOURCEW(1)),
        )

        if reg_should_use_dark_mode():
            self.apply_theme(True)

        rc = self.get_client_rect()

        self.webview = WebView2(
            self.hwnd,
            url = START_URL,
            environment_options = EnvironmentOptions(ADDITIONAL_BROWSER_ARGUMENTS = '--allow-file-access-from-files')
        )
        self.webview.add_script_to_execute_on_document_created(DROP_INIT_JS)
        self.webview.move_focus()

        ########################################
        #
        ########################################
        def _on_map_changed(zoom, lat, lng):
            self.set_window_text(f'{APP_NAME} - map={zoom}/{lat}/{lng}')

        self.webview.expose('map_changed', _on_map_changed)

        ########################################
        #
        ########################################
        def _on_WM_SIZE(hwnd, wparam, lparam):
            width, height = lparam & 0xFFFF, (lparam >> 16) & 0xFFFF
            self.webview.put_bounds(RECT(0, 0, width, height))

        self.register_message_callback(WM_SIZE, _on_WM_SIZE)

        ########################################
        #
        ########################################
        def _on_WM_COMMAND(hwnd, wparam, lparam):
            command_id = LOWORD(wparam)
            if command_id in self.COMMAND_MESSAGE_MAP:
                self.COMMAND_MESSAGE_MAP[command_id]()

        self.register_message_callback(WM_COMMAND, _on_WM_COMMAND)

        ########################################
        #
        ########################################
        def _on_WM_SETTINGCHANGE(hwnd, wparam, lparam):
            if lparam and cast(lparam, LPCWSTR).value == 'ImmersiveColorSet':
                self.apply_theme(reg_should_use_dark_mode())

        self.register_message_callback(WM_SETTINGCHANGE, _on_WM_SETTINGCHANGE)

        ########################################
        #
        ########################################
        def on_web_message_received(emitter, sender, args):
            data = json.loads(args.get_WebMessageAsJson())
            if data == 'files_dropped':
                additional_objects = args.get_AdditionalObjects()
                files = [additional_objects.GetValueAtIndex(i).get_Path() for i in range(additional_objects.get_Count())]
                iso_files = [f for f in files if os.path.isfile(f) and f.lower().endswith('.iso')]
                if iso_files:
                    self.mount_isos(iso_files)

        self.webview.connect(EVENT.WEB_MESSAGE_RECEIVED, on_web_message_received)

        ########################################
        #
        ########################################
        def _on_dom_content_loaded(emitter, sender, args):
            self.tile_drives = []
            self.base_found = False
            self.find_tile_dirs()

        self.webview.connect(EVENT.DOM_CONTENT_LOADED, _on_dom_content_loaded)

        self.show()

    ########################################
    #
    ########################################
    def open_file(self):
        filename = show_open_file_dialog(
            self.hwnd,
            title = 'Mount ISO File',
            filter_string = 'ISO Files (*.iso)\0*.iso\0\0'
        )
        if filename:
            self.mount_isos([filename])

    ########################################
    #
    ########################################
    def save_as_pdf(self):
        filename = show_save_file_dialog(self.hwnd, title = 'Save as PDF', filter_string = 'PDF Files (*.pdf)\0*.pdf\0\0', initial_path = 'page.pdf')
        if filename:
            self.webview.print_to_pdf(filename)

    ########################################
    #
    ########################################
    def save_as_image(self):
        filename = show_save_file_dialog(self.hwnd, title = 'Save as Image', filter_string = 'PNG Files (*.png)\0*.png\0JPEG Files (*.jpg)\0*.jpg\0\0', initial_path = 'page.png')
        if filename:
            image_format = IMAGE_FORMAT.JPEG if filename.lower().endswith('.jpg') else IMAGE_FORMAT.PNG
            istream = POINTER(IStream)()
            hr = shlwapi.SHCreateStreamOnFileW(filename, STGM_CREATE | STGM_WRITE, byref(istream))
            self.webview.capture_preview(image_format, istream, lambda error_code, args: print(error_code == 0))

    ########################################
    #
    ########################################
    def print(self):
        self.webview.show_print_ui()

    ########################################
    #
    ########################################
    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        style = user32.GetWindowLongA(self.hwnd, GWL_STYLE)
        if self.is_fullscreen:
            user32.SetMenu(self.hwnd, None)
            style &= ~(WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU)
        else:
            style |= (WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU)
            user32.SetMenu(self.hwnd, self.h_menu)
        user32.SetWindowLongA(self.hwnd, GWL_STYLE, style)
        user32.ShowWindow(self.hwnd, SW_SHOWMAXIMIZED if self.is_fullscreen else SW_NORMAL)

    ########################################
    #
    ########################################
    def escape_fullscreen(self):
        if self.is_fullscreen:
            self.toggle_fullscreen()

    ########################################
    #
    ########################################
    def open_dev_tools(self):
        self.webview.open_dev_tools_window()

    ########################################
    #
    ########################################
    def about(self):
        show_message_box(
            self.hwnd,
            (
                f'{APP_NAME} v{APP_VERSION}\n\n'
                'A simple offline viewer for tile based maps and overlays written in Python.\n\n'
            ),
            'About',
            is_dark = self.is_dark
        )
        self.webview.move_focus()

    ########################################
    #
    ########################################
    def check_update(self):
        command = f'"{os.path.join(APP_DIR, "update.ps1")}" "{APP_NAME}" {APP_VERSION} "https://github.com/59de44955ebd/{APP_NAME}"'
        if os.path.isfile(os.path.join(os.path.dirname(sys.executable), 'uninstall.exe')):
            command += f' "{APP_NAME}-x64-setup.exe"'
        sei = SHELLEXECUTEINFOW()
        sei.lpFile = 'powershell.exe'
        sei.lpParameters = command
        shell32.ShellExecuteExW(byref(sei))

    ########################################
    #
    ########################################
    def find_tile_dirs(self):
        base_layers = []
        overlay_layers = []
        for drive in os.listdrives():

            if drive in self.tile_drives:
                continue

            tiles_dir = drive + 'tiles'

            if os.path.isdir(tiles_dir):

                for dir_name in os.listdir(tiles_dir):
                    fn_params = os.path.join(tiles_dir, dir_name, 'params.json')
                    if not os.path.isfile(fn_params):
                        continue

                    with open(fn_params, 'r') as f:
                        params = f.read()

                    url = f"file:///{tiles_dir.replace('\\', '/')}/{dir_name}" + '/{z}/{x}/{y}.{ext}'

                    if json.loads(params)['base']:
                        self.base_found = True
                        base_layers.append([drive, dir_name, url, params])
                    else:
                        overlay_layers.append([drive, dir_name, url, params])

        # We only add overlays if there is at least one base map
        if not self.base_found:
            self.webview.execute_js('div_no_base.style.display="block";')
        else:
            for layer in base_layers:
                self.webview.execute_js(f"add_layer('{layer[1]}', '{layer[2]}', {layer[3]});")
                self.tile_drives.append(layer[0])
            for layer in overlay_layers:
                self.webview.execute_js(f"add_layer('{layer[1]}', '{layer[2]}', {layer[3]});")
                self.tile_drives.append(layer[0])
            self.webview.execute_js('div_no_base.style.display="none";')

    ########################################
    #
    ########################################
    def mount_isos(self, iso_files):
        for iso_file in iso_files:
            exec_wait('powershell.exe', f'''-Command "Mount-DiskImage -ImagePath '{iso_file}' -PassThru -Access ReadOnly"''')
        self.find_tile_dirs()


if __name__ == '__main__':
    sys.excepthook = traceback.print_exception
    sys.exit(App().run())
