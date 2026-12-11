#!/usr/bin/env python3
"""按老站 p-develop / 首页 / 英文站 contact 的内容，校正关于与联系页。

同时把二维码配置补回 site.json（上一轮替换整个 contact 段时被覆盖了）。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'src', 'content')

# ---------------------------------------------------------------- site.json

site_path = os.path.join(CONTENT, 'site.json')
site = json.load(open(site_path, encoding='utf-8'))
site['contact']['qr_image'] = 'assets/img/脱电解液回转干燥/脱电解液回转干燥_07.webp'
with open(site_path, 'w', encoding='utf-8', newline='\n') as handle:
    json.dump(site, handle, ensure_ascii=False, indent=1)
    handle.write('\n')
print('site.json 已补回二维码配置')

# ---------------------------------------------------------------- pages.json

pages_path = os.path.join(CONTENT, 'pages.json')
pages = json.load(open(pages_path, encoding='utf-8'))

pages['about']['body'] = [
    '江苏鑫普干燥工程科技有限公司位于苏皖经济合作区郎溪工业园，毗邻常州，距离常州、南京均约 1 小时车程。'
    '公司注册资金 2580 万元，现有员工 200 余人，其中技术研发人员 32 人、高级工程师 8 人。',
    '公司拥有 A2 级压力容器制造许可证，并通过美国 ASME 认证，同时通过 ISO 9001 质量管理体系、'
    'ISO 14001 环境管理体系与 ISO 45001 职业健康安全管理体系认证。'
    '生产环节配备大型光纤激光切割机等制造加工与检验装备，各类精密制造监测装备 200 余套。',
    '在业务结构上，公司以回转窑焙烧炉、旋转闪蒸干燥机、喷雾干燥机三大主要装备为基础，'
    '为粉状、粒状、膏状及液态物料提供从脱水干燥到高温焙烧的整体解决方案。'
    '三大设备可单独使用，也可组合成完整工艺线，例如磷酸铁「旋转闪蒸干燥 + 回转焙烧窑」生产线、磷酸铁锂喷雾干燥机组。',
    '公司配备专业试验装备，可供客户试验，随时为客户提供技术服务。'
    '在设计环节，坚持在设计之前尽可能采样试验，再根据用户具体要求及试验结果编制相应的工艺文件。',
]
pages['about']['stats'] = [
    ['注册资金', '2580 万元'],
    ['占地面积', '268 亩'],
    ['车间面积', '85000 余平方米'],
    ['重型车间', '45000 余平方米'],
    ['大吨位行车', '100 吨与 50 吨共 20 余台'],
    ['制造检测装备', '200 余套'],
    ['员工人数', '200 余人'],
    ['技术研发人员', '32 人'],
    ['高级工程师', '8 人'],
]

pages['contact']['items'] = [
    ['服务热线', '13337886008'],
    ['联系人', '汪经理'],
    ['销售办公室', '江苏省常州市武进区步步高广场 2 幢 20 楼'],
    ['生产基地', '苏皖经济合作区郎溪工业园（安徽）'],
    ['电子邮箱', 'sales@jsxpdrying.com、caler.cai@jsxpdrying.com'],
]

pages['history']['body'] = [
    '2023 年，江苏鑫普干燥工程科技有限公司成立，是一家集干燥及焙烧设备设计、制造、研发为一体的'
    '高起点综合性企业，属民营股份制企业。',
    '2024 年，公司立足化工、制药等行业，致力于为 SCR 催化剂、石化催化剂及其它各类催化剂行业'
    '提供干燥、焙烧、涂覆等各类设备。',
    '2025 年，公司具备的试验装备可供客户试验，随时为客户提供技术服务，并拥有完整的营销队伍和售后服务体系。'
    '同年向锂电材料客户交付 2 套 16 米级磷酸铁锂喷雾干燥机；2026 年 3 台 18 米级喷雾干燥塔完成交付并稳定投产。',
    '2026 年，公司持续发展，业务覆盖锂电正极材料、催化剂、环保与氟化工等行业。',
]

pages['honors']['lead'] = ('高新技术企业，持有 A2 级压力容器制造许可证，通过美国 ASME 认证，'
                           '并建立 ISO 9001、ISO 14001 与 ISO 45001 三套管理体系。')
pages['honors']['body'] = [
    '公司为高新技术企业。制造资质方面，公司持有 A2 级压力容器制造许可证，并通过美国 ASME 认证。',
    '公司建立并通过 ISO 9001 质量管理体系、ISO 14001 环境管理体系与 ISO 45001 职业健康安全管理体系认证。',
    '上述资质与认证的证书编号及有效期以公司实物证书为准。',
    '公司业务覆盖锂电材料、催化剂、氟化工与环保等行业。',
]

with open(pages_path, 'w', encoding='utf-8', newline='\n') as handle:
    json.dump(pages, handle, ensure_ascii=False, indent=1)
    handle.write('\n')
print('pages.json 已按老站与英文站核实内容校正')
