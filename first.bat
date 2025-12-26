@echo off
chcp 65001 nul 2&1
echo ==============================================
echo 正在创建conda环境 chaoxing (Python 3.12)
echo ==============================================
 检查conda是否可用
conda --version nul 2&1
if errorlevel 1 (
    echo 错误 未找到conda，请确保AnacondaMiniconda已添加到系统环境变量中！
    pause
    exit b 1
)

 创建conda环境（指定Python 3.12版本）
conda create -y -n chaoxing python=3.12 nul 2&1
if errorlevel 1 (
    echo 错误 创建conda环境失败！请检查Python 3.12是否在你的conda源中可用
    pause
    exit b 1
)

echo ==============================================
echo 正在激活conda环境并安装Python依赖
echo ==============================================
 激活环境
call conda activate chaoxing
 安装依赖（使用清华源）
pip install -r requirements.txt -i httpspypi.tuna.tsinghua.edu.cnsimple

if errorlevel 1 (
    echo 错误 依赖安装失败！
    pause
    exit b 1
)

echo ==============================================
echo 环境配置完成！当前环境Python版本：
python --version
echo ==============================================
pause