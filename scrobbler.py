import csv
import os
import requests

CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
REFRESH_TOKEN = os.environ["SPOTIFY_REFRESH_TOKEN"]
ARQUIVO_CSV = "historico_spotify.csv"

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

# 3. Lê o que já está salvo para não duplicar
ja_salvos = set()
arquivo_existe = os.path.isfile(ARQUIVO_CSV)
if arquivo_existe:
    with open(ARQUIVO_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ja_salvos.add(row["played_at"])

# 4. Salva apenas as músicas novas (em ordem cronológica)
novas = 0
with open(ARQUIVO_CSV, mode="a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    if not arquivo_existe:
        writer.writerow(["played_at", "musica", "artista", "album", "duracao_ms"])

    for item in reversed(itens):
        played_at = item["played_at"]
        if played_at not in ja_salvos:
            track = item["track"]
            artistas = ", ".join(a["name"] for a in track["artists"])
            writer.writerow([
                played_at,
                track["name"],
                artistas,
                track["album"]["name"],
                track["duration_ms"],
            ])
            novas += 1

print(f"Concluído! {novas} músicas novas salvas.")
