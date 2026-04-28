"""
WebSocket路由 - 实时进度推送
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import logging

from web.api.services.websocket_service import websocket_manager
from web.api.services.task_manager import task_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ws", tags=["WebSocket"])


@router.websocket("/generator/{task_id}")
async def websocket_generator_progress(websocket: WebSocket, task_id: str):
    """
    WebSocket连接 - 接收生成任务实时进度
    
    使用方式：
    const ws = new WebSocket('ws://localhost:8000/api/ws/generator/{task_id}')
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        // 处理进度更新
    }
    """
    await websocket_manager.connect(websocket, task_id)
    
    try:
        # 发送当前状态
        current_status = await task_manager.get_task_status(task_id)
        if current_status:
            await websocket_manager.send_progress_update(task_id, current_status)
        
        # 保持连接，等待消息
        while True:
            data = await websocket.receive_text()
            
            # 可以处理客户端发送的消息（如暂停、取消等）
            logger.debug(f"收到WebSocket消息: {data}")
    
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket, task_id)
        logger.info(f"WebSocket客户端断开: {task_id}")
    
    except Exception as e:
        logger.error(f"WebSocket错误: {e}", exc_info=True)
        websocket_manager.disconnect(websocket, task_id)
