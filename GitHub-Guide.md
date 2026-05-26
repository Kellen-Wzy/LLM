# GitHub 配置与使用完全指南

> 本文档基于实际项目部署经验整理，涵盖从零开始配置 GitHub 到成功推送代码的完整流程。

---

## 目录

1. [环境准备](#一环境准备)
2. [Git 基础配置](#二git-基础配置)
3. [SSH Key 配置](#三ssh-key-配置)
4. [HTTPS 推送方式](#四https-推送方式)
5. [仓库初始化与推送](#五仓库初始化与推送)
6. [常见错误与解决方案](#六常见错误与解决方案)
7. [安全最佳实践](#七安全最佳实践)
8. [常用 Git 命令速查](#八常用-git-命令速查)

---

## 一、环境准备

### 1.1 安装 Git

**Windows：**
```bash
# 下载地址：https://git-scm.com/download/win
# 安装后打开 Git Bash 或 PowerShell 验证
git --version
```

**验证安装：**
```bash
git --version
# 输出：git version 2.x.x.windows.x
```

### 1.2 注册 GitHub 账号

1. 访问 https://github.com/signup
2. 填写用户名、邮箱、密码
3. 完成邮箱验证

---

## 二、Git 基础配置

### 2.1 设置用户信息

```bash
# 设置用户名（与 GitHub 用户名一致）
git config user.name "YourUsername"

# 设置邮箱（与 GitHub 注册邮箱一致）
git config user.email "your-email@example.com"
```

**作用：** 每次提交代码时，Git 会记录是谁提交的。这两个信息会显示在提交历史中。

### 2.2 查看当前配置

```bash
git config --list
```

### 2.3 配置级别

```bash
# 仅对当前仓库生效（推荐）
git config user.name "xxx"

# 对所有仓库生效
git config --global user.name "xxx"
```

---

## 三、SSH Key 配置

### 3.1 什么是 SSH Key？

SSH Key 是一种安全认证方式，用于在本地和 GitHub 之间建立安全连接，无需每次输入密码。

**工作原理：**
```
本地生成一对密钥：
├── 私钥（id_ed25519）    → 保存在本地，不能泄露
└── 公钥（id_ed25519.pub）→ 上传到 GitHub

推送代码时：
本地用私钥签名 → GitHub 用公钥验证 → 认证通过
```

### 3.2 生成 SSH Key

```bash
# 生成 ed25519 算法的密钥（推荐）
ssh-keygen -t ed25519 -C "your-email@example.com"
```

**执行过程：**
```
Generating public/private ed25519 key pair.
Enter file in which to save the key (C:\Users\YourName/.ssh/id_ed25519):  # 直接回车
Enter passphrase (empty for no passphrase):  # 直接回车（空密码）
Enter same passphrase again:  # 直接回车
```

**参数说明：**
- `-t ed25519`：使用 ed25519 算法（更安全、更快）
- `-C "邮箱"`：注释，用于标识密钥

### 3.3 查看公钥

```bash
cat ~/.ssh/id_ed25519.pub
```

**输出示例：**
```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx your-email@example.com
```

**复制整行内容**（从 `ssh-ed25519` 开头到邮箱结束）

### 3.4 将公钥添加到 GitHub

1. 打开 https://github.com/settings/keys
2. 点击 **New SSH key**
3. 填写：
   - **Title：** 任意名称（如 "My PC"、"公司电脑"）
   - **Key：** 粘贴刚才复制的公钥
4. 点击 **Add SSH key**

### 3.5 测试 SSH 连接

```bash
ssh -T git@github.com
```

**成功输出：**
```
Hi YourUsername! You've successfully authenticated, but GitHub does not provide shell access.
```

### 3.6 SSH 连接失败的解决方案

#### 问题：Host key verification failed

**原因：** GitHub 的主机密钥未添加到 known_hosts

**解决方案：**
```bash
# 方法一：手动添加
ssh-keyscan github.com >> ~/.ssh/known_hosts

# 方法二：首次连接时手动确认
ssh -T git@github.com
# 提示 Are you sure you want to continue connecting (yes/no)?
# 输入 yes
```

#### 问题：Windows SSH 版本过旧

**错误信息：**
```
choose_kex: unsupported KEX method sntrup761x25519-sha512@openssh.com
```

**原因：** Windows 自带的 OpenSSH 版本较旧，不支持 GitHub 新的加密算法

**解决方案：**
```bash
# 方案一：使用 HTTPS 替代（推荐）
git remote set-url origin https://github.com/Username/Repo.git

# 方案二：更新 OpenSSH
winget install Microsoft.OpenSSH.Beta
```

---

## 四、HTTPS 推送方式

### 4.1 什么是 HTTPS？

HTTPS 是另一种推送方式，通过用户名 + Token 认证。

**SSH vs HTTPS 对比：**

| 特性 | SSH | HTTPS |
|------|-----|-------|
| 认证方式 | 密钥对 | 用户名 + Token |
| 配置复杂度 | 较高 | 较低 |
| 安全性 | 更高 | 较高 |
| 适用场景 | 固定机器 | 临时使用 |

### 4.2 生成 Personal Access Token (PAT)

**为什么需要 Token？**
GitHub 已不支持密码登录，必须使用 Token。

**生成步骤：**

1. 打开 https://github.com/settings/tokens
2. 点击 **Generate new token (classic)**
3. 填写配置：
   - **Note：** 令牌名称（如 "llm-demo"）
   - **Expiration：** 过期时间（建议 90 天）
   - **Select scopes：** 勾选 **repo**（完整仓库权限）
4. 点击 **Generate token**
5. **立即复制 Token**（只显示一次！）

**Token 示例：**
```
ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 4.3 使用 HTTPS 推送

```bash
# 设置远程仓库为 HTTPS
git remote set-url origin https://github.com/Username/Repo.git

# 推送
git push -u origin main
```

**提示输入认证信息：**
```
Username for 'https://github.com': YourUsername
Password for 'https://YourUsername@github.com': 粘贴你的Token
```

### 4.4 缓存认证信息（避免重复输入）

```bash
# 永久缓存
git config --global credential.helper store

# 缓存 15 分钟
git config --global credential.helper cache
```

---

## 五、仓库初始化与推送

### 5.1 创建远程仓库

1. 打开 https://github.com/new
2. 填写：
   - **Repository name：** 仓库名称（如 "LLM"）
   - **Description：** 描述（可选）
   - **Public/Private：** 可见性
   - **不要勾选** "Add a README file"（本地已有）
3. 点击 **Create repository**

### 5.2 本地仓库初始化

```bash
# 进入项目目录
cd /path/to/your/project

# 初始化 Git 仓库
git init

# 配置用户信息
git config user.name "YourUsername"
git config user.email "your-email@example.com"
```

### 5.3 关联远程仓库

```bash
# SSH 方式
git remote add origin git@github.com:Username/Repo.git

# HTTPS 方式
git remote add origin https://github.com/Username/Repo.git
```

### 5.4 添加文件并提交

```bash
# 添加所有文件到暂存区
git add .

# 查看状态
git status

# 提交
git commit -m "Initial commit: 项目描述"
```

### 5.5 推送到远程仓库

```bash
# 重命名分支为 main（GitHub 默认分支名）
git branch -M main

# 推送并设置上游分支
git push -u origin main
```

**参数说明：**
- `-u`：设置上游分支，之后直接 `git push` 即可
- `origin`：远程仓库名称
- `main`：分支名称

### 5.6 强制推送（覆盖远程）

```bash
git push -u origin main --force
```

**警告：** 强制推送会覆盖远程仓库的所有内容，仅在确定需要时使用！

---

## 六、常见错误与解决方案

### 6.1 权限错误

**错误：**
```
Permission denied (publickey)
```

**原因：** SSH Key 未配置或配置错误

**解决：**
1. 检查公钥是否添加到 GitHub
2. 检查 SSH 连接：`ssh -T git@github.com`

### 6.2 认证失败

**错误：**
```
remote: Support for password authentication was removed on August 13, 2021
```

**原因：** 使用密码登录，GitHub 已不支持

**解决：** 使用 Personal Access Token

### 6.3 密钥泄露被阻止

**错误：**
```
remote: error: GH013: Repository rule violations found for refs/heads/main
remote: - Push cannot contain secrets
```

**原因：** 代码中包含 API Key、密码等敏感信息

**解决方案：**

**方案一：允许该密钥（密钥已更换时）**
1. 访问错误信息中提供的链接
2. 点击 **Allow secret**

**方案二：移除密钥并重写历史**
```bash
# 删除 .git 目录
Remove-Item -Recurse -Force .git

# 重新初始化
git init
git config user.name "YourUsername"
git config user.email "your-email@example.com"
git remote add origin https://github.com/Username/Repo.git

# 确保密钥已从代码中移除后
git add .
git commit -m "Initial commit"
git push -u origin main --force
```

### 6.4 分支名称问题

**错误：**
```
error: src refspec main does not match any
```

**原因：** 本地分支名与推送的分支名不一致

**解决：**
```bash
# 查看当前分支
git branch

# 重命名为 main
git branch -M main
```

### 6.5 远程仓库已存在内容

**错误：**
```
! [rejected]        main -> main (fetch first)
```

**原因：** 远程仓库有本地没有的提交

**解决：**
```bash
# 方案一：先拉取再推送
git pull origin main --allow-unrelated-histories
git push -u origin main

# 方案二：强制推送（覆盖远程）
git push -u origin main --force
```

### 6.6 文件名编码问题

**现象：**
```
warning: in the working copy of 'customs-declaration/code/澶氬晢鍝佹敼閫犳柟妗?md'
```

**原因：** 中文文件名在 Git 中编码显示异常

**解决：**
```bash
# 设置 Git 支持中文文件名
git config --global core.quotepath false
```

---

## 七、安全最佳实践

### 7.1 绝对不要提交的内容

| 类型 | 示例 |
|------|------|
| API Keys | `API_KEY=sk-xxxxx` |
| 密码 | `password=123456` |
| 私钥文件 | `id_rsa`, `id_ed25519` |
| 环境变量文件 | `.env`, `env.sh` |
| 数据库文件 | `*.db`, `*.sqlite3` |
| 上传的文件 | `uploads/` |

### 7.2 使用环境变量

**错误示例：**
```python
API_KEY = "sk-xxxxx"  # 硬编码，会被提交
```

**正确示例：**
```python
import os
API_KEY = os.environ.get("API_KEY", "")  # 从环境变量读取
```

### 7.3 配置 .gitignore

创建 `.gitignore` 文件，排除敏感文件：

```gitignore
# 环境变量
.env
env.sh
*.env

# Python
__pycache__/
*.pyc

# Node.js
node_modules/

# 上传文件
uploads/

# 数据库
*.db
*.sqlite3

# IDE
.vscode/
.idea/
```

### 7.4 创建环境变量模板

创建 `env.example.sh` 作为模板：

```bash
#!/bin/bash
# 复制此文件为 env.sh 并填入真实值
export API_KEY="your-api-key-here"
export API_SECRET="your-api-secret-here"
```

**使用流程：**
```bash
cp env.example.sh env.sh
# 编辑 env.sh 填入真实密钥
# env.sh 已被 .gitignore 排除，不会被提交
```

### 7.5 密钥泄露后的处理

1. **立即更换密钥**：到服务商控制台重新生成
2. **移除代码中的密钥**：替换为环境变量
3. **重写 Git 历史**：删除 `.git` 目录重新初始化
4. **检查其他地方**：确认密钥未在其他地方使用

---

## 八、常用 Git 命令速查

### 8.1 仓库操作

```bash
git init                    # 初始化仓库
git clone <url>             # 克隆远程仓库
git remote add origin <url> # 关联远程仓库
git remote -v               # 查看远程仓库
```

### 8.2 文件操作

```bash
git add .                   # 添加所有文件
git add <file>              # 添加指定文件
git status                  # 查看状态
git diff                    # 查看修改内容
```

### 8.3 提交操作

```bash
git commit -m "描述"        # 提交
git log                     # 查看提交历史
git log --oneline           # 简洁模式
```

### 8.4 分支操作

```bash
git branch                  # 查看分支
git branch <name>           # 创建分支
git checkout <name>         # 切换分支
git checkout -b <name>      # 创建并切换
git branch -M main          # 重命名当前分支为 main
```

### 8.5 远程操作

```bash
git push -u origin main     # 推送
git pull origin main        # 拉取
git fetch                   # 获取远程更新
```

### 8.6 撤销操作

```bash
git checkout -- <file>      # 撤销文件修改
git reset HEAD <file>       # 取消暂存
git reset --soft HEAD~1     # 撤销最后一次提交（保留修改）
git reset --hard HEAD~1     # 撤销最后一次提交（丢弃修改）
```

---

## 九、完整流程总结

### 场景一：新项目推送到 GitHub

```bash
# 1. 创建远程仓库（GitHub 网页）

# 2. 本地初始化
cd /path/to/project
git init
git config user.name "Username"
git config user.email "email@example.com"

# 3. 关联远程仓库
git remote add origin https://github.com/Username/Repo.git

# 4. 添加文件并提交
git add .
git commit -m "Initial commit"

# 5. 推送
git branch -M main
git push -u origin main
```

### 场景二：已有项目推送到新仓库

```bash
# 1. 创建远程仓库（GitHub 网页）

# 2. 关联远程仓库
git remote add origin https://github.com/Username/Repo.git

# 3. 推送
git branch -M main
git push -u origin main
```

### 场景三：强制推送覆盖远程

```bash
# 确认本地代码是最新版本后
git push -u origin main --force
```

---

## 十、学习资源

### 官方文档
- [GitHub Docs](https://docs.github.com)
- [Git 官方文档](https://git-scm.com/doc)

### 推荐教程
- [Git 入门指南](https://git-scm.com/book/zh/v2)
- [GitHub Skills](https://skills.github.com)

### 常用工具
- [GitHub Desktop](https://desktop.github.com) - 图形化界面
- [VS Code Git 集成](https://code.visualstudio.com/docs/editor/versioncontrol)

---

## 附录：本次项目实战记录

### 遇到的问题及解决过程

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| SSH Host key verification failed | GitHub 主机密钥未添加 | `ssh-keyscan github.com >> ~/.ssh/known_hosts` |
| SSH 版本过旧 | Windows OpenSSH 不支持新算法 | 改用 HTTPS 方式 |
| Push protection 阻止 | 代码中包含 API Key | 移除密钥，重新初始化仓库 |
| PowerShell 语法错误 | PowerShell 不支持 `\` 续行 | 使用 PowerShell 原生命令 |
| `rm -rf` 命令不存在 | PowerShell 的 rm 是 Remove-Item | 使用 `Remove-Item -Recurse -Force` |

### 最终成功的命令序列

```bash
# PowerShell 环境
Remove-Item -Recurse -Force .git
git init
git config user.name "Kellen-Wzy"
git config user.email "2629364694@qq.com"
git remote add origin https://github.com/Kellen-Wzy/LLM.git
git add .
git commit -m "Initial commit: LLM project collection"
git branch -M main
git push -u origin main --force
```

---

**文档版本：** v1.0
**最后更新：** 2026-05-26
**适用环境：** Windows 11 + PowerShell + Git
