"""
规则与字段映射配置
根据规则代码和文档类型，确定需要提取的字段
基于 RULE-FIELDS-MAPPING.md
"""
from typing import Dict, List, Set

# 规则与字段的映射关系（只包含来自合同文档的字段，不包含外部系统字段）
RULE_FIELD_MAPPING: Dict[str, List[str]] = {
    # R1-R10: 金额、期限、利率、还款计划规则
    "R1": ["loan_amount", "voucher_amount"],  # 需要外部: quota_usage_amount
    "R2": ["loan_term", "maturity_date"],  # 需要外部: system_maturity_date
    "R3": ["loan_term", "maturity_date"],  # 需要外部: system_maturity_date, system_loan_term
    "R4": ["repayment_method"],  # 需要外部: system_repayment_type, installment_plan
    "R5": [],  # 仅依赖外部系统
    "R6": ["interest_rate", "rate_type"],  # 需要外部: system_pricing_rate, system_pricing_method
    "R7": ["interest_rate", "voucher_interest_rate"],  # 需要外部: system_pricing_rate
    "R8": ["interest_rate", "withdrawal_interest_rate"],
    "R9": ["loan_amount", "loan_purpose", "withdrawal_amount"],  # 需要主合同编号
    "R10": ["withdrawal_issue_date", "withdrawal_maturity_date"],  # 需要外部: system_maturity_date
    
    # R11-R16: 合同编号与文档关联规则
    "R11": ["contract_number", "withdrawal_contract_ref"],  # 需要外部: system_contract_number
    "R12": ["contract_number"],  # 需要外部: system_contract_number
    "R13": ["contract_number", "guarantee_contract_number"],
    "R14": ["financing_contract_number"],  # 需要外部: system_financing_number
    "R15": ["contract_number", "financing_contract_number"],  # 需要外部: system_financing_number
    "R16": ["contract_sign_date"],  # 需要外部: system_sign_date
    
    # R17-R20: 担保人与批复一致性规则（当前场景）
    "R17": ["guarantor_name", "approval_guarantor_list"],
    "R18": ["business_license_number"],  # 需要外部: enterprise_approval_date, enterprise_status
    "R19": ["guarantor_id_number", "guarantor_legal_rep"],  # 需要外部: id_verification_result
    "R20": ["company_seal_info"],  # 需要外部: enterprise_registration_info
    
    # R21-R29: 下一场景（不在当前支持范围）
    "R21": ["financing_guarantee_scope", "guarantee_contract_scope"],
    "R22": ["mortgage_certificate_number", "mortgage_registration_date"],
    "R23": ["pledge_certificate_number", "pledge_item_info"],
    "R24": ["loan_amount", "guarantee_amount"],
    "R25": ["loan_term", "maturity_date", "guarantee_start_date", "guarantee_end_date"],
    "R26": ["approval_guarantor_list", "guarantor_name"],
    "R27": ["financing_guarantee_scope", "guarantee_period"],
    "R28": ["decision_date", "approval_final_date", "guarantee_sign_date", "contract_sign_date"],
    "R29": ["other_terms", "loan_purpose", "approval_loan_purpose", "old_loan_ref"],
}

