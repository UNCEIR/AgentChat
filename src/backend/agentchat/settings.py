import os
import yaml
from loguru import logger
from types import SimpleNamespace
from pydantic.v1 import BaseSettings, Field

from agentchat.schema.common import MultiModels, ModelConfig, Tools, Rag

class Settings(BaseSettings):
    aliyun_oss: dict = {}
    redis: dict = {}
    mysql: dict = {}
    server: dict = {}
    langfuse: dict = {}
    whitelist_paths: list = []
    wechat_config: dict = {}
    multi_models: MultiModels = MultiModels()
    default_config: dict = {}

    tools: Tools = Tools()

    rag: Rag = Rag()


app_settings = Settings()

async def initialize_app_settings(file_path: str = None):
    global app_settings

    file_path = file_path or "agentchat/config.yaml"
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
            if data is None:
                logger.error("YAML 文件解析为空")
                return

            # 特殊处理multi_models配置
            if 'multi_models' in data:
                # 将字典转换为可以用点号访问的对象
                models_config = SimpleNamespace()
                for model_name, model_config in data['multi_models'].items():
                    setattr(models_config, model_name, ModelConfig(**model_config))
                data['multi_models'] = models_config

            if 'tools' in data:
                tools_config = SimpleNamespace()
                for tool_name, tool_config in data['tools'].items():
                    setattr(tools_config, tool_name, tool_config)
                data['tools'] = tools_config

            if 'rag' in data:
                rag_configs = SimpleNamespace()
                for rag_name, rag_config in data['rag'].items():
                    setattr(rag_configs, rag_name, rag_config)
                data['rag'] = rag_configs


            for key, value in data.items():
                setattr(app_settings, key, value)

            # 环境变量覆盖：如果 Docker 提供了 DATABASE_URL/REDIS_URL，优先使用它们
            db_url = os.getenv("DATABASE_URL")
            if db_url:
                endpoint = db_url
                if db_url.startswith("mysql://"):
                    endpoint = db_url.replace("mysql://", "mysql+pymysql://", 1)
                app_settings.mysql["endpoint"] = endpoint
                async_db = os.getenv("ASYNC_DATABASE_URL")
                if async_db:
                    app_settings.mysql["async_endpoint"] = async_db
                else:
                    app_settings.mysql["async_endpoint"] = endpoint.replace("mysql+pymysql://", "mysql+aiomysql://", 1)

            redis_url = os.getenv("REDIS_URL")
            if redis_url:
                app_settings.redis["endpoint"] = redis_url
    except Exception as e:
        logger.error(f"Yaml file loading error: {e}")
