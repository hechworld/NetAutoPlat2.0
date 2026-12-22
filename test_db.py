from db import init_db, firewall, switch
init_db()

# 测防火墙新建
fw_id = firewall.create_device({"name": "FW_Test", "host": "1.1.1.1"})
print("Firewall created with ID:", fw_id)

# 测交换机新建
sw_id = switch.create_device({"name": "SW_Test", "host": "2.2.2.2", "username": "admin"})
print("Switch created with ID:", sw_id)

# 删除防火墙1号，再新建一个，看能不能补上
firewall.delete_device(1)
fw_id_new = firewall.create_device({"name": "FW_New", "host": "3.3.3.3"})
print("New Firewall ID (should be 1):", fw_id_new)