# 字段与文档类型的映射关系
FIELD_DOCUMENT_TYPE_MAPPING: Dict[str, List[str]] = {
    # 借款合同字段
    "loan_amount": ["loan_contract"],
    "loan_term": ["loan_contract"],
    "maturity_date": ["loan_contract"],
    "interest_rate": ["loan_contract"],
    "rate_type": ["loan_contract"],
    "repayment_method": ["loan_contract"],
    "contract_number": ["loan_contract"],
    "contract_sign_date": ["loan_contract"],
    "loan_purpose": ["loan_contract", "withdrawal_application"],
    "other_terms": ["loan_contract"],
    "old_loan_ref": ["loan_contract"],
    
    # 借款凭证字段
    "voucher_amount": ["loan_voucher"],
    "voucher_interest_rate": ["loan_voucher"],
    
    # 提款申请书字段
    "withdrawal_amount": ["withdrawal_application"],
    "withdrawal_interest_rate": ["withdrawal_application"],
    "withdrawal_issue_date": ["withdrawal_application"],
    "withdrawal_maturity_date": ["withdrawal_application"],
    "withdrawal_contract_ref": ["withdrawal_application"],
    
    # 担保合同字段
    "guarantee_amount": ["guarantee_contract"],
    "guarantee_contract_number": ["guarantee_contract"],
    "guarantor_name": ["guarantee_contract"],
    "guarantor_id_number": ["guarantee_contract"],
    "guarantor_legal_rep": ["guarantee_contract"],
    "business_license_number": ["guarantee_contract"],
    "company_seal_info": ["guarantee_contract"],
    "guarantee_sign_date": ["guarantee_contract"],
    "guarantee_start_date": ["guarantee_contract"],
    "guarantee_end_date": ["guarantee_contract"],
    "guarantee_contract_scope": ["guarantee_contract", "mortgage_contract", "pledge_contract"],
    "guarantee_period": ["guarantee_contract"],
    
    # 最高额融资合同字段
    "financing_contract_number": ["financing_contract"],
    "financing_guarantee_scope": ["financing_contract"],
    
    # 抵押合同字段
    "mortgage_certificate_number": ["mortgage_contract"],
    "mortgage_registration_date": ["mortgage_contract"],
    
    # 质押合同字段
    "pledge_certificate_number": ["pledge_contract"],
    "pledge_item_info": ["pledge_contract"],
    
    # 决议字段
    "decision_date": ["resolution"],
    
    # 授信批复字段
    "approval_final_date": ["credit_approval"],
    "approval_guarantor_list": ["credit_approval"],
    "approval_loan_purpose": ["credit_approval"],
}

# 字段名到中文描述的映射
FIELD_DESCRIPTION_MAPPING: Dict[str, str] = {
    # 借款合同字段
    "loan_amount": "贷款金额",
    "loan_term": "贷款期限",
    "maturity_date": "到期日期",
    "interest_rate": "利率",
    "rate_type": "利率类型",
    "repayment_method": "还款方式",
    "contract_number": "合同编号",
    "contract_sign_date": "合同签署日期",
    "loan_purpose": "贷款用途",
    "other_terms": "其他条款",
    "old_loan_ref": "原贷款编号",
    
    # 借款凭证字段
    "voucher_amount": "凭证金额",
    "voucher_interest_rate": "凭证利率",
    
    # 提款申请书字段
    "withdrawal_amount": "提款金额",
    "withdrawal_interest_rate": "提款利率",
    "withdrawal_issue_date": "提款发放日期",
    "withdrawal_maturity_date": "提款到期日期",
    "withdrawal_contract_ref": "提款合同编号",
    
    # 担保合同字段
    "guarantee_amount": "担保金额",
    "guarantee_contract_number": "担保合同编号",
    "guarantor_name": "担保人姓名",
    "guarantor_id_number": "担保人身份证号",
    "guarantor_legal_rep": "担保人法定代表人",
    "business_license_number": "营业执照号",
    "company_seal_info": "公司印章信息",
    "guarantee_sign_date": "担保签署日期",
    "guarantee_start_date": "担保起始日期",
    "guarantee_end_date": "担保结束日期",
    "guarantee_contract_scope": "担保合同范围",
    "guarantee_period": "担保期限",
    
    # 最高额融资合同字段
    "financing_contract_number": "融资合同编号",
    "financing_guarantee_scope": "融资担保范围",
    
    # 抵押合同字段
    "mortgage_certificate_number": "抵押证书编号",
    "mortgage_registration_date": "抵押登记日期",
    
    # 质押合同字段
    "pledge_certificate_number": "质押证书编号",
    "pledge_item_info": "质押物信息",
    
    # 决议字段
    "decision_date": "决议日期",
    
    # 授信批复字段
    "approval_final_date": "批复最终日期",
    "approval_guarantor_list": "批复担保人列表",
    "approval_loan_purpose": "批复贷款用途",
}


