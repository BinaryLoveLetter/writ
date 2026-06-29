"""
WebSocket路由 - 实时进度推送
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
import hmac
import os
import logging

from web.api.services.websocket_service import websocket_manager
from web.api.services.task_manager import task_manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])

def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()


AUTH_TOKEN = _env_value("AUTH_TOKEN", "")


@router.websocket("/generator/{task_id}")
async def websocket_generator_progress(
    websocket: WebSocket,
    task_id: str,
    token: str = Query(default="")
):
    """
    WebSocket连接 - 接收生成任务实时进度

    使用方式：
    const ws = new WebSocket('ws://localhost:8000/api/ws/generator/{task_id}?token=YOUR_AUTH_TOKEN')
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        // 处理进度更新
    }
    """
    if AUTH_TOKEN and not hmac.compare_digest(token.strip(), AUTH_TOKEN):
        await websocket.close(code=4001, reason="认证失败")
        return

    await websocket_manager.connect(websocket, task_id)

    try:
        current_status = await task_manager.get_task_status(task_id)
        if current_status:
            await websocket_manager.send_progress_update(task_id, current_status)

        while True:
            data = await websocket.receive_text()
            logger.debug(f"收到WebSocket消息: {data}")

    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket, task_id)
        logger.info(f"WebSocket客户端断开: {task_id}")

    except Exception as e:
        logger.error(f"WebSocket错误: {e}", exc_info=True)
        websocket_manager.disconnect(websocket, task_id)
