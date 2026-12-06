# Mall 电商后台接口自动化测试框架 (Mall API Automation)

## 项目简介
本项目基于开源微服务电商系统 `mall`，独立从 0 到 1 搭建了完整的 API 接口自动化测试框架。
采用数据驱动（DDT）设计，覆盖 8 大核心业务模块（登录、品牌、分类、商品、SKU、订单、退货、优惠券），实现了 **“接口请求 + 数据库落库”** 的双重闭环验证，并彻底解决了自动化测试中长链路数据的污染问题。

## 技术栈
- **编程语言**：Python 3.10
- **测试框架**：pytest
- **请求库**：requests
- **测试报告**：Allure Report
- **数据库**：MySQL + PyMySQL
- **接口调试与冒烟**：Postman + Newman
- **持续集成**：GitHub Actions

## 核心架构与亮点

1. **数据驱动测试 (DDT)**：脱离代码维护测试用例，基于 `Excel` 维护 177 条测试用例，代码零修改即可实现新增/变更。
2. **三层断言机制**：不仅校验 HTTP 状态码与业务 JSON Code，更通过 `PyMySQL` 引入数据库落库断言，杜绝“接口假成功”。
3. **独创“软断言”机制**：即使业务断言失败，框架依然会强行执行 SQL 查库，将“数据污染证据”完整保留在 Allure 报告中，最后统一抛出异常。
4. **环境自动治理 (防污染)**：利用 `pytest` 生命周期钩子，结合 `mysqldump`，实现**跑前整库快照备份，跑后一键还原**。无论测试期间怎么增删改，环境 100% 纯净。
5. **防雪崩与自动重试**：内置动态占位符替换机制，前置接口失败自动跳过后续依赖用例；内置 Token 过期 401 自动拦截重试器，保证长链路用例稳定性。

## 目录结构
```text
mall_api_auto/
├── data/
│   └── mall_testcases.xlsx    # 177条测试用例数据源
├── testcases/
│   └── test_run.py            # 核心测试执行引擎
├── utils/
│   └── excel_util.py          # Excel 解析工具
├── conftest.py                # 全局 Fixture、鉴权、环境备份与还原
├── pytest.ini                 # pytest 执行配置
├── requirements.txt           # 依赖清单
└── README.md
