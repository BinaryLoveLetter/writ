"""
WebSocket实时进度推送服务
"""

import asyncio
import json
import logging
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect
import threading

logger = logging.getLogger(__name__)


class WebSocketManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = {}
        self._lock = threading.Lock()
    
    async def connect(self, websocket: WebSocket, task_id: str):
        """建立WebSocket连接"""
        await websocket.accept()
        
        with self._lock:
            if task_id not in self.connections:
                self.connections[task_id] = set()
            self.connections[task_id].add(websocket)
        logger.info(f"WebSocket连接建立: {task_id}, 当前连接数: {len(self.connections.get(task_id, set()))}")
    
    def disconnect(self, websocket: WebSocket, task_id: str):
        """断开WebSocket连接"""
        with self._lock:
            if task_id in self.connections:
                self.connections[task_id].discard(websocket)
                if not self.connections[task_id]:
                    del self.connections[task_id]
        logger.info(f"WebSocket连接断开: {task_id}")
    
    async def broadcast(self, task_id: str, message: dict):
        with self._lock:
            connections_snapshot = list(self.connections.get(task_id, set()))
        
        if not connections_snapshot:
            return
        
        message_str = json.dumps(message, ensure_ascii=False)
        
        disconnected = set()
        for websocket in connections_snapshot:
            try:
                await websocket.send_text(message_str)
            except Exception as e:
                logger.error(f"WebSocket发送失败: {e}")
                disconnected.add(websocket)
        
        for ws in disconnected:
            self.disconnect(ws, task_id)
    
    async def send_progress_update(self, task_id: str, progress_data: dict):
        """发送进度更新"""
        message = {
            "type": "progress_update",
            "data": progress_data
        }
        await self.broadcast(task_id, message)
    
    async def send_log_message(self, task_id: str, log_data: dict):
        """发送日志消息"""
        message = {
            "type": "log_message",
            "data": log_data
        }
        await self.broadcast(task_id, message)
    
    async def send_task_complete(self, task_id: str, result_data: dict):
        """发送任务完成消息"""
        message = {
            "type": "task_complete",
            "data": result_data
        }
        await self.broadcast(task_id, message)
    
    async def send_task_failed(self, task_id: str, error_data: dict):
        """发送任务失败消息"""
        message = {
            "type": "task_failed",
            "data": error_data
        }
        await self.broadcast(task_id, message)


# 全局WebSocket管理器实例
websocket_manager = WebSocketManager()
