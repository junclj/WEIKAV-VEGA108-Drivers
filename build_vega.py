from pathlib import Path
from PIL import Image, ImageDraw
import PyInstaller.__main__

folder=Path("build")
folder.mkdir(exist_ok=True)
im=Image.new("RGBA",(256,256))
draw=ImageDraw.Draw(im)
draw.rounded_rectangle((4,4,251,251),radius=54,fill="#171c23")
draw.polygon([(30,61),(93,61),(128,141),(163,61),(226,61),(152,207),(104,207)],fill="#baf57b")
im.save(folder/"vega.ico")
PyInstaller.__main__.run(["--onefile","--windowed","--name=VEGA Studio","--distpath=dist",
    "--specpath=.","--hidden-import=pystray._win32","--icon=build/vega.ico","--add-data=VEGA108-2.4G.json:.",
    "--add-data=VEGA108-USB.json:.","--exclude-module=numpy","--exclude-module=matplotlib",
    "--exclude-module=IPython","--exclude-module=pytest","--exclude-module=pandas","vega_studio.py"])
