import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import os

class BrandInfo:
    def __init__(self, name: str, quantity: float):
        self.name = name
        self.quantity = quantity
        self.assigned_day = 0

class GroupInfo:
    def __init__(self, name: str, member_count: int):
        self.name = name
        self.member_count = member_count
        self.assigned_days = 0
        self.start_day = 0

class InventoryPlanner:
    def __init__(self):
        self.brand_data = []
        self.group_data = []
        self.daily_workload = [0.0] * 20
        self.daily_brands = [[] for _ in range(20)]
        
    def clear_previous_results(self):
        """清空之前的结果"""
        self.brand_data.clear()
        self.group_data.clear()
        self.daily_workload = [0.0] * 20
        self.daily_brands = [[] for _ in range(20)]
    
    def read_brand_data(self, file_path: str, sheet_name: str = "品牌数据"):
        """读取品牌数据"""
        try:
            # 读取Excel文件
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=0)
            
            # 检查列名，如果没有列名则使用第一行数据
            if df.shape[1] >= 2:
                # 获取第一列和第二列的数据
                for index, row in df.iterrows():
                    if pd.notna(row.iloc[0]) and pd.notna(row.iloc[1]):
                        try:
                            brand_name = str(row.iloc[0])
                            quantity = float(row.iloc[1])
                            brand = BrandInfo(name=brand_name, quantity=quantity)
                            self.brand_data.append(brand)
                        except (ValueError, TypeError):
                            continue
            
            if not self.brand_data:
                raise Exception("没有找到有效的品牌数据")
                
            self._sort_brands_by_quantity()
            print(f"成功读取 {len(self.brand_data)} 个品牌数据")
            
        except Exception as e:
            raise Exception(f"读取品牌数据失败: {str(e)}")
    
    def read_group_data(self, file_path: str, sheet_name: str = "分组数据"):
        """读取分组数据"""
        try:
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=0)
            
            for index, row in df.iterrows():
                if pd.notna(row.iloc[0]):
                    try:
                        group_name = str(row.iloc[0])
                        member_count = 1  # 默认值
                        
                        if pd.notna(row.iloc[1]):
                            try:
                                member_count = int(float(row.iloc[1]))
                            except (ValueError, TypeError):
                                # 如果不是数字，尝试解析人员列表
                                member_count = self._parse_member_count(str(row.iloc[1]))
                        
                        group = GroupInfo(name=group_name, member_count=member_count)
                        self.group_data.append(group)
                    except Exception:
                        continue
            
            if not self.group_data:
                raise Exception("没有找到有效的分组数据")
                
            print(f"成功读取 {len(self.group_data)} 个分组数据")
            
        except Exception as e:
            raise Exception(f"读取分组数据失败: {str(e)}")
    
    def _parse_member_count(self, member_str: str) -> int:
        """解析人员列表字符串，返回人数"""
        # 简单的解析逻辑，可以根据实际情况调整
        if not member_str:
            return 1
        # 如果包含逗号、顿号等分隔符，按分隔符计数
        separators = [',', '、', '，', ';', '；']
        for sep in separators:
            if sep in member_str:
                return len(member_str.split(sep))
        # 如果没有分隔符，尝试判断是否为数字
        try:
            return int(member_str)
        except ValueError:
            return 1  # 默认值
    
    def _sort_brands_by_quantity(self):
        """按数量降序排序品牌"""
        self.brand_data.sort(key=lambda x: x.quantity, reverse=True)
    
    def assign_brands_to_days(self):
        """分配品牌到天（使用贪心算法）"""
        # 重置每日数据
        self.daily_workload = [0.0] * 20
        self.daily_brands = [[] for _ in range(20)]
        
        # 分配品牌
        for brand in self.brand_data:
            min_day = self._find_min_workload_day()
            brand.assigned_day = min_day
            self.daily_workload[min_day] += brand.quantity
            self.daily_brands[min_day].append(brand.name)
    
    def _find_min_workload_day(self) -> int:
        """找到工作量最小的一天"""
        min_day = 0
        min_workload = self.daily_workload[0]
        
        for i in range(1, 20):
            if self.daily_workload[i] < min_workload:
                min_day = i
                min_workload = self.daily_workload[i]
        
        return min_day
    
    def assign_groups_to_days(self):
        """分配组到天"""
        if not self.group_data:
            raise Exception("没有分组数据可供分配")
        
        # 计算总人数
        total_members = sum(group.member_count for group in self.group_data)
        
        if total_members == 0:
            raise Exception("总人数不能为0")
        
        # 重置分配天数
        for group in self.group_data:
            group.assigned_days = 0
            group.start_day = 0
        
        # 计算每组应分配的天数
        remaining_days = 20
        
        # 先分配整数部分
        for group in self.group_data:
            group.assigned_days = int((group.member_count / total_members) * 20)
            remaining_days -= group.assigned_days
        
        # 分配剩余天数（按人数比例）
        while remaining_days > 0:
            assigned = False
            for group in self.group_data:
                expected_days = (group.member_count / total_members) * 20
                if expected_days - group.assigned_days > 0.001:
                    group.assigned_days += 1
                    remaining_days -= 1
                    assigned = True
                    if remaining_days <= 0:
                        break
            # 防止无限循环
            if not assigned:
                # 如果无法按比例分配，将剩余天数分配给第一个组
                if self.group_data:
                    self.group_data[0].assigned_days += remaining_days
                    break
        
        # 设置每组的开始天数
        current_day = 0
        for group in self.group_data:
            group.start_day = current_day
            current_day += group.assigned_days
    
    def generate_output_plan(self, output_file: str = None):
        """生成输出计划"""
        # 创建盘点计划DataFrame
        plan_data = []
        
        # 生成日期列 (5号到24号，共20天)
        base_date = datetime(datetime.now().year, datetime.now().month, 5)
        
        for day in range(20):
            current_date = base_date + timedelta(days=day)
            date_str = current_date.strftime("%m月%d日")
            
            # 获取该天的组
            group_name = ""
            for group in self.group_data:
                if group.start_day <= day < group.start_day + group.assigned_days:
                    group_name = group.name
                    break
            
            # 获取该天的品牌列表
            brand_list = "、".join(self.daily_brands[day])
            
            plan_data.append({
                '日期': date_str,
                '分配组': group_name,
                '盘点品牌': brand_list
            })
        
        plan_df = pd.DataFrame(plan_data)
        
        # 生成统计信息
        stats_data = []
        for day in range(20):
            # 获取该天的组人数
            group_name = plan_df.iloc[day]['分配组']
            member_count = self._get_group_member_count(group_name)
            
            avg_workload = "N/A"
            if member_count > 0:
                avg_workload = round(self.daily_workload[day] / member_count, 2)
            
            stats_data.append({
                '日期': f"第{day+1}天",
                '总数量': round(self.daily_workload[day], 2),
                '平均每人数量': avg_workload
            })
        
        stats_df = pd.DataFrame(stats_data)
        
        if output_file:
            try:
                # 保存到Excel文件
                with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                    plan_df.to_excel(writer, sheet_name='盘点计划', index=False)
                    stats_df.to_excel(writer, sheet_name='统计信息', index=False)
                    
                    # 获取工作表对象设置列宽
                    workbook = writer.book
                    worksheet_plan = workbook['盘点计划']
                    worksheet_stats = workbook['统计信息']
                    
                    worksheet_plan.column_dimensions['A'].width = 12
                    worksheet_plan.column_dimensions['B'].width = 15
                    worksheet_plan.column_dimensions['C'].width = 50
                    
                    worksheet_stats.column_dimensions['A'].width = 12
                    worksheet_stats.column_dimensions['B'].width = 15
                    worksheet_stats.column_dimensions['C'].width = 15
                
                print(f"盘点计划已保存到: {output_file}")
                
            except Exception as e:
                print(f"保存文件时出错: {e}")
                # 如果保存失败，仍然返回DataFrame
                return plan_df, stats_df
        
        return plan_df, stats_df
    
    def _get_group_member_count(self, group_name: str) -> int:
        """获取组的成员数量"""
        for group in self.group_data:
            if group.name == group_name:
                return group.member_count
        return 0
    
    def generate_inventory_plan(self, brand_file: str, group_file: str, output_file: str = None):
        """主函数 - 生成盘点计划"""
        try:
            print("开始生成盘点计划...")
            
            # 清空之前的结果
            self.clear_previous_results()
            
            # 读取品牌数据
            self.read_brand_data(brand_file)
            
            # 读取分组数据
            self.read_group_data(group_file)
            
            # 分配品牌到天
            print("正在分配品牌到各天...")
            self.assign_brands_to_days()
            
            # 分配组到天
            print("正在分配组到各天...")
            self.assign_groups_to_days()
            
            # 生成输出计划
            print("正在生成输出计划...")
            plan_df, stats_df = self.generate_output_plan(output_file)
            
            print("盘点计划生成完成！")
            return plan_df, stats_df
            
        except Exception as e:
            print(f"错误: {str(e)}")
            raise

