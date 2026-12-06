# 用来读取测试用例

from openpyxl import load_workbook

def read_excel(file_path, sheet_name="测试用例"):
    """
    读取 Excel 测试用例文件
    :param file_path: Excel 文件的路径
    :param sheet_name: 工作表名称，默认读第一页
    :return: 一个列表，列表里装着每一行数据对应的字典
    """
    # 加载 Excel 工作簿
    wb = load_workbook(file_path)
    # 选中指定的 Sheet 页
    sheet = wb[sheet_name]

    # 获取第一行（表头），例如 ["用例编号", "请求方法", "接口路径", ...]
    headers = [cell.value for cell in sheet[1]]

    data_list = []
    # 从第二行开始遍历（min_row=2），values_only=True 表示只取单元格的值，不要公式和格式
    for row in sheet.iter_rows(min_row=2, values_only=True):
        # 如果这一行的第一列（用例编号）不是空的，说明这是一条有效用例
        if row[0]:
            # 把表头和这一行的数据一一对应，打包成字典：{"用例编号": "TC-001", "请求方法": "POST", ...}
            row_dict = dict(zip(headers, row))
            data_list.append(row_dict)

    return data_list