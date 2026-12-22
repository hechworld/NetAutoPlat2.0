# NetAutoPlat 2.0

面向中小型网络的**多厂商配置管理与批量操作平台**。本机启动后是一个 Web 界面 + 系统托盘程序，用于统一管理防火墙、交换机、Linux 服务器的资产信息、配置备份、批量命令与连通性巡检。

---

## 功能一览

| 模块 | 说明 |
|---|---|
| 资产清单 | 防火墙 / 交换机 / Linux 三类资产，支持手工录入、Excel 模板导入导出、启停用 |
| 配置拉取 | 按计划或手动拉取设备配置，自动比对内容变化并生成版本 |
| 配置下发 | 勾选设备批量下发同一段配置，逐台返回执行结果 |
| 配置查看 | 批量执行只读命令（`display` / `show`），左右双栏对照不同设备回显，结果自动归档 |
| 连通性检测 | 资产清单内一键 ICMP 检测，结果显示在「连通」列 |
| 运行日志 | 拉取 / 下发 / 服务日志分通道记录，界面实时刷新 |
| 参数设置 | 拉取周期、并发数、各类归档目录、FTP/SFTP 服务参数 |

---

## 环境要求

- Windows（界面、托盘、ICMP 检测均按 Windows 适配）
- Python 3.10 及以上（开发环境为 3.13）
- 设备侧需开启 SSH / FTP / SFTP，具体方式见下方「三种设备的拉取方式」

## 快速开始

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

启动后浏览器访问：**http://127.0.0.1:49756**

> 默认只监听 `127.0.0.1`。若要让同事通过浏览器访问，把 `main.py` 里的 `HOST` 改成 `0.0.0.0`，并放行对应端口的入站规则（注意：界面无登录鉴权，仅限内网使用）。

---

## 目录结构

```
NetAutoPlat2.0/
├── main.py                 启动入口：初始化数据库、后台线程、FTP/SFTP、托盘、Web 服务
├── core/
│   ├── puller.py           配置拉取（交换机 SCP/FTP、防火墙接收、Linux 命令）
│   ├── deployer.py         配置下发（Netmiko）
│   ├── shower.py           配置查看：只读命令执行 + 回显归档 + 索引维护
│   ├── pingcheck.py        连通性检测（系统 ping，识别假成功）
│   ├── worker.py           定时拉取与手动拉取队列
│   ├── receiver.py         接收文件落地与解析
│   ├── ftp_server.py       FTP 服务（供防火墙回传配置）
│   ├── sftp_server.py      SFTP 服务
│   ├── sha1_kex_patch.py   老设备 SHA1 算法兼容补丁
│   └── tray.py             系统托盘
├── db/
│   ├── base.py             数据库初始化、设置项、日志、路径解析
│   ├── firewall.py         防火墙资产
│   ├── switch.py           交换机资产
│   └── linux.py            Linux 资产
├── web/
│   ├── app.py              FastAPI 应用
│   ├── api.py              资产 / 拉取 / 下发 / 设置 / 导入导出接口
│   ├── show_api.py         配置查看接口
│   ├── ping_api.py         连通性检测接口
│   ├── ui.py               主页面（HTML + JS）
│   ├── show_ui.py          配置查看页片段（注入主页面）
│   └── ping_ui.py          连通性检测脚本片段（注入主页面）
├── data/                   运行期数据（不入库，见下方说明）
├── requirements.txt
└── NetAutoPlat.spec        PyInstaller 打包配置
```

---

## 数据目录与归档规则

`data/` 全部是运行期数据，**不纳入版本管理**：

| 路径 | 内容 |
|---|---|
| `data/netcfg.db` | 资产、设置、配置版本索引（SQLite） |
| `data/configs/firewall/` | 防火墙配置归档 |
| `data/configs/switch/` | 交换机配置归档 |
| `data/configs/linux/` | Linux 配置归档 |
| `data/show/` | 只读命令回显归档 + `_index.json` |
| `data/incoming/` | FTP/SFTP 接收暂存 |
| `data/logs/` | 运行日志 |

命名规则：`{设备名称}_{IP}_v{版本号}_{时间戳}.cfg`，内容无变化时不生成新版本，每设备保留最近 5 个版本。

配置查看的归档命名：`{设备名称}_{命令}_{YYYYMMDD_HHMMSS}.txt`，同一秒内重复执行自动追加 `-1`、`-2`，**不覆盖**已有记录。

---

## 三种设备的拉取方式

| 类型 | 方式 |
|---|---|
| 交换机 | SSH 登录后通过 SCP 或 FTP 取配置文件（如 H3C 的 `flash:/startup.cfg`） |
| 防火墙 | 设备主动向本机 FTP/SFTP 回传配置，由 `receiver` 落地解析 |
| Linux | SSH 登录执行「Linux 默认抓取路径」中配置的命令（默认 `/etc/fstab`、`/etc/hosts`、`/etc/resolv.conf`） |

---

## 配置查看的只读约束

「配置查看」只允许执行只读命令，按**第一个词**判定，支持厂商缩写：

- 是 `display` 的前缀且长度 ≥ 3：`dis`、`disp`、`dis int bri` 均可
- 是 `show` 的前缀且长度 ≥ 2：`sh`、`sho ver` 均可
- 完整等于：`dir`、`more`、`ping`、`ping6`、`tracert`、`traceroute`
- 含换行、`;`、`&` 的命令直接拦截，防止拼接多条命令

判定方向是「用户输入是否为 show 的前缀」，因此 `shutdown` 这类写操作不会被 `sh` 放行。命令输错不做语义校验，设备返回的错误信息会原样展示并归档。

---

## 端口

| 端口 | 用途 | 默认 |
|---|---|---|
| 49756 | Web 界面 | 仅本机 |
| 21 | FTP 服务（防火墙回传） | 可在设置页修改 |
| 2222 | SFTP 服务（防火墙回传） | 可在设置页修改 |

---

## 打包为可执行文件

```powershell
.\.venv\Scripts\pyinstaller NetAutoPlat.spec --noconfirm
```

产物在 `dist\NetAutoPlat\`，整个目录压缩即可分发，目标机器无需安装 Python。

---

## 安全说明（重要）

1. **资产密码是明文存储**在 `data/netcfg.db` 中，请限制该文件的访问权限，且不要提交到代码仓库。
2. **首次部署后请立即在「参数设置」页修改 FTP / SFTP 的默认账号密码**，并确认端口只对内网开放。
3. Web 界面**没有登录鉴权**，能访问端口的人即可修改资产、下发配置、执行命令。请只在内网使用，不要映射到公网。
4. 配置查看模块只读，但下发模块仍是完整的配置变更通道，批量操作前请确认勾选范围。

---

## 许可

内部运维工具，未附带开源许可证。如需对外分发请先确认合规要求。
