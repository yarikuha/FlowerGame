# 花語小舖

## 本機執行

    pip install -r requirements.txt
    python app.py

開啟 http://127.0.0.1:5000

玩家上傳的作品存在 `works.db`（SQLite），所有連到這台伺服器的玩家都看得到彼此的作品。

## 讓別人連線（正式部署）

在 Render、PythonAnywhere 等平台部署，啟動指令用：

    gunicorn app:app

`requirements.txt` 已包含 gunicorn。注意：免費方案的磁碟可能在重新部署或休眠後清空，`works.db` 會跟著重置。
需要長期保存作品，請改用平台提供的持久磁碟或外部資料庫。

## 只放 index.html（GitHub Pages）

遊戲仍可玩，但沒有伺服器，作品只會存在玩家自己的瀏覽器，看不到別人的。
