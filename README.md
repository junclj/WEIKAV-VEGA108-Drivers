<img src="assets/vega.png" alt="VEGA Studio" width="84">

# VEGA Studio · WEIKAV VEGA108

[English](#english) · [简体中文](#简体中文)

## English

[VEGA Studio home](https://junclj.github.io/WEIKAV-VEGA108-Drivers/) · [Windows setup](https://junclj.github.io/WEIKAV-VEGA108-Drivers/install.html) · [Troubleshooting](https://junclj.github.io/WEIKAV-VEGA108-Drivers/troubleshooting.html) · [Download for Windows](https://github.com/junclj/WEIKAV-VEGA108-Drivers/releases/latest)

In **Assets**, choose <code>VEGA.Studio.exe</code> for Windows. VEGA Studio is an independent configuration app for the WEIKAV VEGA108 keyboard.

### Windows desktop app

Open `VEGA Studio.exe` to configure your WEIKAV VEGA108. The executable includes Python, the application icon and both keyboard definitions. The interface is in English.

- **Connection** — The app looks for a responding keyboard on USB and 2.4 GHz. USB takes priority when both respond. Disconnect pauses automatic connection. Use **Settings** to resume it.
- **Key mapping** — Select Standard or Fn, click a key, choose an action and review **Apply layer**. Undo is available for the last layer write during the same connection.
- **ARGB lighting** — The page loads the keyboard settings automatically. Adjust the effect and sliders, then apply. Reset restores the local defaults until you apply them.
- **Macros and Advanced keys** — Edit keyboard sequences and bind device slots. Advanced bindings include SOCD, tap/hold, toggle and shortcuts.
- **Clock & status** — Sync the keyboard clock to Windows local time. Sign-in sync runs when Windows starts the app with `--startup`. **Lock notifications** controls individual popups and their transparency.
- **Settings** — Manage startup, the tray, device preferences and profile files. Local files are stored in `%LOCALAPPDATA%\VEGA Studio`. An exported profile contains pending edits and local preferences. It does not back up the entire keyboard.
- **LCD Display** — Preview and export 150 × 128 artwork. Connect via USB with Fn + T to upload a GIF or image. Upload replaces the custom artwork. Use Fn + Num 3 to view it.
- **Key test** — Test keys while the window has focus. Some Fn and system actions may not reach the app.

**Settings** automatically reads device settings and polling rate. Use **Read settings** to refresh both. Choose 1000, 4000 or 8000 Hz and confirm **Apply device settings**. When the rate changes, Studio reconnects to check the keyboard setting. This does not measure the actual report frequency.

See the [desktop guide](VEGA%20Studio%20Desktop.md) for macro syntax and workflow details. Use the [official driver](https://weikav.driveall.cn/custom-keys) for firmware updates and factory reset. Close other keyboard tools before connecting.

### Running and building from source

Use Python 3.12 on Windows with Tkinter. From the project directory, run the following commands. The build script regenerates the [SVG logo](assets/vega.svg), [PNG logo](assets/vega.png) and [Windows icon](assets/vega.ico) and writes `dist/VEGA Studio.exe`.

```sh
python -m pip install Pillow hidapi pystray pyinstaller
python vega_studio.py
python test_vega.py --gui
python test_switch.py
python build_vega.py
```

### VEGA108 developer reference

Open `VEGA108.html` for offline lookup. Search for `Spacebar` or `#83`. The two JSON files preserve the model definitions from the manufacturer's web app. They contain no personal settings, firmware, image data or HID implementation. They have not been converted to VIA format.

| File | VID:PID | Product name | Configuration usage page / usage |
|---|---|---|---|
| VEGA108-2.4G.json | 0C45:FEF9 | VEGA108 2.4G | FF60 / 0061 |
| VEGA108-USB.json | 0C45:8802 | VEGA108 | FF68 / 0061 |

The original Windows capture identified the receiver on MI_03 (FF60 / 0061) and MI_04 (FF70 / 0071). The web app's common filter includes FF60. The initial extraction did not test wired communication. Later desktop tests confirmed reads on both connections, including USB MI_03 (FF68 / 0061). IDs can be shared across models. Check the product name and interface as well. These observations do not establish VIA compatibility.

### Key lookup

Use Node.js to look up the spacebar from the local definition.

```js
const config = require('./VEGA108-2.4G.json')
const keys = new Map(config.keyList.flat().map(k => [k.value, k]))
console.log(keys.get(83))
```

Each file contains six rows and 108 unique `value` identifiers ranging from 0 to 110, excluding 97, 98 and 101. The web app uses `value` to identify a physical position. Do not assume it is a byte offset. Neither `keyCode` nor `key` is unique. All four media keys have `keyCode` 0, and the Fn key uses the string `-1` for `key`. The `routesName` list enables pages. Only USB includes `tft`, although both files contain `tftConfig`.

### Source and reproduction

The [official site](https://weikav.driveall.cn/custom-keys) referenced `main-rSGmSOuN.js` and [layout-classic-CYZ7q8Hg.js](https://weikav.driveall.cn/assets/layout-classic-CYZ7q8Hg.js). The original public resource came from Chrome's cache. Its decompressed size was 3,348,666 bytes and its SHA-256 was `b0fdcd807a829900573406db91c81e0aa687c5f9954f771caf1bc97891ba1f37`.

The bundled modules were `/src/config/keyboards/weikav/3141-34818-VEGA108.ts` and `/src/config/keyboards/weikav/3141-65273-VEGA108 2.4G.ts`. The extractor parses object text without running the website's scripts. Copy `extract.cjs` and the matching bundle into a separate directory before running the command below. It overwrites same-named JSON files in that directory. Future site updates may change the filenames or object structure.

```sh
node extract.cjs layout-classic-CYZ7q8Hg.js
```

---

## 简体中文

[返回 VEGA Studio 首页](https://junclj.github.io/WEIKAV-VEGA108-Drivers/zh.html) · [Windows 安装教程](https://junclj.github.io/WEIKAV-VEGA108-Drivers/install-zh.html) · [故障排除](https://junclj.github.io/WEIKAV-VEGA108-Drivers/troubleshooting-zh.html) · [下载 Windows 版](https://github.com/junclj/WEIKAV-VEGA108-Drivers/releases/latest)

请在 **Assets** 下选择 <code>VEGA.Studio.exe</code>。VEGA Studio 是为维咖 WEIKAV VEGA108 键盘开发的第三方 Windows 配置工具。

进入 **Settings** 会自动读取设备设置和回报率，点击 **Read settings** 可刷新两者。选择 1000、4000 或 8000 Hz，点击 **Apply device settings** 并确认。更改回报率时，软件会重连并核对设备保存的档位，不测量实际每秒上报次数。

在 **06 LCD Display** 中打开 GIF 或静态图片，预览 150 × 128 的画面。连接 USB 数据线并按 **Fn + T** 后，工具会根据设备上限抽帧。**Upload to LCD** 将覆盖原有自定义内容，确认后请保持连接。用 **Fn + 小键盘 3** 查看动画。

双击 `VEGA Studio.exe` 打开英文桌面工具。使用说明见[桌面版指南](VEGA%20Studio%20Desktop.md)。下方保留最初提取设备定义时的中文记录。后续桌面版已实测两种模式均可读取设备信息，USB 有线配置接口为 `FF68 / 0061`，2.4G 接收器为 `FF60 / 0061`。

### WEIKAV VEGA108 开发参考

双击 VEGA108.html 离线查询。搜索框可输入 Spacebar 或 #83。两份 JSON 是官网前端的型号定义，保留原始字段。它们不包含个人设置、固件、图片本体或 HID 读写实现，未转换成 VIA 格式。

| 文件 | VID:PID | 产品名称 |
|---|---|---|
| VEGA108-2.4G.json | 0C45:FEF9 | VEGA108 2.4G |
| VEGA108-USB.json | 0C45:8802 | VEGA108 |

Windows 当前 USB 产品描述与 2.4G 版本匹配。多个型号共用 ID，建议同时核对产品名。接收器 MI_03 的 Usage Page / Usage 为 FF60 / 0061，MI_04 为 FF70 / 0071（均为十六进制）。网页通用筛选包含 FF60。接口用途、报告长度和命令格式仍需实测，不能据此推断 VIA 兼容性。USB 有线配置来自网页，未进行有线通信测试。

### 键位查询

以下 Node.js 代码从本地定义读取空格键。

~~~js
const config = require('./VEGA108-2.4G.json')
const keys = new Map(config.keyList.flat().map(k => [k.value, k]))
console.log(keys.get(83))
~~~

每份有六行，共 108 个唯一 value，范围 0 到 110，缺 97、98、101。value 是网页键位标识，不保证等于报文偏移。keyCode 和 key 也不能作为唯一标识，例如四个多媒体键的 keyCode 都是 0，Fn 的 key 为字符串 -1。routesName 控制网页功能入口，USB 多出 tft。两种模式都保留 tftConfig。

### 来源与复现

[官网入口](https://weikav.driveall.cn/custom-keys) 引用 main-rSGmSOuN.js 和 [layout-classic-CYZ7q8Hg.js](https://weikav.driveall.cn/assets/layout-classic-CYZ7q8Hg.js)。源文件取自 Chrome 对该公开资源的缓存，解压后共 3348666 字节，SHA-256 为 b0fdcd807a829900573406db91c81e0aa687c5f9954f771caf1bc97891ba1f37。

打包模块位于 /src/config/keyboards/weikav/ 下，分别为 3141-34818-VEGA108.ts 和 3141-65273-VEGA108 2.4G.ts。提取器只解析对象文本，不执行网页脚本。若要复现，将对应版本的脚本保存在新目录中，复制 extract.cjs 到该目录，运行以下命令。会覆盖该目录的同名 JSON。官网更新后文件名和对象结构可能改变。

~~~sh
node extract.cjs layout-classic-CYZ7q8Hg.js
~~~

