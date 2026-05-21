"""
中文日志系统
"""
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import json


class ChineseLogger:
    """中文简洁日志记录器"""
    
    def __init__(self, name: str = "app", log_dir: str = "./storage/logs"):
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 当前日志文件
        timestamp = datetime.now().strftime("%Y%m%d")
        self.log_file = self.log_dir / f"{timestamp}.log"
    
    def _write_log(self, level: str, node: str, message: str, data: Optional[dict] = None):
        """写入日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 控制台输出（简洁格式）
        print(f"[{level}] {node}: {message}")
        
        # 文件输出（详细格式）
        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "node": node,
            "message": message
        }
        if data:
            log_entry["data"] = data
        
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
    
    def info(self, node: str, message: str, data: Optional[dict] = None):
        """信息日志"""
        self._write_log("信息", node, message, data)
    
    def success(self, node: str, message: str, data: Optional[dict] = None):
        """成功日志"""
        self._write_log("成功", node, message, data)
    
    def warning(self, node: str, message: str, data: Optional[dict] = None):
        """警告日志"""
        self._write_log("警告", node, message, data)
    
    def error(self, node: str, message: str, data: Optional[dict] = None):
        """错误日志"""
        self._write_log("错误", node, message, data)
    
    def step(self, node: str, step_num: int, total: int, message: str):
        """步骤日志"""
        self._write_log("步骤", node, f"[{step_num}/{total}] {message}")


# 全局日志实例
logger = ChineseLogger()
