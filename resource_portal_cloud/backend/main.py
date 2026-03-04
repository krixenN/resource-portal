from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from reportlab.pdfgen import canvas
import os

app = FastAPI(title="Resource Portal API", version="cloud-1.0")

# CORS (Vercel will call this API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- встроенный демонстрационный набор данных (2015–2023) ---
regions = [
    "Республика Татарстан",
    "Республика Башкортостан",
    "Красноярский край",
    "Кемеровская область",
    "Сахалинская область",
    "Ханты-Мансийский АО — Югра",
    "Ямало-Ненецкий АО",
    "Тюменская область",
    "Краснодарский край",
]
resources = ["oil", "gas", "coal", "forest", "water", "agri"]

rng = np.random.default_rng(42)
rows = []
for r in regions:
    base_pop = int(rng.integers(900_000, 4_500_000))
    for y in range(2015, 2024):
        # небольшая динамика населения
        pop = base_pop + int(rng.integers(-50_000, 50_000))
        for res in resources:
            production = float(rng.integers(40, 260))
            reserves = float(rng.integers(400, 3200))
            rows.append({
                "region": r,
                "resource": res,
                "year": y,
                "production": production,
                "reserves": reserves,
                "population": float(max(pop, 100_000)),
            })

df = pd.DataFrame(rows)

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/regions")
def regions_list():
    return sorted(df["region"].unique().tolist())

@app.get("/api/top")
def top(resource: str, year: int, n: int = 10):
    d = df[(df["resource"] == resource) & (df["year"] == year)].copy()
    d = d.sort_values("production", ascending=False).head(n)
    return d[["region", "production"]].to_dict(orient="records")

@app.get("/api/indices")
def indices(year: int):
    d = df[df["year"] == year].copy()
    d["res_pc"] = d["reserves"] / d["population"]

    # HHI по структуре добычи
    hhi = d.groupby("region")["production"].apply(lambda x: float(((x / x.sum()) ** 2).sum()))

    out = d.groupby("region")["res_pc"].mean().to_frame()
    out["hhi"] = hhi

    mx = float(out["res_pc"].max()) if len(out) else 0.0
    norm = (out["res_pc"] / mx) if mx > 0 else 0.0
    out["vulnerability"] = (out["hhi"] + (1 - norm)) / 2

    out = out.reset_index().rename(columns={"res_pc": "resource_per_capita"})
    return out.to_dict(orient="records")

@app.get("/api/clusters")
def clusters(year: int, k: int = 4):
    idx = pd.DataFrame(indices(year))
    if idx.empty:
        return []
    X = idx[["resource_per_capita", "hhi"]].to_numpy()
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    idx["cluster"] = km.fit_predict(X)
    return idx[["region", "cluster"]].to_dict(orient="records")

@app.get("/api/report")
def report(region: str, year: int = 2023):
    # краткий PDF-отчет по региону
    tmp = "report.pdf"

    # базовая аналитика
    d = df[(df["region"] == region) & (df["year"] == year)].copy()
    if d.empty:
        # сделаем пустой отчет
        c = canvas.Canvas(tmp)
        c.setFont("Times-Roman", 12)
        c.drawString(72, 760, "Resource Portal Report")
        c.drawString(72, 740, f"Region: {region}")
        c.drawString(72, 720, f"Year: {year}")
        c.drawString(72, 700, "No data for this region/year.")
        c.save()
        return FileResponse(tmp, media_type="application/pdf", filename=f"report_{year}.pdf")

    # индексы
    all_idx = pd.DataFrame(indices(year))
    rec = all_idx[all_idx["region"] == region].iloc[0].to_dict()

    # подготовка
    top_res = d.sort_values("production", ascending=False).head(3)[["resource", "production"]].values.tolist()

    c = canvas.Canvas(tmp)
    c.setFont("Times-Roman", 14)
    c.drawString(72, 780, "Resource Portal — Short Analytical Report")
    c.setFont("Times-Roman", 12)
    c.drawString(72, 760, f"Region: {region}")
    c.drawString(72, 742, f"Year: {year}")

    c.drawString(72, 716, f"Resource per capita index: {rec['resource_per_capita']:.6f}")
    c.drawString(72, 698, f"HHI concentration index: {rec['hhi']:.6f}")
    c.drawString(72, 680, f"Vulnerability index: {rec['vulnerability']:.6f}")

    c.drawString(72, 650, "Top resources by production:")
    y = 632
    for rname, prod in top_res:
        c.drawString(90, y, f"- {rname}: {prod:.1f}")
        y -= 16

    c.drawString(72, y-10, "Conclusion:")
    c.drawString(90, y-26, "Use indices to identify mono-resource dependence and diversification priorities.")

    c.save()
    return FileResponse(tmp, media_type="application/pdf", filename=f"report_{year}.pdf")

# Render uses $PORT; local can still use 8000
# Start command is in render.yaml / README
