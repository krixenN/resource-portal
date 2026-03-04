# resource-portal (Cloud demo: Render + Vercel)

## Что получится
- **Backend FastAPI** на Render: API + Swagger + PDF отчет
- **Frontend** на Vercel: карта + фильтры + графики + кнопка PDF

## 1) Backend (Render)
1. Render → New → **Blueprint**
2. Подключи GitHub repo **resource-portal**
3. Render сам прочитает `render.yaml` и создаст сервис
4. После деплоя открой:
   - `https://<your-render>.onrender.com/docs`

Скопируй базовый URL Render вида:
`https://<your-render>.onrender.com`

## 2) Frontend (Vercel)
1. Vercel → Add New Project → выбери repo **resource-portal**
2. Root Directory: **frontend**
3. После первого деплоя зайди в репозиторий и открой `frontend/vercel.json`
4. Замени `RENDER_URL_PLACEHOLDER` на URL Render (пример: `https://abc.onrender.com`)
5. Сделай Commit → Vercel автоматически передеплоит

## 3) Проверка
- Dashboard: `https://<your-vercel>.vercel.app`
- Swagger: `https://<your-render>.onrender.com/docs`
- PDF: кнопка «Скачать PDF‑отчёт» на дашборде
