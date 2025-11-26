# -*- coding: utf-8 -*-
# sys.path.insert(0, "..")


from common.sendrequest import SendRequest
from common.readyaml import ReadYamlData
from common.recordlog import logs
from conf.operationConfig import OperationConfig
from common.assertions import Assertions
from common.debugtalk import DebugTalk
import allure
import json
import jsonpath
import re
import traceback
from json.decoder import JSONDecodeError

assert_res = Assertions()


class RequestBase(object):
    def __init__(self):
        self.run = SendRequest()
        self.read = ReadYamlData()
        self.conf = OperationConfig()

    def handler_yaml_list(self, data_dict):
        """处理yaml文件测试用例请求参数为list情况，以数组形式"""
        try:
            for key, value in data_dict.items():  # 遍历字典的所有键值对（key：参数名，value：参数值）
                if isinstance(value, list):  # 判断当前参数值是否为列表类型
                    # 关键处理逻辑：
                    # 1. 先将列表用逗号拼接成字符串（例如 [1,2,3] → "1,2,3"；["a","b"] → "a,b"）
                    # 2. 再将拼接后的字符串按逗号分割，生成新的列表（例如 "1,2,3" → ['1','2','3']）
                    # 目的：统一列表格式，避免 YAML 解析后出现嵌套列表或格式混乱的情况
                    value_lst = ','.join(value).split(',')
                    data_dict[key] = value_lst  # 将处理后的标准列表赋值回原字典对应键
                return data_dict  # 遍历完成后，返回处理后的字典
        except Exception:
            logs.error(str(traceback.format_exc()))  # 捕获所有异常（如字典格式错误、列表元素非字符串等），打印详细错误堆栈信息到日志

    # 热处理 yaml 中的表达式
    def replace_load(self, data):
        """yaml数据替换解析"""
        str_data = data  # 初始化str_data，为传入的原始数据
        if not isinstance(data, str):  # 统一转化为Json字符串，便于解析
            str_data = json.dumps(data, ensure_ascii=False)
        for i in range(str_data.count('${')):  # 此时认为str_data是一个动态参数表达式，根据字符串中"${"的出现次数循环，确保所有动态参数都被替换
            if '${' in str_data and '}' in str_data:  # 如果当前字符串中还存在未处理的动态参数标记"${"和"}"，就继续处理
                start_index = str_data.index('$')  # 找到"$"的起始索引（动态参数的开始位置）
                end_index = str_data.index('}', start_index)  # 找到"}"的结束索引（动态参数的结束位置）
                ref_all_params = str_data[start_index:end_index + 1]  # 截取完整的动态参数表达式，如：${get_yaml_data(loginname)}
                func_name = ref_all_params[2:ref_all_params.index("(")]  # 获取表达式中的函数名
                func_params = ref_all_params[ref_all_params.index("(") + 1:ref_all_params.index(")")]  # 获取表达式中，函数里的参数
                extract_data = getattr(DebugTalk(), func_name)(
                    *func_params.split(
                        ',') if func_params else "")  # 调用DebugTalk类中对应的函数并传入参数，返回给 extract_data，这样就几乎完成了动态参数的替换
                if extract_data and isinstance(extract_data, list):
                    extract_data = ','.join(e for e in extract_data)  # 如果函数返回结果是列表，将其转换为逗号分隔的字符串
                str_data = str_data.replace(ref_all_params,
                                            str(extract_data))  # 用函数返回的实际值替换原始字符串中的动态参数表达式，于是str_data中就不包含动态参数表达式了
        if data and isinstance(data, dict):  # 如果原始数据是字典类型，将JSON字符串（str_data）转换回字典，并处理字典中的列表参数
            data = json.loads(str_data)  # data转换为字典
            self.handler_yaml_list(data)  # 通过handler_yaml_list，列表中的每一项都会是字符或字符串，统一格式
        else:
            data = str_data  # 非字典类型（字符串、列表等）可以直接使用，所以直接return 使用处理后的字符串作为结果
        return data  # return

    def specification_yaml(self, case_info):  # 传入一个case_info：[baseInfo,testCase]
        """
        规范yaml测试用例的写法
        :param case_info: list类型,调试取case_info[0]-->dict
        :return:
        """
        params_type = ['params', 'data', 'json']
        cookie = None

        # 处理baseInfo，进行相应的封装
        try:
            # 封装url
            base_url = self.conf.get_section_for_data('api_envi', 'host')  # config.ini下的[api_envi] host = ...
            # base_url = self.replace_load(case_info['baseInfo']['url'])
            url = base_url + case_info["baseInfo"]["url"]
            allure.attach(url, f'接口地址：{url}')
            # 封装api_name
            api_name = case_info["baseInfo"]["api_name"]
            allure.attach(api_name, f'接口名：{api_name}')
            # 封装method
            method = case_info["baseInfo"]["method"]
            allure.attach(method, f'请求方法：{method}')
            # 封装header
            header = self.replace_load(case_info["baseInfo"]["header"])
            allure.attach(str(header), '请求头信息', allure.attachment_type.TEXT)

            # 这里不能直接 cookie = case_info["baseInfo"]["cookies"]，因为case_info["baseInfo"]["cookies"]有可能是动态参数（需要热加载），所以需要一个新的方法 replace_load 来解析它
            try:
                cookie = self.replace_load(case_info["baseInfo"][
                                               "cookies"])
                allure.attach(str(cookie), 'Cookie', allure.attachment_type.TEXT)
            except:
                pass

            # 接下来，处理testCase
            for tc in case_info["testCase"]:
                # 封装case_name
                case_name = tc.pop("case_name")
                allure.attach(case_name, f'测试用例名称：{case_name}', allure.attachment_type.TEXT)

                # 断言结果解析替换
                val = self.replace_load(tc.get('validation'))
                tc['validation'] = val  # 假设为'[{"contains": {"error_code": "0000"}}]'

                # 字符串形式的列表转换为list类型：删除'validation'键，返回'[{"contains": {"error_code": "0000"}}]'，然后将'[{"contains": {"error_code": "0000"}}]'转换为字典
                validation = eval(tc.pop('validation'))
                allure_validation = str([str(list(i.values())) for i in validation])
                allure.attach(allure_validation, "预期结果", allure.attachment_type.TEXT)

                # 解析需要提取的内容
                extract = tc.pop('extract', None)
                extract_lst = tc.pop('extract_list', None)

                # 检查：是否还有key为['params', 'data', 'json']，有的话转换为字典或字符串，或进行动态参数替换
                for key, value in tc.items():
                    if key in params_type:
                        tc[key] = self.replace_load(value)

                # 尝试从 tc 字典中移除键为 "files" 的项，并返回其值。如果 "files" 键不存在，则返回 None
                file, files = tc.pop("files", None), None
                if file is not None:    # 如果file不为None，根据fv 以二进制读取模式打开文件，并返回一个文件对象
                    for fk, fv in file.items():
                        allure.attach(json.dumps(file), '导入文件')
                        files = {fk: open(fv, 'rb')}    #生成files字典

                # 封装，调用SendRequest().run_main发送请求，实际上就是调用requests.session().request()
                res = self.run.run_main(name=api_name,  # self.run = SendRequest()
                                        url=url,
                                        case_name=case_name,
                                        header=header,
                                        cookies=cookie,
                                        method=method,
                                        file=files, **tc)
                res_text = res.text
                allure.attach(res_text, '接口响应信息', allure.attachment_type.TEXT)
                status_code = res.status_code
                allure.attach(self.allure_attach_response(res.json()), '接口响应信息', allure.attachment_type.TEXT)

                # 返回响应后，做最后的两件事，提取数据和处理断言
                try:
                    # 提取数据：这里传入上述提取出的extract表达式，以及传入res_text，可以简单的进行提取
                    res_json = json.loads(res_text)
                    if extract is not None:
                        self.extract_data(extract, res_text)
                    if extract_lst is not None:
                        self.extract_data_list(extract_lst, res_text)
                    # 处理断言：这里传入上述提取出的断言表达式，以及传入res_json，可以简单的进行断言
                    assert_res.assert_result(validation, res_json, status_code)
                # 处理异常
                except JSONDecodeError as js:
                    logs.error("系统异常或接口未请求！")
                    raise js
                except Exception as e:
                    logs.error(str(traceback.format_exc()))
                    raise e
        except Exception as e:
            logs.error(e)
            raise e

    @classmethod
    def allure_attach_response(cls, response):
        if isinstance(response, dict):
            allure_response = json.dumps(response, ensure_ascii=False, indent=4)
        else:
            allure_response = response
        return allure_response

    def extract_data(self, testcase_extract, response):
        """
        提取接口的返回参数，支持正则表达式和json提取，提取单个参数
        :param testcase_extract: testcase文件yaml中的extract值
        :param response: 接口的实际返回值,str类型
        :return:
        """
        pattern_lst = ['(.+?)', '(.*?)', r'(\d+)', r'(\d*)']
        try:
            for key, value in testcase_extract.items():
                for pat in pattern_lst:
                    if pat in value:
                        ext_list = re.search(value, response)
                        if pat in [r'(\d+)', r'(\d*)']:
                            extract_date = {key: int(ext_list.group(1))}
                        else:
                            extract_date = {key: ext_list.group(1)}
                        logs.info('正则提取到的参数：%s' % extract_date)
                        self.read.write_yaml_data(extract_date)
                if "$" in value:
                    ext_json = jsonpath.jsonpath(json.loads(response), value)[0]
                    if ext_json:
                        extract_date = {key: ext_json}
                    else:
                        extract_date = {key: "未提取到数据，该接口返回结果可能为空"}
                    logs.info('json提取到参数：%s' % extract_date)
                    self.read.write_yaml_data(extract_date)
        except:
            logs.error('接口返回值提取异常，请检查yaml文件extract表达式是否正确！')

    def extract_data_list(self, testcase_extract_list, response):
        """
        提取多个参数，支持正则表达式和json提取，提取结果以列表形式返回
        :param testcase_extract_list: yaml文件中的extract_list信息
        :param response: 接口的实际返回值,str类型
        :return:
        """
        try:
            for key, value in testcase_extract_list.items():
                if "(.+?)" in value or "(.*?)" in value:
                    ext_list = re.findall(value, response, re.S)
                    if ext_list:
                        extract_date = {key: ext_list}
                        logs.info('正则提取到的参数：%s' % extract_date)
                        self.read.write_yaml_data(extract_date)
                if "$" in value:
                    # 增加提取判断，有些返回结果为空提取不到，给一个默认值
                    ext_json = jsonpath.jsonpath(json.loads(response), value)
                    if ext_json:
                        extract_date = {key: ext_json}
                    else:
                        extract_date = {key: "未提取到数据，该接口返回结果可能为空"}
                    logs.info('json提取到参数：%s' % extract_date)
                    self.read.write_yaml_data(extract_date)
        except:
            logs.error('接口返回值提取异常，请检查yaml文件extract_list表达式是否正确！')
