# BVAnalysis 服务器部署指南

## 一、快速测试（Flask 自带开发服务器）

适合本机调试或临时验证。**不要用于生产**——单线程、无并发、有调试接口。

```bash
pip install -r requirements.txt
python app.py
# 监听 0.0.0.0:5000
```

## 二、Linux 生产部署（推荐 gunicorn）

```bash
pip install -r requirements.txt
pip install gunicorn

# 4 个 worker，监听 0.0.0.0:5000
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

简单后台跑：
```bash
nohup gunicorn -w 4 -b 0.0.0.0:5000 app:app > server.log 2>&1 &
```

### 用 systemd 管理（推荐）

把项目放到 `/opt/bvanalysis`，创建 `/etc/systemd/system/bvanalysis.service`：

```ini
[Unit]
Description=BVAnalysis Bilibili Resolver
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/bvanalysis
ExecStart=/usr/bin/python3 -m gunicorn -w 4 -b 0.0.0.0:5000 app:app
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

启用：
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now bvanalysis
sudo systemctl status bvanalysis
journalctl -u bvanalysis -f   # 看实时日志
```

## 三、Windows 服务器（waitress）

```cmd
pip install -r requirements.txt
pip install waitress

waitress-serve --host=0.0.0.0 --port=5000 app:app
```

## 四、Nginx 反代（可选，绑域名 + HTTPS）

```nginx
server {
    listen 443 ssl http2;
    server_name bv.example.com;

    ssl_certificate     /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 五、可选：登录态（拿更高画质 / VIP 内容）

未登录状态下 B 站 API 返回的视频清晰度受限。如需登录态：

1. 浏览器登录 b站
2. 打开 DevTools → Application → Cookies → `https://www.bilibili.com`
3. 复制 `SESSDATA` 的值
4. 改写 `data.json`：

```json
{
    "SESSDATA": "你的_SESSDATA_值"
}
```

> ⚠️ `SESSDATA` 等同登录凭证。**不要把带有效 SESSDATA 的部署对外开放**，否则陌生人通过你的服务调用 B 站 API 时会用你的账号身份。

## 六、防火墙 / 安全

服务监听 5000。如果你的机器是公网 VPS：
- 不需要对外开放：用 `127.0.0.1:5000` 替换 `0.0.0.0:5000`，仅本机 / SSH 隧道访问
- 想对外开放：建议套 Nginx + HTTPS（见第四节），并考虑加一层 IP 白名单或 HTTP Basic Auth
- 防火墙：`ufw allow 5000/tcp`（或仅 `ufw allow 443`）

## 七、客户端连接

把客户端的"设置 → 服务器地址"改成你的部署地址即可，例如：
- `http://192.168.1.100:5000`
- `https://bv.example.com`
