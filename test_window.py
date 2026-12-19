import tempfile
from vega_studio import Studio,tk,Path,json
from vega_windows import visible_geometry
from unittest.mock import Mock
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    (home/"preferences.json").write_text('{"auto":false,"usb":false,"notify":false}')
    def launch():
        root=tk.Tk()
        root.attributes("-alpha",0)
        app=Studio(root,home)

        root.update()
        return app,root
    app,r=launch()
    app.render("LCD Display")
    r.geometry("1010x650+57+46")
    r.update()
    app.close()
    print((home/"window.json").read_text())
    app,r=launch()
    print(r.geometry(),app.page)
    assert r.geometry()=="1010x650+57+46" and app.page=="LCD Display"
    r.state("zoomed")
    r.update()
    app.tray=Mock()
    app.hide()
    r.update()
    app.close()
    print((home/"window.json").read_text())
    app,r=launch()
    print(r.state(),app.normal_rect)
    assert r.state()=="zoomed"
    r.state("normal")
    r.update()
    print(r.geometry())
    assert r.geometry()=="1010x650+57+46"
    app.close()
    assert visible_geometry([-20000,-9000,1010,650])!="1010x650+-20000+-9000"
    import sys
    from unittest.mock import patch
    (home/"preferences.json").write_text('{"auto":false,"usb":false,"notify":false,"minimized":true}')
    with patch.object(sys,"argv",["test","--startup"]),patch("pystray.Icon"):
        app,r=launch()
        assert r.state()=="withdrawn"
        app.restore_window()
        r.update()
        assert r.geometry()=="1010x650+57+46"
        app.close()
    print("Window restore OK")
