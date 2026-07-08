from farm_watering.app import run
from farm_watering.windows import is_admin, restart_as_admin


if __name__ == "__main__":
    if is_admin():
        run()
    elif not restart_as_admin():
        raise SystemExit("需要管理员权限捕获王者荣耀窗口的键盘输入，且用户取消了 UAC 授权。")
