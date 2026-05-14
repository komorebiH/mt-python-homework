#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书数据读取与分析（基础版）
作业A：从飞书多维表格读取英雄数据并进行统计分析
作者：韩叙论
"""

import json
import os
import time
from typing import List, Dict, Any
import requests


class FeishuHeroAnalyzer:
    """飞书英雄数据分析器"""
    
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.access_token = None
        self.token_expire_time = 0
        
        # 从链接提取的 token 和 table_id
        self.app_token = "ISvLwe1XJi97oPkXXKwcpoavnm7"
        self.table_id = "tbl2My5W6t0it6hY"
        
        # 修改为跨平台兼容的相对路径缓存目录
        self.cache_dir = "./feishu_cache"
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def get_access_token(self) -> str:
        """获取tenant_access_token"""
        token_cache_file = os.path.join(self.cache_dir, "token_cache.json")
        current_time = int(time.time())
        
        if os.path.exists(token_cache_file):
            try:
                with open(token_cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                    token = cache_data.get("access_token")
                    expire_time = cache_data.get("expire_time", 0)
                    
                    if token and expire_time > current_time + 600:
                        self.access_token = token
                        self.token_expire_time = expire_time
                        print(f"使用缓存的访问令牌 (有效期至: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(expire_time))})")
                        return token
            except Exception as e:
                print(f"警告: 读取token缓存失败: {e}")
        
        url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        headers = {
            "Content-Type": "application/json; charset=utf-8"
        }
        data = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            result = response.json()
            
            if result.get("code") == 0:
                self.access_token = result.get("tenant_access_token")
                expire_seconds = result.get("expire", 7200)
                self.token_expire_time = current_time + expire_seconds
                
                cache_data = {
                    "access_token": self.access_token,
                    "expire_time": self.token_expire_time,
                    "created_at": current_time,
                    "expire_seconds": expire_seconds
                }
                with open(token_cache_file, 'w', encoding='utf-8') as f:
                    json.dump(cache_data, f, indent=2)
                
                print(f"成功获取访问令牌 (有效期: {expire_seconds}秒)")
                return self.access_token
            else:
                error_msg = result.get("msg", "未知错误")
                raise Exception(f"获取token失败: {error_msg}")
        except requests.RequestException as e:
            raise Exception(f"网络请求失败: {e}")
    
    def get_all_heroes(self) -> List[Dict[str, Any]]:
        """通过飞书官方 API 获取所有英雄记录"""
        if not self.access_token:
            self.get_access_token()
        
        print("正在通过飞书 API 读取多维表格数据...")
        
        url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{self.app_token}/tables/{self.table_id}/records"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json; charset=utf-8"
        }
        
        heroes = []
        page_token = ""
        has_more = True
        
        try:
            while has_more:
                params = {"page_size": 100}
                if page_token:
                    params["page_token"] = page_token
                    
                response = requests.get(url, headers=headers, params=params, timeout=15)
                response.raise_for_status()
                result = response.json()
                
                if result.get("code") != 0:
                    raise Exception(f"API 请求失败: {result.get('msg')}")
                
                data = result.get("data", {})
                items = data.get("items", [])
                
                for item in items:
                    fields = item.get("fields", {})
                    hero = {}
                    
                    hero_id_fields = ["英雄ID", "英雄id", "hero_id", "ID", "id"]
                    for field in hero_id_fields:
                        if field in fields:
                            hero["hero_id"] = fields[field]
                            break
                    
                    job_fields = ["英雄职业", "职业", "job", "role", "职业类型"]
                    for field in job_fields:
                        if field in fields:
                            hero["job"] = fields[field]
                            break
                    
                    skill_fields = ["技能类型", "技能", "skill_type", "skill", "技能分类"]
                    for field in skill_fields:
                        if field in fields:
                            hero["skill_type"] = fields[field]
                            break
                    
                    if all(key in hero for key in ["hero_id", "job", "skill_type"]):
                        heroes.append(hero)
                
                has_more = data.get("has_more", False)
                page_token = data.get("page_token", "")
            
            print(f"成功通过 API 读取 {len(heroes)} 条有效记录")
            return heroes
            
        except requests.RequestException as e:
            raise Exception(f"网络请求或 API 调用失败: {e}")
    
    def analyze_heroes(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析英雄数据"""
        if not records:
            return {
                "total_heroes": 0,
                "job_distribution": {},
                "skill_distribution": {},
                "job_percentage": {},
                "unique_heroes": set()
            }
        
        print(f"正在分析 {len(records)} 条记录...")
        
        unique_heroes = set()
        for record in records:
            if "hero_id" in record and record["hero_id"]:
                unique_heroes.add(str(record["hero_id"]))
        
        total_heroes = len(unique_heroes)
        
        job_distribution = {}
        job_counts = {}
        
        hero_jobs = {}
        for record in records:
            hero_id = record.get("hero_id")
            job = record.get("job")
            
            if hero_id and job:
                hero_id_str = str(hero_id)
                if hero_id_str not in hero_jobs:
                    hero_jobs[hero_id_str] = job
        
        for job in hero_jobs.values():
            if job not in job_counts:
                job_counts[job] = 0
            job_counts[job] += 1
        
        job_percentage = {}
        for job, count in job_counts.items():
            percentage = (count / total_heroes * 100) if total_heroes > 0 else 0
            job_percentage[job] = percentage
            job_distribution[job] = f"{count}个 ({percentage:.1f}%)"
        
        skill_distribution = {}
        for record in records:
            skill_type = record.get("skill_type")
            if skill_type:
                if skill_type not in skill_distribution:
                    skill_distribution[skill_type] = 0
                skill_distribution[skill_type] += 1
        
        return {
            "total_heroes": total_heroes,
            "job_distribution": job_distribution,
            "skill_distribution": skill_distribution,
            "job_percentage": job_percentage,
            "unique_heroes": list(unique_heroes)
        }
    
    def print_report(self, analysis_result: Dict[str, Any]) -> None:
        """打印分析报告"""
        total_heroes = analysis_result["total_heroes"]
        job_distribution = analysis_result["job_distribution"]
        skill_distribution = analysis_result["skill_distribution"]
        
        print("\n" + "=" * 45 + " 英雄数据分析报告 " + "=" * 45)
        print()
        
        if total_heroes == 0:
            print("未找到英雄数据，请检查表格字段和内容")
            return
        
        print(f"【基本统计】")
        print(f"总英雄数量（去重）: {total_heroes}")
        print()
        
        print(f"【职业分布】")
        if job_distribution:
            sorted_jobs = sorted(
                job_distribution.items(),
                key=lambda x: float(x[1].split('个')[0]),
                reverse=True
            )
            for job, count_str in sorted_jobs:
                print(f"  {job}: {count_str}")
        else:
            print("  （无职业数据）")
        print()
        
        print(f"【技能类型分布】")
        if skill_distribution:
            sorted_skills = sorted(
                skill_distribution.items(),
                key=lambda x: x[1],
                reverse=True
            )
            for skill_type, count in sorted_skills:
                print(f"  {skill_type}: {count}个")
        else:
            print("  （无技能类型数据）")
        print()
        
        unique_heroes = analysis_result.get("unique_heroes", set())
        print(f"【数据质量】")
        print(f"  • 去重后英雄数: {len(unique_heroes)}")
        print(f"  • 职业类型数: {len(job_distribution)}")
        print(f"  • 技能类型数: {len(skill_distribution)}")
        print()
        
        print("=" * 110)
    
    def main(self) -> None:
        """主程序"""
        try:
            print("开始执行飞书英雄数据分析任务")
            print(f"执行时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            
            print("步骤1: 获取访问令牌")
            try:
                token = self.get_access_token()
                if token:
                    print("成功获取访问令牌")
            except Exception as e:
                print(f"错误: 获取访问令牌失败: {e}")
                print("尝试使用本地缓存的token...")
            
            print("\n步骤2: 读取飞书数据")
            try:
                heroes = self.get_all_heroes()
                if not heroes:
                    print("警告: 未读取到英雄数据，请检查表格内容")
                    return
                print(f"成功读取 {len(heroes)} 条记录")
            except Exception as e:
                print(f"错误: 读取数据失败: {e}")
                return
            
            print("\n步骤3: 数据分析")
            try:
                analysis_result = self.analyze_heroes(heroes)
                print("数据分析完成")
            except Exception as e:
                print(f"错误: 数据分析失败: {e}")
                return
            
            print("\n步骤4: 生成分析报告")
            self.print_report(analysis_result)
            
            output_file = os.path.join(self.cache_dir, "analysis_result.json")
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "analysis_time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "total_records": len(heroes),
                    "analysis_result": analysis_result,
                    "sample_records": heroes[:5] if heroes else []
                }, f, indent=2, ensure_ascii=False)
            
            print(f"\n详细分析结果已保存到: {output_file}")
            print("任务执行完成")
            
        except KeyboardInterrupt:
            print("\n\n用户中断执行")
        except Exception as e:
            print(f"\n程序执行失败: {e}")
            import traceback
            traceback.print_exc()


def main():
    """程序入口点"""
    app_id = "cli_a92bfa7ab8b89cef"
    app_secret = "Yfi1VOYuravdLXAZ89Kh2c3b0wtXh1gS"
    
    print("=" * 60)
    print("飞书数据读取与分析（API版）")
    print("作业A：英雄数据分析")
    print(f"执行者: 韩叙论")
    print("=" * 60)
    print()
    
    analyzer = FeishuHeroAnalyzer(app_id, app_secret)
    analyzer.main()


if __name__ == "__main__":
    main()