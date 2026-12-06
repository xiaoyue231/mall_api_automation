# 核心测试脚本
import sys
import io

# ⚠️ 强制将标准输出流设定为 UTF-8 编码。防止在 Windows 终端打印中文日志时报错
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pytest
import requests
import json
import allure
from utils.excel_util import read_excel

# 🌟 定义一个全局变量池，用来存放各种创建成功的 ID。
# 作用：比如用例 A 创建了品牌，拿到了 ID=60，存入这里；用例 B 要用时，直接从这里取。
GLOBAL_VARS = {}

# 后端服务的基础地址
BASE_URL = "http://localhost:8080"

# 调用工具类，把 Excel 里的 177 条用例全部读进内存，变成一个列表
CASES = read_excel("./data/mall_testcases.xlsx")
# 提取所有的用例编号（如 TC-LOGIN-001），用作 pytest 报告里的简短 ID，避免报告里显示一长串乱七八糟的字典
CASE_IDS = [c.get("用例编号", "未命名") for c in CASES]


# 告诉 Allure 报告，这是一个大模块
@allure.feature("mall电商后台接口自动化")
class TestMallApi:

    # 🌟 数据驱动核心：@pytest.mark.parametrize 会把 CASES 里的数据一条条喂给 case 参数
    @pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
    def test_all_cases(self, case, token, db):  # <--- token 和 db 是从全局配置里拿过来的
        # 1. 从字典（Excel的一行）中提取各个字段
        case_id = case.get("用例编号", "")
        title = case.get("用例标题", "")
        method = str(case.get("请求方法", "GET")).upper()  # 统一转成大写 POST/GET
        path = case.get("接口路径", "")
        req_data = case.get("请求参数/请求体", "")
        expect_code = case.get("预期业务码/断言", "")
        precondition = case.get("前置条件", "")

        # 2. 动态设置 Allure 报告的标题，显示为：TC-BRAND-021 - id有不存在，批量更新显示状态失败
        allure.dynamic.title(f"{case_id} - {title}")

        # 3. ⚠️ 特殊逻辑：如果是测试“登出”的用例，直接跳过。
        # 原因：一旦执行登出，后端 Token 就失效了，后面的 100 多条用例全部会报 401 错误。
        if "/admin/logout" in path and "成功" in title:
            pytest.skip("跳过登出接口，防止后续用例因为没有Token而崩溃")

        # 4. 处理请求头鉴权
        headers = {}
        # 如果前置条件里没写“未登录”，且不是登录接口本身，就带上 Token
        if "未登录" not in precondition and "login" not in path:
            headers["Authorization"] = token

        # 5. 解析请求参数（这是重点：要区分 Query 参数和 JSON 参数）
        is_query_format = False  # 🌟 标志位：记录这次请求到底是不是 Query 参数
        payload = {}
        if req_data and str(req_data) != "无":
            # 如果参数是以 { 或 [ 开头，说明它是 JSON 格式
            if str(req_data).startswith(("{", "[")):
                try:
                    payload = json.loads(str(req_data))
                except Exception as e:
                    print(f"JSON解析失败: {e}")
            # 如果参数里包含等号（比如 ids=58,59），说明它是 Query 参数
            elif "=" in str(req_data):
                is_query_format = True  # 标记为 Query 参数
                # 按 & 切分，再按 = 切分，塞进字典里
                for item in str(req_data).split("&"):
                    if "=" in item:
                        k, v = item.split("=", 1)
                        payload[k] = v

        # 拼接完整的 URL
        url = BASE_URL + path

        # ================== 🌟 防雪崩机制 1：替换 URL 中的占位符 ==================
        # 比如路径是 /brand/update/{new_brand_id}，把 {new_brand_id} 换成真实的数字
        for k, v in GLOBAL_VARS.items():
            url = url.replace(f"{{{k}}}", str(v))

        # 如果 URL 里还有没被替换的 {xxx}，说明前置接口挂了，没生成 ID，直接跳过当前用例！
        if "{" in url:
            pytest.skip(f"前置接口未成功生成变量，跳过当前用例。当前路径: {url}")
        # ======================================================================

        # ================== 🌟 防雪崩机制 2：替换参数中的占位符 ==================
        if payload:
            # 如果 payload 是字典或列表（JSON格式）
            if isinstance(payload, (dict, list)):
                # 先把它压平成一段 JSON 字符串，方便做文本替换
                payload_str = json.dumps(payload, ensure_ascii=False)
                # 遍历全局变量，把 "{new_product_id}" 替换成真实的数字
                for k, v in GLOBAL_VARS.items():
                    payload_str = payload_str.replace(f"{{{k}}}", str(v))
                # 替换完再还原成 Python 字典
                payload = json.loads(payload_str)
            else:
                # 如果是 Query 字符串，直接转为字符串后替换
                payload_str = str(payload)
                for k, v in GLOBAL_VARS.items():
                    payload_str = payload_str.replace(f"{{{k}}}", str(v))
                payload = payload_str
        # ==============================================================================

        # 6. 发送请求并记录到 Allure 报告中
        with allure.step(f"发送 {method} 请求"):

            # 定义一个内部函数专门负责发请求
            def send_request():
                if method == "POST":
                    # 如果是 Query 参数，用 params；如果是 JSON，用 json
                    if is_query_format:
                        return requests.post(url, params=payload, headers=headers)
                    else:
                        return requests.post(url, json=payload, headers=headers)
                else:
                    return requests.get(url, params=payload, headers=headers)

            # 打印日志，方便在终端排查到底发了什么参数
            print(f"\n========== 【DEBUG】Payload 类型: {type(payload)} | req_data: {req_data} ==========")
            print(f"========== 【DEBUG】实际发出去的 Payload: {payload}\n===========")

            response = send_request()

            # ================== 🌟 终极保险：Token 过期自动重试机制 ==================
            # 如果发现 401（未授权），说明 Token 失效了。立刻重新登录，拿新 Token 重发一次！
            if ("未登录" not in precondition) and (response.status_code == 401 or response.json().get("code") == 401):
                print(f"\n️ 发现 Token 失效，正在自动重新登录并重试用例: {case_id}")

                login_res = requests.post(f"{BASE_URL}/admin/login", json={"username": "admin", "password": "123456"})
                # ⚠️ 注意：这里必须加空格拼接！否则 BearereyJ 会导致解析失败
                new_token = login_res.json()["data"]["tokenHead"].strip() + " " + login_res.json()["data"][
                    "token"].strip()
                headers["Authorization"] = new_token
                response = send_request()  # 重新发一次请求
            # ======================================================================

            # 把响应体作为附件挂载到 Allure 报告里，开发一看就懂
            allure.attach(response.text, name="响应内容", attachment_type=allure.attachment_type.JSON)

        print(f"\n【执行】{case_id} {method} {url}")

        # 7. 核心断言逻辑（软断言）
        try:
            actual_code = response.json().get("code")
        except Exception:
            actual_code = response.status_code  # 防止后端返回 HTML 导致 json 解析崩溃

        business_assert_passed = True  # 记录业务断言是否成功
        business_error_msg = ""

        with allure.step("验证业务断言"):
            # 如果预期是 200 成功
            if "200" in str(expect_code) and "!=" not in str(expect_code):
                if actual_code != 200:
                    business_assert_passed = False
                    business_error_msg = f"失败， 预期成功但报错: {response.text}"
            # 如果预期是 失败（!=200）
            else:
                if actual_code == 200:
                    business_assert_passed = False
                    business_error_msg = f"失败， 预期失败但成功了！"

        # ================== 🌟 请求成功后，反查数据库提取真实 ID ==================
        # 如果接口返回 200，且是一个 create（创建）接口，我们需要提取它生成的 ID
        if actual_code == 200:
            resp_data = response.json().get("data")
            if "create" in path:
                module_name = path.split("/")[1]
                # 映射表：知道接口名，就知道去查哪张数据库表
                table_map = {"brand": "pms_brand", "productCategory": "pms_product_category", "product": "pms_product",
                             "coupon": "sms_coupon"}
                table_name = table_map.get(module_name)

                # 如果接口只返回了 1（受影响行数），我们就得自己去数据库查真实 ID
                if resp_data == 1 and table_name:
                    test_name = payload.get("name") if isinstance(payload, dict) else None
                    db.ping(reconnect=True)  # 检查数据库连接是否还活着
                    cur = db.cursor()
                    # 用 name 倒序查出最新插入的那条数据的 ID
                    if test_name:
                        sql = f"SELECT id FROM {table_name} WHERE name=%s ORDER BY id DESC LIMIT 1"
                        cur.execute(sql, (test_name,))
                    else:
                        sql = f"SELECT id FROM {table_name} ORDER BY id DESC LIMIT 1"
                        cur.execute(sql)

                    row = cur.fetchone()
                    if row:
                        real_id = row[0]
                        GLOBAL_VARS[f"new_{module_name}_id"] = real_id  # 存入全局变量池
                        print(f"\n 【数据库反查】成功从表 {table_name} 查出真实ID: new_{module_name}_id = {real_id}")
                # 如果接口很良心，直接返回了真实 ID，直接存起来
                elif resp_data != 1:
                    GLOBAL_VARS[f"new_{module_name}_id"] = resp_data
        # =================================================================================

        # ================== 终极版：数据库双重校验（正向+反向断言） ==================
        db_assert_passed = True
        result = None  # 防止没有数据库校验的用例执行到最后报未定义错误
        sql_str = case.get("数据库校验", "")

        if sql_str and sql_str != "无" and "select" in str(sql_str).lower():
            # 替换 SQL 里的变量，比如把 {new_brand_id} 换成真实的数字
            for k, v in GLOBAL_VARS.items():
                sql_str = sql_str.replace(f"{{{k}}}", str(v))

            with allure.step(f"数据库双重校验: {sql_str}"):
                db.ping(reconnect=True)
                cur = db.cursor()
                cur.execute(sql_str)
                result = cur.fetchone()

                allure.attach(str(result), name="数据库查询结果", attachment_type=allure.attachment_type.TEXT)

                # 🌟 核心逻辑：根据接口的结果和类型，推算数据库里应该是什么样
                if actual_code == 200:  # 如果接口成功了
                    if "delete" in path:  # 删除成功，数据库肯定查不到
                        expect_found = False
                        scene = "接口成功 + 删除 → 期望数据库查不到"
                    else:  # 创建/更新成功，数据库肯定查得到
                        expect_found = True
                        scene = "接口成功 + 创建/更新 → 期望数据库查得到"
                else:  # 如果接口失败了
                    if "create" in path:  # 创建失败，数据库绝对不能有脏数据
                        expect_found = False
                        scene = "接口失败 + 创建 → 期望数据库查不到（防脏数据落库）"
                    else:  # 更新/删除失败，原本合法的老数据不能被破坏
                        expect_found = True
                        scene = "接口失败 + 更新/删除 → 期望数据库查得到（防原数据被破坏）"

                actual_found = (result is not None)
                # 比对期望值和实际值
                db_assert_passed = (actual_found == expect_found)

                if db_assert_passed:
                    msg = (f"✅【数据库校验通过】{scene} | 实际查询结果: {result} | SQL: {sql_str}")
                    print(f"\n{msg}")
                    allure.attach(msg, name="数据库校验-通过", attachment_type=allure.attachment_type.TEXT)
                else:
                    msg = (f"❌【数据库校验失败】{scene} | 期望{'查得到' if expect_found else '查不到'}，"
                           f"实际{'查得到' if actual_found else '查不到'} | 实际查询结果: {result} | SQL: {sql_str}")
                    print(f"\n{msg}")
                    allure.attach(msg, name="数据库校验-失败", attachment_type=allure.attachment_type.TEXT)

        # =========================================================
        # 最后，在用例彻底执行完毕后，统一抛出异常
        # 为什么在这里抛？因为前面用软断言，不管错没错都把查库做完了，保住了证据！
        # =========================================================
        if not business_assert_passed:
            pytest.fail(business_error_msg)

        if not db_assert_passed:
            pytest.fail(f"数据库校验失败。SQL: {sql_str}，查询结果: {result}")
        # ==============================================================================