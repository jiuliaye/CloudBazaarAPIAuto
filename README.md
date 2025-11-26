# ☁️ CloudBazaarAPIAuto 云市易选接口测试自动化框架

## 1. 框架结构

- base 基础类封装
  - 以 apiutil_business.py 为例，该模块中封装了将用例的 yaml 文件解析为请求四要素的方法，是 business 测试用例的基础类
- common  公共方法封装（大量可复用的工具函数）
  - 以 sendrequest.py 为例，该模块封装了 get/post 等发送请求的可复用的工具函数
- conf  存放全局配置文件目录
  - config.ini 存放一些随时可能会更改的数据，如连接配置信息，通过 operationConfig.py 读取
  - setting.py 存放项目常量和路径，是项目中不常变动的基础设置，其他模块直接 import 即可
- data  存放测试数据路径，用于接口测试自动化的参数化和数据驱动
- logs  存放测试日志目录
- report    测试报告生成目录，目前支持生成两种形式的报告（allure/html）
- testcase  存放测试用例文件目录
- venv  本框架使用的虚拟环境
- conftest.py 全局操作固件 fixture
- environment.xml  Allure 测试报告中展示的环境信息
- extract.yaml 接口依赖参数的存放文件
- pytest.ini pytest 框架规范约束，名称是固定写法不可更改
- requirements.txt 本框架所使用的到的第三方库
- run.py 主程序入口

## 2. 用例模板

```yaml
- baseInfo:
    description: 业务场景测试用例编写示范
    api_name: 商品列表
    url: /coupApply/cms/goodsList
    method: Get
    header:
      Content-Type: application/x-www-form-urlencoded;charset=UTF-8
      token: ${get_extract_data(token)}
  testCase:
    - case_name: 获取商品列表
      params:
        msgType: getHandsetListOfCust
        page: 1
        size: 20
      validation:
        - contains: { 'error_code': '0000' }
      extract_list:
        goodsIds: $.goodsList[*].goodsId
- baseInfo:
    api_name: 商品详情
    url: /coupApply/cms/productDetail
    method: post
    header:
      Content-Type: application/json;charset=UTF-8
  testCase:
    - case_name: 获取商品详情
      json:
        pro_id: ${get_extract_data(goodsIds,1)}
        page: 1
        size: 20
      validation:
        - eq: { 'error_code': '0000' }
- baseInfo:
    api_name: 提交订单
    url: /coupApply/cms/placeAnOrder
    method: post
    header:
      Content-Type: application/json;charset=UTF-8
  testCase:
    - case_name: 详情页面选择规格，提交订单
      json:
        goods_id: ${get_extract_data(goodsIds,1)}
        number: 2
        propertyChildIds: "2:9"
        inviter_id: 127839112
        price: "128"
        freight_insurance: "0.00"
        discount_code: "002399"
        consignee_info:
          { "name": "张三","phone": 13800000000,"address": "北京市海淀区西三环北路74号院4栋3单元1008" }
      validation:
        - eq: { 'message': '提交订单成功' }
      extract:
        orderNumber: $.orderNumber
        userId: $.userId
- baseInfo:
    api_name: 订单支付
    url: /coupApply/cms/orderPay
    method: post
    header:
      Content-Type: application/json;charset=UTF-8
  testCase:
    - case_name: 订单支付
      json:
        orderNumber: ${get_extract_data(orderNumber)}
        userId: ${get_extract_data(userId)}
        timeStamp: ${timestamp()}
      validation:
        - eq: { 'message': '订单支付成功' }
- baseInfo:
    api_name: 校验订单状态
    url: /coupApply/cms/checkOrderStatus
    method: post
    header:
      Content-Type: application/json;charset=UTF-8
  testCase:
    - case_name: 校验商品订单状态
      json:
        orderNumber: ${get_extract_data(orderNumber)}
        timeStamp: ${timestamp()}
      validation:
        - eq: { 'status': '0' }
```

> json提取器表达式可以使用这个在线jsonpath解析器：http://www.atoolbox.net/Tool.php?Id=792

## 3. 参数说明

- `url`：只写接口地址，ip和端口可以在`conf`目录下的`config.ini`配置`[api_envi]`
- 参数传递:` ${get_extract_data(token)}` ：参数传递格式为：`${函数名(*args)}`，args参数可有可无，函数实现可以去`common`目录下的`debugtalk.py`实现具体方法

## 4. 接口参数类型

- 参数类型主要有：`params、data、json`（只能填这三个其中一个，根据接口接口的请求方式、参数类型选择）

- post请求：

  - 1. 表单提交 --> data

  - 2. json提交 ---> json

- get请求：
  - 1. url传参 ---> params

> 注：参数类型一定要写对，根据你的实际接口传参类型，对应的 header 也要变更
>
> data 对应的header为 Content-Type:application/x-www-form-urlencoded;charset=UTF-8
> json  对应的header为 Content-Type:application/json;charset=UTF-8
> files  文件提交对应的header为 Content-type:multipart/form-data; charset=utf-8

## 5. 注意事项

1. 首先安装本项目所需的依赖库，命令为：`pip install -i -r requirements.txt` 
2. 环境配置，建议使用本地的python环境，当然也可以使用项目下的venv虚拟环境，但是虚拟环境的第三方库版本和你本地的python解释器版本会有不兼容的情况，遇到哪个第三方库报错就需要卸载再重装；本项目结构下的文件，除了data目录下的文件可以自由删除，其他文件均不可以删除，否则会报错无法运行    

## 6. 测试报告的显示环境配置

根目录下的`environment.xml`、`environment.properties`是测试报告的显示环境配置

1. 可根据需要选择其中一种，建议使用xml格式，因为在报告中可显示中文，.properties格式在报告中中文会乱码
2. 内容可自定义编写，格式保持正确即可
3. 在执行`pytest`命令生成allure报告的时候，经常会加` --clean-alluredir`参数，其功能即是清除之前创建的`allure`测试报告原始数据（会将测试报告原始数据文件夹下的文件全部清空），即此命令同样会将 `environment.properties` 文件删除。
   - 为防止` environment.properties/environment.xml `文件被删掉，可以先把该目录放在项目根目录。
   - 执行完`run.py`第一行代码后将` environment.properties `文件再`copy `到 `allure`测试报告原始数据目录`（report/temp）`。