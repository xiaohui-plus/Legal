"""
法律工具箱 - 计算器服务
"""

import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from api.models.personal_center import Calculation


class CalculatorService:
    """计算器服务"""
    
    @staticmethod
    def calculate_litigation_fee(
        db: Session,
        user_id: int,
        claim_amount: float,
        case_type: str
    ) -> Dict[str, Any]:
        """
        计算诉讼费
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            claim_amount: 诉讼标的额（元）
            case_type: 案件类型
            
        Returns:
            计算结果
        """
        # 根据《诉讼费用交纳办法》计算
        # 简化版本，实际应该更复杂
        
        if claim_amount <= 10000:
            fee = 50
        elif claim_amount <= 100000:
            fee = claim_amount * 0.025 - 200
        elif claim_amount <= 200000:
            fee = claim_amount * 0.02 + 300
        elif claim_amount <= 500000:
            fee = claim_amount * 0.015 + 1300
        elif claim_amount <= 1000000:
            fee = claim_amount * 0.01 + 3800
        elif claim_amount <= 2000000:
            fee = claim_amount * 0.009 + 4800
        elif claim_amount <= 5000000:
            fee = claim_amount * 0.008 + 6800
        elif claim_amount <= 10000000:
            fee = claim_amount * 0.007 + 11800
        elif claim_amount <= 20000000:
            fee = claim_amount * 0.006 + 21800
        else:
            fee = claim_amount * 0.005 + 41800
        
        result = {
            "totalFee": round(fee, 2),
            "breakdown": {
                "caseFee": round(fee, 2),
                "otherFee": 0
            },
            "calculationDetails": f"诉讼标的额：{claim_amount}元\n案件类型：{case_type}\n诉讼费：{round(fee, 2)}元"
        }
        
        # 保存计算历史
        CalculatorService.save_calculation(
            db, user_id, "litigation_fee", "诉讼费计算器",
            {"claimAmount": claim_amount, "caseType": case_type},
            result
        )
        
        return result
    
    @staticmethod
    def calculate_injury_compensation(
        db: Session,
        user_id: int,
        disability_level: int,
        monthly_wage: float,
        province: str,
        age: int
    ) -> Dict[str, Any]:
        """
        计算工伤赔偿
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            disability_level: 伤残等级（1-10）
            monthly_wage: 月工资（元）
            province: 省份
            age: 年龄
            
        Returns:
            计算结果
        """
        # 简化版本
        # 一次性伤残补助金
        disability_months = {
            1: 27, 2: 25, 3: 23, 4: 21,
            5: 18, 6: 16, 7: 13, 8: 11,
            9: 9, 10: 7
        }
        
        disability_subsidy = monthly_wage * disability_months.get(disability_level, 0)
        
        # 一次性工伤医疗补助金（简化）
        medical_subsidy = monthly_wage * (disability_level * 2)
        
        # 一次性伤残就业补助金（简化）
        employment_subsidy = monthly_wage * (disability_level * 3)
        
        total = disability_subsidy + medical_subsidy + employment_subsidy
        
        result = {
            "totalCompensation": round(total, 2),
            "breakdown": {
                "disabilitySubsidy": round(disability_subsidy, 2),
                "medicalSubsidy": round(medical_subsidy, 2),
                "employmentSubsidy": round(employment_subsidy, 2)
            },
            "calculationDetails": f"伤残等级：{disability_level}级\n月工资：{monthly_wage}元\n省份：{province}\n年龄：{age}岁\n\n一次性伤残补助金：{round(disability_subsidy, 2)}元\n一次性工伤医疗补助金：{round(medical_subsidy, 2)}元\n一次性伤残就业补助金：{round(employment_subsidy, 2)}元\n\n总计：{round(total, 2)}元"
        }
        
        # 保存计算历史
        CalculatorService.save_calculation(
            db, user_id, "injury_compensation", "工伤赔偿计算器",
            {"disabilityLevel": disability_level, "monthlyWage": monthly_wage, "province": province, "age": age},
            result
        )
        
        return result
    
    @staticmethod
    def calculate_tax(
        db: Session,
        user_id: int,
        monthly_income: float,
        social_insurance: float = 0,
        special_deductions: float = 0,
        other_deductions: float = 0
    ) -> Dict[str, Any]:
        """
        计算个人所得税
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            monthly_income: 月收入（元）
            social_insurance: 社保公积金扣除（元）
            special_deductions: 专项附加扣除（元）
            other_deductions: 其他扣除（元）
            
        Returns:
            计算结果
        """
        # 起征点
        threshold = 5000
        
        # 应纳税所得额
        taxable_income = monthly_income - threshold - social_insurance - special_deductions - other_deductions
        
        if taxable_income <= 0:
            tax_amount = 0
        elif taxable_income <= 3000:
            tax_amount = taxable_income * 0.03
        elif taxable_income <= 12000:
            tax_amount = taxable_income * 0.1 - 210
        elif taxable_income <= 25000:
            tax_amount = taxable_income * 0.2 - 1410
        elif taxable_income <= 35000:
            tax_amount = taxable_income * 0.25 - 2660
        elif taxable_income <= 55000:
            tax_amount = taxable_income * 0.3 - 4410
        elif taxable_income <= 80000:
            tax_amount = taxable_income * 0.35 - 7160
        else:
            tax_amount = taxable_income * 0.45 - 15160
        
        after_tax_income = monthly_income - tax_amount - social_insurance
        
        result = {
            "taxableIncome": round(max(taxable_income, 0), 2),
            "taxAmount": round(max(tax_amount, 0), 2),
            "afterTaxIncome": round(after_tax_income, 2),
            "calculationDetails": f"月收入：{monthly_income}元\n起征点：{threshold}元\n社保公积金：{social_insurance}元\n专项附加扣除：{special_deductions}元\n其他扣除：{other_deductions}元\n\n应纳税所得额：{round(max(taxable_income, 0), 2)}元\n应纳税额：{round(max(tax_amount, 0), 2)}元\n税后收入：{round(after_tax_income, 2)}元"
        }
        
        # 保存计算历史
        CalculatorService.save_calculation(
            db, user_id, "tax", "个税计算器",
            {"monthlyIncome": monthly_income, "socialInsurance": social_insurance, "specialDeductions": special_deductions, "otherDeductions": other_deductions},
            result
        )
        
        return result
    
    @staticmethod
    def calculate_compensation(
        db: Session,
        user_id: int,
        comp_type: str,
        monthly_wage: float,
        work_years: float,
        reason: str
    ) -> Dict[str, Any]:
        """
        计算经济补偿金/赔偿金
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            comp_type: 类型（经济补偿金、赔偿金）
            monthly_wage: 月工资（元）
            work_years: 工作年限
            reason: 解除原因
            
        Returns:
            计算结果
        """
        # 经济补偿金 = 工作年限 × 月工资
        # 赔偿金 = 经济补偿金 × 2
        
        # 工作年限向上取整（满6个月按1年）
        years = int(work_years) if work_years == int(work_years) else int(work_years) + 1
        
        if comp_type == "经济补偿金":
            amount = monthly_wage * years
            multiplier = 1
        else:  # 赔偿金
            amount = monthly_wage * years * 2
            multiplier = 2
        
        result = {
            "totalAmount": round(amount, 2),
            "calculationDetails": f"类型：{comp_type}\n月工资：{monthly_wage}元\n工作年限：{work_years}年（计算为{years}年）\n解除原因：{reason}\n\n计算公式：{monthly_wage} × {years} × {multiplier} = {round(amount, 2)}元"
        }
        
        # 保存计算历史
        CalculatorService.save_calculation(
            db, user_id, "compensation", "经济补偿金计算器",
            {"type": comp_type, "monthlyWage": monthly_wage, "workYears": work_years, "reason": reason},
            result
        )
        
        return result
    
    @staticmethod
    def save_calculation(
        db: Session,
        user_id: int,
        tool_type: str,
        tool_name: str,
        input_data: Dict[str, Any],
        result_data: Dict[str, Any]
    ) -> Calculation:
        """
        保存计算历史
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            tool_type: 工具类型
            tool_name: 工具名称
            input_data: 输入数据
            result_data: 结果数据
            
        Returns:
            计算记录
        """
        calculation = Calculation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            tool_type=tool_type,
            tool_name=tool_name,
            input_data=input_data,
            result_data=result_data
        )
        
        db.add(calculation)
        db.commit()
        db.refresh(calculation)
        
        return calculation
    
    @staticmethod
    def get_calculation_history(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        tool_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取计算历史
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            page: 页码
            page_size: 每页数量
            tool_type: 工具类型筛选
            
        Returns:
            分页结果
        """
        # 构建查询
        query = db.query(Calculation).filter(
            Calculation.user_id == user_id
        )
        
        # 工具类型筛选
        if tool_type:
            query = query.filter(Calculation.tool_type == tool_type)
        
        # 总数
        total = query.count()
        
        # 分页
        calculations = query.order_by(desc(Calculation.created_at))\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        
        # 计算总页数
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": calculations,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
