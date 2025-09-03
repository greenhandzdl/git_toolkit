"""Git 环境配置插件

提供在 Debian 系统上自动化配置 Git 环境的功能，包括：

- 检查并安装 Git
- 配置 SSH 私钥和公钥
- 设置 Git 全局用户信息

插件通过 `git_prepare` 方法由 Agent 自动调用，无需额外参数。
"""

import asyncio
import shutil
from pathlib import Path
from typing import Tuple

from pydantic import Field

from nekro_agent.services.plugin.base import NekroPlugin, ConfigBase, SandboxMethodType
from nekro_agent.api.schemas import AgentCtx
from nekro_agent.core import logger
from nekro_agent.api.plugin import (
    ConfigBase,
    ExtraField,
    NekroPlugin,
    SandboxMethodType,
)

# ----------------------------------------------------------------------
# 插件实例
# ----------------------------------------------------------------------
plugin = NekroPlugin(
    name="git_toolkit",
    module_name="git_toolkit",
    description="用于 Git 环境设置。",
    version="0.1.0",
    author="greenhandzdl",
    url="https://github.com/greenhandzdl/git_toolkit",
)


# ----------------------------------------------------------------------
# 配置类
# ----------------------------------------------------------------------
@plugin.mount_config()
class GitToolkitConfig(ConfigBase):
    """Git 环境插件配置"""

    git_user_name: str = Field(
        default="Your Name",
        title="Git 用户名",
        description="用于 Git 提交的用户名",
    )
    git_user_email: str = Field(
        default="you@example.com",
        title="Git 邮箱",
        description="用于 Git 提交的邮箱地址",
    )
    ssh_private_key_filename: str = Field(
        default="id_rsa",
        title="SSH 私钥文件名",
        description="私钥文件的名称，例如 'id_rsa'",
    )
    ssh_private_key_content: str = Field(
        default="",
        title="SSH 私钥内容",
        description="完整的 SSH 私钥文本内容",
        json_schema_extra=ExtraField(is_textarea=True).model_dump(),
    )
    ssh_public_key_filename: str = Field(
        default="id_rsa.pub",
        title="SSH 公钥文件名",
        description="公钥文件的名称，例如 'id_rsa.pub'",
    )
    ssh_public_key_content: str = Field(
        default="",
        title="SSH 公钥内容",
        description="完整的 SSH 公钥文本内容",
        json_schema_extra=ExtraField(is_textarea=True).model_dump(),
    )


# 获取插件配置实例
config = plugin.get_config(GitToolkitConfig)


# ----------------------------------------------------------------------
# 辅助函数
# ----------------------------------------------------------------------
def _log_error(message: str, exc: Exception) -> None:
    """记录错误日志并附加异常信息。

    Args:
        message: 错误描述信息。
        exc: 捕获的异常实例。
    """
    logger.error(f"{message}: {exc}")


