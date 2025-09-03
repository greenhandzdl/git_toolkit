# Git Toolkit

一个用于在 Debian 系统上自动化配置 Git 环境的插件工具。

## 功能

- 检查并安装 Git
- 配置 SSH 私钥和公钥
- 设置 Git 全局用户信息

## 使用方法

该插件通过 `git_prepare` 方法由 Agent 自动调用，无需额外参数。

## 配置项

- `git_user_name`: Git 用户名
- `git_user_email`: Git 邮箱
- `ssh_private_key_filename`: SSH 私钥文件名
- `ssh_private_key_content`: SSH 私钥内容
- `ssh_public_key_filename`: SSH 公钥文件名
- `ssh_public_key_content`: SSH 公钥内容

## 工作流程

1. 检查系统是否已安装 Git，如未安装则自动安装
2. 创建 `~/.ssh` 目录并设置适当权限
3. 写入 SSH 私钥和公钥文件并设置权限
4. 设置 Git 全局用户名和邮箱

## 作者

greenhandzdl

## 许可证

[MIT](./LICENSE)