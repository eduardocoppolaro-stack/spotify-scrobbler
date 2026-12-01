import csv
import os
import requests

CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
REFRESH_TOKEN = os.environ["SPOTIFY_REFRESH_TOKEN"]
ARQUIVO_CSV = "historico_spotify.csv"
COLUNAS = ["played_at", "musica", "artista", "album", "duracao_ms", "capa_url"]

# 1. Pede um Access Token novo usando o Refresh Token
token_res = requests.post(
    "https://accounts.spotify.com/api/token",
    data={"grant_type": "refresh_token", "refresh_token": REFRESH_TOKEN},
    auth=(CLIENT_ID, CLIENT_SECRET),
)
token_res.raise_for_status()
access_token = token_res.json()["access_token"]

# 2. Busca as últimas 50 músicas tocadas
headers = {"Authorization": f"Bearer {access_token}"}
res = requests.get(
    "https://api.spotify.com/v1/me/player/recently-played?limit=50",
    headers=headers,
)
res.raise_for_status()
itens = res.json().get("items", [])

# Mapa de capas para preencher músicas antigas que estavam sem capa
capas_por_chave = {}
for item in itens:
    track = item["track"]
    imagens = track["album"].get("images", [])
    capa_url = imagens[1]["url"] if len(imagens) > 1 else (imagens[0]["url"] if imagens else "")
    if capa_url:
        capas_por_chave[(track["name"], track["album"]["name"])] = capa_url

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

print(f"Concluído! {novas} músicas novas salvas e {capas_preenchidas} capas preenchidas.")