def get_field_description(field_name: str) -> str:
    """
    根据字段名获取中文描述
    
    参数:
    - field_name: 字段名
    
    返回:
    - 字段的中文描述，如果找不到则返回字段名本身
    """
    return FIELD_DESCRIPTION_MAPPING.get(field_name, field_name)


# 当前场景支持的规则（R1-R20）
CURRENT_SCENARIO_RULES: Set[str] = {
    "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10",
    "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"
}


def get_fields_by_rules(rule_codes: List[str], document_type: str, only_current_scenario: bool = True) -> List[str]:
    """
    根据规则代码列表和文档类型，确定需要提取的字段
    
    参数:
    - rule_codes: 规则代码列表（如 ["R1", "R2", "R3"]）
    - document_type: 文档类型（如 "loan_contract"）
    - only_current_scenario: 是否只返回当前场景（R1-R20）的规则字段
    
    返回:
    - 需要提取的字段列表（去重）
    """
    fields_set: Set[str] = set()
    
    for rule_code in rule_codes:
        # 如果设置了只返回当前场景，跳过 R21-R29
        if only_current_scenario and rule_code not in CURRENT_SCENARIO_RULES:
            continue
            
        # 获取该规则需要的字段
        rule_fields = RULE_FIELD_MAPPING.get(rule_code, [])
        
        for field in rule_fields:
            # 检查字段是否属于该文档类型
            field_doc_types = FIELD_DOCUMENT_TYPE_MAPPING.get(field, [])
            if document_type in field_doc_types:
                fields_set.add(field)
    
    return sorted(list(fields_set))


def get_all_fields_for_document_type(document_type: str, only_current_scenario: bool = True) -> List[str]:
    """
    获取某个文档类型在当前场景下所有可能需要的字段
    
    参数:
    - document_type: 文档类型
    - only_current_scenario: 是否只返回当前场景的字段
    
    返回:
    - 字段列表
    """
    fields_set: Set[str] = set()
    
    rules_to_check = CURRENT_SCENARIO_RULES if only_current_scenario else RULE_FIELD_MAPPING.keys()
    
    for rule_code in rules_to_check:
        rule_fields = RULE_FIELD_MAPPING.get(rule_code, [])
        for field in rule_fields:
            field_doc_types = FIELD_DOCUMENT_TYPE_MAPPING.get(field, [])
            if document_type in field_doc_types:
                fields_set.add(field)
    
    return sorted(list(fields_set))


def parse_rule_set(rule_set: str) -> List[str]:
    """
    解析规则集合字符串
    
    支持格式:
    - "R1-R20" - 范围格式
    - "R1,R2,R3" - 列表格式
    - "all" - 全部规则
    
    返回:
    - 规则代码列表
    """
    if not rule_set or rule_set.strip() == "" or rule_set.lower() == "all":
        return list(CURRENT_SCENARIO_RULES)
    
    rules = []
    parts = rule_set.split(",")
    
    for part in parts:
        part = part.strip()
        
        # 处理范围格式：R1-R20
        if "-" in part:
            range_parts = part.split("-")
            if len(range_parts) == 2:
                start = range_parts[0].strip()
                end = range_parts[1].strip()
                
                if start.startswith("R") and end.startswith("R"):
                    try:
                        start_num = int(start[1:])
                        end_num = int(end[1:])
                        
                        for i in range(start_num, end_num + 1):
                            rule_code = f"R{i}"
                            if rule_code in RULE_FIELD_MAPPING:
                                rules.append(rule_code)
                    except ValueError:
                        pass
        else:
            # 单个规则代码
            if part in RULE_FIELD_MAPPING:
                rules.append(part)
    
    return rules

