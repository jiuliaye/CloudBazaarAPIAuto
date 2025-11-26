import allure
import pytest

from common.readyaml import get_testcase_yaml
from base.apiutil_business import RequestBase
from base.generateId import m_id, c_id


# 注意：业务场景的接口测试要调用base目录下的apiutil_business文件

@allure.feature(next(m_id) + '电子商务管理系统（业务场景）')
class TestBusinessScenario:

    @allure.story(next(c_id) + '商品列表到下单支付流程')
    @pytest.mark.parametrize('case_info', get_testcase_yaml('./testcase/BusinessInterface/BusinessScenario.yml'))   # 通过get_testcase_yaml方法，读取yaml文件，return一个列表，使用这个列表做数据驱动parametrize
    def test_business_scenario(self, case_info):    # case_info一定是[baseInfo,testCase]
        allure.dynamic.title(case_info['baseInfo']['api_name'])     # 设置allure的title为baseInfo的api_name
        RequestBase().specification_yaml(case_info) # 调用“规范yaml的方法”，这个方法会提取case_info数据，并且调用sendrequest.run_main方法发送请求