def create_template_files():
    """创建模板Excel文件"""
    try:
        # 创建品牌数据模板
        brand_data = [
            ['品牌A', 1000],
            ['品牌B', 800],
            ['品牌C', 600],
            ['品牌D', 400],
            ['品牌E', 300],
            ['品牌F', 200],
            ['品牌G', 150],
            ['品牌H', 100],
        ]
        
        brand_df = pd.DataFrame(brand_data, columns=['品牌名称', '品牌数量'])
        
        # 创建分组数据模板
        group_data = [
            ['第一组', 5],
            ['第二组', 3],
            ['第三组', 2],
        ]
        
        group_df = pd.DataFrame(group_data, columns=['组名', '组人数'])
        
        # 保存模板文件
        with pd.ExcelWriter('盘点计划模板.xlsx', engine='openpyxl') as writer:
            brand_df.to_excel(writer, sheet_name='品牌数据', index=False)
            group_df.to_excel(writer, sheet_name='分组数据', index=False)
        
        print("模板文件 '盘点计划模板.xlsx' 已创建成功！")
        print("请在模板文件中填写您的实际数据，然后重新运行程序生成盘点计划。")
        
    except Exception as e:
        print(f"创建模板文件失败: {e}")

def main_demo():
    """演示主函数"""
    print("=== 盘点计划生成器 ===")
    
    # 检查模板文件是否存在
    if not os.path.exists('盘点计划模板.xlsx'):
        print("首次使用，正在创建模板文件...")
        create_template_files()
        return
    
    # 初始化盘点计划器
    planner = InventoryPlanner()
    
    try:
        # 使用模板文件生成盘点计划
        print("使用模板文件生成盘点计划...")
        plan_df, stats_df = planner.generate_inventory_plan(
            brand_file='盘点计划模板.xlsx',
            group_file='盘点计划模板.xlsx',
            output_file='盘点计划结果.xlsx'
        )
        
        # 显示结果预览
        print("\n=== 盘点计划预览 (前5天) ===")
        print(plan_df.head().to_string(index=False))
        
        print("\n=== 统计信息预览 (前5天) ===")
        print(stats_df.head().to_string(index=False))
        
        print(f"\n完整的盘点计划已保存到 '盘点计划结果.xlsx'")
        
    except Exception as e:
        print(f"生成盘点计划时出错: {e}")
        print("请检查模板文件中的数据格式是否正确。")

