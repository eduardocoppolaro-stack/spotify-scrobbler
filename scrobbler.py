import csv
import json
import os
from collections import Counter
import requests

CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
REFRESH_TOKEN = os.environ["SPOTIFY_REFRESH_TOKEN"]
ARQUIVO_CSV = "historico_spotify.csv"
ARQUIVO_ARTISTAS = "artistas.json"
COLUNAS = ["played_at", "musica", "artista", "album", "duracao_ms", "capa_url"]

# 1. Pede um Access Token novo usando o Refresh Token
token_res = requests.post(
    "https://accounts.spotify.com/api/token",
    data={"grant_type": "refresh_token", "refresh_token": REFRESH_TOKEN},
    auth=(CLIENT_ID, CLIENT_SECRET),
)
token_res.raise_for_status()
access_token = token_res.json()["access_token"]
headers = {"Authorization": f"Bearer {access_token}"}

# 2. Busca as últimas 50 músicas tocadas
res = requests.get(
    "https://api.spotify.com/v1/me/player/recently-played?limit=50",
    headers=headers,
)
res.raise_for_status()
itens = res.json().get("items", [])

# Mapa de capas e IDs de artistas das músicas recentes
capas_por_chave = {}
ids_artistas_recentes = {}
for item in itens:
    track = item["track"]
    imagens = track["album"].get("images", [])
    capa_url = imagens[1]["url"] if len(imagens) > 1 else (imagens[0]["url"] if imagens else "")
    if capa_url:
        capas_por_chave[(track["name"], track["album"]["name"])] = capa_url
    for art in track["artists"]:
        ids_artistas_recentes[art["name"]] = art["id"]

# 3. Lê o histórico atual e preenche capas vazias
ja_salvos = set()
linhas_existentes = []
capas_preenchidas = 0

if os.path.isfile(ARQUIVO_CSV):
    with open(ARQUIVO_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ja_salvos.add(row["played_at"])
            capa_atual = (row.get("capa_url") or "").strip()
            if not capa_atual:
                nova_capa = capas_por_chave.get((row.get("musica", ""), row.get("album", "")), "")
                if nova_capa:
                    capa_atual = nova_capa
                    capas_preenchidas += 1
            linhas_existentes.append([
                row.get("played_at", ""),
                row.get("musica", ""),
                row.get("artista", ""),
                row.get("album", ""),
                row.get("duracao_ms", ""),
                capa_atual,
            ])

# 4. Adiciona as músicas novas
novas = 0
for item in reversed(itens):
    played_at = item["played_at"]
    if played_at not in ja_salvos:
        track = item["track"]
        artistas = ", ".join(a["name"] for a in track["artists"])
        imagens = track["album"].get("images", [])
        capa_url = imagens[1]["url"] if len(imagens) > 1 else (imagens[0]["url"] if imagens else "")
        linhas_existentes.append([
            played_at,
            track["name"],
            artistas,
            track["album"]["name"],
            track["duration_ms"],
            capa_url,
        ])
        novas += 1

# 5. Salva o CSV atualizado
with open(ARQUIVO_CSV, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(COLUNAS)
    writer.writerows(linhas_existentes)

# 6. Atualiza fotos reais dos artistas (artistas.json)
fotos_artistas = {}
if os.path.isfile(ARQUIVO_ARTISTAS):
    with open(ARQUIVO_ARTISTAS, mode="r", encoding="utf-8") as f:
        fotos_artistas = json.load(f)

# Conta os artistas mais ouvidos no histórico inteiro
contagem_artistas = Counter()
for linha in linhas_existentes:
    for art in linha[2].split(","):
        nome = art.strip()
        if nome and nome != "Desconhecido":
            contagem_artistas[nome] += 1

# Pega até 40 artistas mais ouvidos que ainda não têm foto salva
faltando = [nome for nome, _ in contagem_artistas.most_common() if nome not in fotos_artistas][:40]
fotos_novas = 0

for nome in faltando:
    foto_url = ""
    try:
        if nome in ids_artistas_recentes:
            r = requests.get(f"https://api.spotify.com/v1/artists/{ids_artistas_recentes[nome]}", headers=headers)
            if r.ok:
                imgs = r.json().get("images", [])
                foto_url = imgs[1]["url"] if len(imgs) > 1 else (imgs[0]["url"] if imgs else "")
        else:
            r = requests.get(
                "https://api.spotify.com/v1/search",
                params={"q": nome, "type": "artist", "limit": 1},
                headers=headers,
            )
            if r.ok:
                resultados = r.json().get("artists", {}).get("items", [])
                if resultados:
                    imgs = resultados[0].get("images", [])
                    foto_url = imgs[1]["url"] if len(imgs) > 1 else (imgs[0]["url"] if imgs else "")
    except Exception:
        pass

    fotos_artistas[nome] = foto_url
    if foto_url:
        fotos_novas += 1

with open(ARQUIVO_ARTISTAS, mode="w", encoding="utf-8") as f:
    json.dump(fotos_artistas, f, ensure_ascii=False, indent=2)

print(f"Concluído! {novas} músicas novas, {capas_preenchidas} capas preenchidas e {fotos_novas} fotos de artistas salvas.")