async def _run_shell_command(command: str) -> Tuple[int, str, str]:
    """异步执行 shell 命令并返回结果。

    Args:
        command: 要执行的完整 shell 命令字符串。

    Returns:
        Tuple[int, str, str]: (返回码, 标准输出, 标准错误)

    Raises:
        RuntimeError: 当命令执行出现异常时抛出。
    """
    proc = await asyncio.create_subprocess_shell(
        command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await proc.communicate()
    stdout = stdout_bytes.decode().strip()
    stderr = stderr_bytes.decode().strip()
    return proc.returncode, stdout, stderr


# ----------------------------------------------------------------------
# 主功能：Git 环境准备
# ----------------------------------------------------------------------
@plugin.mount_sandbox_method(
    SandboxMethodType.AGENT,
    name="Git 环境准备",
    description="检查并安装 Git，配置 SSH 密钥以及设置全局 Git 用户信息",
)
async def git_prepare(_ctx: AgentCtx) -> str:
    """自动化配置 Git 环境，包括安装 Git、写入 SSH 密钥并设置全局 Git 用户信息。

    Returns:
        str: 操作结果的简要描述，包含成功的步骤或错误信息。

    Example:
        git_prepare()
    """
    try:
        # --------------------------------------------------------------
        # 1. 检查 Git 是否已安装
        # --------------------------------------------------------------
        git_path = shutil.which("git")
        if git_path:
            logger.info("Git 已安装，路径: %s", git_path)
        else:
            logger.info("Git 未检测到，开始安装...")
            install_cmd = "apt-get update && apt-get install -y git"
            rc, _, err = await _run_shell_command(install_cmd)
            if rc != 0:
                _log_error("Git 安装失败", Exception(err))
                return f"Git 安装失败: {err}"
            logger.info("Git 安装成功")

        # --------------------------------------------------------------
        # 2. 确保 ~/.ssh 目录存在并设置权限
        # --------------------------------------------------------------
        ssh_dir: Path = Path.home() / ".ssh"
        try:
            ssh_dir.mkdir(parents=True, exist_ok=True)
            ssh_dir.chmod(0o700)
            logger.info("已创建或确认 ~/.ssh 目录，权限已设为 700")
        except Exception as e:
            _log_error("创建或设置 ~/.ssh 目录失败", e)
            return f"创建或设置 ~/.ssh 目录失败: {e}"

        # --------------------------------------------------------------
        # 3. 写入 SSH 私钥
        # --------------------------------------------------------------
        private_key_path = ssh_dir / config.ssh_private_key_filename
        try:
            private_key_path.write_text(config.ssh_private_key_content, encoding="utf-8")
            private_key_path.chmod(0o600)
            logger.info(
                "SSH 私钥已写入 %s，权限设为 600", private_key_path
            )
        except Exception as e:
            _log_error("写入 SSH 私钥文件失败", e)
            return f"写入 SSH 私钥文件失败: {e}"

        # --------------------------------------------------------------
        # 4. 写入 SSH 公钥
        # --------------------------------------------------------------
        public_key_path = ssh_dir / config.ssh_public_key_filename
        try:
            public_key_path.write_text(config.ssh_public_key_content, encoding="utf-8")
            public_key_path.chmod(0o644)
            logger.info(
                "SSH 公钥已写入 %s，权限设为 644", public_key_path
            )
        except Exception as e:
            _log_error("写入 SSH 公钥文件失败", e)
            return f"写入 SSH 公钥文件失败: {e}"

        # --------------------------------------------------------------
        # 5. 设置 Git 全局 user.name
        # --------------------------------------------------------------
        rc, _, err = await _run_shell_command(
            f'git config --global user.name "{config.git_user_name}"'
        )
        if rc != 0:
            _log_error("设置 Git user.name 失败", Exception(err))
            return f"设置 Git user.name 失败: {err}"
        logger.info("Git 全局 user.name 已设置为 %s", config.git_user_name)

        # --------------------------------------------------------------
        # 6. 设置 Git 全局 user.email
        # --------------------------------------------------------------
        rc, _, err = await _run_shell_command(
            f'git config --global user.email "{config.git_user_email}"'
        )
        if rc != 0:
            _log_error("设置 Git user.email 失败", Exception(err))
            return f"设置 Git user.email 失败: {err}"
        logger.info("Git 全局 user.email 已设置为 %s", config.git_user_email)

        # --------------------------------------------------------------
        # 所有步骤成功
        # --------------------------------------------------------------
        return (
            "Git 环境已成功配置：Git 已安装，SSH 密钥已写入，"
            "Git 全局用户信息已设置。"
        )
    except Exception as e:
        _log_error("Git 环境配置过程中出现未知错误", e)
        return f"Git 环境配置出现未知错误: {e}"


# ----------------------------------------------------------------------
# 清理方法（当前插件无持久资源）
# ----------------------------------------------------------------------
@plugin.mount_cleanup_method()
async def clean_up() -> None:
    """清理插件资源（当前插件无持久资源）"""
    # 该插件不保持长期资源，故无需额外清理逻辑
    logger.info("git_toolkit 插件清理完成")