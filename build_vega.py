from vega_logo import generate
import PyInstaller.__main__

generate()
PyInstaller.__main__.run(["--onefile","--windowed","--name=VEGA Studio","--distpath=dist",
    "--specpath=.","--hidden-import=pystray._win32","--icon=assets/vega.ico","--add-data=assets/vega.ico:assets","--add-data=VEGA108-2.4G.json:.",
    "--add-data=VEGA108-USB.json:.","--exclude-module=numpy","--exclude-module=matplotlib",
    "--exclude-module=IPython","--exclude-module=pytest","--exclude-module=pandas","vega_studio.py"])
