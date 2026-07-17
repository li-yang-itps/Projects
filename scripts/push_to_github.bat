@echo off
chcp 65001 >nul
REM ============================================
REM  一键推送到 GitHub（在项目根目录的上一级不要运行，
REM  请在 llm-courtyard 目录内双击或命令行运行）
REM  首次推送需要 GitHub 用户名 + Personal Access Token
REM ============================================
cd /d "%~dp0.."

where git >nul 2>nul
if errorlevel 1 (
  echo [错误] 找不到 git。请参考 scripts\GIT_PUSH_指南.md 使用免安装 PortableGit。
  pause
  exit /b 1
)

if not exist .git (
  git init
  git branch -M main
  git remote add origin https://github.com/Rcom13/Projects.git
)

git add -A
git commit -m "feat: llm-courtyard 阶段1-2 文字仿真原型"
git push -u origin main
if errorlevel 1 (
  echo.
  echo [提示] 若推送被拒绝（远端已有内容），可执行：
  echo    git pull origin main --rebase --allow-unrelated-histories
  echo    git push -u origin main
)
pause
