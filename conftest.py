# 全局配置(获取token、连接数据库)
import sys

# 安全地将标准输出流设定为 UTF-8 编码（兼容 Python 3.7+）
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import os
# 把当前文件所在目录加入环境变量，防止终端运行时报 ModuleNotFoundError
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import pytest, requests, subprocess, webbrowser
import pymysql

BASE_URL = "http://localhost:8080"

# ================== Fixture：获取 Token ==================
# ⚠️ 这里用 scope="session"（全局只登录一次）。
# 如果设成 function（每次都登录），跑 177 条用例会登录 177 次，直接被后端风控当成黑客拦截！
@pytest.fixture(scope="session")
def token():
    r = requests.post(f"{BASE_URL}/admin/login", json={"username": "admin", "password": "123456"})
    # 注意：strip() 去除首尾空格，中间拼接一个空格，确保是 "Bearer eyJ..."
    return r.json()["data"]["tokenHead"].strip() + " " + r.json()["data"]["token"].strip()

# ================== Fixture：数据库连接 ==================
@pytest.fixture(scope="session")
def db():
    """全局数据库连接，贯穿所有测试用例"""
    conn = pymysql.connect(
        host="localhost", user="root", password="1234",
        database="mall", charset="utf8mb4", autocommit=True
    )
    yield conn  # 用例执行期间，把连接交出去使用
    conn.close() # 所有用例跑完后，关闭连接

# ================== 🌟 终极护城河：测试开始前，备份整个数据库 ==================
DUMP_FILE = "./mall_backup.sql" # 备份文件的路径

def pytest_sessionstart(session):
    print("\n" + "=" * 50)
    print(">>> 开始备份了！正在备份整个 mall 数据库...")
    # 调用系统命令 mysqldump，把整个库“拍照”存下来
    # 备份部分
    subprocess.run(
        f'mysqldump --defaults-extra-file=my.cnf --default-character-set=utf8mb4 mall > "{DUMP_FILE}"',
        shell=True,
    )
    print("✅ 数据库备份完成！")
    print("=" * 50 + "\n")


# ================== 🌟 测试跑完后的：生成报告 + 还原数据库 ==================
def pytest_sessionfinish(session, exitstatus):
    print("\n" + "=" * 50)
    print("测试执行完毕，正在打包单文件报告...")

    single_dir = "./allure-single-report"
    # 核心区别：加了 --single-file 参数！把所有的 CSS/JS/数据塞进一个 html 里，方便微信发送
    subprocess.run(f"allure generate ./allure-results --single-file -o {single_dir} --clean", shell=True)

    # 自动在浏览器里打开看一眼
    index_path = os.path.abspath(os.path.join(single_dir, "index.html"))
    webbrowser.open(f"file:///{index_path}")

    print(f"✅ 单文件报告已生成！请去左侧找 {single_dir}/index.html。")
    print("=" * 50 + "\n")

    # ================== 🌟 时光倒流：整库还原 ==================
    print("\n>>> 开始还原了！正在还原整个 mall 数据库...")
    try:
        # 调用 mysql 命令，把刚才拍的“照片”导回数据库。把测试产生的脏数据瞬间抹除！
        # 还原部分
        subprocess.run(
            f'mysql --defaults-extra-file=my.cnf --default-character-set=utf8mb4 mall < "{DUMP_FILE}"',
            shell=True, check=True,
        )
        print("✅ 数据库已整库还原，测试产生的脏数据已全部清除，环境恢复干净！")
    except Exception as e:
        print(f"⚠️ 还原失败，请手动执行: mysql -uroot -p1234 mall < {DUMP_FILE}，错误: {e}")

    print("=" * 50 + "\n")




# # 测试跑完后自动打开报告的操作
# def pytest_sessionfinish(session, exitstatus):
#     print("\n" + "=" * 50)
#     print("测试执行完毕，正在生成并启动本地报告...")
#
#     # 1. 生成常规的多文件报告（存在 allure-report 文件夹）
#     subprocess.run("allure generate ./allure-results -o ./allure-report --clean", shell=True)
#
#     # 2. 启动本地服务并自动打开浏览器（这种方式自己看绝对不白屏）
#     subprocess.Popen("allure open ./allure-report", shell=True)
#     print("✅ 本地报告已启动，浏览器即将弹出。")
#     print("=" * 50 + "\n")
#     # 3. 👑 全局兜底清理数据库脏数据