def simple_ui():
    """简单的用户界面"""
    while True:
        print("\n" + "="*50)
        print("           盘点计划生成器")
        print("="*50)
        print("1. 创建模板文件")
        print("2. 生成盘点计划")
        print("3. 退出程序")
        print("="*50)
        
        choice = input("请选择操作 (1-3): ").strip()
        
        if choice == '1':
            create_template_files()
            
        elif choice == '2':
            print("\n请提供数据文件路径：")
            brand_file = input("品牌数据文件路径 (直接回车使用模板): ").strip()
            group_file = input("分组数据文件路径 (直接回车使用模板): ").strip()
            output_file = input("输出文件路径 (直接回车使用默认名称): ").strip()
            
            # 设置默认文件路径
            if not brand_file:
                brand_file = '盘点计划模板.xlsx'
            if not group_file:
                group_file = '盘点计划模板.xlsx'
            if not output_file:
                output_file = '盘点计划结果.xlsx'
            
            # 检查输入文件是否存在
            if not os.path.exists(brand_file):
                print(f"错误: 品牌数据文件 '{brand_file}' 不存在")
                continue
            if not os.path.exists(group_file):
                print(f"错误: 分组数据文件 '{group_file}' 不存在")
                continue
            
            planner = InventoryPlanner()
            try:
                plan_df, stats_df = planner.generate_inventory_plan(
                    brand_file=brand_file,
                    group_file=group_file,
                    output_file=output_file
                )
                print("✓ 盘点计划生成成功！")
                
            except Exception as e:
                print(f"✗ 错误: {e}")
                
        elif choice == '3':
            print("感谢使用，再见！")
            break
        else:
            print("无效选择，请重新输入")

if __name__ == "__main__":
    # 安装必要的库
    try:
        import openpyxl
    except ImportError:
        print("请先安装必要的库：")
        print("pip install pandas openpyxl")
        exit(1)
    
    # 运行用户界面
    simple_ui()