"""
Anthropic 格式的 API 客户端
用于调用 Kimi Coding Plan API
"""

import os
import httpx
from typing import List, Dict, Optional
from config import settings


class AnthropicClient:
    """Anthropic 格式的 API 客户端"""
    
    def __init__(self, api_key: str = None, base_url: str = None):
        self.api_key = api_key or settings.MOONSHOT_API_KEY
        self.base_url = base_url or "https://api.kimi.com/coding"
        self.model = "kimi-for-coding"
        
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.3,
        stream: bool = False
    ):
        """
        调用聊天完成 API
        
        Args:
            messages: 消息列表
            max_tokens: 最大输出 token 数
            temperature: 温度参数
            stream: 是否流式输出
        """
        headers = {
            'x-api-key': self.api_key,
            'anthropic-version': '2023-06-01',
            'content-type': 'application/json'
        }
        
        # Anthropic 格式需要 system 单独处理
        system_message = None
        chat_messages = []
        
        for msg in messages:
            if msg['role'] == 'system':
                system_message = msg['content']
            else:
                chat_messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
        
        payload = {
            'model': self.model,
            'messages': chat_messages,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'stream': stream
        }
        
        if system_message:
            payload['system'] = system_message
        
        with httpx.Client(timeout=60) as client:
            response = client.post(
                f'{self.base_url}/v1/messages',
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()
    
    def chat_completion_stream(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2000,
        temperature: float = 0.3
    ):
        """流式调用"""
        headers = {
            'x-api-key': self.api_key,
            'anthropic-version': '2023-06-01',
            'content-type': 'application/json'
        }
        
        system_message = None
        chat_messages = []
        
        for msg in messages:
            if msg['role'] == 'system':
                system_message = msg['content']
            else:
                chat_messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
        
        payload = {
            'model': self.model,
            'messages': chat_messages,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'stream': True
        }
        
        if system_message:
            payload['system'] = system_message
        
        with httpx.Client(timeout=60) as client:
            with client.stream(
                'POST',
                f'{self.base_url}/v1/messages',
                headers=headers,
                json=payload
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if line:
                        yield line


def get_anthropic_client():
    """获取 Anthropic 客户端实例"""
    api_key = os.getenv("MOONSHOT_API_KEY")
    if not api_key:
        raise ValueError("未配置 MOONSHOT_API_KEY")
    
    base_url = os.getenv("ANTHROPIC_BASE_URL", "https://api.kimi.com/coding")
    return AnthropicClient(api_key=api_key, base_url=base_url)
