# OpenTopoOffline

OpenTopoOffline is a simple offline viewer for tile based maps and overlays. It's a desktop application for Windows written in Python.

OpenTopoOffline uses [Microsoft Edge WebView2](https://developer.microsoft.com/en-us/microsoft-edge/webview2) and is based on the Python packages [webview2-for-python](https://github.com/59de44955ebd/webview2-for-python) and [winapp](https://github.com/59de44955ebd/winapp).

![](screenshots/open-topo-offline-win11-dark.png)

## Offline Maps

Some OpenTopoMap offline maps (up to zoom level 13) as well as hiking and cycling trail overlays are provided for countries [France](https://github.com/59de44955ebd/OpenTopoOffline/releases/tag/tiles-fr), [Spain](https://github.com/59de44955ebd/OpenTopoOffline/releases/tag/tiles-es) and [Germany](https://github.com/59de44955ebd/OpenTopoOffline/releases/tag/tiles-de).


They are provided as `.iso` disk images that can be mounted either with Explorer or by dropping them into the application window.

## Build/Freeze

```
pip install -r requirements.txt
make_dist_x64.cmd
```
