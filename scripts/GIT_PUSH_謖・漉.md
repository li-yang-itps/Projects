# 推送到 GitHub（公司电脑 · 免安装方案）

目标仓库：https://github.com/Rcom13/Projects.git

## 第 0 步：确认电脑上有没有 git

打开 cmd 或 PowerShell，输入 `git --version`。
- 有版本号 → 直接跳到第 2 步。
- 报错"不是内部或外部命令" → 走第 1 步。

## 第 1 步：免安装 PortableGit（无需管理员权限）

1. 打开 https://git-scm.com/download/win
2. 下载页面中的 **"Portable ('thumbdrive edition')"** 64-bit 版本
   （这是一个自解压包 `PortableGit-x.xx-64-bit.7z.exe`，**不是安装程序**，
   双击后只是解压文件，不写注册表、不需要管理员权限）
3. 解压到例如 `C:\Users\你的用户名\PortableGit`
4. 之后用它自带的 `git-cmd.exe`（在解压目录里）打开命令行窗口，
   在这个窗口里 git 命令即可用。

## 第 2 步：准备 GitHub 凭证

GitHub 已不支持密码推送，需要 Personal Access Token (PAT)：
1. 登录 GitHub → 右上角头像 → Settings → Developer settings
   → Personal access tokens → Tokens (classic) → Generate new token
2. 勾选 `repo` 权限，生成后**复制保存**（只显示一次）
3. 推送时用户名填 GitHub 用户名，密码处粘贴这个 token

## 第 3 步：推送

方式 A —— 直接双击 `scripts\push_to_github.bat`

方式 B —— 手动命令（在 llm-courtyard 目录下）：
```bash
git init
git branch -M main
git remote add origin https://github.com/Rcom13/Projects.git
git add -A
git commit -m "feat: llm-courtyard 阶段1-2 文字仿真原型"
git push -u origin main
```

若远端仓库已有文件（如自带 README）导致推送被拒：
```bash
git pull origin main --rebase --allow-unrelated-histories
git push -u origin main
```

## 建议：作为子目录推送

Projects.git 看起来是一个汇总仓库。若你想把本项目作为其中一个子目录：
把整个 `llm-courtyard` 文件夹放进你本地克隆的 Projects 仓库里再
add/commit/push 即可，`.gitignore` 已经写好，不会把 `.env`（API密钥）
和存档推上去。

⚠️ 再次提醒：`.env` 里有 API Key，已在 .gitignore 中排除，
   **绝对不要**把它改名或强制加入版本库。
