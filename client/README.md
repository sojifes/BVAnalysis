# 猪猪B站剪贴板链接解析工具（Windows）

托盘常驻的剪贴板辅助工具：在 B 站点击"分享"后自动调用 BVAnalysis 服务器解析直链，回填到剪贴板；如果是分 P / 合集则弹出列表窗口供逐个解析。

## 功能

- 监听剪贴板，仅识别 `BV+10位字符` / `bilibili.com/video/...` / `b23.tv/...`，其它内容一概不处理
- b23.tv 短链自动 HEAD 跟随重定向解析出 BV
- 单视频：自动写回 .mp4 直链，托盘通知
- 分 P 或合集：先解析当前 P / 当前 BV 写回剪贴板，再弹出列表窗口（同一时间只存在一个），列表里每条独立"解析+复制"按钮
- 复制按钮三态：未复制 / 刚复制（绿）/ 之前复制过（琥珀）；持久化到本地。同窗口同时只有一个 key 处于"刚复制"状态，新点击会让旧的降级
- 设置项：服务器地址、监听开关、通知开关、提示音开关 + 自定义 .wav、合集弹窗开关、Windows 开机自启

## 运行（Windows，源码方式）

```bat
pip install -r requirements.txt
python main.py
```

或后台无控制台启动：
```bat
pythonw main.py
```

## 打包成单文件 .exe

在 Windows 上运行（PyInstaller 不能从 Linux 交叉编译到 Windows）：

```bat
build.bat
```

输出 `dist\PiggyBVClient.exe`。

## 配置文件位置

- Windows: `%APPDATA%\PiggyBVClient\config.json`
- Linux:   `~/.config/PiggyBVClient/config.json`

可手动编辑或在"设置"对话框中修改。

## 隐私

- **不收集、不上传、不存储**任何剪贴板内容
- 触发处理的判定**完全本地**完成，不符合 B 站链接特征的剪贴板内容**不会被读入应用逻辑**
- 仅识别到的 BV 号会发送到你在"设置"中配置的服务器（默认 `http://localhost:5000`，由你自部署）
- 不连接任何第三方分析、统计、遥测服务

## 作者

qiandao &amp; Claude
