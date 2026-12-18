# WEIKAV VEGA108 开发参考

双击 VEGA108.html 离线查询。搜索框可输入 Spacebar 或 #83。两份 JSON 是官网前端的型号定义，保留原始字段。它们不包含个人设置、固件、图片本体或 HID 读写实现，未转换成 VIA 格式。

| 文件 | VID:PID | 产品名称 |
|---|---|---|
| VEGA108-2.4G.json | 0C45:FEF9 | VEGA108 2.4G |
| VEGA108-USB.json | 0C45:8802 | VEGA108 |

Windows 当前 USB 产品描述与 2.4G 版本匹配。多个型号共用 ID，建议同时核对产品名。接收器 MI_03 的 Usage Page / Usage 为 FF60 / 0061，MI_04 为 FF70 / 0071（均为十六进制）。网页通用筛选包含 FF60。接口用途、报告长度和命令格式仍需实测，不能据此推断 VIA 兼容性。USB 有线配置来自网页，未进行有线通信测试。

## 键位查询

以下 Node.js 代码从本地定义读取空格键。

~~~js
const config = require('./VEGA108-2.4G.json')
const keys = new Map(config.keyList.flat().map(k => [k.value, k]))
console.log(keys.get(83))
~~~

每份有六行，共 108 个唯一 value，范围 0 到 110，缺 97、98、101。value 是网页键位标识，不保证等于报文偏移。keyCode 和 key 也不能作为唯一标识，例如四个多媒体键的 keyCode 都是 0，Fn 的 key 为字符串 -1。routesName 控制网页功能入口，USB 多出 tft。两种模式都保留 tftConfig。

## 来源与复现

[官网入口](https://weikav.driveall.cn/custom-keys) 引用 main-rSGmSOuN.js 和 [layout-classic-CYZ7q8Hg.js](https://weikav.driveall.cn/assets/layout-classic-CYZ7q8Hg.js)。源文件取自 Chrome 对该公开资源的缓存，解压后共 3348666 字节，SHA-256 为 b0fdcd807a829900573406db91c81e0aa687c5f9954f771caf1bc97891ba1f37。

打包模块位于 /src/config/keyboards/weikav/ 下，分别为 3141-34818-VEGA108.ts 和 3141-65273-VEGA108 2.4G.ts。提取器只解析对象文本，不执行网页脚本。若要复现，将对应版本的脚本保存在新目录中，复制 extract.cjs 到该目录，运行以下命令。会覆盖该目录的同名 JSON。官网更新后文件名和对象结构可能改变。

~~~sh
node extract.cjs layout-classic-CYZ7q8Hg.js
~~~
