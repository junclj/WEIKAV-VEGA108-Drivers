# VEGA Studio

用 Windows 桌面版 Chrome 或 Edge 打开同目录的 **VEGA Studio.html**。它内置两份键盘定义，可单独复制、离线运行。原有 VEGA108.html 仍是键位查询页。

## 连接与改键

1. 关闭占用键盘的官网驱动页面，唤醒键盘。选择 2.4G 或 USB，点击 **Connect keyboard** 并在浏览器里选择 VEGA108。蓝牙模式不支持。
2. 在 **Key mapping** 选择 Standard 或 Fn，先点键盘上的源键，再从下面选择目标。**Clear edit** 取消待应用的修改。要恢复单键默认值，用 **Reset → Factory key**。
3. **Apply layer** 只应用当前层的待处理项。确认列表后保持连接，等待写入和读回验证。**Undo last write** 可在同一次连接中撤销该层最后一次成功写入，断开后失效。
4. 先用 **Key test** 检查键盘输入。Fn、系统快捷键及部分多媒体键可能不会发送给浏览器。按 Shift + Tab 可移出测试控件。

## 其他功能

- **Advanced keys** 提供 SOCD 双键、MT 点按与长按、TGL 切换、CB 组合快捷键。添加后到普通层确认。SOCD 模式沿用固件编号。
- **Lighting** 先点 Read lighting，再调整内置灯效、颜色、亮度和速度。预览只模拟色调和节奏。未实现逐键灯光、音乐同步。
- **Macros** 在页面内点 Record，录入按键后全部松开，点 Stop。可点击事件修改延时。Save locally 后用 Upload to empty slot 上传，再选键和层，用 Bind device slot 和 Apply layer 绑定。仅支持一次播放。已有宏不会被列为本地录音。宏写入会重写索引与数据区，请勿中途断电。
- **Settings** 先点 Read settings，读取锁键和按键延迟。轮询率仅保存为本地偏好。Export JSON 导出当前连接模式的待应用改键、偏好和本地录制的宏，不是键盘完整备份。已写入的改键不再属于待应用项。导入会替换本地配置，宏槽号需与实际设备一致。
- **Display** 仅 USB 可用。导出居中裁剪的 150 × 128 PNG。屏幕上传、轮询率写入等操作请使用[官方驱动](https://weikav.driveall.cn/custom-keys)。

## 兼容性与开发

非官方工具，已在 Chrome 中模拟两种设备和 32、64 字节 HID 报告，尚未实机验证。首次请只改一个不常用键。如提示超时或校验失败，请停止连续写入，重新连接检查实际状态。原始设备定义文件不包含用户设置。

源码在 studio 目录。运行 `node studio/build.cjs` 重新生成单文件工具。`node studio/test.cjs` 另外生成模拟测试页 studio/test.html，请用独立浏览器配置打开测试页，以免与日常配置混淆。通过时显示 STUDIO_TEST_OK。
