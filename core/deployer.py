import netmiko
from core.sha1_kex_patch import enable_sha1_kex
from db import log

# 在第一次创建 SSH 连接之前就把 SHA1 KEX 补回 paramiko
enable_sha1_kex()


def deploy_config(device, config_lines):
    try:
        vendor = str(device.get("vendor", "")).lower()
        if "huawei" in vendor or "华为" in vendor:
            driver = "huawei"
        elif "cisco" in vendor or "思科" in vendor:
            driver = "cisco_ios"
        else:
            driver = "hp_comware"

        conn_params = {
            "device_type": driver,
            "host": device["host"],
            "username": device["username"],
            "password": device["password"],
            "port": int(device.get("port") or 22),
            "timeout": 15,
            "conn_timeout": 15,
            "fast_cli": False,
            "global_delay_factor": 2,
        }

        net_connect = netmiko.ConnectHandler(**conn_params)
        net_connect.enable()
        net_connect.config_mode()

        for line in config_lines.splitlines():
            line = line.strip()
            if not line or line.startswith("#"): continue
            net_connect.send_command_timing(line)

        net_connect.exit_config_mode()
        net_connect.disconnect()
        return True, "配置下发成功。"

    except netmiko.NetmikoTimeoutException as e:
        return False, f"连接超时: 详情 {str(e)}"
    except netmiko.NetmikoAuthenticationException:
        return False, "认证失败（用户名或密码错误）"
    except Exception as e:
        return False, f"执行异常: {str(e)}"
