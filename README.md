# OO SAY HI — Facebook +1 自動私訊機器人 v2（多篇貼文版）

有人在 posts.json 裡的任一篇貼文留言關鍵字，Facebook 立刻推播給這支程式，
程式就用粉專身份私訊對方，不用等排程檢查，幾秒內就回。

已預設好這篇：
- 粉專：OO SAY HI（`100063899612488`）
- 貼文：2026-09-24 富士山民宿那篇（`1610082284465077`）
- 關鍵字：`+1`

## 新增貼文怎麼做（v2）

不用改程式、不用改環境變數，只要在 `posts.json` 加一筆：

```json
{
  "name": "新貼文名稱",
  "post_id": "新貼文的數字 ID",
  "post_url": "新貼文連結",
  "trigger": "+1",
  "message": "要私訊給對方的文字",
  "public_reply": "已私訊給你囉，請收一下 Messenger 陌生訊息，謝謝！"
}
```

加完推上 GitHub，Render 重新部署就生效。
每篇可以有自己的關鍵字和私訊內容。
`post_id` 怎麼拿：把貼文連結貼給 Muse，Muse 會幫你查。

## 檔案

- `app.py`：主程式，Webhook + 私訊 + 公開回覆 + 防重複
- `requirements.txt`：Flask、requests、gunicorn
- `.env.example`：設定範本，複製成 `.env` 再填
- `Dockerfile`：部署用
- `render.yaml`：一鍵部署到 Render 用
- `seen.json`：已私訊過的留言 ID，不會重複傳

## 上線前一定要改的三件事

1. **私訊內容**：`app.py` 裡的 `MESSAGE_TEMPLATE`
   現在是範例文字，要換成真正的民宿名稱、Tripadvisor / Jalan 連結。
2. **Page Access Token**：`PAGE_ACCESS_TOKEN`
   在 Meta 開發者後台拿，不要寫進程式碼、不要貼給別人。
3. **VERIFY_TOKEN**：自己設一組密碼，Meta 設定 Webhook 時要對得上。

## 部署（選一種，推薦 Render）

### Render
1. 把這個資料夾推上 GitHub
2. Render → New → Web Service，選這個 repo
3. 它會讀 `render.yaml` 自動裝好
4. Environment 加上 `PAGE_ACCESS_TOKEN`、`VERIFY_TOKEN` 等變數
5. 拿到公開網址，例如 `https://oosayhi-bot.onrender.com`

### 本機測試
```bash
cd facebook-plus1-bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # 填好再跑
python3 app.py
# 另開一個終端機
curl http://localhost:8080/health
curl "http://localhost:8080/webhook?hub.mode=subscribe&hub.verify_token=oosayhi-verify-123&hub.challenge=hello"
```

## 在 Meta 設定 Webhook

1. https://developers.facebook.com → 建立 App → 類型選「其他」
2. 加入產品：Webhook、Messenger、Facebook Login
3. Webhook → 新增訂閱：
   - 回呼網址：`https://你的網址/webhook`
   - 驗證權杖：跟 `VERIFY_TOKEN` 一模一樣
   - 訂閱欄位：`feed`、`messages`
4. 粉專授權：給 `pages_read_engagement`、`pages_messaging`、
   `pages_manage_metadata`，並訂閱粉專的 Webhook
5. 拿 Page Access Token，填進環境變數

設定好後，用另一個帳號在貼文留言 `+1` 測試，
幾秒內應該會收到粉專私訊，留言下方也會有一句「已私訊給你囉」。

## 注意事項

- 私訊是用 Facebook 官方的 `private_replies`，只能回覆留言者，
  不能主動私訊沒留言過的人。
- Messenger 也有 24 小時規則，超過時間就只能用有核准範本的訊息。
- 不要用這支程式去洗版、發廣告，臉書會停權粉專。
- Token 外洩要立刻在 Meta 後台重設。
